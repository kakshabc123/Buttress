"""Unit tests for the Grimp infrastructure adapter."""

from pathlib import Path

from buttress.domain.graph import DependencyGraph
from buttress.infrastructure.grimp_adapter import GrimpAdapter


class TestGrimpAdapter:
    def test_build_graph_for_buttress(self) -> None:
        adapter = GrimpAdapter(Path.cwd())
        # Grimp requires top-level packages
        graph = adapter.build_graph(["buttress"])

        assert isinstance(graph, DependencyGraph)
        assert graph.node_count > 0
        assert graph.has_node("buttress.domain.module")
        assert graph.has_node("buttress.domain.finding")
        assert graph.has_node("buttress.domain.exceptions")
