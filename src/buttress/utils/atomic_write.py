"""Atomic and concurrency-safe file persistence utility for Buttress.

Provides atomic file replacement, cross-thread synchronization, multi-process
collision avoidance with unique temporary files, and exponential backoff on
Windows file-sharing collisions.
"""

from __future__ import annotations

import os
import tempfile
import threading
import time
from pathlib import Path
from typing import Any, Callable, Optional

import tomli_w
try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore[no-redef]

# Per-canonical-path thread locks to serialize in-process concurrent writers
_PATH_LOCKS: dict[str, threading.RLock] = {}
_REGISTRY_LOCK = threading.Lock()


def _get_path_lock(path: Path) -> threading.RLock:
    """Obtain or create a re-entrant thread lock for a canonical file path."""
    canonical_key = str(path.resolve()).lower() if os.name == "nt" else str(path.resolve())
    with _REGISTRY_LOCK:
        if canonical_key not in _PATH_LOCKS:
            _PATH_LOCKS[canonical_key] = threading.RLock()
        return _PATH_LOCKS[canonical_key]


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

        try:
            with open(temp_fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())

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
