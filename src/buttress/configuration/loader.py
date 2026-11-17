"""Configuration file loader with support for TOML, pyproject.toml, includes, and profiles.

Adheres strictly to CONFIGURATION.md and ARCHITECTURE.md.
"""

from __future__ import annotations

import os
import sys
import time
from pathlib import Path
from typing import Any, Optional, cast

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

from pydantic import ValidationError

from buttress.configuration.models import ButtressConfig
from buttress.configuration.validator import validate_configuration_semantics
from buttress.domain.exceptions import ConfigurationError


def load_raw_toml(file_path: Path) -> dict[str, Any]:
    """Read and parse a TOML file into a dictionary with retry resilience for concurrent replacement."""
    last_exc: Optional[Exception] = None
    max_attempts = 15

    for attempt in range(max_attempts):
        try:
            content = file_path.read_text(encoding="utf-8")
            return cast(dict[str, Any], tomllib.loads(content))
        except OSError as exc:
            last_exc = exc
            if attempt < max_attempts - 1:
                time.sleep(0.01 * (attempt + 1))
                continue
            raise ConfigurationError(
                f"Failed to read configuration file '{file_path}': {exc}",
                resource=str(file_path),
                remediation="Verify file permissions and accessibility.",
            ) from exc
        except Exception as exc:  # TOMLDecodeError
            last_exc = exc
            if attempt < max_attempts - 1 and (not file_path.exists() or file_path.stat().st_size == 0):
                time.sleep(0.01 * (attempt + 1))
                continue
            raise ConfigurationError(
                f"Syntax error in configuration file '{file_path}': {exc}",
                resource=str(file_path),
                remediation="Verify TOML formatting and syntax.",
            ) from exc

    raise ConfigurationError(
        f"Failed to load configuration file '{file_path}': {last_exc}",
        resource=str(file_path),
        remediation="Verify file permissions and accessibility.",
    )


def extract_buttress_section(raw_data: dict[str, Any], file_path: Path) -> dict[str, Any]:
    """Extract Buttress configuration table depending on whether file is pyproject.toml or buttress.toml."""
    if file_path.name == "pyproject.toml":
        tool_section = raw_data.get("tool", {})
        if "buttress" not in tool_section:
            raise ConfigurationError(
                f"No [tool.buttress] table found in '{file_path}'.",
                resource=str(file_path),
                remediation="Add [tool.buttress] to your pyproject.toml or use a standalone buttress.toml.",
            )
        return cast(dict[str, Any], tool_section["buttress"])
    return raw_data


def deep_merge_dicts(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Deep merge override dictionary into base dictionary."""
    result = base.copy()
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = deep_merge_dicts(result[key], value)
        elif key in result and isinstance(result[key], list) and isinstance(value, list):
            # For lists like contracts and modules, append new items
            result[key] = result[key] + value
        else:
            result[key] = value
    return result


def apply_env_overrides(config_dict: dict[str, Any]) -> dict[str, Any]:
    """Apply BUTTRESS_* environment variables to configuration dictionary."""
    result = config_dict.copy()

    if "BUTTRESS_STRICT" in os.environ:
        val = os.environ["BUTTRESS_STRICT"].lower()
        result["strict"] = val in ("1", "true", "yes")

    if "BUTTRESS_INCLUDE_TYPE_CHECKING" in os.environ:
        val = os.environ["BUTTRESS_INCLUDE_TYPE_CHECKING"].lower()
        result["include_type_checking"] = val in ("1", "true", "yes")

    if "BUTTRESS_TREAT_WARNINGS_AS_ERRORS" in os.environ:
        val = os.environ["BUTTRESS_TREAT_WARNINGS_AS_ERRORS"].lower()
        result["treat_warnings_as_errors"] = val in ("1", "true", "yes")

    if "BUTTRESS_CACHE_DIR" in os.environ:
        result["cache_dir"] = os.environ["BUTTRESS_CACHE_DIR"]

    return result


def load_config(
    file_path: Path,
    *,
    profile: Optional[str] = None,
    visited_files: Optional[set[Path]] = None,
) -> ButtressConfig:
    """Load, merge includes/profiles/env, validate, and return typed ButtressConfig."""
    visited = visited_files or set()
    canonical_path = file_path.resolve()

    if canonical_path in visited:
        raise ConfigurationError(
            f"Circular configuration include detected: '{canonical_path}'",
            resource=str(canonical_path),
        )
    visited.add(canonical_path)

    raw_data = load_raw_toml(canonical_path)
    buttress_dict = extract_buttress_section(raw_data, canonical_path)

    # Process includes
    merged_data: dict[str, Any] = {}
    includes = buttress_dict.get("includes", [])
    config_dir = canonical_path.parent

    for inc_str in includes:
        inc_path = (config_dir / inc_str).resolve()
        if not inc_path.is_file():
            raise ConfigurationError(
                f"Included configuration file '{inc_str}' not found at '{inc_path}'.",
                resource=str(canonical_path),
            )
        inc_raw = load_raw_toml(inc_path)
        inc_buttress = extract_buttress_section(inc_raw, inc_path)
        merged_data = deep_merge_dicts(merged_data, inc_buttress)

    # Merge main configuration over included data
    merged_data = deep_merge_dicts(merged_data, buttress_dict)

    # Apply profile if requested
    if profile:
        profiles = merged_data.get("profiles", {})
        if profile not in profiles:
            raise ConfigurationError(
                f"Requested configuration profile '{profile}' does not exist.",
                resource=str(canonical_path),
                details={"available_profiles": list(profiles.keys())},
            )
        profile_override = profiles[profile]
        merged_data = deep_merge_dicts(merged_data, profile_override)

    # Apply environment variable overrides
    merged_data = apply_env_overrides(merged_data)

    # Validate against Pydantic schema
    try:
        config = ButtressConfig(**merged_data)
    except ValidationError as exc:
        errors_summary = []
        for err in exc.errors():
            loc = " -> ".join(str(part) for part in err["loc"])
            errors_summary.append(f"{loc}: {err['msg']}")
        raise ConfigurationError(
            f"Validation error in configuration '{canonical_path}':\n" + "\n".join(errors_summary),
            resource=str(canonical_path),
            details={"validation_errors": exc.errors()},
            remediation="Review configuration fields against schema or run 'buttress config schema'.",
        ) from exc

    # Run semantic validation (duplicate contract names, invalid layer structures, etc.)
    validate_configuration_semantics(config, config_path=canonical_path)

    return config

