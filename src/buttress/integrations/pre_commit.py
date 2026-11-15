"""Pre-commit integration and hook installer for Buttress.

Provides programmatic configuration generation, hook detection, and safe installation
into local .pre-commit-config.yaml files.
Adheres strictly to INTEGRATIONS.md Section 4 and TACH-32 / IL-38.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

DEFAULT_PRE_COMMIT_CONFIG = """repos:
  - repo: local
    hooks:
      - id: buttress
        name: Buttress Architecture Check
        entry: buttress check
        language: system
        types_or: [python, pyi, toml]
        always_run: true
        pass_filenames: false
"""

LOCAL_HOOK_SNIPPET = """  - repo: local
    hooks:
      - id: buttress
        name: Buttress Architecture Check
        entry: buttress check
        language: system
        types_or: [python, pyi, toml]
        always_run: true
        pass_filenames: false
"""


def generate_pre_commit_config() -> str:
    """Generate default standalone .pre-commit-config.yaml configuration."""
    return DEFAULT_PRE_COMMIT_CONFIG


def is_pre_commit_installed(project_root: Path) -> bool:
    """Check if .pre-commit-config.yaml exists and contains a Buttress hook entry."""
    config_file = project_root / ".pre-commit-config.yaml"
    if not config_file.exists():
        return False
    try:
        content = config_file.read_text(encoding="utf-8")
        return "id: buttress" in content or "entry: buttress" in content
    except OSError:
        return False


def install_pre_commit_hook(
    project_root: Path,
    force: bool = False,
) -> tuple[bool, str]:
    """Install Buttress pre-commit hook into .pre-commit-config.yaml.

    Returns:
        tuple[bool, str]: (Success boolean, human-readable status message).
    """
    config_file = project_root / ".pre-commit-config.yaml"

    if not config_file.exists():
        try:
            config_file.write_text(DEFAULT_PRE_COMMIT_CONFIG, encoding="utf-8")
            return True, f"Created new '{config_file.name}' with Buttress check hook."
        except OSError as exc:
            return False, f"Failed to create '{config_file.name}': {exc}"

    # File exists, check if already installed
    try:
        content = config_file.read_text(encoding="utf-8")
    except OSError as exc:
        return False, f"Could not read '{config_file.name}': {exc}"

    if "id: buttress" in content or "entry: buttress" in content:
        if not force:
            return False, f"Buttress hook is already configured in '{config_file.name}'."

    # Append local repo hook
    if "repos:" in content:
        new_content = content.rstrip() + "\n" + LOCAL_HOOK_SNIPPET
    else:
        new_content = content.rstrip() + "\n\n" + DEFAULT_PRE_COMMIT_CONFIG

    try:
        config_file.write_text(new_content, encoding="utf-8")
        return True, f"Successfully added Buttress hook to '{config_file.name}'."
    except OSError as exc:
        return False, f"Failed to update '{config_file.name}': {exc}"

