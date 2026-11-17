"""Unit tests for custom plugin contract and remediation rule extensions."""

from pathlib import Path
import pytest

from buttress.contracts.base import BaseContract
from buttress.domain.contract import ContractResult
from buttress.domain.finding import Finding, Severity
from buttress.domain.graph import DependencyGraph
from buttress.plugins.loader import PluginLoader
from buttress.remediation.models import FixabilityStatus, RemediationProposal, SafetyClassification
from buttress.remediation.rules.base import BaseRemediationRule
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
