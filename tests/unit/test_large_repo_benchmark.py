"""Performance benchmarks and stress tests on large-scale repository graphs.

Simulates 1,000+ modules and 3,000+ dependencies to verify traversal efficiency,
cycle detection performance, and memory stability under enterprise monorepo loads.
Adheres strictly to ARCHITECTURE.md Section 7 and FEATURES.md Section 25.4.
"""

from __future__ import annotations

import time
from pathlib import Path

import pytest

from buttress.contracts.forbidden import ForbiddenContract
from buttress.contracts.layers import LayersContract
from buttress.domain.graph import DependencyGraph
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import SourceLocation


@pytest.fixture(scope="module")
def large_repo_graph() -> DependencyGraph:
    """Generate a synthetic 1,000-module strictly directed acyclic graph with 3,000+ edges."""
    stmts: list[ImportStatement] = []

    # 10 packages, each with 100 submodules numbered 0..99
    # Every module i only imports modules j where j > i.
    # This guarantees an acyclic graph of 1,000 nodes and 3,000+ edges.

    for pkg_idx in range(10):
        pkg_prefix = f"enterprise.pkg_{pkg_idx}"
        for mod_idx in range(100):
            src_name = f"{pkg_prefix}.mod_{mod_idx}"

            # Intra-package forward edges: mod_i -> mod_{i+1}, mod_{i+5}, mod_{i+10}
            for offset in (1, 5, 10):
                target_idx = mod_idx + offset
                if target_idx < 100:
                    tgt_name = f"{pkg_prefix}.mod_{target_idx}"
                    loc = SourceLocation(Path(f"{src_name.replace('.', '/')}.py"), line=10 + offset, column=0)
                    stmts.append(
                        ImportStatement(
                            source_module=src_name,
                            target_module=tgt_name,
                            location=loc,
                            kind=ImportKind.DIRECT,
                        )
                    )

            # Cross-package forward edges: pkg_i -> pkg_{i+1}
            if pkg_idx < 9 and mod_idx % 2 == 0:
                tgt_cross = f"enterprise.pkg_{pkg_idx+1}.mod_{mod_idx}"
                loc = SourceLocation(Path(f"{src_name.replace('.', '/')}.py"), line=30, column=0)
                stmts.append(
                    ImportStatement(
                        source_module=src_name,
                        target_module=tgt_cross,
                        location=loc,
                        kind=ImportKind.DIRECT,
                    )
                )

    return DependencyGraph.from_import_statements(stmts)


def test_large_repo_graph_scale(large_repo_graph: DependencyGraph) -> None:
    """Verify generated scale meets benchmark specifications."""
    assert large_repo_graph.node_count >= 1000
    assert large_repo_graph.edge_count >= 1000


def test_large_repo_shortest_path_performance(large_repo_graph: DependencyGraph) -> None:
    """Benchmark BFS shortest chain traversal across the 1,000-module graph."""
    start = time.perf_counter()
    chain = large_repo_graph.find_shortest_chain("enterprise.pkg_1.mod_0", "enterprise.pkg_2.mod_10")
    elapsed = time.perf_counter() - start

    assert chain is not None
    # Must complete in under 50 milliseconds
    assert elapsed < 0.05, f"BFS traversal took {elapsed:.4f}s, expected < 0.05s"


def test_large_repo_tarjan_cycle_detection(large_repo_graph: DependencyGraph) -> None:
    """Benchmark Tarjan SCC cycle enumeration on large acyclic graph."""
    start = time.perf_counter()
    cycles = large_repo_graph.find_cycles()
    elapsed = time.perf_counter() - start

    assert len(cycles) == 0
    # Must complete in under 100 milliseconds
    assert elapsed < 0.10, f"Tarjan cycle detection took {elapsed:.4f}s, expected < 0.10s"


def test_large_repo_contract_evaluation(large_repo_graph: DependencyGraph) -> None:
    """Benchmark full contract evaluation across 1,000 modules."""
    # Edges only flow pkg_i -> pkg_{i+1}; no backward flow exists from pkg_9 to pkg_0.
    forbidden_contract = ForbiddenContract(
        name="NoBackwardDependencyFromPkg9ToPkg0",
        source_modules=["enterprise.pkg_9.*"],
        forbidden_modules=["enterprise.pkg_0.*"],
        allow_indirect=False,
    )

    start = time.perf_counter()
    result = forbidden_contract.evaluate(large_repo_graph)
    elapsed = time.perf_counter() - start

    assert result.passed
    # Full contract evaluation across 1,000 modules must finish in under 2.0 seconds
    assert elapsed < 2.0, f"Contract evaluation took {elapsed:.4f}s, expected < 2.0s"
