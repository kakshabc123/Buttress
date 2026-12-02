"""Unit tests for Findings, Fingerprints, and Baselines."""

from pathlib import Path

import pytest

from buttress.domain.baseline import Baseline
from buttress.domain.finding import (
    Finding,
    Severity,
    compute_finding_fingerprint,
)
from buttress.domain.module import SourceLocation


class TestFindingsAndFingerprints:
    def test_fingerprint_deterministic_and_line_independent(self) -> None:
        fp1 = compute_finding_fingerprint(
            rule_name="LayerEnforcement",
            contract_type="layers",
            source_module="myapp.domain",
            target_module="myapp.infrastructure",
            relative_file_path="src/myapp/domain/model.py",
        )
        fp2 = compute_finding_fingerprint(
            rule_name="LayerEnforcement",
            contract_type="layers",
            source_module="myapp.domain",
            target_module="myapp.infrastructure",
            relative_file_path="src/myapp/domain/model.py",
        )
        assert fp1 == fp2
        assert len(fp1) == 64  # SHA-256 hex string

    def test_finding_auto_fingerprint(self) -> None:
        loc = SourceLocation(Path("src/app.py"), 10, 5)
        finding = Finding(
            id="viol_1",
            rule_name="ForbiddenRule",
            contract_type="forbidden",
            severity=Severity.ERROR,
            message="Forbidden import",
            location=loc,
            import_chain=("pkg.a", "pkg.b"),
        )
        assert finding.fingerprint != ""
        assert len(finding.fingerprint) == 64
        assert finding.formatted_location == "src/app.py:10:5"

    def test_baseline_creation_and_comparison(self) -> None:
        f1 = Finding(
            id="f1",
            rule_name="rule1",
            contract_type="forbidden",
            severity=Severity.ERROR,
            message="msg1",
            import_chain=("a", "b"),
        )
        f2 = Finding(
            id="f2",
            rule_name="rule2",
            contract_type="layers",
            severity=Severity.ERROR,
            message="msg2",
            import_chain=("c", "d"),
        )

        baseline = Baseline.from_findings([f1, f2])
        assert baseline.contains(f1.fingerprint)
        assert baseline.contains(f2.fingerprint)

        # Introduce a new finding f3, keep f1, resolve f2 (omit f2)
        f3 = Finding(
            id="f3",
            rule_name="rule3",
            contract_type="forbidden",
            severity=Severity.ERROR,
            message="msg3",
            import_chain=("e", "f"),
        )

        comparison = baseline.compare_with_findings([f1, f3])
        assert comparison.has_new_violations
        assert comparison.has_drift
        assert len(comparison.new_findings) == 1
        assert comparison.new_findings[0].id == "f3"
        assert len(comparison.retained_findings) == 1
        assert comparison.retained_findings[0].id == "f1"
        assert len(comparison.resolved_entries) == 1
        assert comparison.resolved_entries[0].fingerprint == f2.fingerprint

    def test_baseline_serialization(self) -> None:
        f = Finding(
            id="f1",
            rule_name="rule1",
            contract_type="forbidden",
            severity=Severity.ERROR,
            message="msg1",
            import_chain=("a", "b"),
        )
        baseline = Baseline.from_findings([f])
        data = baseline.to_dict()

        restored = Baseline.from_dict(data)
        assert restored.version == baseline.version
        assert restored.contains(f.fingerprint)

    def test_custom_baseline_path_resolution(self, tmp_path: Path) -> None:
        from buttress.api.project import Project
        from buttress.configuration.models import ButtressConfig

        # Default path
        cfg_default = ButtressConfig()
        assert cfg_default.get_baseline_path(tmp_path) == tmp_path / "buttress.baseline.json"

        # Explicit baseline_file
        cfg_custom = ButtressConfig(baseline_file=".custom/my_baseline.json")
        assert cfg_custom.get_baseline_path(tmp_path) == (tmp_path / ".custom/my_baseline.json").resolve()

        # Configured [baseline] table
        cfg_table = ButtressConfig(baseline={"path": "custom_dir/baseline.json"})
        assert cfg_table.get_baseline_path(tmp_path) == (tmp_path / "custom_dir/baseline.json").resolve()

        # Project property integration
        proj = Project(root=tmp_path, config=cfg_custom)
        assert proj.baseline_path == (tmp_path / ".custom/my_baseline.json").resolve()

    def test_baseline_service_rejects_non_object_json_with_configuration_error(self, tmp_path: Path) -> None:
        from buttress.application.baseline_service import BaselineService
        from buttress.domain.exceptions import ConfigurationError

        service = BaselineService()
        for payload in ("[]", '"not-an-object"', '{"entries": "bad"}', '{"entries": [123]}'):
            b_file = tmp_path / "buttress.baseline.json"
            b_file.write_text(payload, encoding="utf-8")
            with pytest.raises(ConfigurationError):
                service.load_baseline(b_file)

    def test_fingerprint_violation_kind_discriminator_and_backward_compat(self) -> None:
        import hashlib

        base_kwargs = {
            "rule_name": "TachModulePolicies",
            "contract_type": "module_policy",
            "source_module": "a",
            "target_module": "b",
            "imported_symbol": None,
            "relative_file_path": "a.py",
        }
        fp_default = compute_finding_fingerprint(**base_kwargs)
        fp_none = compute_finding_fingerprint(**base_kwargs, violation_kind=None)
        expected_legacy = hashlib.sha256(b"TachModulePolicies|module_policy|a|b||a.py").hexdigest()
        assert fp_default == fp_none == expected_legacy

        fp_dep = compute_finding_fingerprint(**base_kwargs, violation_kind="deprecated_dep")
        fp_und = compute_finding_fingerprint(**base_kwargs, violation_kind="undeclared_dep")
        assert fp_dep == compute_finding_fingerprint(**base_kwargs, violation_kind="deprecated_dep")
        assert fp_dep != fp_und
        assert fp_dep != fp_default
        assert fp_und != fp_default

    def test_baseline_retains_distinct_module_policy_violations_on_same_edge(self) -> None:
        from buttress.contracts.module_policy import ModulePolicyContract
        from buttress.domain.graph import DependencyGraph
        from buttress.domain.import_statement import ImportKind, ImportStatement
        from buttress.domain.policy import DeprecatedDependency, ModulePolicy

        stmt = ImportStatement(
            source_module="a",
            target_module="b",
            kind=ImportKind.DIRECT,
            location=SourceLocation(Path("a.py"), 1, 0),
        )
        graph = DependencyGraph.from_import_statements([stmt])
        policy = ModulePolicy(
            path="a",
            depends_on=(),
            deprecated_dependencies=(DeprecatedDependency(source="a", target="b", reason="old"),),
        )
        res = ModulePolicyContract(policies=[policy]).evaluate(graph)
        assert {f.id for f in res.findings} == {"deprecated_dep_a_b", "undeclared_dep_a_b"}

        baseline = Baseline.from_findings(res.findings)
        assert len(baseline.entries) == 2

        deprecated_only = [f for f in res.findings if f.id == "deprecated_dep_a_b"]
        partial_baseline = Baseline.from_findings(deprecated_only)
        comparison = partial_baseline.compare_with_findings(res.findings)
        assert [f.id for f in comparison.retained_findings] == ["deprecated_dep_a_b"]
        assert [f.id for f in comparison.new_findings] == ["undeclared_dep_a_b"]

