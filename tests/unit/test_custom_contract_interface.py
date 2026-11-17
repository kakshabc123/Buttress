"""Tests for Milestone M2: Custom Contract Interface and Public Abstractions."""

import pytest
from buttress.contracts.base import ContractBase, BaseContract
from buttress.domain.finding import Severity
from buttress.domain.graph import DependencyGraph
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import SourceLocation


class SampleCustomContract(ContractBase):
    contract_type = "sample_custom"
    description = "A sample contract testing the public interface."
    required_fields = ("forbidden_suffix",)
    optional_fields = ("allow_test_modules",)

    def __init__(self, name: str, *, forbidden_suffix: str = "", allow_test_modules: bool = False, **kwargs):
        super().__init__(name, **kwargs)
        self.forbidden_suffix = forbidden_suffix
        self.allow_test_modules = allow_test_modules

    def evaluate(self, graph: DependencyGraph, context=None):
        findings = []
        for src in graph.nodes:
            for target in graph.direct_dependencies(src):
                if target.endswith(self.forbidden_suffix):
                    edge = graph.get_edge(src, target)
                    loc = edge.sites[0].location if edge and edge.sites else SourceLocation(file_path="src/app.py", line=42, column=5)
                    f = self.create_finding(
                        message=f"Module '{src}' must not import '{target}' with forbidden suffix '{self.forbidden_suffix}'",
                        source_module=src,
                        target_module=target,
                        location=loc,
                        guidance="Rename the module or remove the dependency.",
                    )
                    findings.append(f)
        return self.create_result(passed=len(findings) == 0, findings=findings)


def test_contract_base_inheritance_and_properties():
    c = SampleCustomContract(
        name="NoInternalSuffix",
        forbidden_suffix="_internal",
        severity=Severity.ERROR,
        guidance="Do not use internal modules",
    )
    assert isinstance(c, BaseContract)
    assert isinstance(c, ContractBase)
    assert c.name == "NoInternalSuffix"
    assert c.contract_type == "sample_custom"
    assert c.severity == Severity.ERROR
    assert c.forbidden_suffix == "_internal"
    assert c.required_fields == ("forbidden_suffix",)


def test_contract_base_evaluate_and_create_finding():
    stmt1 = ImportStatement(
        source_module="app.services",
        target_module="app.repo_internal",
        kind=ImportKind.DIRECT,
        location=SourceLocation(file_path="src/app.py", line=42, column=5),
    )
    stmt2 = ImportStatement(
        source_module="app.services",
        target_module="app.utils",
        kind=ImportKind.DIRECT,
        location=SourceLocation(file_path="src/app.py", line=43, column=5),
    )
    g = DependencyGraph.from_import_statements([stmt1, stmt2])

    c = SampleCustomContract(
        name="NoInternalSuffix",
        forbidden_suffix="_internal",
    )
    res = c.evaluate(g)

    assert not res.passed
    assert len(res.findings) == 1
    finding = res.findings[0]
    assert finding.rule_name == "NoInternalSuffix"
    assert finding.contract_type == "sample_custom"
    assert finding.import_chain == ("app.services", "app.repo_internal")
    assert finding.location.line == 42
    assert finding.fingerprint is not None
    assert finding.id.startswith("sample_custom_")


def test_contract_base_passed_case():
    stmt = ImportStatement(
        source_module="app.services",
        target_module="app.utils",
        kind=ImportKind.DIRECT,
        location=SourceLocation(file_path="src/app.py", line=43, column=5),
    )
    g = DependencyGraph.from_import_statements([stmt])

    c = SampleCustomContract(
        name="NoInternalSuffix",
        forbidden_suffix="_internal",
    )
    res = c.evaluate(g)

    assert res.passed
    assert len(res.findings) == 0
