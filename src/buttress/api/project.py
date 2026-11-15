"""Public Python Project API abstraction.

Adheres strictly to API.md Section 5.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional, Sequence

from buttress.analysis.scanner import ScanResult
from buttress.application.analysis_service import AnalysisService
from buttress.application.context import ApplicationContext
from buttress.application.contract_service import ContractService
from buttress.application.sync_service import SyncService
from buttress.configuration.discovery import find_config_file
from buttress.configuration.loader import load_config
from buttress.configuration.models import ButtressConfig
from buttress.configuration.precedence import resolve_project_configuration
from buttress.domain.contract import EvaluationSummary
from buttress.domain.finding import Finding
from buttress.domain.graph import DependencyGraph


class Project:
    """Public high-level representation of a Python repository configured for Buttress."""

    def __init__(
        self,
        root: Path,
        config: ButtressConfig,
        config_path: Optional[Path] = None,
    ) -> None:
        self.root = root.resolve()
        self.config = config
        self.config_path = config_path
        self._analysis_service = AnalysisService()
        self._contract_service = ContractService()
        self._sync_service = SyncService()
        self._cached_scan: Optional[ScanResult] = None

    @classmethod
    def open(
        cls,
        root: str | Path = ".",
        config: Optional[str | Path] = None,
        profile: Optional[str] = None,
    ) -> Project:
        """Open and configure an existing Python project."""
        root_path = Path(root).resolve()
        cfg_path = Path(config).resolve() if config else None

        ctx = ApplicationContext(project_root=root_path, config_path=cfg_path)
        cfg, resolved_path = resolve_project_configuration(ctx, profile=profile)

        return cls(root=root_path, config=cfg, config_path=resolved_path)

    @property
    def name(self) -> str:
        """Project name."""
        return self.root.name

    @property
    def source_roots(self) -> list[str]:
        """Configured source roots."""
        return list(self.config.source_roots)

    @property
    def modules(self) -> list[str]:
        """Configured module paths."""
        return [m.path for m in self.config.modules]

    @property
    def contracts(self) -> list[dict[str, Any]]:
        """Configured contract declarations."""
        return list(self.config.contracts)

    def scan(self, force: bool = False) -> ScanResult:
        """Scan project source code and construct the dependency graph."""
        if self._cached_scan is None or force:
            ctx = ApplicationContext(project_root=self.root, config_path=self.config_path)
            self._cached_scan = self._analysis_service.scan_project(ctx, self.config)
        return self._cached_scan

    def check(
        self,
        contract_filter: Optional[Sequence[str]] = None,
    ) -> tuple[list[Finding], list[Finding], EvaluationSummary]:
        """Execute configured architectural contracts against the project dependency graph."""
        scan_res = self.scan()
        contracts = self._contract_service.build_contracts(
            contract_dicts=self.config.contracts,
            module_policies=self.config.modules,
            contract_filter=contract_filter,
        )
        return self._contract_service.evaluate_all(
            graph=scan_res.graph,
            contracts=contracts,
            suppressions=scan_res.suppressions,
        )

    def sync(self, dry_run: bool = True) -> tuple[dict[str, list[str]], bool]:
        """Synchronize declared module dependencies with actual imports."""
        if not self.config_path:
            return {}, False
        scan_res = self.scan()
        proposals = self._sync_service.compute_sync_proposals(
            project=scan_res.project,
            graph=scan_res.graph,
            config=self.config,
        )
        return self._sync_service.apply_sync(self.config_path, proposals, dry_run=dry_run)

