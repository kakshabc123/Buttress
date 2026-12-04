"""Atomic and concurrency-safe file persistence utility for Buttress.

Provides atomic file replacement, cross-thread synchronization, multi-process
collision avoidance with unique temporary files, and exponential backoff on
Windows file-sharing collisions.
"""

from __future__ import annotations

import copy
import os
import stat
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Callable, Generator, Optional

import tomli_w

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

# Per-canonical-path thread locks to serialize in-process concurrent writers
_PATH_LOCKS: dict[str, threading.RLock] = {}
_REGISTRY_LOCK = threading.Lock()
_HELD_LOCK_DEPTHS = threading.local()
_ACTIVE_LOCK_FDS: set[int] = set()


def _open_and_register_lock_fd(lock_file: Path, flags: int) -> int:
    """Open a lock descriptor and register it atomically with respect to fork()."""
    with _REGISTRY_LOCK:
        fd = os.open(str(lock_file), flags)
        _ACTIVE_LOCK_FDS.add(fd)
        return fd


def _close_and_unregister_lock_fd(fd: int) -> None:
    """Unregister and close a lock descriptor atomically with respect to fork()."""
    with _REGISTRY_LOCK:
        _ACTIVE_LOCK_FDS.discard(fd)
        try:
            os.close(fd)
        except OSError:
            pass


def _before_fork() -> None:
    """Acquire registry lock before fork so lock state is consistent."""
    _REGISTRY_LOCK.acquire()


def _after_fork_parent() -> None:
    """Release registry lock in parent after fork."""
    _REGISTRY_LOCK.release()


def _after_fork_child() -> None:
    """Reset inherited lock state and close inherited lock fds in forked child.

    Closing inherited lock fds without calling flock(LOCK_UN) prevents
    descriptor leaks in the child while keeping the parent's OS lock intact.
    """
    global _REGISTRY_LOCK, _HELD_LOCK_DEPTHS
    for inherited_fd in list(_ACTIVE_LOCK_FDS):
        try:
            os.close(inherited_fd)
        except OSError:
            pass
    _ACTIVE_LOCK_FDS.clear()
    _PATH_LOCKS.clear()
    _HELD_LOCK_DEPTHS = threading.local()
    _REGISTRY_LOCK = threading.Lock()


if hasattr(os, "register_at_fork"):
    os.register_at_fork(
        before=_before_fork,
        after_in_parent=_after_fork_parent,
        after_in_child=_after_fork_child,
    )


def _canonical_lock_key(path: Path) -> str:
    """Return a canonical filesystem key for lock tracking."""
    resolved = path.resolve()
    return str(resolved).lower() if os.name == "nt" else str(resolved)


def _get_thread_held_locks() -> dict[str, int]:
    """Return per-thread lock re-entrancy depth map keyed by canonical path."""
    depths: dict[str, int] | None = getattr(_HELD_LOCK_DEPTHS, "depths", None)
    if depths is None:
        depths = {}
        _HELD_LOCK_DEPTHS.depths = depths
    return depths


def _get_thread_toml_buffers() -> dict[str, dict[str, Any]]:
    """Return per-thread active TOML transaction buffers keyed by canonical path."""
    buffers: dict[str, dict[str, Any]] | None = getattr(_HELD_LOCK_DEPTHS, "toml_buffers", None)
    if buffers is None:
        buffers = {}
        _HELD_LOCK_DEPTHS.toml_buffers = buffers
    return buffers


def _get_path_lock(path: Path) -> threading.RLock:
    """Obtain or create a re-entrant thread lock for a canonical file path."""
    canonical_key = _canonical_lock_key(path)
    with _REGISTRY_LOCK:
        if canonical_key not in _PATH_LOCKS:
            _PATH_LOCKS[canonical_key] = threading.RLock()
        return _PATH_LOCKS[canonical_key]


@contextmanager
def interprocess_file_lock(
    lock_path: Path,
    timeout: float = 15.0,
    poll_interval: float = 0.02,
) -> Generator[None, None, None]:
    """Acquire an operating-system-level exclusive file lock across independent processes.

    Uses `msvcrt.locking` on Windows and `fcntl.flock` on POSIX platforms.
    Guarantees cross-process mutual exclusion for transactional read-modify-write operations.
    """
    lock_file = lock_path.resolve()
    lock_file.parent.mkdir(parents=True, exist_ok=True)
    start_time = time.monotonic()
    owner_pid = os.getpid()
    locked = False
    fd = None

    try:
        flags = os.O_CREAT | os.O_RDWR
        if hasattr(os, "O_BINARY"):
            flags |= os.O_BINARY

        while not locked:
            try:
                if fd is None:
                    fd = _open_and_register_lock_fd(lock_file, flags)

                if sys.platform == "win32":
                    import msvcrt
                    msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
                    locked = True
                else:
                    import fcntl
                    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    locked = True
            except (BlockingIOError, OSError, PermissionError) as exc:
                if fd is not None:
                    _close_and_unregister_lock_fd(fd)
                    fd = None

                if time.monotonic() - start_time > timeout:
                    raise TimeoutError(f"Timed out acquiring interprocess lock on {lock_file}") from exc
                time.sleep(poll_interval)

        yield
    finally:
        if os.getpid() == owner_pid:
            if locked and fd is not None:
                try:
                    if sys.platform == "win32":
                        import msvcrt
                        msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
                    else:
                        import fcntl
                        fcntl.flock(fd, fcntl.LOCK_UN)
                except OSError:
                    pass
            if fd is not None:
                _close_and_unregister_lock_fd(fd)


@contextmanager
def locked_file_transaction(
    file_path: Path,
    *,
    timeout: float = 15.0,
) -> Generator[None, None, None]:
    """Acquire both in-process thread lock and OS-level interprocess lock for a file.

    Re-entrant on the same thread and canonical path: nested acquisitions reuse the
    active OS-level interprocess lock rather than opening a second file descriptor.
    """
    target = file_path.resolve()
    canonical_key = _canonical_lock_key(target)
    lock_path = target.with_suffix(target.suffix + ".lock")
    with _get_path_lock(target):
        held = _get_thread_held_locks()
        depth = held.get(canonical_key, 0)
        if depth > 0:
            held[canonical_key] = depth + 1
            try:
                yield
            finally:
                remaining = held.get(canonical_key, 0) - 1
                if remaining <= 0:
                    held.pop(canonical_key, None)
                else:
                    held[canonical_key] = remaining
            return

        with interprocess_file_lock(lock_path, timeout=timeout):
            held[canonical_key] = 1
            try:
                yield
            finally:
                remaining = held.get(canonical_key, 0) - 1
                if remaining <= 0:
                    held.pop(canonical_key, None)
                else:
                    held[canonical_key] = remaining


def update_toml_transaction(
    config_path: Path,
    modifier: Callable[[dict[str, Any]], None],
    *,
    timeout: float = 15.0,
    skip_if_unchanged: bool = False,
) -> dict[str, Any]:
    """Execute a read-modify-write operation under both in-process and inter-process locks.

    Guarantees:
    1. Cross-process isolation: No two processes can perform read-modify-write concurrently.
    2. Zero lost updates: Loads the latest state from disk, applies modifier, and atomically writes.
    3. TOML validity check: Ensures syntax is verified before replacing target file.
    4. Safe lock file handling.
    """
    target = config_path.resolve()
    canonical_key = _canonical_lock_key(target)

    with locked_file_transaction(target, timeout=timeout):
        active_buffers = _get_thread_toml_buffers()
        if canonical_key in active_buffers:
            # Nested inside an outer update_toml_transaction() on the same thread and file:
            # mutate the live outer buffer so neither inner nor outer updates are overwritten.
            live_data = active_buffers[canonical_key]
            modifier(live_data)
            return live_data

        # 1. Read latest raw data from disk
        if target.is_file() and target.stat().st_size > 0:
            raw_bytes = target.read_bytes()
            raw_data = tomllib.loads(raw_bytes.decode("utf-8")) if raw_bytes.strip() else {}
        else:
            raw_data = {}

        # 2. Apply modifications in place (tracking active buffer for any nested TOML updates)
        before_data = copy.deepcopy(raw_data) if skip_if_unchanged else None
        active_buffers[canonical_key] = raw_data
        try:
            modifier(raw_data)
        finally:
            active_buffers.pop(canonical_key, None)

        if skip_if_unchanged and raw_data == before_data:
            return raw_data

        # 3. Atomically persist with verification
        atomic_write_toml(target, raw_data)
        return raw_data


def atomic_write_bytes(
    target_path: Path,
    data: bytes,
    *,
    validate_func: Optional[Callable[[bytes], None]] = None,
    max_retries: int = 30,
    initial_backoff: float = 0.01,
) -> None:
    """Atomically write binary data to target_path using unique temporary files and retry backoff.

    Guarantees:
    1. Cross-thread serialization via canonical path mutex.
    2. Zero temporary file collisions across threads and processes (unique PID + thread ID + UUID).
    3. fsync durability before directory replace.
    4. Safe cleanup of temporary files on error without corrupting existing destination file.
    5. Retry with exponential backoff on Windows sharing violations (WinError 32).
    """
    target = target_path.resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    lock = _get_path_lock(target)

    with lock:
        # Pre-validation of payload if requested
        if validate_func:
            validate_func(data)

        # Create unique temporary file in the same directory (same filesystem / mount)
        prefix = f".{target.name}.tmp_{os.getpid()}_{threading.get_ident()}_"
        temp_fd, temp_path_str = tempfile.mkstemp(prefix=prefix, suffix=".tmp", dir=target.parent)
        temp_path = Path(temp_path_str)

        existing_mode: Optional[int] = None
        if os.name != "nt" and target.exists():
            try:
                existing_mode = stat.S_IMODE(target.stat().st_mode)
            except OSError:
                existing_mode = None

        try:
            with open(temp_fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            if existing_mode is not None:
                os.chmod(temp_path, existing_mode)

            # Platform-aware atomic replacement with exponential backoff on Windows
            backoff = initial_backoff
            for attempt in range(max_retries):
                try:
                    os.replace(temp_path, target)
                    break
                except (PermissionError, FileExistsError):
                    if attempt == max_retries - 1:
                        raise
                    time.sleep(backoff)
                    backoff = min(backoff * 1.5, 0.2)
        finally:
            if temp_path.exists():
                try:
                    temp_path.unlink(missing_ok=True)
                except OSError:
                    pass


def atomic_write_text(
    target_path: Path,
    text: str,
    encoding: str = "utf-8",
    **kwargs: Any,
) -> None:
    """Atomically write text data to target_path."""
    atomic_write_bytes(target_path, text.encode(encoding), **kwargs)


atomic_write = atomic_write_text



def atomic_write_toml(
    target_path: Path,
    data: dict[str, Any],
    **kwargs: Any,
) -> None:
    """Atomically persist a dictionary as formatted TOML with syntax verification."""
    toml_bytes = tomli_w.dumps(data).encode("utf-8")

    def _verify_toml(raw: bytes) -> None:
        tomllib.loads(raw.decode("utf-8"))

    atomic_write_bytes(target_path, toml_bytes, validate_func=_verify_toml, **kwargs)


def atomic_write_json(
    target_path: Path,
    data: Any,
    indent: int = 2,
    **kwargs: Any,
) -> None:
    """Atomically persist data as JSON with verification."""
    import json
    json_bytes = json.dumps(data, indent=indent).encode("utf-8")

    def _verify_json(raw: bytes) -> None:
        json.loads(raw.decode("utf-8"))

    atomic_write_bytes(target_path, json_bytes, validate_func=_verify_json, **kwargs)
