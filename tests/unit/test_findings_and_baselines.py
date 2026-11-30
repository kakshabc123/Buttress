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

