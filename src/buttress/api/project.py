"""Public Python Project API abstraction.

Adheres strictly to API.md Section 5.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any, Optional, Sequence

from buttress.analysis.manifest_parser import ManifestParser
from buttress.analysis.scanner import ScanResult
from buttress.application.analysis_service import AnalysisService, ExternalCheckResult
from buttress.application.baseline_service import BaselineService
from buttress.application.context import ApplicationContext
from buttress.application.contract_service import ContractService
from buttress.application.report_service import ReportService
from buttress.application.sync_service import SyncService
from buttress.application.test_impact_service import TestImpactResult, TestImpactService
from buttress.configuration.models import ButtressConfig
from buttress.configuration.precedence import resolve_project_configuration
from buttress.domain.baseline import Baseline, BaselineComparisonResult
from buttress.domain.contract import EvaluationSummary
from buttress.domain.finding import Finding
from buttress.domain.graph import DependencyGraph
from buttress.remediation.models import (
    RemediationPlan,
    RemediationProposal,
    RemediationScope,
    TransactionRecord,
    VerificationResult,
)
from buttress.remediation.service import RemediationService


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
        self._remediation_service = RemediationService(project_root=self.root)
        if self.config.plugins:
            self._contract_service.load_plugins(
                self.config.plugins,
                project_root=self.root,
                remediation_registry=self._remediation_service.registry,
            )
        self._sync_service = SyncService()
        self._baseline_service = BaselineService()
        self._report_service = ReportService()
        self._test_impact_service = TestImpactService()
        self._lock = threading.RLock()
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
    def project_name(self) -> str:
        """Project name alias for backward/forward compatibility."""
        return self.name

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
        with self._lock:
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
            deprecated_dependencies=self.config.deprecated_dependencies,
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

    @property
    def project_root(self) -> Path:
        """Alias for root path."""
        return self.root

    @property
    def graph(self) -> Optional[DependencyGraph]:
        """The scanned dependency graph."""
        if self._cached_scan is None:
            self.scan()
        return self._cached_scan.graph if self._cached_scan else None

    @property
    def _scan_result(self) -> Optional[ScanResult]:
        """Internal cached scan result."""
        return self._cached_scan

    @property
    def baseline_path(self) -> Path:
        """Resolved path to the project baseline file."""
        if hasattr(self.config, "get_baseline_path"):
            return self.config.get_baseline_path(self.root)
        baseline_file = getattr(self.config, "baseline_file", None) or "buttress.baseline.json"
        return self.root / baseline_file

    @property
    def baseline(self) -> Optional[Baseline]:
        """The loaded baseline file if present."""
        return self._baseline_service.load_baseline(self.baseline_path)

    def create_baseline(self, output_path: Optional[str | Path] = None) -> Baseline:
        """Generate and save baseline from active violations."""
        active, _, _ = self.check()
        target = Path(output_path).resolve() if output_path else self.baseline_path
        return self._baseline_service.create_or_update_baseline(active, target)

    def compare_baseline(
        self,
        findings: Sequence[Finding],
        baseline_path: Optional[str | Path] = None,
    ) -> BaselineComparisonResult:
        """Compare findings against baseline."""
        target = Path(baseline_path).resolve() if baseline_path else self.baseline_path
        res = self._baseline_service.compare_findings(findings, target)
        if res is None:
            return BaselineComparisonResult(new_findings=list(findings), resolved_entries=[], retained_findings=[])
        return res

    def analyze_test_impact(self, base_ref: str = "HEAD~1") -> TestImpactResult:
        """Analyze test impact against Git base revision."""
        ctx = ApplicationContext(project_root=self.root, config_path=self.config_path)
        return self._test_impact_service.run_test_impact_analysis(
            context=ctx,
            config=self.config,
            base_ref=base_ref,
        )

    def export_report(self, format: str = "json") -> str:
        """Export project architecture report in specified format."""
        fmt = format.lower()
        if fmt == "dot":
            return self._report_service.format_dot(self.scan().graph)
        elif fmt == "mermaid":
            return self._report_service.format_mermaid(self.scan().graph)
        elif fmt == "sarif":
            active, _, _ = self.check()
            return self._report_service.format_sarif(active)
        elif fmt == "plain":
            active, _, _ = self.check()
            return self._report_service.format_plain_text(active)
        else:
            # JSON
            active, _, summary = self.check()
            return self._report_service.format_json(active, summary)

    def add_or_update_contract(self, contract: dict[str, Any]) -> None:
        """Add or update an individual contract atomically across processes without lost updates."""
        from buttress.utils.atomic_write import update_toml_transaction

        cfg_file = self.config_path or (self.root / "buttress.toml")
        if not cfg_file.is_file():
            cfg_file.parent.mkdir(parents=True, exist_ok=True)
            cfg_file.write_text("", encoding="utf-8")

        contract_name = contract.get("name")

        def _modify(raw: dict[str, Any]) -> None:
            is_pyproject = "tool" in raw and isinstance(raw.get("tool"), dict) and "buttress" in raw["tool"]
            target_dict = raw["tool"]["buttress"] if is_pyproject else raw
            contracts_raw = target_dict.setdefault("contracts", [])
            if isinstance(contracts_raw, dict):
                contracts_list = []
                for c_type, entries in contracts_raw.items():
                    if isinstance(entries, list):
                        for entry in entries:
                            if isinstance(entry, dict):
                                item = dict(entry)
                                item.setdefault("type", c_type)
                                contracts_list.append(item)
                    elif isinstance(entries, dict):
                        item = dict(entries)
                        item.setdefault("type", c_type)
                        contracts_list.append(item)
            elif isinstance(contracts_raw, list):
                contracts_list = contracts_raw
            else:
                contracts_list = []

            new_list = [c for c in contracts_list if isinstance(c, dict) and c.get("name") != contract_name]
            new_list.append(dict(contract))
            target_dict["contracts"] = new_list

        updated = update_toml_transaction(cfg_file, _modify)
        is_pyproject = "tool" in updated and isinstance(updated.get("tool"), dict) and "buttress" in updated["tool"]
        target_dict = updated["tool"]["buttress"] if is_pyproject else updated
        self.config.contracts = list(target_dict.get("contracts", []))
        self.config_path = cfg_file

    def delete_contract(self, contract_name: str) -> bool:
        """Remove a contract by name atomically across processes without lost updates."""
        from buttress.utils.atomic_write import update_toml_transaction

        cfg_file = self.config_path or (self.root / "buttress.toml")
        if not cfg_file.is_file():
            return False

        found = [False]

        def _modify(raw: dict[str, Any]) -> None:
            is_pyproject = "tool" in raw and isinstance(raw.get("tool"), dict) and "buttress" in raw["tool"]
            target_dict = raw["tool"]["buttress"] if is_pyproject else raw
            contracts_raw = target_dict.get("contracts", [])
            if isinstance(contracts_raw, dict):
                contracts_list = []
                for c_type, entries in contracts_raw.items():
                    if isinstance(entries, list):
                        for entry in entries:
                            if isinstance(entry, dict):
                                item = dict(entry)
                                item.setdefault("type", c_type)
                                contracts_list.append(item)
                    elif isinstance(entries, dict):
                        item = dict(entries)
                        item.setdefault("type", c_type)
                        contracts_list.append(item)
            elif isinstance(contracts_raw, list):
                contracts_list = contracts_raw
            else:
                contracts_list = []

            initial_len = len(contracts_list)
            new_list = [c for c in contracts_list if isinstance(c, dict) and c.get("name") != contract_name]
            if len(new_list) < initial_len:
                found[0] = True
            target_dict["contracts"] = new_list

        updated = update_toml_transaction(cfg_file, _modify)
        is_pyproject = "tool" in updated and isinstance(updated.get("tool"), dict) and "buttress" in updated["tool"]
        target_dict = updated["tool"]["buttress"] if is_pyproject else updated
        self.config.contracts = list(target_dict.get("contracts", []))
        return found[0]

    def save_contracts(self, contracts: list[dict[str, Any]]) -> None:
        """Update in-memory contracts and persist to buttress.toml or pyproject.toml atomically."""
        from buttress.utils.atomic_write import update_toml_transaction

        cfg_file = self.config_path or (self.root / "buttress.toml")
        if not cfg_file.is_file():
            cfg_file = self.root / "buttress.toml"
            cfg_file.parent.mkdir(parents=True, exist_ok=True)
            if not cfg_file.exists():
                cfg_file.write_text("", encoding="utf-8")

        def _modify(raw: dict[str, Any]) -> None:
            if "tool" in raw and isinstance(raw.get("tool"), dict) and "buttress" in raw["tool"]:
                raw["tool"]["buttress"]["contracts"] = list(contracts)
            else:
                raw["contracts"] = list(contracts)

        update_toml_transaction(cfg_file, _modify)

        # Mutate in-memory state after successful durability
        self.config.contracts = list(contracts)
        self.config_path = cfg_file

    def evaluate_remediations(
        self,
        scope: str = "project",
        file_filter: Optional[str] = None,
        contract_filter: Optional[str] = None,
        rule_filter: Optional[str] = None,
    ) -> RemediationPlan:
        """Evaluate architectural findings and compute remediation plan."""
        active_violations, _, _ = self.check()
        rem_scope = RemediationScope(scope) if scope in RemediationScope._value2member_map_ else RemediationScope.PROJECT
        return self._remediation_service.create_plan(
            findings=active_violations,
            project=self,
            scope=rem_scope,
            file_filter=file_filter,
            contract_filter=contract_filter,
            rule_filter=rule_filter,
        )

    def preview_remediation(self, finding_id: str) -> Optional[RemediationProposal]:
        """Generate diff preview for a specific finding."""
        active_violations, _, _ = self.check()
        matched = next((f for f in active_violations if f.id == finding_id), None)
        if not matched:
            return None
        return self._remediation_service.evaluate_finding(matched, self)

    def apply_remediations(
        self,
        plan: Optional[RemediationPlan] = None,
        proposal_ids: Optional[Sequence[str]] = None,
        finding_id: Optional[str] = None,
    ) -> tuple[TransactionRecord, VerificationResult]:
        """Apply approved remediation plan or individual finding fix with post-fix verification."""
        if plan is None:
            active_violations, _, _ = self.check()
            if finding_id:
                active_violations = [f for f in active_violations if f.id == finding_id]
            plan = self._remediation_service.create_plan(
                findings=active_violations,
                project=self,
                scope=RemediationScope.VIOLATION if finding_id else RemediationScope.PROJECT,
            )

        return self._remediation_service.apply_plan(
            plan=plan,
            project=self,
            selected_proposal_ids=proposal_ids,
        )

    def rollback_remediation(self, tx_id: str) -> tuple[TransactionRecord, VerificationResult]:
        """Rollback an applied transaction by transaction ID."""
        return self._remediation_service.rollback(tx_id, self)

    def get_remediation_history(self) -> list[TransactionRecord]:
        """Retrieve persistent remediation transaction history."""
        return self._remediation_service.get_history()

    def get_remediation_rules(self) -> list[dict[str, Any]]:
        """List metadata for all active remediation rules."""
        rules = self._remediation_service.registry.list_rules()
        return [
            {
                "rule_id": r.rule_id,
                "name": r.name,
                "description": r.description,
                "supported_contract_types": list(r.supported_contract_types),
                "safety": r.safety.value,
            }
            for r in rules
        ]

    def audit_contracts(self) -> dict[str, Any]:
        """Audit configured contracts for contradictions, conflicts, and ineffectiveness."""
        if self._cached_scan is None:
            self.scan()
        assert self._cached_scan is not None
        known_modules = set(self._cached_scan.graph.nodes) if self._cached_scan.graph else set()

        contracts = self._contract_service.build_contracts(
            contract_dicts=self.config.contracts or [],
            module_policies=self.config.modules,
            deprecated_dependencies=self.config.deprecated_dependencies,
        )

        policies = []
        if self.config.modules:
            from buttress.domain.policy import ModulePolicy

            for m in self.config.modules:
                policies.append(
                    ModulePolicy(
                        path=m.path,
                        depends_on=tuple(m.depends_on),
                        cannot_depend_on=tuple(m.cannot_depend_on),
                        visibility=tuple(m.visibility),
                        is_utility=m.is_utility,
                        is_unchecked=m.is_unchecked,
                        public_interface=tuple(m.public_interface) if m.public_interface else None,
                        exclusive_interface=m.exclusive_interface,
                        domain=m.domain,
                    )
                )

        conflicts = self._contract_service.check_conflicts(contracts, module_policies=policies)
        ineffective = self._contract_service.check_ineffective_contracts(contracts, known_modules=known_modules)

        # Audit inline suppressions against evaluated findings
        stale_suppressions: list[dict[str, Any]] = []
        if self._cached_scan.suppressions:
            from buttress.domain.suppression import SuppressionManager

            supp_mgr = SuppressionManager(list(self._cached_scan.suppressions))
            raw_findings: list[Finding] = []
            for c in contracts:
                try:
                    raw_findings.extend(c.evaluate(self._cached_scan.graph).findings)
                except Exception:
                    pass
            supp_mgr.filter_findings(raw_findings)
            for s in supp_mgr.get_unmatched_suppressions():
                stale_suppressions.append({
                    "source_module": s.source_module,
                    "rule_name": s.rule_name,
                    "file": s.location.file_path.as_posix() if s.location else None,
                    "line": s.location.line if s.location else None,
                    "reason": s.reason,
                    "expired": s.is_expired(),
                })

        return {
            "conflicts": conflicts,
            "ineffective": ineffective,
            "stale_suppressions": stale_suppressions,
            "total_contracts": len(contracts),
            "healthy": len(conflicts) == 0 and len(ineffective) == 0 and len(stale_suppressions) == 0,
        }

    def check_external_dependencies(
        self,
        manifest_path: Optional[Path | str] = None,
        include_optional: bool = True,
        include_dev: bool = False,
        strict_conditional: bool = False,
    ) -> ExternalCheckResult:
        """Analyze third-party module imports against declared project requirements."""
        if self._cached_scan is None:
            self.scan()
        assert self._cached_scan is not None

        declared_deps = None
        if manifest_path:
            m_path = Path(manifest_path).resolve()
            parser = ManifestParser(m_path.parent)
            if m_path.name == "pyproject.toml":
                declared_deps = sorted(list(parser.parse_pyproject(m_path).all_declared))
            elif m_path.name.endswith(".cfg"):
                declared_deps = sorted(list(parser.parse_setup_cfg(m_path).all_declared))
            elif m_path.is_file():
                declared_deps = sorted(list(parser.parse_requirements_file(m_path).all_declared))

        return self._analysis_service.check_external_dependencies(
            scan_result=self._cached_scan,
            declared_dependencies=declared_deps,
            workspace_root=self.root,
            include_optional=include_optional,
            include_dev=include_dev,
            strict_conditional=strict_conditional,
        )



