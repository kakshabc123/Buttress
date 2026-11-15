"""Analysis orchestration application service.

Coordinates project discovery, scanning, external dependency checking, and graph building.
Adheres strictly to ARCHITECTURE.md Layer 2.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from buttress.analysis.external import ExternalDependencyResolver
from buttress.analysis.scanner import ProjectScanner, ScanResult
from buttress.application.context import ApplicationContext
from buttress.configuration.models import ButtressConfig


@dataclass
class ExternalCheckResult:
    """Summary of third-party external dependency analysis."""

    declared_dependencies: list[str]
    used_external_modules: list[str]
    undeclared_modules: list[str]
    uninstalled_modules: list[str]


class AnalysisService:
    """Application service for code analysis, scanning, and external dependency checking."""

    def __init__(
        self,
        scanner: Optional[ProjectScanner] = None,
        external_resolver: Optional[ExternalDependencyResolver] = None,
    ) -> None:
        self.external_resolver = external_resolver or ExternalDependencyResolver()
        self.scanner = scanner or ProjectScanner(self.external_resolver)

    def scan_project(
        self,
        context: ApplicationContext,
        config: ButtressConfig,
    ) -> ScanResult:
        """Scan project repository and return complete ScanResult domain container."""
        if self.scanner.cache_manager is None and context.cache_enabled:
            from buttress.infrastructure.cache.manager import CacheManager
            self.scanner.cache_manager = CacheManager(
                cache_dir=context.cache_dir,
                enabled=context.cache_enabled,
            )
        return self.scanner.scan(context.project_root, config)

    def check_external_dependencies(
        self,
        scan_result: ScanResult,
        declared_dependencies: Optional[list[str]] = None,
    ) -> ExternalCheckResult:
        """Analyze third-party module imports against declared project requirements."""
        used_externals: set[str] = set()
        uninstalled: set[str] = set()

        for imp in scan_result.unresolved_imports:
            root_name = imp.target_module.split(".")[0]
            if not self.external_resolver.is_installed_external(root_name):
                uninstalled.add(root_name)

        declared_set = set(declared_dependencies or [])
        undeclared: set[str] = set()

        for imp in scan_result.imports:
            root_name = imp.target_module.split(".")[0]
            if self.external_resolver.is_installed_external(root_name):
                used_externals.add(root_name)
                dist_name = self.external_resolver.get_distribution_name(root_name)
                if dist_name and declared_set and dist_name.lower() not in {d.lower() for d in declared_set}:
                    undeclared.add(dist_name)

        return ExternalCheckResult(
            declared_dependencies=sorted(declared_set),
            used_external_modules=sorted(used_externals),
            undeclared_modules=sorted(undeclared),
            uninstalled_modules=sorted(uninstalled),
        )

