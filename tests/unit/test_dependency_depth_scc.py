"""Regression tests for exact dependency depth through strongly connected components."""

from pathlib import Path

import pytest

import buttress.domain.graph as graph_module
from buttress.domain.exceptions import GraphDepthCalculationError
from buttress.domain.graph import DependencyGraph
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import SourceLocation


def graph_from_edges(edges: list[tuple[str, str]]) -> DependencyGraph:
    location = SourceLocation(Path("module.py"), 1, 0)
    statements = [
        ImportStatement(source, target, location, ImportKind.DIRECT)
        for source, target in edges
    ]
    return DependencyGraph.from_import_statements(statements)


def test_nine_node_scc_uses_longest_simple_path_with_shortcut() -> None:
    edges = [(f"n{i}", f"n{i + 1}") for i in range(8)]
    edges.extend([("n8", "n0"), ("n0", "n8"), ("n8", "leaf")])
    graph = graph_from_edges(edges)

    assert graph.find_shortest_chain("n0", "leaf") == ["n0", "n8", "leaf"]
    assert graph.dependency_depth("n0") == 9


def test_eight_node_scc_keeps_exact_small_component_depth() -> None:
    edges = [(f"n{i}", f"n{i + 1}") for i in range(7)]
    edges.extend([("n7", "n0"), ("n0", "n7"), ("n7", "leaf")])
    graph = graph_from_edges(edges)

    assert graph.find_shortest_chain("n0", "leaf") == ["n0", "n7", "leaf"]
    assert graph.dependency_depth("n0") == 8


def test_larger_scc_with_multiple_cycles_has_exact_depth() -> None:
    nodes = [f"v{i:02}" for i in range(10)]
    edges = [(source, target) for source in nodes for target in nodes if source != target]
    edges.append(("v09", "leaf"))
    graph = graph_from_edges(edges)

    assert graph.dependency_depth("v00") == 10


def test_depth_composes_across_multiple_sccs_and_acyclic_edges() -> None:
    graph = graph_from_edges(
        [
            ("a0", "a1"),
            ("a1", "a2"),
            ("a2", "a0"),
            ("a2", "b0"),
            ("b0", "b1"),
            ("b1", "b0"),
            ("b1", "leaf"),
        ]
    )

    assert graph.dependency_depth("a0") == 5
    assert graph.dependency_depth("a2") == 3
    assert graph.dependency_depth("b0") == 2
    assert graph.dependency_depth("b1") == 1


def test_self_loop_does_not_extend_a_simple_dependency_path() -> None:
    graph = graph_from_edges([("self", "self"), ("self", "tail"), ("tail", "end")])

    assert graph.dependency_depth("self") == 2


def test_disconnected_graph_components_have_independent_depths() -> None:
    graph = graph_from_edges([("a", "b"), ("x", "y"), ("y", "z")])

    assert graph.dependency_depth("a") == 1
    assert graph.dependency_depth("x") == 2
    assert graph.dependency_depth("missing") == 0


def test_large_scc_depth_is_deterministic_across_edge_orders_and_repeated_calls() -> None:
    edges = [(f"n{i}", f"n{i + 1}") for i in range(8)]
    edges.extend([("n8", "n0"), ("n0", "n8"), ("n8", "leaf")])
    graphs = (graph_from_edges(edges), graph_from_edges(list(reversed(edges))))

    for graph in graphs:
        assert [graph.dependency_depth("n0") for _ in range(5)] == [9] * 5


def test_large_scc_search_budget_raises_instead_of_returning_an_approximation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    edges = [(f"n{i}", f"n{i + 1}") for i in range(8)]
    edges.extend([("n8", "n0"), ("n8", "leaf")])
    graph = graph_from_edges(edges)
    monkeypatch.setattr(graph_module, "_MAX_SCC_PATH_STATES", 1)

    with pytest.raises(GraphDepthCalculationError) as exc_info:
        graph.dependency_depth("n0")

    assert exc_info.value.details["max_search_states"] == 1
