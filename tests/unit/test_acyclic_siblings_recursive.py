"""Test suite for recursive generational sibling cycle detection in AcyclicSiblingsContract."""

from __future__ import annotations

from pathlib import Path
import pytest

from buttress.contracts.acyclic_siblings import AcyclicSiblingsContract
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


class TestAcyclicSiblingsRecursive:
    """Validate immediate, two-level, three-level nested, and depth-limited sibling cycle detection."""

    def test_immediate_sibling_cycle(self) -> None:
        stmts = [
            _make_stmt("app.billing", "app.shipping"),
            _make_stmt("app.shipping", "app.billing"),
        ]
        graph = DependencyGraph.from_import_statements(stmts)
        contract = AcyclicSiblingsContract("test_imm", parent_package="app")
        result = contract.evaluate(graph)

        assert not result.passed
        assert len(result.findings) == 1
        assert "Circular dependency between sibling packages in 'app'" in result.findings[0].message
        assert "app.billing" in result.findings[0].import_chain
        assert "app.shipping" in result.findings[0].import_chain

    def test_two_level_nested_sibling_cycle(self) -> None:
        # Example from prompt:
        # application.billing.invoices <-> application.billing.payments
        stmts = [
            _make_stmt("application.billing.invoices", "application.billing.payments"),
            _make_stmt("application.billing.payments", "application.billing.invoices"),
        ]
        graph = DependencyGraph.from_import_statements(stmts)

        # Parent is configured as top-level 'application'
        contract = AcyclicSiblingsContract("test_nested", parent_package="application", recursive=True)
        result = contract.evaluate(graph)

        assert not result.passed
        assert len(result.findings) == 1
        assert "Circular dependency between sibling packages in 'application.billing'" in result.findings[0].message
        assert "application.billing.invoices" in result.findings[0].import_chain
        assert "application.billing.payments" in result.findings[0].import_chain

    def test_three_level_nested_sibling_cycle(self) -> None:
        stmts = [
            _make_stmt("corp.platform.services.auth.tokens", "corp.platform.services.auth.crypto"),
            _make_stmt("corp.platform.services.auth.crypto", "corp.platform.services.auth.tokens"),
        ]
        graph = DependencyGraph.from_import_statements(stmts)
        contract = AcyclicSiblingsContract("test_deep", parent_package="corp", recursive=True)
        result = contract.evaluate(graph)

        assert not result.passed
        assert len(result.findings) == 1
        assert "Circular dependency between sibling packages in 'corp.platform.services.auth'" in result.findings[0].message

    def test_multiple_sibling_cycles_in_different_trees(self) -> None:
        stmts = [
            # Cycle 1 in billing
            _make_stmt("app.billing.invoices", "app.billing.payments"),
            _make_stmt("app.billing.payments", "app.billing.invoices"),
            # Cycle 2 in identity
            _make_stmt("app.identity.auth", "app.identity.roles"),
            _make_stmt("app.identity.roles", "app.identity.auth"),
        ]
        graph = DependencyGraph.from_import_statements(stmts)
        contract = AcyclicSiblingsContract("test_multi", parent_package="app", recursive=True)
        result = contract.evaluate(graph)

        assert not result.passed
        assert len(result.findings) == 2
        parents = {f.message for f in result.findings}
        assert any("app.billing" in m for m in parents)
        assert any("app.identity" in m for m in parents)

    def test_max_depth_restriction(self) -> None:
        stmts = [
            # Nested at depth 2 (relative to app): app.sub.leaf1 <-> app.sub.leaf2
            _make_stmt("app.sub.leaf1", "app.sub.leaf2"),
            _make_stmt("app.sub.leaf2", "app.sub.leaf1"),
        ]
        graph = DependencyGraph.from_import_statements(stmts)
        # Depth 0: only direct children of app
        contract = AcyclicSiblingsContract("test_depth_limit", parent_package="app", recursive=True, max_depth=0)
        result = contract.evaluate(graph)

        # Depth 0 does not inspect 'app.sub'
        assert result.passed
        assert len(result.findings) == 0

    def test_recursive_false_ignores_nested_cycles(self) -> None:
        stmts = [
            _make_stmt("app.sub.a", "app.sub.b"),
            _make_stmt("app.sub.b", "app.sub.a"),
        ]
        graph = DependencyGraph.from_import_statements(stmts)
        contract = AcyclicSiblingsContract("test_non_rec", parent_package="app", recursive=False)
        result = contract.evaluate(graph)

        assert result.passed

    def test_no_cycle_control_case(self) -> None:
        stmts = [
            _make_stmt("app.billing.invoices", "app.billing.payments"),
            _make_stmt("app.identity.auth", "app.billing.payments"),
        ]
        graph = DependencyGraph.from_import_statements(stmts)
        contract = AcyclicSiblingsContract("test_clean", parent_package="app", recursive=True)
        result = contract.evaluate(graph)

        assert result.passed
        assert len(result.findings) == 0

