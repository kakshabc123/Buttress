"""Configuration precedence resolver.

Applies the 5-tier configuration hierarchy:
CLI Options > Environment Variables > Local/Domain Config > Project Root Config > Defaults.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

if TYPE_CHECKING:
    from buttress.application.context import ApplicationContext
from buttress.configuration.discovery import (
    discover_project_packages,
    discover_source_roots,
    find_config_file,
)
from buttress.configuration.domain import DomainConfigDiscovery
from buttress.configuration.loader import load_config
from buttress.configuration.models import ButtressConfig


def resolve_project_configuration(
    context: ApplicationContext,
    *,
    profile: Optional[str] = None,
) -> tuple[ButtressConfig, Path]:
    """Resolve and build the final ButtressConfig for the current application context.

    Returns the validated ButtressConfig and the Path of the active configuration file.
    """
    config_file = find_config_file(
        start_path=context.project_root,
        explicit_path=context.config_path,
    )

    if config_file:
        config = load_config(config_file, profile=profile)
    else:
        # Default empty configuration if no config file discovered
        config = ButtressConfig()
        config_file = context.project_root / "buttress.toml"

    # If source_roots not explicitly configured, discover them
    if not config.source_roots:
        discovered_roots = discover_source_roots(context.project_root)
        config.source_roots = [
            r.relative_to(context.project_root).as_posix() if r != context.project_root else "."
            for r in discovered_roots
        ]

    # If project_packages not configured, discover them from source roots
    if not config.project_packages:
        s_paths = [
            context.project_root / r if r != "." else context.project_root
            for r in config.source_roots
        ]
        config.project_packages = discover_project_packages(s_paths)

    # Discover decentralized domain configurations if present
    try:
        domain_configs = DomainConfigDiscovery.discover_domains(context.project_root)
        if domain_configs:
            domain_modules = DomainConfigDiscovery.resolve_cross_domain_policies(domain_configs)
            config.modules.extend(domain_modules)
    except Exception:
        # Ignore domain discovery errors if not running in a monorepo setup
        pass

    return config, config_file

