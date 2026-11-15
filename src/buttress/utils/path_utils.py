"""Cross-platform path normalization, validation, and module identity resolution.

Ensures seamless compatibility across Windows, Linux, and macOS filesystems,
handling drive letters, directory separators, relative path anchoring, and path traversal protection.
Adheres strictly to ARCHITECTURE.md Section 4 and EXT-19.
"""

from __future__ import annotations

import os
import re
from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Optional, Sequence

from buttress.domain.exceptions import SecurityTraversalError
from buttress.domain.module import ModuleId


def normalize_path(path: Path | str) -> Path:
    """Normalize path resolving redundant separators, relative segments, and Windows drive casing."""
    p = Path(path)
    try:
        resolved = p.resolve()
        # On Windows, normalize drive letter to lowercase or uppercase consistently
        if os.name == "nt" and resolved.drive:
            drive = resolved.drive.upper()
            resolved = Path(f"{drive}{str(resolved)[len(drive):]}")
        return resolved
    except (RuntimeError, OSError):
        # Fallback if path doesn't exist or permissions prevent full resolution
        return p


def to_posix_path(path: Path | str) -> str:
    """Convert any filesystem path or string to a canonical forward-slash POSIX representation."""
    if isinstance(path, str):
        # Replace backslashes
        posix_str = path.replace("\\", "/")
        # Strip redundant consecutive slashes (except leading for UNC)
        parts = [p for p in posix_str.split("/") if p]
        prefix = "/" if posix_str.startswith("/") else ""
        return prefix + "/".join(parts)
    return path.as_posix()


def is_safe_subpath(target_path: Path | str, base_dir: Path | str) -> bool:
    """Check that target_path resides within base_dir and does not escape via traversal (..)."""
    base = normalize_path(base_dir)
    target = normalize_path(target_path)
    try:
        target.relative_to(base)
        return True
    except ValueError:
        return False


def validate_safe_path(target_path: Path | str, base_dir: Path | str) -> Path:
    """Validate that target_path does not escape base_dir, raising SecurityTraversalError if breached."""
    base = normalize_path(base_dir)
    target = normalize_path(target_path)
    if not is_safe_subpath(target, base):
        raise SecurityTraversalError(
            path=str(target),
            base_dir=str(base),
            reason=f"Path '{target}' escapes allowed base directory '{base}'",
        )
    return target


def path_to_module_id(file_path: Path | str, source_root: Path | str) -> ModuleId:
    """Convert a Python source or stub path relative to source root into a canonical ModuleId.

    Handles:
    - Normal .py files: src/app/services/orders.py -> app.services.orders
    - Package inits: src/app/services/__init__.py -> app.services
    - Type stubs: src/app/services/__init__.pyi -> app.services
    - Single module stubs: src/app/services/orders.pyi -> app.services.orders
    """
    p_file = Path(file_path)
    p_root = Path(source_root)

    try:
        rel = p_file.relative_to(p_root)
    except ValueError:
        # Try after normalization
        rel = normalize_path(p_file).relative_to(normalize_path(p_root))

    parts = list(rel.parts)
    if not parts:
        raise ValueError(f"Path '{file_path}' equals source root '{source_root}', cannot derive ModuleId.")

    # Check for __init__
    stem = Path(parts[-1]).stem
    suffix = Path(parts[-1]).suffix

    if suffix not in (".py", ".pyi"):
        raise ValueError(f"File '{file_path}' is not a Python source or stub (.py, .pyi).")

    if stem == "__init__":
        mod_parts = parts[:-1]
    else:
        mod_parts = list(parts[:-1]) + [stem]

    if not mod_parts:
        raise ValueError(f"Root __init__ at source root cannot form a valid module name.")

    return ModuleId(".".join(mod_parts))


def module_id_to_relative_path(
    module_id: ModuleId | str,
    is_package: bool = False,
    is_stub: bool = False,
) -> Path:
    """Convert ModuleId to expected relative filesystem path."""
    name = module_id.name if isinstance(module_id, ModuleId) else module_id
    parts = name.split(".")
    ext = ".pyi" if is_stub else ".py"

    if is_package:
        return Path(*parts) / f"__init__{ext}"
    return Path(*parts[:-1]) / f"{parts[-1]}{ext}" if len(parts) > 1 else Path(f"{parts[0]}{ext}")

