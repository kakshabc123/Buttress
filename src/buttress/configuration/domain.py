"""Decentralized domain configuration and monorepo workspace discovery.

Enables team-partitioned domain files (domain.toml / buttress.toml), module prefixing,
workspace scoping, and cross-domain dependency resolution.
Adheres strictly to CONFIGURATION.md Section 21, ARCHITECTURE.md Section 8, and TACH-34/35/36.
"""

from __future__ import annotations

try:
    import tomllib
except ModuleNotFoundError:
    import tomli as tomllib  # type: ignore[no-redef]
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional, Sequence

from buttress.configuration.models import ModuleConfig
from buttress.domain.exceptions import ConfigurationError
from buttress.domain.policy import ModulePolicy


@dataclass(frozen=True)
class DomainConfig:
    """Decentralized architecture domain configuration."""

    name: str
    root_path: Path
    module_prefix: Optional[str] = None
    modules: tuple[ModuleConfig, ...] = field(default_factory=tuple)
    owner: Optional[str] = None
    description: Optional[str] = None

    def canonicalize_module_path(self, path: str) -> str:
        """Resolve local path to canonical dotted module path using module_prefix."""
        if not self.module_prefix:
            return path
        if path == "*" or path == "**":
            return path
        if path.startswith(f"{self.module_prefix}."):
            return path
        return f"{self.module_prefix}.{path}"


class DomainConfigDiscovery:
    """Discovers and resolves domain-level configurations across monorepo workspaces."""

    DOMAIN_FILE_NAMES = ("domain.toml", "buttress.domain.toml")

    @classmethod
    def discover_domains(cls, project_root: Path) -> list[DomainConfig]:
        """Scan project subdirectories for domain configuration files."""
        domains: list[DomainConfig] = []

        for domain_file_name in cls.DOMAIN_FILE_NAMES:
            for file_path in project_root.rglob(domain_file_name):
                # Avoid hidden directories or build folders
                if any(part.startswith(".") or part in ("build", "dist", "__pycache__") for part in file_path.parts):
                    continue

                try:
                    domain = cls.load_domain_file(file_path, project_root)
                    domains.append(domain)
                except Exception as exc:
                    raise ConfigurationError(
                        f"Failed to load domain configuration from '{file_path}': {exc}",
                        file_path=file_path,
                        remediation="Check domain TOML syntax and structure.",
                    ) from exc

        return domains

    @classmethod
    def load_domain_file(cls, file_path: Path, project_root: Path) -> DomainConfig:
        """Parse a single domain.toml configuration file."""
        content = file_path.read_text(encoding="utf-8")
        data = tomllib.loads(content)

        # Top-level domain metadata
        domain_sec = data.get("domain", data)
        domain_name = domain_sec.get("name", file_path.parent.name)
        module_prefix = domain_sec.get("module_prefix")
        owner = domain_sec.get("owner")
        description = domain_sec.get("description")

        # Modules
        raw_modules = domain_sec.get("modules", data.get("modules", []))
        module_configs: list[ModuleConfig] = []

        for m in raw_modules:
            local_path = m.get("path", "")
            prefix = module_prefix or ""
            canonical_path = f"{prefix}.{local_path}".strip(".") if prefix and not local_path.startswith(f"{prefix}.") else local_path

            # Canonicalize depends_on
            canonical_depends = []
            for dep in m.get("depends_on", []):
                if prefix and not dep.startswith(prefix) and dep not in ("*", "**"):
                    # Check if relative or external
                    canonical_depends.append(dep)
                else:
                    canonical_depends.append(dep)

            module_configs.append(
                ModuleConfig(
                    path=canonical_path,
                    depends_on=canonical_depends,
                    cannot_depend_on=list(m.get("cannot_depend_on", [])),
                    visibility=list(m.get("visibility", ["*"])),
                    is_utility=m.get("utility", False),
                    is_unchecked=m.get("unchecked", False),
                    public_interface=list(m.get("public_interface", [])) if "public_interface" in m else None,
                    exclusive_interface=m.get("exclusive_interface", False),
                    domain=domain_name,
                )
            )

        return DomainConfig(
            name=domain_name,
            root_path=file_path.parent,
            module_prefix=module_prefix,
            modules=tuple(module_configs),
            owner=owner,
            description=description,
        )

    @classmethod
    def resolve_cross_domain_policies(
        cls,
        domains: Sequence[DomainConfig],
    ) -> list[ModuleConfig]:
        """Aggregate all domain modules into a unified policy list with conflict checking."""
        aggregated: list[ModuleConfig] = []
        seen_paths: dict[str, str] = {}

        for dom in domains:
            for mod in dom.modules:
                if mod.path in seen_paths:
                    prev_domain = seen_paths[mod.path]
                    raise ConfigurationError(
                        f"Duplicate module declaration across domains: module '{mod.path}' is declared in both "
                        f"domain '{prev_domain}' and domain '{dom.name}'.",
                        remediation="Ensure each Python module is owned by exactly one domain.",
                    )
                seen_paths[mod.path] = dom.name
                aggregated.append(mod)

        return aggregated

