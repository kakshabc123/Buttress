"""Test suite for multi-dimensional orthogonal layer planes and closed layer validation in LayersContract."""

from __future__ import annotations

from pathlib import Path
import pytest

from buttress.contracts.layers import LayersContract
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


class TestLayersMultidimensionalAndClosed:
    """Validate 2D orthogonal dimensions (technical tiers x business domains) and closed layers."""

    def test_multidimensional_valid_dependencies(self) -> None:
        # Technical dimension: presentation -> domain -> data
        # Business dimension: billing -> common
        stmts = [
            # presentation.billing imports domain.billing (downward technical, same domain)
            _make_stmt("app.presentation.billing", "app.domain.billing"),
            # domain.billing imports domain.common (same technical, downward domain)
            _make_stmt("app.domain.billing", "app.domain.common"),
            # domain.billing imports data.billing (downward technical, same domain)
            _make_stmt("app.domain.billing", "app.data.billing"),
        ]
        graph = DependencyGraph.from_import_statements(stmts)

        dimensions = {
            "technical": {
                "layers": ["app.presentation", "app.domain", "app.data"],
            },
            "business": {
                "layers": ["billing", "common"],
                "containers": ["app.presentation", "app.domain", "app.data"],
                "optional_layers": ["common"],  # not present in presentation or data
            },
        }

        contract = LayersContract("two_dimensional", dimensions=dimensions)
        result = contract.evaluate(graph)

        assert result.passed
        assert len(result.findings) == 0

    def test_multidimensional_technical_layer_breach(self) -> None:
        # data imports presentation (upward technical violation)
        stmts = [
            _make_stmt("app.data.billing", "app.presentation.billing"),
        ]
        graph = DependencyGraph.from_import_statements(
            stmts,
            extra_nodes={"app.domain.billing"},  # domain exists in project
        )

        dimensions = {
            "technical": {
                "layers": ["app.presentation", "app.domain", "app.data"],
            },
            "business": {
                "layers": ["billing", "common"],
                "containers": ["app.presentation", "app.domain", "app.data"],
                "optional_layers": ["common"],
            },
        }

        contract = LayersContract("two_dimensional", dimensions=dimensions)
        result = contract.evaluate(graph)

        assert not result.passed
        assert any(
            "dimension 'technical'" in f.message and "illegally imports from higher layer" in f.message
            for f in result.findings
        )

    def test_multidimensional_business_domain_breach(self) -> None:
        # common imports billing (upward domain violation, even though downward technical)
        stmts = [
            _make_stmt("app.presentation.common", "app.domain.billing"),
        ]
        graph = DependencyGraph.from_import_statements(
            stmts,
            extra_nodes={"app.data.billing"},
        )

        dimensions = {
            "technical": {
                "layers": ["app.presentation", "app.domain", "app.data"],
            },
            "business": {
                "layers": ["billing", "common"],
                "containers": ["app.presentation", "app.domain", "app.data"],
                "optional_layers": ["billing", "common"],
            },
        }

        contract = LayersContract("two_dimensional", dimensions=dimensions)
        result = contract.evaluate(graph)

        assert not result.passed
        assert any(
            "dimension 'business'" in f.message and "illegally imports from higher layer" in f.message
            for f in result.findings
        )

    def test_closed_layer_breach_in_1d(self) -> None:
        # Layers: ui (0), service (1), dao (2)
        # ui imports dao directly, skipping service (jumping over intermediate layer)
        stmts = [
            _make_stmt("app.ui", "app.dao"),
        ]
        graph = DependencyGraph.from_import_statements(
            stmts,
            extra_nodes={"app.service"},
        )

        # In standard open layers, ui -> dao is allowed
        contract_open = LayersContract("open_layers", layers=["app.ui", "app.service", "app.dao"], closed=False)
        assert contract_open.evaluate(graph).passed

        # In closed layers, jumping is forbidden
        contract_closed = LayersContract("closed_layers", layers=["app.ui", "app.service", "app.dao"], closed=True)
        res_closed = contract_closed.evaluate(graph)
        assert not res_closed.passed
        assert len(res_closed.findings) == 1
        assert "Closed layer breach" in res_closed.findings[0].message
        assert "jumps over intermediate layers" in res_closed.findings[0].message

    def test_closed_layer_adjacent_import_passes(self) -> None:
        # ui -> service (adjacent, step 1), service -> dao (adjacent, step 1)
        stmts = [
            _make_stmt("app.ui", "app.service"),
            _make_stmt("app.service", "app.dao"),
        ]
        graph = DependencyGraph.from_import_statements(stmts)
        contract = LayersContract("closed_layers", layers=["app.ui", "app.service", "app.dao"], closed=True)
        result = contract.evaluate(graph)

        assert result.passed
        assert len(result.findings) == 0
