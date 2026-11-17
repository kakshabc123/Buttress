"""Unit tests for ForbiddenContract as_packages semantics and custom plugin registration."""

from __future__ import annotations

from pathlib import Path
import pytest

from buttress.contracts.base import BaseContract
from buttress.contracts.forbidden import ForbiddenContract
from buttress.contracts.registry import ContractRegistry
from buttress.domain.contract import ContractResult
from buttress.domain.graph import DependencyGraph
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import SourceLocation


def _make_stmt(src: str, tgt: str) -> ImportStatement:
    return ImportStatement(
        source_module=src,
        target_module=tgt,
        location=SourceLocation(Path(f"{src.replace('.', '/')}.py"), 1, 0),
        kind=ImportKind.DIRECT,
    )


class TestForbiddenAsPackages:
    """Validate Import Linter parity for as_packages behavior in ForbiddenContract."""

    def test_as_packages_false_does_not_forbid_submodules(self) -> None:
        # app.billing.invoices imports app.auth.tokens
        # Contract targets app.billing -> app.auth, with as_packages=False
        stmts = [_make_stmt("app.billing.invoices", "app.auth.tokens")]
        graph = DependencyGraph.from_import_statements(
            stmts,
            extra_nodes={"app.billing", "app.auth"},
        )

        contract = ForbiddenContract(
            "no_billing_auth",
            source_modules=["app.billing"],
            forbidden_modules=["app.auth"],
            as_packages=False,
        )
        res = contract.evaluate(graph)
        # Because as_packages=False, exact match only: app.billing != app.billing.invoices
        assert res.passed
        assert len(res.findings) == 0

    def test_as_packages_true_forbids_submodules(self) -> None:
        # app.billing.invoices imports app.auth.tokens
        # Contract targets app.billing -> app.auth, with as_packages=True
        stmts = [_make_stmt("app.billing.invoices", "app.auth.tokens")]
        graph = DependencyGraph.from_import_statements(
            stmts,
            extra_nodes={"app.billing", "app.auth"},
        )

        contract = ForbiddenContract(
            "no_billing_auth",
            source_modules=["app.billing"],
            forbidden_modules=["app.auth"],
            as_packages=True,
        )
        res = contract.evaluate(graph)
        assert not res.passed
        assert len(res.findings) == 1
        assert "Forbidden import" in res.findings[0].message
        assert res.findings[0].import_chain == ("app.billing.invoices", "app.auth.tokens")

    def test_as_packages_via_registry(self) -> None:
        registry = ContractRegistry()
        contract = registry.create_contract({
            "name": "registry_forbidden",
            "type": "forbidden",
            "source_modules": ["app.billing"],
            "forbidden_modules": ["app.auth"],
            "as_packages": True,
        })
        assert isinstance(contract, ForbiddenContract)
        assert contract.as_packages is True


class DummyPluginContract(BaseContract):
    """Custom third-party contract plugin for testing registry extension."""

    def __init__(self, name: str, **kwargs) -> None:
        super().__init__(name, contract_type="dummy_plugin")

    def evaluate(self, graph: DependencyGraph, context=None) -> ContractResult:
        return ContractResult(
            contract_name=self.name,
            contract_type=self.contract_type,
            passed=True,
            findings=(),
            execution_time_seconds=0.001,
        )


class TestPluginRegistration:
    """Validate dynamic contract registration and entry point discovery."""

    def test_manual_plugin_registration(self) -> None:
        registry = ContractRegistry()
        registry.register("dummy_plugin", DummyPluginContract)

        cls = registry.get_contract_class("dummy_plugin")
        assert cls is DummyPluginContract

        contract = registry.create_contract({
            "name": "my_dummy_rule",
            "type": "dummy_plugin",
        })
        assert isinstance(contract, DummyPluginContract)
        res = contract.evaluate(DependencyGraph())
        assert res.passed
