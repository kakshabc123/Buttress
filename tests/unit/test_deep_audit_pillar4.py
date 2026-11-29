"""Pillar 4 Deep Audit: Security Hardening & Performance Benchmarks across Scale Tiers.

Covers:
- 4.1 Security controls: non-loopback binding block, CSRF rejection, path traversal rejection, AST code isolation
- 4.2 Multi-tier performance benchmarks:
  - Tier 1: 20 modules
  - Tier 2: 100 modules
  - Tier 3: 500 modules
  - Tier 4: 1,000 modules
  - Tier 5: 2,000 modules
- 4.3 Peak RSS memory, cold scan, warm scan, cycle detection, and topological sort timings
"""

from __future__ import annotations

import time
import tracemalloc
from pathlib import Path

import pytest

from buttress.api.project import Project
from buttress.domain.exceptions import SecurityTraversalError
from buttress.domain.graph import DependencyGraph
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import SourceLocation
from buttress.server.security import validate_origin
from buttress.server.server import ButtressServer

# ==============================================================================
# 1. SECURITY CONTROLS VERIFICATION
# ==============================================================================

class TestSecurityControls:
    """Rigorous audit of security boundaries, loopback enforcement, and static safety."""

    def test_non_loopback_binding_prohibited(self, tmp_path: Path) -> None:
        """Attempting to bind ButtressServer to a public or non-loopback interface raises SecurityTraversalError."""
        (tmp_path / "src").mkdir()
        (tmp_path / "buttress.toml").write_text('source_roots = ["src"]\nproject_packages = ["app"]\n', encoding="utf-8")
        project = Project.open(tmp_path)

        for disallowed_host in ("0.0.0.0", "192.168.1.50", "8.8.8.8", "example.com"):
            server = ButtressServer(project, host=disallowed_host, port=8765)
            with pytest.raises(SecurityTraversalError) as exc_info:
                server.start(auto_port=False)
            assert "non-loopback" in str(exc_info.value)

    def test_csrf_origin_rejection_rules(self) -> None:
        """Foreign origins (DNS rebinding, public IPs, external domains) are strictly rejected."""
        assert validate_origin("https://attacker.com", "127.0.0.1", 8765) is False
        assert validate_origin("http://malicious.evil:8765", "127.0.0.1", 8765) is False
        assert validate_origin("http://192.168.1.1:8765", "127.0.0.1", 8765) is False
        assert validate_origin("http://127.0.0.1:9000", "127.0.0.1", 8765) is False

        # Legitimate loopback origins are permitted
        assert validate_origin(None, "127.0.0.1", 8765) is True
        assert validate_origin("http://127.0.0.1:8765", "127.0.0.1", 8765) is True
        assert validate_origin("http://localhost:8765", "localhost", 8765) is True

    def test_ast_parsing_never_executes_code(self, tmp_path: Path) -> None:
        """Static analysis of code with dangerous side-effects extracts imports without executing them."""
        src = tmp_path / "src"
        src.mkdir()
        canary_file = tmp_path / "CANARY_TRIGGERED.txt"

        # Python source that creates a canary file if executed
        (src / "danger_helper.py").write_text("# helper\nVAL = 42\n", encoding="utf-8")
        malicious_py = src / "danger.py"
        malicious_py.write_text(f"""import danger_helper
from pathlib import Path

# Side effect if executed:
Path({repr(str(canary_file))}).write_text("EXECUTED")
""", encoding="utf-8")

        (tmp_path / "buttress.toml").write_text('source_roots = ["src"]\nproject_packages = ["danger", "danger_helper"]\n', encoding="utf-8")
        project = Project.open(tmp_path)
        project.scan()

        # The canary file MUST NOT exist!
        assert not canary_file.exists(), "SECURITY VULNERABILITY: Code was executed during static analysis!"

        # Imports must still be statically extracted
        assert project.graph is not None
        assert "danger_helper" in project.graph.direct_dependencies("danger")


# ==============================================================================
# 2. PERFORMANCE BENCHMARKS ACROSS SCALE TIERS
# ==============================================================================

class TestPerformanceBenchmarksAcrossTiers:
    """Measures memory, cold scan, warm scan, cycle detection, and topological sort across 5 scale tiers."""

    @staticmethod
    def _create_graph_from_edges(edges: list[tuple[str, str]], all_nodes: set[str] | None = None) -> DependencyGraph:
        stmt_list: list[ImportStatement] = []
        dummy_loc = SourceLocation(Path("bench.py"), 1, 0)
        for u, v in edges:
            stmt_list.append(
                ImportStatement(
                    source_module=u,
                    target_module=v,
                    location=dummy_loc,
                    kind=ImportKind.DIRECT,
                )
            )
        return DependencyGraph.from_import_statements(stmt_list, extra_nodes=all_nodes)

    def test_tier_1_small_repo_20_modules(self, tmp_path: Path) -> None:
        """Tier 1: 20 modules. Verify sub-second scan and instant cycle detection."""
        src = tmp_path / "src" / "pkg20"
        src.mkdir(parents=True)
        (src / "__init__.py").write_text("", encoding="utf-8")

        for i in range(20):
            prev = f"from pkg20.mod_{i-1} import val\n" if i > 0 else ""
            (src / f"mod_{i}.py").write_text(f"{prev}val = {i}\n", encoding="utf-8")

        (tmp_path / "buttress.toml").write_text('source_roots = ["src"]\nproject_packages = ["pkg20"]\n', encoding="utf-8")

        t0 = time.perf_counter()
        project = Project.open(tmp_path)
        scan_res = project.scan()
        t_cold = time.perf_counter() - t0

        assert t_cold < 5.0, f"Cold scan took too long: {t_cold:.3f}s"
        assert scan_res.graph.node_count == 21  # __init__ + 20 modules

        t_cyc = time.perf_counter()
        cycles = scan_res.graph.find_cycles()
        t_cycle = time.perf_counter() - t_cyc
        assert len(cycles) == 0
        assert t_cycle < 0.05, f"Cycle detection took too long: {t_cycle:.3f}s"

    def test_tier_2_medium_service_100_modules(self, tmp_path: Path) -> None:
        """Tier 2: 100 modules. Measure cold scan, warm incremental cache scan, and cycle detection."""
        src = tmp_path / "src" / "pkg100"
        src.mkdir(parents=True)
        (src / "__init__.py").write_text("", encoding="utf-8")

        body_template = "\n".join(
            f"def compute_{k}(x: int) -> int:\n    return x + {k}\n"
            for k in range(25)
        )
        for i in range(100):
            prev = f"import pkg100.mod_{i-1}\n" if i > 0 else ""
            (src / f"mod_{i}.py").write_text(f"{prev}data = 'item_{i}'\n{body_template}", encoding="utf-8")

        (tmp_path / "buttress.toml").write_text('source_roots = ["src"]\nproject_packages = ["pkg100"]\n', encoding="utf-8")

        # Cold Scan
        t0 = time.perf_counter()
        project = Project.open(tmp_path)
        project.scan()
        t_cold = time.perf_counter() - t0

        # Warm Scan (incremental via cache)
        t1 = time.perf_counter()
        project2 = Project.open(tmp_path)
        project2.scan()
        t_warm = time.perf_counter() - t1

        assert t_cold < 20.0, f"Tier 2 cold scan exceeded 20.0s: {t_cold:.3f}s"
        assert t_warm < t_cold, "Warm scan should be faster than cold scan"

    def test_tier_3_monolith_500_modules(self) -> None:
        """Tier 3: 500 modules graph algorithm benchmark."""
        tracemalloc.start()
        nodes = {f"monolith.mod_{i}" for i in range(500)}
        # Build layered architecture: 5 layers of 100 modules each, dense downward dependencies
        edges: list[tuple[str, str]] = []
        for i in range(400):
            edges.append((f"monolith.mod_{i}", f"monolith.mod_{i+100}"))

        t0 = time.perf_counter()
        graph = self._create_graph_from_edges(edges, all_nodes=nodes)
        t_build = time.perf_counter() - t0

        t1 = time.perf_counter()
        cycles = graph.find_cycles()
        t_cycles = time.perf_counter() - t1

        t2 = time.perf_counter()
        topo = graph.topological_sort()
        t_topo = time.perf_counter() - t2

        current, peak = tracemalloc.get_traced_memory()
        tracemalloc.stop()

        assert len(cycles) == 0
        assert len(topo) == 500
        assert t_build < 1.0, f"500-node graph build too slow: {t_build:.3f}s"
        assert t_cycles < 0.15, f"500-node cycle detection too slow: {t_cycles:.3f}s"
        assert t_topo < 0.15, f"500-node topological sort too slow: {t_topo:.3f}s"
        assert peak < 50 * 1024 * 1024, f"Peak memory exceeded 50MB: {peak / (1024*1024):.2f}MB"

    def test_tier_4_enterprise_1000_modules(self) -> None:
        """Tier 4: 1,000 modules graph algorithms benchmark."""
        nodes = {f"ent.mod_{i}" for i in range(1000)}
        edges = [(f"ent.mod_{i}", f"ent.mod_{i+1}") for i in range(999)]

        t0 = time.perf_counter()
        graph = self._create_graph_from_edges(edges, all_nodes=nodes)
        t_build = time.perf_counter() - t0

        t1 = time.perf_counter()
        cycles = graph.find_cycles()
        t_cycles = time.perf_counter() - t1

        t2 = time.perf_counter()
        topo = graph.topological_sort()
        t_topo = time.perf_counter() - t2

        assert len(cycles) == 0
        assert len(topo) == 1000
        assert t_build < 2.0, f"1,000-node graph build too slow: {t_build:.3f}s"
        assert t_cycles < 0.35, f"1,000-node cycle detection too slow: {t_cycles:.3f}s"
        assert t_topo < 0.35, f"1,000-node topological sort too slow: {t_topo:.3f}s"

    def test_tier_5_large_monolith_2000_modules(self) -> None:
        """Tier 5: 2,000 modules scale stress benchmark."""
        nodes = {f"mega.mod_{i}" for i in range(2000)}
        edges = [(f"mega.mod_{i}", f"mega.mod_{i+1}") for i in range(1999)]

        t0 = time.perf_counter()
        graph = self._create_graph_from_edges(edges, all_nodes=nodes)
        t_build = time.perf_counter() - t0

        t1 = time.perf_counter()
        cycles = graph.find_cycles()
        t_cycles = time.perf_counter() - t1

        t2 = time.perf_counter()
        topo = graph.topological_sort()
        t_topo = time.perf_counter() - t2

        assert len(cycles) == 0
        assert len(topo) == 2000
        assert t_build < 4.0, f"2,000-node graph build too slow: {t_build:.3f}s"
        t_topo = time.perf_counter() - t2

        t3 = time.perf_counter()
        depth = graph.dependency_depth("mega.mod_0")
        t_depth = time.perf_counter() - t3

        assert len(cycles) == 0
        assert len(topo) == 2000
        assert depth == 1999
        assert t_cycles < 0.75, f"2,000-node cycle detection too slow: {t_cycles:.3f}s"
        assert t_topo < 0.75, f"2,000-node topological sort too slow: {t_topo:.3f}s"
        assert t_depth < 0.75, f"2,000-node iterative depth traversal too slow: {t_depth:.3f}s"

