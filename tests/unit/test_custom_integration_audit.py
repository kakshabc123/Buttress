"""Exhaustive integration and edge-case audit tests for:
1. Generic Custom Contract Builder (all 6 capabilities running simultaneously).
2. Custom Remediation Plugins.
3. Full integration loop: Contract -> Violation -> Remediation -> Atomic Apply -> Post-Fix Verification -> Rollback.
4. Robustness against malformed plugins, path traversal, stale files, unexpected exceptions, and conflicting edits.
"""

from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Sequence

import pytest

from buttress.contracts.declarative import DeclarativeContract
from buttress.contracts.registry import ContractRegistry
from buttress.domain.exceptions import PluginLoadError, SecurityTraversalError
from buttress.domain.finding import Finding, Severity, SourceLocation
from buttress.domain.graph import DependencyEdge, DependencyGraph, ImportSite
from buttress.plugins.loader import PluginLoader
from buttress.remediation.diff import DiffGenerator
from buttress.remediation.models import (
    FileEdit,
    FixabilityStatus,
    RemediationPlan,
    RemediationProposal,
    RemediationScope,
    SafetyClassification,
)
from buttress.remediation.rules.custom import CustomRemediationRule
from buttress.remediation.rules.registry import RemediationRuleRegistry
from buttress.remediation.service import RemediationService
from buttress.remediation.transaction import StaleFileError, TransactionManager


class DummyProject:
    """Mock project conforming to the interface required by RemediationService."""

    def __init__(self, root: Path, graph: DependencyGraph, active_findings: list[Finding]):
        self.root = root
        self.project_root = root
        self.root_path = root
        self.graph = graph
        self._findings = active_findings
        self.contracts = []
        self._check_count = 0

    def check(self):
        return list(self._findings), [], []

    def scan(self, force: bool = False):
        pass


def make_test_graph(
    edges_dict: dict[str, list[str]],
    locations: dict[tuple[str, str], SourceLocation] | None = None,
) -> DependencyGraph:
    """Helper to build a deterministic DependencyGraph with DependencyEdge items."""
    modules = set(edges_dict.keys())
    for tgts in edges_dict.values():
        modules.update(tgts)
    forward: dict[str, dict[str, DependencyEdge]] = {}
    locations = locations or {}
    for src, tgts in edges_dict.items():
        for tgt in tgts:
            loc = locations.get((src, tgt))
            sites = (ImportSite(location=loc),) if loc else ()
            forward.setdefault(src, {})[tgt] = DependencyEdge(source=src, target=tgt, sites=sites)
    return DependencyGraph(nodes=modules, edges=forward)


def test_simultaneous_multi_capability_custom_contracts():
    """Verify that multiple custom declarative contracts of different capabilities

    evaluate concurrently on the same dependency graph without state leakage.
    """
    # Topology:
    # app.api.handlers -> app.services.billing -> app.db.engine
    # app.legacy.old -> app.api.handlers, app.services.billing, app.db.engine
    # util_helper -> app.api.handlers
    graph = make_test_graph(
        {
            "app.api.handlers": ["app.services.billing"],
            "app.services.billing": ["app.db.engine"],
            "app.legacy.old": ["app.api.handlers", "app.services.billing", "app.db.engine"],
            "util_helper": ["app.api.handlers"],
        }
    )

    # Contract 1: Forbidden dependencies: app.api.* must never directly import app.db.*
    c_forbidden = DeclarativeContract(
        name="NoDirectDbFromApi",
        capability="forbidden_dependencies",
        source_modules=["app.api.*"],
        forbidden_modules=["app.db.*"],
        allow_indirect=True,
    )

    # Contract 2: Allowed dependencies: app.services.* can only import app.db.* and typing
    c_allowed = DeclarativeContract(
        name="ServiceDependenciesAllowlist",
        capability="allowed_dependencies",
        source_modules=["app.services.*"],
        allowed_targets=["app.db.*", "typing"],
    )

    # Contract 3: Max efferent coupling: app.legacy.old cannot have > 2 dependencies
    c_max_deps = DeclarativeContract(
        name="CapLegacyCoupling",
        capability="max_dependency_limit",
        modules=["app.legacy.*"],
        metric="efferent",
        max_count=2,
    )

    # Contract 4: Naming convention: all utility modules must have prefix 'util_' and suffix '_module'
    c_naming = DeclarativeContract(
        name="NamingPolicy",
        capability="naming_convention",
        modules=["util_*"],
        prefix="util_",
        suffix="_module",
    )

    # Contract 5: Module ownership: teams cannot cross boundaries without declaration
    c_ownership = DeclarativeContract(
        name="OwnershipBoundary",
        capability="module_ownership",
        ownership_map={
            "api_team": ["app.api.*"],
            "data_team": ["app.db.*"],
            "core_team": ["app.services.*"],
        },
        allowed_cross_boundary=["api_team -> core_team", "core_team -> data_team"],
    )

    # Contract 6: Restricted imports: app.db.* restricted to app.services.*
    c_restricted = DeclarativeContract(
        name="DbAccessRestricted",
        capability="restricted_imports",
        restricted_targets=["app.db.*"],
        allowed_importers=["app.services.*"],
    )

    all_contracts = [c_forbidden, c_allowed, c_max_deps, c_naming, c_ownership, c_restricted]

    # Evaluate all simultaneously
    results = [c.evaluate(graph) for c in all_contracts]

    # Assertions:
    # 1. c_forbidden: Clean (no direct api -> db)
    assert results[0].passed is True
    assert len(results[0].findings) == 0

    # 2. c_allowed: Clean (services only imports db)
    assert results[1].passed is True

    # 3. c_max_deps: Fails! app.legacy.old has 3 efferent dependencies > 2
    assert results[2].passed is False
    assert any("exceeding maximum limit of 2" in f.message for f in results[2].findings)

    # 4. c_naming: Fails! util_helper does not end with _module
    assert results[3].passed is False
    assert any("util_helper" in f.message for f in results[3].findings)

    # 5. c_ownership: Clean (api -> core and core -> data are both allowed)
    assert results[4].passed is True

    # 6. c_restricted: Fails! app.legacy.old imports app.db.engine which is restricted
    assert results[5].passed is False
    assert any("app.legacy.old" in f.message for f in results[5].findings)


def test_full_integration_custom_contract_to_custom_remediation_lifecycle():
    """Verify complete end-to-end lifecycle:

    Generic Custom Contract -> Violation -> Custom Remediation Rule -> Unified Diff ->
    Atomic Apply -> Post-Fix Verification -> Rollback -> Verification.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)
        src_file = root / "service.py"
        src_file.write_text(
            "import os\n"
            "from app.internal.legacy import LegacyHelper\n\n"
            "def run():\n"
            "    return LegacyHelper().execute()\n",
            encoding="utf-8",
        )

        # 1. Declarative Custom Contract flagging restricted imports
        contract = DeclarativeContract(
            name="BlockLegacyHelper",
            capability="restricted_imports",
            restricted_targets=["app.internal.legacy.*"],
            allowed_importers=["app.internal.migration"],
            severity=Severity.ERROR,
        )

        loc = SourceLocation(file_path=Path("service.py"), line=2, column=1)
        graph = make_test_graph(
            {"app.services.service": ["app.internal.legacy"]},
            locations={("app.services.service", "app.internal.legacy"): loc},
        )

        contract_res = contract.evaluate(graph)
        assert contract_res.passed is False
        assert len(contract_res.findings) == 1
        finding = contract_res.findings[0]

        # 2. Custom Remediation Rule
        class RedirectLegacyHelperRule(CustomRemediationRule):
            rule_id = "redirect_legacy_helper"
            name = "Redirect Legacy Helper to Modern Facade"
            supported_contract_types = ("custom", "declarative")
            supported_capabilities = ("restricted_imports",)

            def can_remediate(self, finding: Finding, context=None) -> bool:
                return (
                    finding.contract_type in self.supported_contract_types
                    and "app.internal.legacy" in (finding.target_module or "")
                )

            def evaluate(self, finding: Finding, context=None) -> RemediationProposal:
                full_path, source = self._get_file_and_source(finding, context)
                if not source:
                    return RemediationProposal(
                        proposal_id=f"prop_{finding.id}",
                        finding_id=finding.id,
                        rule_id=self.rule_id,
                        rule_name=self.name,
                        fixability=FixabilityStatus.BLOCKED,
                        explanation="Source file not readable",
                    )
                mod_source = source.replace(
                    "from app.internal.legacy import LegacyHelper",
                    "from app.modern.facade import LegacyHelper",
                )
                return self.build_proposal(
                    finding=finding,
                    original_source=source,
                    modified_source=mod_source,
                    file_path=full_path or Path("service.py"),
                    explanation="Redirect legacy import to modern facade",
                )

        rule = RedirectLegacyHelperRule()
        registry = RemediationRuleRegistry()
        registry.register(rule)

        service = RemediationService(registry=registry, project_root=root)
        project = DummyProject(root, graph, list(contract_res.findings))

        # 3. Create plan and verify diff
        plan = service.create_plan(contract_res.findings, project)
        assert len(plan.proposals) == 1
        prop = plan.proposals[0]
        assert prop.fixability == FixabilityStatus.AUTOMATIC
        assert prop.rule_id == "redirect_legacy_helper"
        assert prop.diff is not None
        assert "-from app.internal.legacy import LegacyHelper" in prop.diff.unified_diff
        assert "+from app.modern.facade import LegacyHelper" in prop.diff.unified_diff

        # 4. Apply plan atomically
        tx_record, verification = service.apply_plan(plan, project)
        assert tx_record.applied_proposals[0]["rule_id"] == "redirect_legacy_helper"

        # Check modified file
        updated_code = src_file.read_text(encoding="utf-8")
        assert "from app.modern.facade import LegacyHelper" in updated_code
        assert "from app.internal.legacy" not in updated_code

        # 5. Rollback
        rollback_record, rollback_ver = service.rollback(tx_record.tx_id, project)
        assert rollback_record.rolled_back is True

        # Check restored file
        restored_code = src_file.read_text(encoding="utf-8")
        assert "from app.internal.legacy import LegacyHelper" in restored_code


def test_unsupported_findings_get_manual_classification():
    """Verify that findings without an applicable auto-remediation rule

    receive MANUAL classification with actionable guidance instead of fake fixes.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)
        registry = RemediationRuleRegistry()  # Empty custom registry
        service = RemediationService(registry=registry, project_root=root)

        finding = Finding(
            id="f_custom_naming",
            rule_name="NamingStandard",
            contract_type="custom",
            severity=Severity.ERROR,
            message="Module 'core.utils' does not have required prefix 'svc_'.",
            import_chain=("core.utils",),
            guidance="Rename 'core.utils' to 'core.svc_utils'.",
        )

        project = DummyProject(root, DependencyGraph(nodes={"core.utils"}), [finding])
        prop = service.evaluate_finding(finding, project)

        assert prop.fixability == FixabilityStatus.MANUAL
        assert prop.rule_id == "manual_architectural_redesign"
        assert "requires manual restructuring" in prop.explanation


def test_plugin_security_path_traversal_rejection():
    """Verify that PluginLoader rejects attempts to load plugin files outside project root."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir) / "project"
        root.mkdir()
        outside_file = Path(tmp_dir) / "outside_plugin.py"
        outside_file.write_text("class Malicious:\n    pass\n", encoding="utf-8")

        loader = PluginLoader(project_root=root, registry=ContractRegistry())

        # Attempt to load file outside project root
        with pytest.raises(SecurityTraversalError) as exc_info:
            loader.load_file(outside_file)

        assert "resolves outside project root" in str(exc_info.value)


def test_stale_file_modification_detection_aborts_transaction():
    """Verify that modifying a target file between proposal generation and application

    triggers StaleFileError and prevents silent file corruption.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)
        src = root / "app.py"
        orig_code = "import bad_module\n"
        src.write_text(orig_code, encoding="utf-8")

        tx_mgr = TransactionManager(project_root=root)
        hash_before = tx_mgr.compute_file_hash(orig_code)

        diff_res = DiffGenerator.compute_diff(
            file_path="app.py",
            original_content=orig_code,
            modified_content="import good_module\n",
        )
        prop = RemediationProposal(
            proposal_id="p1",
            finding_id="f1",
            rule_id="test_rule",
            rule_name="Test Rule",
            fixability=FixabilityStatus.AUTOMATIC,
            file_path="app.py",
            explanation="Replace bad module with good module",
            source_hash_before=hash_before,
            edits=(
                FileEdit(
                    file_path=Path("app.py"),
                    start_line=1,
                    start_col=0,
                    end_line=1,
                    end_col=18,
                    replacement="import good_module\n",
                    original_text=orig_code,
                ),
            ),
            diff=diff_res,
        )
        plan = RemediationPlan(
            plan_id="plan_stale",
            created_at=100.0,
            scope=RemediationScope.PROJECT,
            proposals=(prop,),
        )

        # Concurrently modify file on disk before apply
        src.write_text("import bad_module\n# Concurrent external edit\n", encoding="utf-8")

        # Attempt to apply plan
        with pytest.raises(StaleFileError) as exc_info:
            tx_mgr.apply_plan(plan)

        assert "app.py" in str(exc_info.value)
        # Verify file content was not overwritten
        assert "Concurrent external edit" in src.read_text(encoding="utf-8")


def test_failing_custom_remediation_rule_handled_gracefully():
    """Verify that an unexpected exception in a custom remediation rule

    is captured as BLOCKED rather than crashing the evaluation process.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)

        class ExplodingRule(CustomRemediationRule):
            rule_id = "exploding_rule"
            name = "Exploding Rule"
            supported_contract_types = ("custom",)

            def can_remediate(self, finding: Finding, context=None) -> bool:
                return True

            def evaluate(self, finding: Finding, context=None) -> RemediationProposal:
                raise RuntimeError("Simulated crash in custom rule analysis")

        reg = RemediationRuleRegistry()
        reg.register(ExplodingRule())
        service = RemediationService(registry=reg, project_root=root)

        finding = Finding(
            id="f1",
            rule_name="CustomContract",
            contract_type="custom",
            severity=Severity.ERROR,
            message="Violation",
            import_chain=("a", "b"),
        )
        project = DummyProject(root, DependencyGraph(nodes={"a", "b"}), [finding])

        prop = service.evaluate_finding(finding, project)
        assert prop.fixability == FixabilityStatus.BLOCKED
        assert "Simulated crash in custom rule analysis" in (prop.blocked_reason or "")


def test_plugin_with_syntax_error_fails_cleanly():
    """Verify that a plugin source file with syntax errors raises PluginLoadError."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)
        plugin_file = root / "broken_plugin.py"
        plugin_file.write_text("def broken_syntax(:\n    pass\n", encoding="utf-8")

        loader = PluginLoader(project_root=root, registry=ContractRegistry())
        with pytest.raises(PluginLoadError) as exc_info:
            loader.load_file(plugin_file)

        assert "Error executing plugin file" in str(exc_info.value)


def test_conflicting_proposals_are_marked_blocked_in_plan():
    """Verify that multiple proposals with overlapping line edits in the same file

    are flagged as conflicts and marked BLOCKED to protect code integrity.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)

        # Propose two conflicting edits targeting lines 1-5 of service.py
        prop1 = RemediationProposal(
            proposal_id="prop_conflict_1",
            finding_id="f1",
            rule_id="rule_a",
            rule_name="Rule A",
            fixability=FixabilityStatus.AUTOMATIC,
            file_path="service.py",
            explanation="Edit lines 1 to 5",
            edits=(
                FileEdit(
                    file_path=Path("service.py"),
                    start_line=1,
                    start_col=0,
                    end_line=5,
                    end_col=10,
                    replacement="# Transform A",
                ),
            ),
        )
        prop2 = RemediationProposal(
            proposal_id="prop_conflict_2",
            finding_id="f2",
            rule_id="rule_b",
            rule_name="Rule B",
            fixability=FixabilityStatus.AUTOMATIC,
            file_path="service.py",
            explanation="Edit lines 3 to 7",
            edits=(
                FileEdit(
                    file_path=Path("service.py"),
                    start_line=3,
                    start_col=0,
                    end_line=7,
                    end_col=10,
                    replacement="# Transform B",
                ),
            ),
        )

        class MockConflictService(RemediationService):
            def evaluate_finding(self, finding: Finding, project=None):
                return prop1 if finding.id == "f1" else prop2

        svc = MockConflictService(project_root=root)
        f1 = Finding(id="f1", rule_name="R1", contract_type="custom", severity=Severity.ERROR, message="m1", import_chain=("a",))
        f2 = Finding(id="f2", rule_name="R2", contract_type="custom", severity=Severity.ERROR, message="m2", import_chain=("b",))
        proj = DummyProject(root, DependencyGraph(nodes={"a", "b"}), [f1, f2])

        plan = svc.create_plan([f1, f2], proj)
        assert len(plan.conflicts) > 0
        assert "Conflict in 'service.py'" in plan.conflicts[0]

        # Both conflicting proposals must be blocked
        assert all(p.fixability == FixabilityStatus.BLOCKED for p in plan.proposals)
        assert all("Conflicting edits" in (p.blocked_reason or "") for p in plan.proposals)

