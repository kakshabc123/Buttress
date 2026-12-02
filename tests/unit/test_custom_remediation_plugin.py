"""Unit and integration tests for Custom Remediation Plugins."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from buttress.domain.finding import Finding, Severity, SourceLocation
from buttress.plugins.loader import PluginLoader
from buttress.remediation.models import FixabilityStatus, SafetyClassification
from buttress.remediation.rules.custom import CustomRemediationRule
from buttress.remediation.rules.registry import RemediationRuleRegistry
from buttress.remediation.service import RemediationService
from buttress.remediation.transformer import SourceCodeTransformer


class MockCustomRule(CustomRemediationRule):
    rule_id = "test_custom_rule"
    name = "Test Custom Rule"
    description = "Test rule for unit testing custom remediation plugin interface."
    supported_contract_types = ("custom", "forbidden")
    supported_capabilities = ("restricted_imports",)
    safety = SafetyClassification.SAFE

    def can_remediate(self, finding: Finding, context=None) -> bool:
        return finding.details.get("capability") == "restricted_imports"

    def evaluate(self, finding: Finding, context=None):
        full_path, source = self._get_file_and_source(finding, context)
        mod_source = (source or "") + "\n# Fixed by MockCustomRule\n"
        return self.build_proposal(
            finding=finding,
            original_source=source or "",
            modified_source=mod_source,
            file_path=full_path or "test.py",
            explanation="Appended safe remediation comment.",
        )


def test_custom_remediation_rule_interface():
    rule = MockCustomRule()
    assert rule.rule_id == "test_custom_rule"
    assert rule.name == "Test Custom Rule"
    assert rule.validate_configuration() == []

    # Invalid rule configuration check
    class IncompleteRule(CustomRemediationRule):
        def can_remediate(self, finding, context=None):
            return False

        def evaluate(self, finding, context=None):
            return None

    with pytest.raises(ValueError, match="must define 'rule_id'"):
        IncompleteRule()


def test_remediation_rule_registry_duplicate_and_override():
    registry = RemediationRuleRegistry()
    rule1 = MockCustomRule()
    registry.register(rule1)

    assert registry.get_rule("test_custom_rule") is rule1

    # Duplicate registration should raise ValueError by default
    rule2 = MockCustomRule()
    with pytest.raises(ValueError, match="already registered"):
        registry.register(rule2, allow_override=False)

    # With allow_override=True, replacement succeeds
    registry.register(rule2, allow_override=True)
    assert registry.get_rule("test_custom_rule") is rule2

    # Unregister
    assert registry.unregister("test_custom_rule") is True
    assert registry.get_rule("test_custom_rule") is None


def test_remediation_rule_registry_candidate_matching():
    registry = RemediationRuleRegistry()
    rule = MockCustomRule()
    registry.register(rule)

    # Finding with matching contract type and capability
    matching_finding = Finding(
        id="f1",
        rule_name="RestrictedDirectSQL",
        contract_type="custom",
        severity=Severity.ERROR,
        message="Violation",
        import_chain=("app.service", "external.sql"),
        details={"capability": "restricted_imports"},
    )
    candidates = registry.find_candidates(matching_finding)
    assert len(candidates) == 1
    assert candidates[0].rule_id == "test_custom_rule"

    # Finding with non-matching capability
    non_matching_cap = Finding(
        id="f2",
        rule_name="NamingStandard",
        contract_type="custom",
        severity=Severity.ERROR,
        message="Violation",
        import_chain=("app.service",),
        details={"capability": "naming_convention"},
    )
    assert registry.find_candidates(non_matching_cap) == []

    # Finding with non-matching contract type
    non_matching_type = Finding(
        id="f3",
        rule_name="StrictLayers",
        contract_type="layers",
        severity=Severity.ERROR,
        message="Violation",
        import_chain=("app.domain", "app.data"),
        details={"capability": "restricted_imports"},
    )
    assert registry.find_candidates(non_matching_type) == []


def test_plugin_loader_remediation_discovery(tmp_path: Path):
    # Create a plugin file with both a custom remediation rule class and a hook
    plugin_code = '''
from buttress.remediation.rules.custom import CustomRemediationRule
from buttress.remediation.models import FixabilityStatus

class DynamicFileRemediationRule(CustomRemediationRule):
    rule_id = "dynamic_file_rule"
    name = "Dynamic File Remediation Rule"
    supported_contract_types = ("*",)

    def can_remediate(self, finding, context=None):
        return True

    def evaluate(self, finding, context=None):
        return self.build_proposal(
            finding=finding,
            original_source="",
            modified_source="# Fixed\\n",
            file_path="foo.py",
            explanation="Dynamic fix.",
        )
'''
    plugin_file = tmp_path / "my_remediation_plugin.py"
    plugin_file.write_text(plugin_code, encoding="utf-8")

    rem_registry = RemediationRuleRegistry()
    loader = PluginLoader(remediation_registry=rem_registry, project_root=tmp_path)
    # Loading remediation-only plugin file succeeds without raising BaseContract error
    loader.load_file(plugin_file)

    assert rem_registry.get_rule("dynamic_file_rule") is not None
    assert rem_registry.get_rule("dynamic_file_rule").name == "Dynamic File Remediation Rule"


def test_end_to_end_custom_remediation_lifecycle(tmp_path: Path):
    src_file = tmp_path / "app.py"
    src_file.write_text("import raw_database_module\n\ndef run():\n    pass\n", encoding="utf-8")

    finding = Finding(
        id="finding_123",
        rule_name="NoRawDatabase",
        contract_type="custom",
        severity=Severity.ERROR,
        message="Raw database import forbidden",
        location=SourceLocation(file_path=Path("app.py"), line=1, column=1),
        import_chain=("app", "raw_database_module"),
        details={"capability": "restricted_imports"},
    )

    from examples.plugins.custom_import_remediation import RewriteRestrictedImportRule

    rem_registry = RemediationRuleRegistry()
    rule = RewriteRestrictedImportRule()
    rem_registry.register(rule)

    mock_project = MagicMock()
    mock_project.root = tmp_path
    mock_project.project_root = tmp_path

    # Step 1: Check can_remediate
    assert rule.can_remediate(finding, mock_project) is True

    # Step 2: Evaluate and generate diff
    proposal = rule.evaluate(finding, mock_project)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert proposal.diff is not None
    assert "+from app.core.facades import safe_proxy as raw_database_module" in proposal.diff.unified_diff

    # Step 3: Run through RemediationService plan
    service = RemediationService(registry=rem_registry, project_root=tmp_path)
    plan = service.create_plan(findings=[finding], project=mock_project)
    assert len(plan.proposals) == 1
    assert plan.proposals[0].rule_id == "rewrite_restricted_import"

    # Step 4: Apply plan atomically
    mock_project.check.return_value = ([], [], MagicMock(passed=True))
    record, verification = service.apply_plan(plan, mock_project)
    assert src_file.resolve().as_posix() in [Path(f).as_posix() for f in record.modified_files]

    # Confirm source code was updated cleanly
    updated_content = src_file.read_text(encoding="utf-8")
    assert "safe_proxy as raw_database_module" in updated_content
    assert "Redirected restricted import" in updated_content

    # Step 5: Rollback transaction
    service.rollback(record.tx_id, mock_project)
    rolled_back_content = src_file.read_text(encoding="utf-8")
    assert rolled_back_content == "import raw_database_module\n\ndef run():\n    pass\n"


def test_custom_rule_build_proposal_roundtrips_through_apply_edits() -> None:
    """CustomRemediationRule.build_proposal offsets must match apply_edits for insert, replace, delete, and EOF."""

    class DiffRoundtripRule(CustomRemediationRule):
        rule_id = "diff_roundtrip"
        name = "Diff Roundtrip"

        def can_remediate(self, finding: Finding, context=None) -> bool:
            return True

        def evaluate(self, finding: Finding, context=None):
            return None

    rule = DiffRoundtripRule()
    finding = Finding(
        id="f_rt",
        rule_name="custom",
        contract_type="custom",
        severity=Severity.ERROR,
        message="msg",
        location=SourceLocation(file_path=Path("app.py"), line=1, column=0),
        import_chain=("app", "mod"),
    )

    cases = [
        ("a = 1\nb = 2\n", "a = 1\nx = 0\nb = 2\n"),
        ("a = 1\nb = 2\nc = 3\n", "a = 1\nb = 99\nc = 3\n"),
        ("a = 1\nb = 2\nc = 3\n", "a = 1\nc = 3\n"),
        ("a = 1\nb = 2", "a = 1"),
        ("a = 1", "a = 1\nb = 2"),
        ("a = 1\r\nb = 2\r\n", "a = 1\r\nx = 0\r\nb = 99\r\n"),
    ]
    for orig, mod in cases:
        proposal = rule.build_proposal(finding, orig, mod, "app.py", "apply test")
        applied = SourceCodeTransformer.apply_edits(orig, proposal.edits)
        assert applied == mod


def _make_containment_finding(file_path: Path) -> Finding:
    return Finding(
        id="f_containment",
        rule_name="custom",
        contract_type="custom",
        severity=Severity.ERROR,
        message="msg",
        location=SourceLocation(file_path=file_path, line=1, column=0),
        import_chain=("app", "mod"),
    )


def test_custom_rule_get_file_and_source_allows_in_root_paths(tmp_path: Path) -> None:
    proj = tmp_path / "proj"
    (proj / "app").mkdir(parents=True)
    in_file = proj / "app" / "mod.py"
    in_file.write_text("VALUE = 42\n", encoding="utf-8")

    rule = MockCustomRule()
    ctx = MagicMock(root=proj, project_root=proj)

    rel_path, rel_src = rule._get_file_and_source(_make_containment_finding(Path("app/mod.py")), ctx)
    assert rel_path is not None and rel_path.resolve() == in_file.resolve()
    assert rel_src == "VALUE = 42\n"

    abs_path, abs_src = rule._get_file_and_source(_make_containment_finding(in_file.resolve()), ctx)
    assert abs_path is not None and abs_path.resolve() == in_file.resolve()
    assert abs_src == "VALUE = 42\n"


def test_custom_rule_get_file_and_source_rejects_outside_paths(tmp_path: Path) -> None:
    proj = tmp_path / "proj"
    proj.mkdir()
    secret = tmp_path / "secret.txt"
    secret.write_text("TOP_SECRET_SENTINEL\n", encoding="utf-8")

    rule = MockCustomRule()
    ctx = MagicMock(root=proj, project_root=proj)

    rel_result = rule._get_file_and_source(_make_containment_finding(Path("../secret.txt")), ctx)
    assert rel_result == (None, None)

    abs_result = rule._get_file_and_source(_make_containment_finding(secret.resolve()), ctx)
    assert abs_result == (None, None)


def test_custom_rule_get_file_and_source_rejects_escaping_symlink(tmp_path: Path) -> None:
    proj = tmp_path / "proj"
    proj.mkdir()
    secret = tmp_path / "secret.txt"
    secret.write_text("TOP_SECRET_SENTINEL\n", encoding="utf-8")
    link = proj / "escape.py"

    try:
        link.symlink_to(secret)
    except (OSError, NotImplementedError) as exc:
        pytest.skip(f"Symlink creation unavailable on this platform/environment: {exc}")

    rule = MockCustomRule()
    ctx = MagicMock(root=proj, project_root=proj)

    assert rule._get_file_and_source(_make_containment_finding(Path("escape.py")), ctx) == (None, None)
    assert rule._get_file_and_source(_make_containment_finding(link), ctx) == (None, None)

