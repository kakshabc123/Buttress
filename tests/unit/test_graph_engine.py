"""Unit tests for the immutable DependencyGraph engine and algorithms."""

from pathlib import Path

from buttress.domain.graph import DependencyGraph
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import SourceLocation


class TestDependencyGraph:
    def test_graph_properties(self, simple_graph: DependencyGraph) -> None:
        assert simple_graph.node_count == 4
        assert simple_graph.edge_count == 3
        assert simple_graph.import_count == 3
        assert simple_graph.has_node("myapp.interfaces")
        assert simple_graph.has_node("myapp.services")
        assert simple_graph.has_node("myapp.domain")
        assert simple_graph.has_node("myapp.infrastructure")

    def test_direct_dependencies_and_dependents(self, simple_graph: DependencyGraph) -> None:
        deps = simple_graph.direct_dependencies("myapp.services")
        assert deps == {"myapp.domain"}

        rev = simple_graph.direct_dependents("myapp.services")
        assert rev == {"myapp.interfaces"}

    def test_transitive_queries(self, simple_graph: DependencyGraph) -> None:
        trans_deps = simple_graph.transitive_dependencies("myapp.interfaces")
        assert trans_deps == {"myapp.services", "myapp.domain", "myapp.infrastructure"}

        trans_rev = simple_graph.transitive_dependents("myapp.infrastructure")
        assert trans_rev == {"myapp.domain", "myapp.services", "myapp.interfaces"}

    def test_find_shortest_chain(self, simple_graph: DependencyGraph) -> None:
        chain = simple_graph.find_shortest_chain("myapp.interfaces", "myapp.infrastructure")
        assert chain == [
            "myapp.interfaces",
            "myapp.services",
            "myapp.domain",
            "myapp.infrastructure",
        ]

        # Non-existent reverse chain
        no_chain = simple_graph.find_shortest_chain("myapp.infrastructure", "myapp.interfaces")
        assert no_chain is None

    def test_find_shortest_chains_to_targets(self, simple_graph: DependencyGraph) -> None:
        # Multiple reachable targets in a single pass
        targets = {"myapp.domain", "myapp.infrastructure", "myapp.nonexistent"}
        chains = simple_graph.find_shortest_chains_to_targets("myapp.interfaces", targets)
        assert len(chains) == 2
        assert chains["myapp.domain"] == ["myapp.interfaces", "myapp.services", "myapp.domain"]
        assert chains["myapp.infrastructure"] == [
            "myapp.interfaces",
            "myapp.services",
            "myapp.domain",
            "myapp.infrastructure",
        ]
        assert "myapp.nonexistent" not in chains

        # Empty targets set
        assert simple_graph.find_shortest_chains_to_targets("myapp.interfaces", set()) == {}

        # Non-existent source
        assert simple_graph.find_shortest_chains_to_targets("nonexistent", {"myapp.domain"}) == {}

        # Source is itself one of the targets
        self_chain = simple_graph.find_shortest_chains_to_targets("myapp.services", {"myapp.services", "myapp.domain"})
        assert self_chain["myapp.services"] == ["myapp.services"]
        assert self_chain["myapp.domain"] == ["myapp.services", "myapp.domain"]

    def test_find_cycles_tarjan(self, cyclic_graph: DependencyGraph) -> None:
        cycles = cyclic_graph.find_cycles()
        assert len(cycles) >= 1
        # Check that the cycle contains all 3 nodes in cycle order
        cycle = cycles[0]
        assert cycle[0] == cycle[-1]  # Closed cycle
        nodes_in_cycle = set(cycle[:-1])
        assert nodes_in_cycle == {"pkg.a", "pkg.b", "pkg.c"}

    def test_acyclic_graph_has_no_cycles(self, simple_graph: DependencyGraph) -> None:
        cycles = simple_graph.find_cycles()
        assert cycles == []

    def test_type_checking_guard_filter(self) -> None:
        loc = SourceLocation(Path("src.py"), 1, 0)
        stmt_tc = ImportStatement(
            source_module="mod.a",
            target_module="mod.b",
            location=loc,
            kind=ImportKind.TYPE_CHECKING,
            is_type_checking=True,
        )
        stmt_runtime = ImportStatement(
            source_module="mod.a",
            target_module="mod.c",
            location=loc,
            kind=ImportKind.DIRECT,
            is_type_checking=False,
        )

        graph = DependencyGraph.from_import_statements([stmt_tc, stmt_runtime])

        # With include_type_checking=True
        assert graph.direct_dependencies("mod.a", include_type_checking=True) == {
            "mod.b",
            "mod.c",
        }
        # With include_type_checking=False
        assert graph.direct_dependencies("mod.a", include_type_checking=False) == {"mod.c"}

    def test_subgraph_extraction(self, simple_graph: DependencyGraph) -> None:
        sub = simple_graph.subgraph({"myapp.interfaces", "myapp.services"})
        assert sub.node_count == 2
        assert sub.edge_count == 1
        assert sub.has_edge("myapp.interfaces", "myapp.services")
        assert not sub.has_node("myapp.domain")

    def test_graph_serialization(self, simple_graph: DependencyGraph) -> None:
        data = simple_graph.to_dict()
        assert data["node_count"] == 4
        assert data["edge_count"] == 3
        assert len(data["edges"]) == 3

    def test_dependency_depth_deterministic_on_cyclic_graphs(self) -> None:
        import os
        import subprocess
        import sys

        loc = SourceLocation(Path("a.py"), 1, 0)
        edges_a = [("X", "A"), ("X", "B"), ("A", "B"), ("B", "A"), ("A", "Z"), ("Z", "W")]
        edges_b = [("X", "B"), ("X", "A"), ("B", "A"), ("A", "B"), ("Z", "W"), ("A", "Z")]

        for edges in (edges_a, edges_b):
            graph = DependencyGraph.from_import_statements(
                [ImportStatement(u, v, loc, ImportKind.DIRECT) for u, v in edges]
            )
            assert graph.dependency_depth("W") == 0
            assert graph.dependency_depth("Z") == 1
            assert graph.dependency_depth("A") == 2
            assert graph.dependency_depth("B") == 3
            assert graph.dependency_depth("X") == 4

        # Pure 3-cycle and self-loop with tail
        pure_cycle = DependencyGraph.from_import_statements(
            [ImportStatement(u, v, loc, ImportKind.DIRECT) for u, v in [("c1", "c2"), ("c2", "c3"), ("c3", "c1")]]
        )
        assert pure_cycle.dependency_depth("c1") == 2
        assert pure_cycle.dependency_depth("c2") == 2

        # Large SCC (> 8 nodes) must also remain deterministic across edge orders
        ring = [(f"n{i}", f"n{(i + 1) % 10}") for i in range(10)] + [("entry", "n0"), ("n5", "leaf")]
        large_cycle_a = DependencyGraph.from_import_statements(
            [ImportStatement(u, v, loc, ImportKind.DIRECT) for u, v in ring]
        )
        large_cycle_b = DependencyGraph.from_import_statements(
            [ImportStatement(u, v, loc, ImportKind.DIRECT) for u, v in reversed(ring)]
        )
        assert large_cycle_a.dependency_depth("entry") == 10  # entry -> n0 -> ... -> n9
        assert large_cycle_b.dependency_depth("entry") == 10

        # Invariance across PYTHONHASHSEED
        snippet = (
            "from pathlib import Path; "
            "from buttress.domain.graph import DependencyGraph; "
            "from buttress.domain.import_statement import ImportKind, ImportStatement; "
            "from buttress.domain.module import SourceLocation; "
            "loc = SourceLocation(Path('a.py'), 1, 0); "
            "edges = [('X','A'),('X','B'),('A','B'),('B','A'),('A','Z'),('Z','W')]; "
            "g = DependencyGraph.from_import_statements([ImportStatement(u,v,loc,ImportKind.DIRECT) for u,v in edges]); "
            "print(g.dependency_depth('X'), g.dependency_depth('B'), g.dependency_depth('A'))"
        )
        outputs = set()
        for seed in (1, 7, 13, 42, 99):
            env = os.environ.copy()
            env["PYTHONHASHSEED"] = str(seed)
            out = subprocess.check_output([sys.executable, "-c", snippet], env=env, text=True).strip()
            outputs.add(out)
        assert outputs == {"4 3 2"}

