"""Configuration and source-root discovery utilities.

Locates buttress.toml, pyproject.toml, and discovers Python source roots.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Optional

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

from buttress.domain.exceptions import ConfigurationError, MissingConfigurationError


def find_config_file(
    start_path: Path,
    explicit_path: Optional[Path] = None,
) -> Optional[Path]:
    """Discover configuration file by inspecting explicit path or walking upward from start_path.

    Precedence:
    1. Explicit file path
    2. buttress.toml
    3. pyproject.toml (if containing [tool.buttress])
    """
    if explicit_path:
        resolved = explicit_path.resolve()
        if not resolved.is_file():
            raise MissingConfigurationError(
                f"Specified configuration file '{explicit_path}' does not exist.",
                resource=str(explicit_path),
            )
        return resolved

    current = start_path.resolve()
    # If start_path is a file, use its parent directory
    if current.is_file():
        current = current.parent

    # Traverse directory tree upward towards filesystem root
    while True:
        # Check for standalone buttress.toml
        standalone = current / "buttress.toml"
        if standalone.is_file():
            return standalone

        # Check for pyproject.toml
        pyproject = current / "pyproject.toml"
        if pyproject.is_file():
            try:
                content = pyproject.read_text(encoding="utf-8")
                data = tomllib.loads(content)
                tool_table = data.get("tool")
                if isinstance(tool_table, dict) and "buttress" in tool_table:
                    return pyproject
            except tomllib.TOMLDecodeError as exc:
                raise ConfigurationError(
                    f"Syntax error in configuration file '{pyproject}': {exc}",
                    resource=str(pyproject),
                    remediation="Verify TOML formatting and syntax in pyproject.toml.",
                ) from exc
            except OSError:
                pass

        parent = current.parent
        if parent == current:
            # Reached root of filesystem
            break
        current = parent

    return None


def discover_source_roots(
    project_root: Path,
    configured_roots: Optional[list[str]] = None,
) -> list[Path]:
    """Identify project Python source roots.

    If configured_roots are provided, resolves and validates them.
    Otherwise, automatically probes standard layouts:
    - 'src/' layout: project_root / 'src'
    - Flat layout: project_root if packages exist at root
    """
    root = project_root.resolve()

    if configured_roots:
        resolved_roots: list[Path] = []
        for c_root in configured_roots:
            p = (root / c_root).resolve()
            if p.is_dir():
                resolved_roots.append(p)
        if resolved_roots:
            return resolved_roots

    # Check for conventional 'src' directory
    src_dir = root / "src"
    if src_dir.is_dir():
        return [src_dir]

    # Check for flat package layout (top-level folders with __init__.py)
    # Exclude standard non-source directories
    excluded_names = {
        "tests",
        "test",
        "docs",
        "build",
        "dist",
        "venv",
        ".venv",
        "env",
        ".git",
        ".github",
        ".pytest_cache",
        ".mypy_cache",
        "site-packages",
    }
    for item in root.iterdir():
        if item.is_dir() and item.name not in excluded_names and not item.name.startswith("."):
            if (item / "__init__.py").is_file():
                # Found a package directly under root
                return [root]

    # Default to project root
    return [root]


def discover_project_packages(source_roots: list[Path]) -> list[str]:
    """Scan source roots and identify top-level package and module names."""
    packages: set[str] = set()
    excluded_names = {
        "tests",
        "test",
        "build",
        "dist",
        "venv",
        ".venv",
        "__pycache__",
    }

    for s_root in source_roots:
        if not s_root.is_dir():
            continue
        for child in s_root.iterdir():
            if child.name.startswith(".") or child.name in excluded_names:
                continue
            if child.is_dir() and (child / "__init__.py").is_file():
                packages.add(child.name)
            elif child.is_file() and child.suffix == ".py" and child.stem != "__init__":
                packages.add(child.stem)

    return sorted(packages)

