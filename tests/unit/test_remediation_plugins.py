"""Unit tests for custom plugin contract and remediation rule extensions."""

from pathlib import Path

import pytest

from buttress.domain.finding import Finding, Severity
from buttress.plugins.loader import PluginLoader
from buttress.remediation.models import FixabilityStatus
from buttress.remediation.rules.registry import RemediationRuleRegistry


@pytest.fixture
def plugin_source_file(tmp_path: Path):
    plugin_file = tmp_path / "custom_naming_plugin.py"
    code = '''
from buttress.contracts.base import BaseContract
from buttress.domain.contract import ContractResult
from buttress.domain.finding import Finding, Severity
from buttress.remediation.rules.base import BaseRemediationRule
from buttress.remediation.models import RemediationProposal, FixabilityStatus, SafetyClassification

class CustomNamingContract(BaseContract):
    contract_type = "custom_naming"

    def evaluate(self, graph, context=None):
        return ContractResult(
            contract_name=self.name,
            contract_type=self.contract_type,
            passed=True,
            findings=[],
        )

class CustomNamingRemediationRule(BaseRemediationRule):
    rule_id = "custom_naming_repair"
    name = "Custom Naming Rule Repair"
    description = "Repairs naming violations"
    supported_contract_types = ("custom_naming",)
    safety = SafetyClassification.SAFE

    def can_remediate(self, finding, context=None):
        return finding.contract_type == "custom_naming"

    def evaluate(self, finding, context=None):
        return RemediationProposal(
            proposal_id=f"prop_{finding.id}",
            finding_id=finding.id,
            rule_id=self.rule_id,
            rule_name=self.name,
            fixability=FixabilityStatus.AUTOMATIC,
            explanation="Custom naming fix applied",
            safety=self.safety,
        )
'''
    plugin_file.write_text(code, encoding="utf-8")
    return plugin_file


def test_plugin_loads_custom_remediation_rule(plugin_source_file: Path, tmp_path: Path):
    rem_reg = RemediationRuleRegistry()
    loader = PluginLoader(project_root=tmp_path, remediation_registry=rem_reg)

    loaded = loader.load_file(plugin_source_file)
    assert len(loaded) == 1
    assert loaded[0].__name__ == "CustomNamingContract"

    # Verify custom remediation rule was registered automatically
    rule = rem_reg.get_rule("custom_naming_repair")
    assert rule is not None
    assert rule.name == "Custom Naming Rule Repair"
    assert "custom_naming" in rule.supported_contract_types

    # Test rule capability on custom finding
    finding = Finding(
        id="f_custom",
        rule_name="naming_rule",
        contract_type="custom_naming",
        severity=Severity.ERROR,
        message="Invalid name",
    )
    assert rule.can_remediate(finding)
    prop = rule.evaluate(finding)
    assert prop.fixability == FixabilityStatus.AUTOMATIC
    assert prop.rule_id == "custom_naming_repair"


def test_mixed_plugin_with_broken_remediation_rule_raises_plugin_load_error(tmp_path: Path) -> None:
    """Issue #25: broken discovered BaseRemediationRule in mixed plugin must raise PluginLoadError, not be swallowed."""
    from buttress.contracts.registry import ContractRegistry
    from buttress.domain.exceptions import PluginLoadError

    mixed_file = tmp_path / "mixed_plugin.py"
    mixed_file.write_text(
        '''
from buttress.contracts.base import ContractBase
from buttress.remediation.rules.base import BaseRemediationRule

class GoodContract(ContractBase):
    contract_type = "good_contract"
    def evaluate(self, graph, context=None):
        return self.create_result(passed=True)

class BrokenRule(BaseRemediationRule):
    rule_id = "broken_rule"
    name = "Broken Rule"
    def __init__(self, required_arg):
        self.required_arg = required_arg
    def can_remediate(self, finding, context=None):
        return False
    def evaluate(self, finding, context=None):
        raise NotImplementedError
''',
        encoding="utf-8",
    )

    loader = PluginLoader(
        registry=ContractRegistry(discover_entrypoints=False),
        remediation_registry=RemediationRuleRegistry(),
        project_root=tmp_path,
    )
    with pytest.raises(PluginLoadError, match="BrokenRule"):
        loader.load_file(mixed_file)


def test_solo_broken_remediation_rule_surfaces_root_cause_error(tmp_path: Path) -> None:
    """Issue #25: solo broken BaseRemediationRule must surface its init error instead of 'No valid concrete ... found'."""
    from buttress.contracts.registry import ContractRegistry
    from buttress.domain.exceptions import PluginLoadError

    solo_file = tmp_path / "solo_broken_rule.py"
    solo_file.write_text(
        '''
from buttress.remediation.rules.base import BaseRemediationRule

class BrokenSoloRule(BaseRemediationRule):
    rule_id = "broken_solo"
    name = "Broken Solo"
    def __init__(self):
        raise RuntimeError("boom in rule __init__")
    def can_remediate(self, finding, context=None):
        return False
    def evaluate(self, finding, context=None):
        raise NotImplementedError
''',
        encoding="utf-8",
    )

    loader = PluginLoader(
        registry=ContractRegistry(discover_entrypoints=False),
        remediation_registry=RemediationRuleRegistry(),
        project_root=tmp_path,
    )
    with pytest.raises(PluginLoadError, match="BrokenSoloRule.*boom in rule __init__"):
        loader.load_file(solo_file)


def test_remediation_registration_failure_and_explicit_target_surface_plugin_load_error(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Issue #25: registration failure, abstract target_class, and failing hooks must raise PluginLoadError."""
    from buttress.contracts.registry import ContractRegistry
    from buttress.domain.exceptions import PluginLoadError

    plugin_file = tmp_path / "failing_reg_rule.py"
    plugin_file.write_text(
        '''
from buttress.remediation.rules.base import BaseRemediationRule

class ValidInitBadRegisterRule(BaseRemediationRule):
    rule_id = "bad_reg_rule"
    name = "Bad Register Rule"
    def can_remediate(self, finding, context=None):
        return False
    def evaluate(self, finding, context=None):
        raise NotImplementedError
''',
        encoding="utf-8",
    )

    rem_reg = RemediationRuleRegistry()

    def _boom_register(*_args: object, **_kwargs: object) -> None:
        raise ValueError("duplicate conflict")

    monkeypatch.setattr(rem_reg, "register", _boom_register)

    loader = PluginLoader(
        registry=ContractRegistry(discover_entrypoints=False),
        remediation_registry=rem_reg,
        project_root=tmp_path,
    )
    with pytest.raises(PluginLoadError, match="ValidInitBadRegisterRule.*duplicate conflict"):
        loader.load_file(plugin_file)
    with pytest.raises(PluginLoadError, match="ValidInitBadRegisterRule.*duplicate conflict"):
        loader.load_file(plugin_file, target_class="ValidInitBadRegisterRule")


def test_remediation_hook_handles_parameterized_rule_and_wraps_hook_failure(tmp_path: Path) -> None:
    """Explicit register_remediation_rules hook bypasses zero-arg auto-instantiation and wraps hook errors."""
    from buttress.contracts.registry import ContractRegistry
    from buttress.domain.exceptions import PluginLoadError

    hook_ok = tmp_path / "hook_ok_plugin.py"
    hook_ok.write_text(
        '''
from buttress.remediation.rules.base import BaseRemediationRule

class ParameterizedRule(BaseRemediationRule):
    rule_id = "param_rule"
    name = "Parameterized Rule"
    def __init__(self, suffix):
        self.suffix = suffix
    def can_remediate(self, finding, context=None):
        return False
    def evaluate(self, finding, context=None):
        raise NotImplementedError

def register_remediation_rules(registry):
    registry.register(ParameterizedRule(suffix="configured"), allow_override=True)
''',
        encoding="utf-8",
    )

    rem_reg = RemediationRuleRegistry()
    loader = PluginLoader(
        registry=ContractRegistry(discover_entrypoints=False),
        remediation_registry=rem_reg,
        project_root=tmp_path,
    )
    loader.load_file(hook_ok)
    registered = rem_reg.get_rule("param_rule")
    assert registered is not None
    assert registered.suffix == "configured"  # type: ignore[attr-defined]

    hook_bad = tmp_path / "hook_bad_plugin.py"
    hook_bad.write_text(
        '''
def register_remediation_rules(registry):
    raise RuntimeError("hook setup failed")
''',
        encoding="utf-8",
    )
    with pytest.raises(PluginLoadError, match="hook setup failed"):
        loader.load_file(hook_bad)
