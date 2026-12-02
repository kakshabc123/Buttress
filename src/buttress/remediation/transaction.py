"""Transaction management, atomic file modification, backup creation, and rollback engine."""

from __future__ import annotations

import errno
import hashlib
import json
import logging
import ntpath
import os
import shutil
import stat
import time
import uuid
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Any, Optional, Sequence

from buttress.domain.exceptions import ButtressError, SecurityTraversalError
from buttress.remediation.models import (
    FileEdit,
    RemediationPlan,
    TransactionRecord,
)
from buttress.remediation.transformer import SourceCodeTransformer
from buttress.utils.atomic_write import (
    atomic_write,
    atomic_write_bytes,
    locked_file_transaction,
)

logger = logging.getLogger(__name__)


class RemediationTransactionError(ButtressError):
    """Base error for transaction failures."""

    def __init__(self, message: str, tx_id: Optional[str] = None) -> None:
        super().__init__(message=message, error_code="TRANSACTION_ERROR")
        self.tx_id = tx_id


class StaleFileError(RemediationTransactionError):
    """Raised when on-disk file content has changed since the preview was generated."""

    def __init__(self, file_path: str, expected_hash: str, actual_hash: str) -> None:
        super().__init__(
            f"File '{file_path}' was modified after preview generation. "
            f"Expected SHA-256 {expected_hash[:8]}..., found {actual_hash[:8]}... "
            "Remediation aborted to prevent overwriting user changes."
        )
        self.file_path = file_path
        self.expected_hash = expected_hash
        self.actual_hash = actual_hash


class RollbackConflictError(RemediationTransactionError):
    """Raised when rolling back a transaction would overwrite newer subsequent user changes."""

    def __init__(self, file_path: str, reason: str) -> None:
        super().__init__(f"Cannot rollback file '{file_path}': {reason}")
        self.file_path = file_path


class TransactionManager:
    """Manages atomic file modifications, pre-change backups, and transaction history."""

    def __init__(
        self,
        project_root: Path,
        backup_dir: Optional[Path] = None,
        history_file: Optional[Path] = None,
    ) -> None:
        self.project_root = Path(project_root).resolve()
        self.backup_dir = Path(backup_dir).resolve() if backup_dir else (self.project_root / ".buttress" / "backups")
        self.history_file = Path(history_file).resolve() if history_file else (self.project_root / ".buttress" / "remediation_history.json")

    def _normalize_transaction_path(self, file_path: str | Path) -> Path:
        """Normalize path separators cross-platform while rejecting empty, NUL, drive-relative, or foreign drive paths."""
        raw_str = os.fspath(file_path) if isinstance(file_path, Path) else str(file_path)
        if not raw_str or not raw_str.strip():
            raise SecurityTraversalError(
                path=str(file_path),
                base_dir=str(self.project_root),
                reason="Transaction target path cannot be empty.",
            )
        if "\x00" in raw_str:
            raise SecurityTraversalError(
                path=str(file_path),
                base_dir=str(self.project_root),
                reason="Transaction target path contains NUL byte.",
            )

        win_path = PureWindowsPath(raw_str)
        if win_path.drive:
            if os.name != "nt":
                raise SecurityTraversalError(
                    path=str(file_path),
                    base_dir=str(self.project_root),
                    reason=f"Foreign Windows drive/UNC path '{file_path}' cannot resolve on POSIX host.",
                )
            if not win_path.is_absolute():
                raise SecurityTraversalError(
                    path=str(file_path),
                    base_dir=str(self.project_root),
                    reason=f"Drive-relative path '{file_path}' is not permitted.",
                )
            return Path(raw_str)

        posix_str = raw_str.replace("\\", "/")
        if posix_str.startswith("/"):
            return Path(posix_str)

        posix_path = PurePosixPath(posix_str)
        return Path(*posix_path.parts) if posix_path.parts else Path(".")

    def _resolve_safe_path(self, file_path: str | Path) -> Path:
        """Resolve path safely against project_root, strictly enforcing sandbox boundaries."""
        raw_path = self._normalize_transaction_path(file_path)
        if raw_path.is_absolute() or bool(raw_path.anchor):
            resolved = raw_path.resolve()
        else:
            resolved = (self.project_root / raw_path).resolve()

        try:
            resolved.relative_to(self.project_root)
        except ValueError as exc:
            raise SecurityTraversalError(
                path=str(file_path),
                base_dir=str(self.project_root),
                reason=f"File path '{file_path}' resolves outside project root '{self.project_root}'.",
            ) from exc

        return resolved

    def _canonical_relative_path(self, file_path: str | Path) -> tuple[Path, str]:
        """Resolve target path inside project_root and return (resolved_abs, canonical_posix_rel)."""
        resolved = self._resolve_safe_path(file_path)
        return resolved, resolved.relative_to(self.project_root).as_posix()

    @staticmethod
    def compute_file_hash(content: str) -> str:
        """Calculate deterministic SHA-256 hash for file content."""
        return hashlib.sha256(content.encode("utf-8")).hexdigest()

    def _get_backup_file_path(
        self,
        tx_backup_dir: Path,
        rel_path: str,
        *,
        resolve_candidate: bool = True,
    ) -> Path:
        """Compute and validate a contained backup path within tx_backup_dir."""
        raw_norm = self._normalize_transaction_path(rel_path)
        if raw_norm.is_absolute() or bool(raw_norm.anchor):
            _, canon_rel = self._canonical_relative_path(raw_norm)
            raw_norm = Path(canon_rel)

        resolved_tx_dir = tx_backup_dir.resolve()
        if raw_norm == Path(".") or not raw_norm.name:
            raise SecurityTraversalError(
                path=str(rel_path),
                base_dir=str(resolved_tx_dir),
                reason=f"Invalid empty backup path derived from '{rel_path}'.",
            )
        raw_candidate = resolved_tx_dir / raw_norm.parent / f"{raw_norm.name}.bak"
        candidate = (
            raw_candidate.resolve()
            if resolve_candidate
            else Path(os.path.abspath(raw_candidate))
        )
        try:
            candidate.relative_to(resolved_tx_dir)
        except ValueError as exc:
            raise SecurityTraversalError(
                path=str(rel_path),
                base_dir=str(resolved_tx_dir),
                reason=f"Backup path for '{rel_path}' resolves outside transaction directory '{resolved_tx_dir}'.",
            ) from exc
        if candidate == resolved_tx_dir:
            raise SecurityTraversalError(
                path=str(rel_path),
                base_dir=str(resolved_tx_dir),
                reason=f"Invalid empty backup path derived from '{rel_path}'.",
            )
        return candidate

    def _read_backup_file(self, tx_backup_dir: Path, backup_file: Path) -> bytes:
        """Read a regular backup file without following symlinks or escaping its transaction directory."""
        try:
            relative_path = backup_file.relative_to(tx_backup_dir)
        except ValueError as exc:
            raise SecurityTraversalError(
                path=str(backup_file),
                base_dir=str(tx_backup_dir),
                reason="Backup file is outside its transaction directory.",
            ) from exc

        if os.name == "nt":
            return self._read_backup_file_windows(tx_backup_dir, backup_file)

        o_nofollow = getattr(os, "O_NOFOLLOW", None)
        o_directory = getattr(os, "O_DIRECTORY", None)
        if (
            not isinstance(o_nofollow, int)
            or not isinstance(o_directory, int)
            or os.open not in os.supports_dir_fd
        ):
            raise SecurityTraversalError(
                path=str(backup_file),
                base_dir=str(tx_backup_dir),
                reason="This platform cannot securely open backup files without following symlinks.",
            )

        directory_flags = os.O_RDONLY | o_directory | o_nofollow
        backup_root = self.backup_dir.resolve()
        try:
            tx_relative_path = tx_backup_dir.relative_to(backup_root)
        except ValueError as exc:
            raise SecurityTraversalError(
                path=str(tx_backup_dir),
                base_dir=str(backup_root),
                reason="Transaction backup directory is outside the configured backup root.",
            ) from exc

        current_fd = -1
        try:
            current_fd = os.open(backup_root, directory_flags)
            for component in (*tx_relative_path.parts, *relative_path.parts[:-1]):
                next_fd = os.open(component, directory_flags, dir_fd=current_fd)
                os.close(current_fd)
                current_fd = next_fd

            o_nonblock_raw = getattr(os, "O_NONBLOCK", 0)
            o_nonblock = o_nonblock_raw if isinstance(o_nonblock_raw, int) else 0
            file_fd = os.open(
                relative_path.parts[-1],
                os.O_RDONLY | o_nofollow | o_nonblock,
                dir_fd=current_fd,
            )
            try:
                if not stat.S_ISREG(os.fstat(file_fd).st_mode):
                    raise SecurityTraversalError(
                        path=str(backup_file),
                        base_dir=str(tx_backup_dir),
                        reason=f"Refusing non-regular backup entry '{backup_file}'.",
                    )
                with os.fdopen(file_fd, "rb") as backup_stream:
                    file_fd = -1
                    return backup_stream.read()
            finally:
                if file_fd >= 0:
                    os.close(file_fd)
        except OSError as exc:
            if isinstance(exc, FileNotFoundError):
                raise
            if exc.errno in (errno.ELOOP, errno.ENOTDIR):
                raise SecurityTraversalError(
                    path=str(backup_file),
                    base_dir=str(tx_backup_dir),
                    reason=f"Refusing symlink or non-directory backup entry '{backup_file}'.",
                ) from exc
            raise RemediationTransactionError(
                f"Unable to securely read backup file '{backup_file}': {exc}"
            ) from exc
        finally:
            if current_fd >= 0:
                os.close(current_fd)

    @staticmethod
    def _read_backup_file_windows(tx_backup_dir: Path, backup_file: Path) -> bytes:
        """Read a Windows backup without traversing reparse-point path components."""
        import ctypes
        import msvcrt
        from ctypes import wintypes

        relative_path = backup_file.relative_to(tx_backup_dir)
        win_dll_factory: Any = getattr(ctypes, "WinDLL", None)
        get_last_error: Any = getattr(ctypes, "get_last_error", None)
        format_error: Any = getattr(ctypes, "FormatError", None)
        open_osfhandle: Any = getattr(msvcrt, "open_osfhandle", None)
        o_binary = getattr(os, "O_BINARY", None)
        if (
            not callable(win_dll_factory)
            or not callable(get_last_error)
            or not callable(format_error)
            or not callable(open_osfhandle)
            or not isinstance(o_binary, int)
        ):
            raise SecurityTraversalError(
                path=str(backup_file),
                base_dir=str(tx_backup_dir),
                reason="Required Windows handle-traversal APIs are unavailable on this platform.",
            )

        kernel32: Any = win_dll_factory("kernel32", use_last_error=True)
        ntdll: Any = win_dll_factory("ntdll")

        class UnicodeString(ctypes.Structure):
            _fields_ = [
                ("Length", wintypes.USHORT),
                ("MaximumLength", wintypes.USHORT),
                ("Buffer", wintypes.LPWSTR),
            ]

        class ObjectAttributes(ctypes.Structure):
            _fields_ = [
                ("Length", wintypes.ULONG),
                ("RootDirectory", wintypes.HANDLE),
                ("ObjectName", ctypes.POINTER(UnicodeString)),
                ("Attributes", wintypes.ULONG),
                ("SecurityDescriptor", wintypes.LPVOID),
                ("SecurityQualityOfService", wintypes.LPVOID),
            ]

        class IoStatusBlock(ctypes.Structure):
            _fields_ = [("Status", wintypes.LONG), ("Information", ctypes.c_size_t)]

        class ByHandleFileInformation(ctypes.Structure):
            _fields_ = [
                ("FileAttributes", wintypes.DWORD),
                ("CreationTime", wintypes.FILETIME),
                ("LastAccessTime", wintypes.FILETIME),
                ("LastWriteTime", wintypes.FILETIME),
                ("VolumeSerialNumber", wintypes.DWORD),
                ("FileSizeHigh", wintypes.DWORD),
                ("FileSizeLow", wintypes.DWORD),
                ("NumberOfLinks", wintypes.DWORD),
                ("FileIndexHigh", wintypes.DWORD),
                ("FileIndexLow", wintypes.DWORD),
            ]

        create_file = kernel32.CreateFileW
        create_file.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.LPVOID,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        ]
        create_file.restype = wintypes.HANDLE
        get_final_path = kernel32.GetFinalPathNameByHandleW
        get_final_path.argtypes = [
            wintypes.HANDLE,
            wintypes.LPWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
        ]
        get_final_path.restype = wintypes.DWORD
        close_handle = kernel32.CloseHandle
        close_handle.argtypes = [wintypes.HANDLE]
        close_handle.restype = wintypes.BOOL
        get_file_info = kernel32.GetFileInformationByHandle
        get_file_info.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(ByHandleFileInformation),
        ]
        get_file_info.restype = wintypes.BOOL
        nt_create_file = ntdll.NtCreateFile
        nt_create_file.argtypes = [
            ctypes.POINTER(wintypes.HANDLE),
            wintypes.DWORD,
            ctypes.POINTER(ObjectAttributes),
            ctypes.POINTER(IoStatusBlock),
            ctypes.c_void_p,
            wintypes.ULONG,
            wintypes.ULONG,
            wintypes.ULONG,
            wintypes.ULONG,
            ctypes.c_void_p,
            wintypes.ULONG,
        ]
        nt_create_file.restype = wintypes.LONG
        status_to_error = ntdll.RtlNtStatusToDosError
        status_to_error.argtypes = [wintypes.LONG]
        status_to_error.restype = wintypes.ULONG

        invalid_handle = int(ctypes.c_void_p(-1).value or 0)
        open_existing = 3
        generic_read = 0x80000000
        file_list_directory = 0x0001
        file_read_attributes = 0x0080
        synchronize = 0x00100000
        share_read = 0x1
        share_all = 0x7
        file_open = 1
        file_directory_file = 0x1
        file_non_directory_file = 0x40
        file_synchronous_io_nonalert = 0x20
        file_open_reparse_point = 0x00200000
        backup_semantics = 0x02000000
        file_attribute_normal = 0x80
        file_attribute_directory = 0x10
        file_attribute_device = 0x40
        file_attribute_reparse_point = 0x400
        object_case_insensitive = 0x40

        expected_root = ntpath.normcase(ntpath.normpath(str(tx_backup_dir)))
        root_handle = create_file(
            str(tx_backup_dir),
            file_list_directory | file_read_attributes,
            share_all,
            None,
            open_existing,
            file_open_reparse_point | backup_semantics,
            None,
        )
        if root_handle == invalid_handle:
            error = get_last_error()
            if error in (2, 3):
                raise FileNotFoundError(error, format_error(error), str(tx_backup_dir))
            raise OSError(error, format_error(error), str(tx_backup_dir))

        current_handle = root_handle
        handle = invalid_handle
        try:
            root_info = ByHandleFileInformation()
            if not get_file_info(current_handle, ctypes.byref(root_info)):
                error = get_last_error()
                raise OSError(error, format_error(error), str(tx_backup_dir))
            if (
                not root_info.FileAttributes & file_attribute_directory
                or root_info.FileAttributes & file_attribute_reparse_point
            ):
                raise SecurityTraversalError(
                    path=str(tx_backup_dir),
                    base_dir=str(tx_backup_dir),
                    reason="Transaction backup directory is not a regular directory.",
                )

            def open_relative_component(component: str, *, is_directory: bool) -> int:
                name_buffer = ctypes.create_unicode_buffer(component)
                name = UnicodeString(
                    len(component) * ctypes.sizeof(ctypes.c_wchar),
                    (len(component) + 1) * ctypes.sizeof(ctypes.c_wchar),
                    ctypes.cast(name_buffer, wintypes.LPWSTR),
                )
                attributes = ObjectAttributes(
                    ctypes.sizeof(ObjectAttributes),
                    current_handle,
                    ctypes.pointer(name),
                    object_case_insensitive,
                    None,
                    None,
                )
                io_status = IoStatusBlock()
                opened_handle = wintypes.HANDLE()
                directory_options = file_directory_file if is_directory else file_non_directory_file
                desired_access = (
                    file_list_directory | file_read_attributes | synchronize
                    if is_directory
                    else generic_read | file_read_attributes | synchronize
                )
                status = nt_create_file(
                    ctypes.byref(opened_handle),
                    desired_access,
                    ctypes.byref(attributes),
                    ctypes.byref(io_status),
                    None,
                    file_attribute_normal,
                    share_all if is_directory else share_read,
                    file_open,
                    directory_options | file_open_reparse_point | file_synchronous_io_nonalert,
                    None,
                    0,
                )
                if status < 0:
                    error = int(status_to_error(status))
                    if error in (2, 3):
                        raise FileNotFoundError(error, format_error(error), component)
                    raise OSError(error, format_error(error), component)
                if opened_handle.value is None:
                    raise OSError(f"Windows returned an invalid handle for '{component}'.")
                return int(opened_handle.value)

            def check_component(
                handle_to_check: int, component: str, *, is_directory: bool
            ) -> None:
                info = ByHandleFileInformation()
                if not get_file_info(handle_to_check, ctypes.byref(info)):
                    error = get_last_error()
                    raise OSError(error, format_error(error), component)
                attributes = info.FileAttributes
                if attributes & file_attribute_reparse_point:
                    raise SecurityTraversalError(
                        path=component,
                        base_dir=str(tx_backup_dir),
                        reason=f"Refusing symlink or reparse-point backup entry '{component}'.",
                    )
                if is_directory:
                    if not attributes & file_attribute_directory:
                        raise SecurityTraversalError(
                            path=component,
                            base_dir=str(tx_backup_dir),
                            reason=f"Refusing non-directory backup entry '{component}'.",
                        )
                elif attributes & (file_attribute_directory | file_attribute_device):
                    raise SecurityTraversalError(
                        path=component,
                        base_dir=str(tx_backup_dir),
                        reason=f"Refusing non-regular backup entry '{component}'.",
                    )

            def final_path(handle_to_check: int) -> str:
                buffer_size = 512
                while True:
                    path_buffer = ctypes.create_unicode_buffer(buffer_size)
                    length = get_final_path(handle_to_check, path_buffer, buffer_size, 0)
                    if length == 0:
                        error = get_last_error()
                        raise OSError(error, format_error(error), str(backup_file))
                    if length < buffer_size:
                        result = path_buffer.value
                        if result.startswith("\\\\?\\UNC\\"):
                            return "\\\\" + result[8:]
                        if result.startswith("\\\\?\\"):
                            return result[4:]
                        return result
                    buffer_size = int(length) + 1

            root_path = ntpath.normcase(ntpath.normpath(final_path(current_handle)))
            if root_path != expected_root:
                raise SecurityTraversalError(
                    path=str(tx_backup_dir),
                    base_dir=str(tx_backup_dir),
                    reason="Transaction backup directory resolves through an unexpected path.",
                )

            for component in relative_path.parts[:-1]:
                next_handle = open_relative_component(component, is_directory=True)
                try:
                    check_component(next_handle, component, is_directory=True)
                except BaseException:
                    close_handle(next_handle)
                    raise
                close_handle(current_handle)
                current_handle = next_handle

            file_component = relative_path.parts[-1]
            handle = open_relative_component(file_component, is_directory=False)
            check_component(handle, str(backup_file), is_directory=False)

            actual_path = ntpath.normcase(ntpath.normpath(final_path(handle)))
            try:
                contained = ntpath.commonpath((expected_root, actual_path)) == expected_root
            except ValueError:
                contained = False
            if not contained:
                raise SecurityTraversalError(
                    path=str(backup_file),
                    base_dir=str(tx_backup_dir),
                    reason=f"Backup file '{backup_file}' resolves outside its transaction directory.",
                )

            file_descriptor = int(
                open_osfhandle(
                    handle,
                    os.O_RDONLY | o_binary,
                )
            )
            handle = invalid_handle
            try:
                if not stat.S_ISREG(os.fstat(file_descriptor).st_mode):
                    raise SecurityTraversalError(
                        path=str(backup_file),
                        base_dir=str(tx_backup_dir),
                        reason=f"Refusing non-regular backup entry '{backup_file}'.",
                    )
                with os.fdopen(file_descriptor, "rb") as backup_stream:
                    file_descriptor = -1
                    return backup_stream.read()
            finally:
                if file_descriptor >= 0:
                    os.close(file_descriptor)
        finally:
            if current_handle != invalid_handle:
                close_handle(current_handle)
            if handle != invalid_handle:
                close_handle(handle)

    def apply_plan(
        self,
        plan: RemediationPlan,
        selected_proposal_ids: Optional[Sequence[str]] = None,
    ) -> TransactionRecord:
        """Apply approved proposals from a remediation plan atomically with full backup."""
        with locked_file_transaction(self.history_file):
            return self._apply_plan_locked(plan, selected_proposal_ids)

    def _apply_plan_locked(
        self,
        plan: RemediationPlan,
        selected_proposal_ids: Optional[Sequence[str]] = None,
    ) -> TransactionRecord:
        proposals_to_apply = [
            p for p in plan.eligible_proposals
            if selected_proposal_ids is None or p.proposal_id in selected_proposal_ids
        ]

        if not proposals_to_apply:
            raise RemediationTransactionError("No eligible proposals selected for application.")

        # Validate every target path upfront and group edits by canonical project-relative path
        edits_by_file: dict[str, list[FileEdit]] = {}
        expected_hashes: dict[str, str] = {}
        # Preserve caller-supplied absolute POSIX key when all proposals for a file use absolute paths
        # (e.g., CustomRemediationRule plugins), otherwise prefer the canonical project-relative key.
        record_keys: dict[str, str] = {}

        for p in proposals_to_apply:
            if not p.file_path:
                if p.edits:
                    raise RemediationTransactionError(
                        f"Proposal '{p.proposal_id}' contains file edits but has no target path."
                    )
                continue
            norm_input = self._normalize_transaction_path(p.file_path)
            abs_p, norm_file = self._canonical_relative_path(norm_input)
            for edit in p.edits:
                _, edit_rel_path = self._canonical_relative_path(edit.file_path)
                if edit_rel_path != norm_file:
                    raise RemediationTransactionError(
                        f"File edit target '{edit.file_path}' resolves to '{edit_rel_path}', "
                        f"which does not match proposal target '{p.file_path}' resolving to "
                        f"'{norm_file}'."
                    )
            edits_by_file.setdefault(norm_file, []).extend(p.edits)
            if not norm_input.is_absolute() and not norm_input.anchor:
                record_keys[norm_file] = norm_file
            elif norm_file not in record_keys:
                record_keys[norm_file] = abs_p.as_posix()
            if p.source_hash_before:
                expected_hashes[norm_file] = p.source_hash_before

        tx_id = f"tx_{int(time.time())}_{uuid.uuid4().hex[:8]}"
        resolved_backup_root = self.backup_dir.resolve()
        tx_backup_dir = (resolved_backup_root / tx_id).resolve()
        tx_backup_dir.mkdir(parents=True, exist_ok=True)

        original_contents: dict[str, str] = {}
        original_bytes: dict[str, bytes] = {}
        original_hashes: dict[str, str] = {}
        modified_contents: dict[str, str] = {}
        new_hashes: dict[str, str] = {}
        crlf_flags: dict[str, bool] = {}

        # 1. Verification and Backup Phase
        try:
            for rel_path, edits in edits_by_file.items():
                abs_path = self._resolve_safe_path(rel_path)
                if not abs_path.is_file():
                    raise RemediationTransactionError(f"Target source file does not exist: {abs_path}", tx_id=tx_id)

                raw_bytes = abs_path.read_bytes()
                crlf_flags[rel_path] = b"\r\n" in raw_bytes
                current_content = abs_path.read_text(encoding="utf-8")
                current_hash = self.compute_file_hash(current_content)

                # Stale preview check
                if rel_path in expected_hashes:
                    exp = expected_hashes[rel_path]
                    if exp and exp != current_hash:
                        raise StaleFileError(rel_path, exp, current_hash)

                original_contents[rel_path] = current_content
                original_bytes[rel_path] = raw_bytes
                original_hashes[rel_path] = current_hash

                # Save backup snapshot with mirrored path to prevent collisions (preserve exact bytes/line endings)
                backup_file = self._get_backup_file_path(tx_backup_dir, rel_path)
                backup_file.parent.mkdir(parents=True, exist_ok=True)
                backup_file.write_bytes(raw_bytes)

                # Transform content in memory
                try:
                    mod_content = SourceCodeTransformer.apply_edits(current_content, edits)
                    modified_contents[rel_path] = mod_content
                    new_hashes[rel_path] = self.compute_file_hash(mod_content)
                except Exception as exc:
                    raise RemediationTransactionError(
                        f"Transformation failed in memory for '{rel_path}': {exc}",
                        tx_id=tx_id,
                    ) from exc
        except Exception:
            # Clean up orphaned backup directory on phase 1 failure
            shutil.rmtree(tx_backup_dir, ignore_errors=True)
            raise

        # 2. Atomic Write Phase
        written_files: list[str] = []
        try:
            for rel_path, mod_content in modified_contents.items():
                abs_path = self._resolve_safe_path(rel_path)
                payload_text = (
                    mod_content.replace("\r\n", "\n").replace("\n", "\r\n")
                    if crlf_flags.get(rel_path)
                    else mod_content
                )
                atomic_write(abs_path, payload_text, encoding="utf-8")
                written_files.append(rel_path)
        except Exception as exc:
            logger.error("Error during atomic write phase: %s. Rolling back written files.", exc)
            failed_rollbacks = self._restore_written_files(written_files, original_bytes)
            if not failed_rollbacks:
                shutil.rmtree(tx_backup_dir, ignore_errors=True)
                raise RemediationTransactionError(
                    f"Write operation failed; transaction rolled back: {exc}",
                    tx_id=tx_id,
                ) from exc
            raise RemediationTransactionError(
                f"Write operation failed ({exc}); rollback failed for {failed_rollbacks}; "
                f"backup preserved at '{tx_backup_dir}'.",
                tx_id=tx_id,
            ) from exc

        # 3. Create and Persist Transaction Record
        record_files = [record_keys[norm] for norm in edits_by_file]
        record = TransactionRecord(
            tx_id=tx_id,
            timestamp=time.time(),
            scope=plan.scope.value,
            applied_proposals=[p.to_dict() for p in proposals_to_apply],
            modified_files=record_files,
            file_hashes_before={record_keys[k]: v for k, v in original_hashes.items()},
            file_hashes_after={record_keys[k]: v for k, v in new_hashes.items()},
            backup_path=str(tx_backup_dir),
            rolled_back=False,
        )

        try:
            self._append_history(record)
        except Exception as exc:
            logger.error("Failed to persist transaction history for %s: %s. Rolling back written files.", tx_id, exc)
            failed_rollbacks = self._restore_written_files(written_files, original_bytes)
            if not failed_rollbacks:
                shutil.rmtree(tx_backup_dir, ignore_errors=True)
                raise RemediationTransactionError(
                    f"Failed to persist transaction history; source changes rolled back: {exc}",
                    tx_id=tx_id,
                ) from exc
            raise RemediationTransactionError(
                f"Failed to persist transaction history ({exc}); rollback failed for {failed_rollbacks}; "
                f"backup preserved at '{tx_backup_dir}'.",
                tx_id=tx_id,
            ) from exc
        return record

    def rollback_transaction(self, tx_id: str) -> TransactionRecord:
        """Rollback a prior transaction safely, ensuring no subsequent edits are destroyed."""
        with locked_file_transaction(self.history_file):
            return self._rollback_transaction_locked(tx_id)

    def _rollback_transaction_locked(self, tx_id: str) -> TransactionRecord:
        record = self.get_transaction(tx_id)
        if not record:
            raise RemediationTransactionError(f"Transaction '{tx_id}' not found in history.", tx_id=tx_id)

        if record.rolled_back:
            raise RemediationTransactionError(f"Transaction '{tx_id}' has already been rolled back.", tx_id=tx_id)

        modified_set = set(record.modified_files)
        after_set = set(record.file_hashes_after.keys())
        if modified_set != after_set:
            missing_hashes = sorted(modified_set - after_set)
            extra_hashes = sorted(after_set - modified_set)
            raise RemediationTransactionError(
                f"Transaction '{tx_id}' has inconsistent path/hash metadata between "
                f"modified_files and file_hashes_after "
                f"(missing_hashes={missing_hashes}, extra_hashes={extra_hashes}).",
                tx_id=tx_id,
            )

        raw_backup = Path(record.backup_path) if record.backup_path else (self.backup_dir / tx_id)
        tx_backup_dir = raw_backup.resolve()
        try:
            tx_backup_dir.relative_to(self.backup_dir.resolve())
        except ValueError as exc:
            raise SecurityTraversalError(
                f"Backup directory '{tx_backup_dir}' resolves outside configured backup root '{self.backup_dir.resolve()}'.",
            ) from exc
        if not tx_backup_dir.is_dir():
            raise RemediationTransactionError(f"Backup directory for transaction '{tx_id}' is missing.", tx_id=tx_id)

        # 1. Conflict Check: verify current files match file_hashes_after and snapshot pre-rollback content
        pre_rollback_contents: dict[Path, bytes] = {}
        for rel_path, expected_after_hash in record.file_hashes_after.items():
            abs_path = self._resolve_safe_path(rel_path)
            if not abs_path.is_file():
                raise RollbackConflictError(rel_path, "Target file no longer exists on disk.")

            curr_content = abs_path.read_text(encoding="utf-8")
            curr_hash = self.compute_file_hash(curr_content)
            if curr_hash != expected_after_hash:
                raise RollbackConflictError(
                    rel_path,
                    "File was modified after this transaction was applied. "
                    "Rollback aborted to avoid destroying subsequent work."
                )
            pre_rollback_contents[abs_path] = abs_path.read_bytes()

        # 2. Restore Files from Backup Atomically
        # Verify all backup files exist inside tx_backup_dir before restoring any file
        files_to_restore: list[tuple[Path, bytes]] = []
        for rel_path in record.modified_files:
            abs_path, canon_rel = self._canonical_relative_path(rel_path)
            backup_file = self._get_backup_file_path(
                tx_backup_dir,
                canon_rel,
                resolve_candidate=False,
            )
            try:
                backup_contents = self._read_backup_file(tx_backup_dir, backup_file)
            except FileNotFoundError:
                safe_flat_name = canon_rel.replace("/", "_").replace("\\", "_") + ".bak"
                legacy_file = Path(os.path.abspath(tx_backup_dir / safe_flat_name))
                try:
                    legacy_file.relative_to(tx_backup_dir)
                except ValueError as exc:
                    raise SecurityTraversalError(
                        path=str(rel_path),
                        base_dir=str(tx_backup_dir),
                        reason=f"Legacy backup path for '{rel_path}' resolves outside transaction directory.",
                    ) from exc
                try:
                    backup_contents = self._read_backup_file(tx_backup_dir, legacy_file)
                except FileNotFoundError as exc:
                    raise RemediationTransactionError(
                        f"Missing backup file for '{rel_path}' in {tx_backup_dir}",
                        tx_id=tx_id,
                    ) from exc
            files_to_restore.append((abs_path, backup_contents))

        restored_paths: list[Path] = []
        try:
            for abs_path, backup_contents in files_to_restore:
                atomic_write_bytes(abs_path, backup_contents)
                restored_paths.append(abs_path)
        except Exception as exc:
            reverted, failed_recovery = self._revert_rollback_paths(restored_paths, pre_rollback_contents)
            if failed_recovery:
                raise RemediationTransactionError(
                    f"Rollback interrupted ({exc}); compensating recovery incomplete. "
                    f"Reverted: {reverted}; Failed to restore: {failed_recovery}; "
                    f"backups preserved at '{tx_backup_dir}'.",
                    tx_id=tx_id,
                ) from exc
            raise RemediationTransactionError(
                f"Rollback interrupted; pre-rollback files restored ({reverted}); "
                f"backups preserved at '{tx_backup_dir}': {exc}",
                tx_id=tx_id,
            ) from exc

        # 3. Update History
        record.rolled_back = True
        try:
            self._update_history_record(record)
        except Exception as exc:
            record.rolled_back = False
            reverted, failed_recovery = self._revert_rollback_paths(restored_paths, pre_rollback_contents)
            if failed_recovery:
                raise RemediationTransactionError(
                    f"Failed to update remediation history for '{tx_id}' ({exc}); "
                    f"compensating recovery incomplete. Reverted: {reverted}; "
                    f"Failed to restore: {failed_recovery}; backups preserved at '{tx_backup_dir}'.",
                    tx_id=tx_id,
                ) from exc
            raise RemediationTransactionError(
                f"Failed to update remediation history for '{tx_id}'; "
                f"pre-rollback files restored ({reverted}): {exc}",
                tx_id=tx_id,
            ) from exc
        return record

    def _revert_rollback_paths(
        self,
        restored_paths: Sequence[Path],
        pre_rollback_contents: dict[Path, bytes],
    ) -> tuple[list[str], list[str]]:
        """Revert partially restored files back to pre-rollback bytes, returning (reverted, failed)."""
        reverted: list[str] = []
        failed: list[str] = []
        for prev_path in restored_paths:
            try:
                label = prev_path.relative_to(self.project_root).as_posix()
            except ValueError:
                label = prev_path.as_posix()
            if prev_path not in pre_rollback_contents:
                logger.critical(
                    "Failed compensating recovery on '%s' during rollback abort: missing pre-rollback snapshot.",
                    label,
                )
                failed.append(label)
                continue
            try:
                atomic_write_bytes(prev_path, pre_rollback_contents[prev_path])
                reverted.append(label)
            except Exception as rb_exc:
                logger.critical("Failed compensating recovery on '%s' during rollback abort: %s", label, rb_exc)
                failed.append(label)
        return reverted, failed

    def _restore_written_files(
        self,
        written_files: Sequence[str],
        original_bytes: dict[str, bytes],
    ) -> list[str]:
        """Restore already-written files to original bytes and return any paths that failed to restore."""
        failed: list[str] = []
        for rel_path in written_files:
            try:
                abs_path = self._resolve_safe_path(rel_path)
                atomic_write_bytes(abs_path, original_bytes[rel_path])
            except Exception as rb_exc:
                logger.critical("Failed to rollback file '%s' during transaction abort: %s", rel_path, rb_exc)
                failed.append(rel_path)
        return failed

    def _read_history_records_raw(self) -> list[dict[str, Any]]:
        """Read and validate transaction dictionaries from history_file without silencing errors."""
        try:
            data = json.loads(self.history_file.read_text(encoding="utf-8"))
        except Exception as exc:
            raise RemediationTransactionError(
                f"Failed to read remediation history from '{self.history_file}': {exc}"
            ) from exc

        if not isinstance(data, dict):
            raise RemediationTransactionError(
                f"Invalid remediation history format in '{self.history_file}': expected JSON object."
            )
        txs = data.get("transactions")
        if not isinstance(txs, list):
            raise RemediationTransactionError(
                f"Invalid remediation history format in '{self.history_file}': 'transactions' must be a list."
            )
        for idx, entry in enumerate(txs):
            if not isinstance(entry, dict):
                raise RemediationTransactionError(
                    f"Invalid transaction entry at index {idx} in '{self.history_file}'."
                )
            try:
                TransactionRecord.from_dict(entry)
            except Exception as exc:
                raise RemediationTransactionError(
                    f"Corrupt transaction entry at index {idx} in '{self.history_file}': {exc}"
                ) from exc
        return list(txs)

    def list_history(self) -> list[TransactionRecord]:
        """Return all transaction records ordered newest first."""
        if not self.history_file.is_file():
            return []
        raw_records = self._read_history_records_raw()
        records = [TransactionRecord.from_dict(d) for d in raw_records]
        records.sort(key=lambda r: r.timestamp, reverse=True)
        return records

    def get_transaction(self, tx_id: str) -> Optional[TransactionRecord]:
        """Fetch a specific transaction record by ID."""
        for r in self.list_history():
            if r.tx_id == tx_id:
                return r
        return None

    def _append_history(self, record: TransactionRecord) -> None:
        """Persist a new transaction record to disk atomically."""
        self.history_file.parent.mkdir(parents=True, exist_ok=True)
        try:
            with locked_file_transaction(self.history_file):
                transactions = self._read_history_records_raw() if self.history_file.is_file() else []
                transactions.append(record.to_dict())
                payload = json.dumps({"version": 1, "transactions": transactions}, indent=2)
                atomic_write(self.history_file, payload, encoding="utf-8")
        except RemediationTransactionError:
            raise
        except Exception as exc:
            raise RemediationTransactionError(
                f"Failed to append remediation history for '{record.tx_id}': {exc}",
                tx_id=record.tx_id,
            ) from exc

    def _update_history_record(self, updated: TransactionRecord) -> None:
        """Update an existing transaction record in the persistent history file."""
        if not self.history_file.is_file():
            raise RemediationTransactionError(
                f"Remediation history file '{self.history_file}' does not exist.",
                tx_id=updated.tx_id,
            )
        try:
            with locked_file_transaction(self.history_file):
                txs = self._read_history_records_raw()
                found = False
                for i, d in enumerate(txs):
                    if d.get("tx_id") == updated.tx_id:
                        txs[i] = updated.to_dict()
                        found = True
                        break
                if not found:
                    raise RemediationTransactionError(
                        f"Transaction '{updated.tx_id}' not found in history '{self.history_file}'.",
                        tx_id=updated.tx_id,
                    )
                payload = json.dumps({"version": 1, "transactions": txs}, indent=2)
                atomic_write(self.history_file, payload, encoding="utf-8")
        except RemediationTransactionError:
            raise
        except Exception as exc:
            raise RemediationTransactionError(
                f"Failed to update remediation history for '{updated.tx_id}': {exc}",
                tx_id=updated.tx_id,
            ) from exc
