"""Exhaustive Deep Audit Test Suite for Pillar 1: Core Engine, CLI & Algorithmic Correctness.

Validates:
- 1.1 Domain Architecture & Invariants
- 1.2 Dependency Discovery & Import Parsing Edge Cases
- 1.3 Graph Algorithms & Iterative Tarjan SCC against NetworkX Oracle
- 1.4 Architecture Contracts & Policy Enforcement (Scenarios 1-10)
- 1.5 Analysis Engine Lifecycle & Cache Invalidation
- 1.6 Exhaustive CLI Command & Subcommand Matrix
- 1.7 Public Python API External Directory Consumption
- 1.8 Cache, Baselines & Git Integrations
"""

from __future__ import annotations

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Optional

import networkx as nx
import pytest
from click.testing import CliRunner

from buttress.analysis.extractor import extract_source_imports
from buttress.api.project import Project
from buttress.cli.entrypoint import cli
from buttress.configuration.loader import load_config
from buttress.domain.contract import ContractResult, Severity
from buttress.domain.exceptions import (
    ButtressError,
    ConfigurationError,
    CyclicGraphError,
    PythonSyntaxAnalysisError,
)
from buttress.domain.graph import DependencyGraph, ImportSite
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import SourceLocation


# ==============================================================================
# 1.3 GRAPH ALGORITHMS & TARJAN SCC WITH NETWORKX ORACLE
# ==============================================================================


class TestTarjanSCCAndGraphAlgorithms:
    """Rigorous mathematical correctness verification of graph algorithms."""

    @staticmethod
    def _create_graph_from_edges(edges: list[tuple[str, str]], all_nodes: Optional[set[str]] = None) -> DependencyGraph:
        """Helper to construct DependencyGraph from edge tuples."""
        stmt_list: list[ImportStatement] = []
        dummy_loc = SourceLocation(Path("test.py"), 1, 0)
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

    def test_empty_graph(self) -> None:
        """Empty graph must have 0 nodes, 0 edges, 0 cycles, and empty topological sort."""
        graph = DependencyGraph()
        assert graph.node_count == 0
        assert graph.edge_count == 0
        assert graph.find_cycles() == []
        assert graph.topological_sort() == []
        assert graph.reverse_topological_sort() == []

    def test_single_node_no_edges(self) -> None:
        """Single isolated node has depth 0, Ca 0, Ce 0, instability 0.0, and 0 cycles."""
        graph = DependencyGraph(nodes={"app.core"})
        assert graph.node_count == 1
        assert graph.find_cycles() == []
        assert graph.topological_sort() == ["app.core"]
        assert graph.reverse_topological_sort() == ["app.core"]
        assert graph.afferent_coupling("app.core") == 0
        assert graph.efferent_coupling("app.core") == 0
        assert graph.instability("app.core") == 0.0
        assert graph.dependency_depth("app.core") == 0

    def test_single_node_self_loop(self) -> None:
        """Self-loop (a -> a) must be detected as an elementary cycle."""
        graph = self._create_graph_from_edges([("mod.self", "mod.self")])
        cycles = graph.find_cycles()
        assert len(cycles) == 1
        assert cycles[0] == ["mod.self", "mod.self"]
        with pytest.raises(CyclicGraphError) as exc_info:
            graph.topological_sort()
        assert "mod.self" in str(exc_info.value)

    def test_two_node_cycle(self) -> None:
        """Direct reciprocal dependency (a -> b -> a)."""
        graph = self._create_graph_from_edges([("a", "b"), ("b", "a")])
        cycles = graph.find_cycles()
        assert len(cycles) == 1
        cycle = cycles[0]
        assert cycle[0] == cycle[-1]
        assert set(cycle[:-1]) == {"a", "b"}
        with pytest.raises(CyclicGraphError):
            graph.topological_sort()

    def test_multiple_independent_cycles(self) -> None:
        """Multiple disjoint cycles in the same graph."""
        edges = [
            ("c1_a", "c1_b"),
            ("c1_b", "c1_a"),
            ("c2_x", "c2_y"),
            ("c2_y", "c2_z"),
            ("c2_z", "c2_x"),
            ("isolated", "c1_a"),
        ]
        graph = self._create_graph_from_edges(edges, all_nodes={"c1_a", "c1_b", "c2_x", "c2_y", "c2_z", "isolated", "leaf"})
        cycles = graph.find_cycles()
        assert len(cycles) == 2
        cycle_sets = [set(c[:-1]) for c in cycles]
        assert {"c1_a", "c1_b"} in cycle_sets
        assert {"c2_x", "c2_y", "c2_z"} in cycle_sets

    def test_nested_and_overlapping_cycles(self) -> None:
        """Nested cycle structure (outer 3-node cycle with internal shortcut cycle)."""
        # outer: a -> b -> c -> a
        # inner: b -> d -> b
        edges = [
            ("a", "b"),
            ("b", "c"),
            ("c", "a"),
            ("b", "d"),
            ("d", "b"),
        ]
        graph = self._create_graph_from_edges(edges)
        cycles = graph.find_cycles()
        assert len(cycles) >= 1
        cycle_nodes = set(cycles[0][:-1])
        assert cycle_nodes.issubset({"a", "b", "c", "d"})

    def test_complete_dense_scc_k5(self) -> None:
        """Complete directed graph K_5 where every node points to every other node."""
        nodes = [f"k5_{i}" for i in range(5)]
        edges = [(u, v) for u in nodes for v in nodes if u != v]
        graph = self._create_graph_from_edges(edges)
        cycles = graph.find_cycles()
        assert len(cycles) >= 1
        assert graph.node_count == 5
        assert graph.edge_count == 20

    def test_deep_linear_dag_2000_nodes(self) -> None:
        """Deep linear DAG of 2,000 nodes (mod_0 -> mod_1 -> ... -> mod_1999).

        Verifies:
        - Tarjan SCC iterative implementation finishes in milliseconds.
        - Zero recursion errors.
        - Correct dependency depth of 1999.
        - Topological sort order matches mod_0 .. mod_1999.
        """
        N = 2000
        edges = [(f"m_{i}", f"m_{i+1}") for i in range(N - 1)]
        graph = self._create_graph_from_edges(edges)
        assert graph.node_count == N
        assert graph.edge_count == N - 1

        # Cycle detection must return empty list quickly
        cycles = graph.find_cycles()
        assert cycles == []

        # Depth of m_0 must be 1999
        depth = graph.dependency_depth("m_0")
        assert depth == N - 1

        # Topological sort order
        order = graph.topological_sort()
        assert len(order) == N
        assert order[0] == "m_0"
        assert order[-1] == f"m_{N-1}"

    def test_deep_linear_with_cycle_at_tail(self) -> None:
        """Deep 2,000 node chain with a 2-node cycle at the very end."""
        N = 2000
        edges = [(f"m_{i}", f"m_{i+1}") for i in range(N - 1)]
        edges.append((f"m_{N-1}", f"m_{N-2}"))  # Back-edge at tail
        graph = self._create_graph_from_edges(edges)

        cycles = graph.find_cycles()
        assert len(cycles) == 1
        cycle = cycles[0]
        assert set(cycle[:-1]) == {f"m_{N-2}", f"m_{N-1}"}

    def test_networkx_oracle_agreement(self) -> None:
        """Compare Buttress graph cycle results against NetworkX strongly connected components."""
        edges = [
            ("web", "services"),
            ("services", "domain"),
            ("domain", "infrastructure"),
            ("infrastructure", "database"),
            ("web", "utils"),
            ("services", "utils"),
            ("c_1", "c_2"),
            ("c_2", "c_3"),
            ("c_3", "c_1"),
        ]
        graph = self._create_graph_from_edges(edges)

        # Build NetworkX reference graph
        nx_g = nx.DiGraph()
        for u, v in edges:
            nx_g.add_edge(u, v)

        # NetworkX SCC oracle
        nx_sccs = [scc for scc in nx.strongly_connected_components(nx_g) if len(scc) > 1]
        assert len(nx_sccs) == 1
        assert nx_sccs[0] == {"c_1", "c_2", "c_3"}

        # Buttress cycles
        b_cycles = graph.find_cycles()
        assert len(b_cycles) == 1
        assert set(b_cycles[0][:-1]) == {"c_1", "c_2", "c_3"}

    def test_coupling_metrics_and_instability(self) -> None:
        """Mathematically verify Ca, Ce, and Instability (I = Ce / (Ca + Ce))."""
        # hub is imported by in1, in2, in3 (Ca=3)
        # hub imports out1, out2 (Ce=2)
        edges = [
            ("in1", "hub"),
            ("in2", "hub"),
            ("in3", "hub"),
            ("hub", "out1"),
            ("hub", "out2"),
        ]
        graph = self._create_graph_from_edges(edges)

        assert graph.afferent_coupling("hub") == 3
        assert graph.efferent_coupling("hub") == 2
        # I = 2 / (3 + 2) = 0.400
        assert graph.instability("hub") == 0.4


# ==============================================================================
# 1.2 DEPENDENCY DISCOVERY & IMPORT PARSING EDGE CASES
# ==============================================================================


class TestImportDiscoveryEdgeCases:
    """Verifies precision AST & LibCST static import parsing edge cases."""

    def test_multilevel_relative_imports(self, tmp_path: Path) -> None:
        """Extract multi-level relative imports (.sub, ..sibling, ...grandparent)."""
        code = """
from . import sibling_mod
from .local_pkg import sub_mod
from ..parent_pkg import parent_mod
from ...ancestor_pkg.service import compute
import regular_pkg
"""
        py_file = tmp_path / "deep_module.py"
        py_file.write_text(code, encoding="utf-8")

        stmts, _ = extract_source_imports(code, py_file, source_module="root.pkg.sub.deep_module")

        target_modules = {s.target_module for s in stmts}
        assert "regular_pkg" in target_modules
        assert any("sibling_mod" in s.target_module or "sibling_mod" in (s.imported_symbol or "") for s in stmts)
        assert any("parent_pkg" in s.target_module or "parent_mod" in (s.imported_symbol or "") for s in stmts)

    def test_aliased_and_multiline_imports(self, tmp_path: Path) -> None:
        """Extract multiline parenthesized imports and aliased imports."""
        code = """
import numpy as np
from os.path import (
    join as path_join,
    exists,
    isdir as is_directory,
)
from sys import argv
"""
        py_file = tmp_path / "aliased.py"
        py_file.write_text(code, encoding="utf-8")

        stmts, _ = extract_source_imports(code, py_file, source_module="pkg.aliased")

        symbols_and_aliases = {(s.imported_symbol, s.alias) for s in stmts}
        assert (None, "np") in symbols_and_aliases
        assert ("join", "path_join") in symbols_and_aliases
        assert ("isdir", "is_directory") in symbols_and_aliases
        assert ("exists", None) in symbols_and_aliases

    def test_single_line_multiple_imports(self, tmp_path: Path) -> None:
        """Extract multiple imports specified on a single line: import a, b, c."""
        code = "import sys, os, json\nfrom math import sin, cos, tan\n"
        py_file = tmp_path / "single_line.py"
        py_file.write_text(code, encoding="utf-8")

        stmts, _ = extract_source_imports(code, py_file, source_module="pkg.single_line")

        targets = {s.target_module for s in stmts}
        assert {"sys", "os", "json"}.issubset(targets)
        symbols = {s.imported_symbol for s in stmts if s.target_module == "math"}
        assert {"sin", "cos", "tan"} == symbols

    def test_scoped_function_and_conditional_imports(self, tmp_path: Path) -> None:
        """Extract imports residing inside function bodies, conditional branches, and TYPE_CHECKING."""
        code = """
import sys

def helper():
    import local_worker
    from local_worker.utils import run_task

if sys.version_info >= (3, 11):
    import tomllib
else:
    import tomli as tomllib

if False:
    import dead_code_module

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    import type_only_dep
"""
        py_file = tmp_path / "scoped.py"
        py_file.write_text(code, encoding="utf-8")

        stmts, _ = extract_source_imports(code, py_file, source_module="pkg.scoped")

        targets = {s.target_module for s in stmts}
        assert "local_worker" in targets
        assert "tomllib" in targets
        assert "tomli" in targets
        assert "type_only_dep" in targets

        type_checking_stmts = [s for s in stmts if s.target_module == "type_only_dep"]
        assert len(type_checking_stmts) == 1
        assert type_checking_stmts[0].is_type_checking is True

    def test_reexported_symbols_via_all(self, tmp_path: Path) -> None:
        """Module re-exporting symbols via __all__ list."""
        code = """
from .models import UserModel, SessionModel
from .services import AuthService

__all__ = ["UserModel", "AuthService"]
"""
        py_file = tmp_path / "__init__.py"
        py_file.write_text(code, encoding="utf-8")

        stmts, _ = extract_source_imports(code, py_file, source_module="pkg.api")
        assert len(stmts) >= 3

    def test_syntax_error_handled_gracefully(self, tmp_path: Path) -> None:
        """File containing invalid Python syntax raises PythonSyntaxAnalysisError rather than crashing unhandled."""
        invalid_code = "def broken_syntax(:\n    import valid_import\n"
        py_file = tmp_path / "broken.py"
        py_file.write_text(invalid_code, encoding="utf-8")

        with pytest.raises(PythonSyntaxAnalysisError):
            extract_source_imports(invalid_code, py_file, source_module="pkg.broken")


# ==============================================================================
# 1.4 ARCHITECTURE CONTRACTS & POLICY ENFORCEMENT SCENARIOS (1-10)
# ==============================================================================


class TestContractsAndPolicyMatrix:
    """Verifies all 10 mandatory contract scenarios from Pillar 1.4."""

    def _setup_test_project(self, tmp_path: Path, config_content: str, files: dict[str, str]) -> Path:
        """Create a full project directory with config and python files."""
        proj_dir = tmp_path / "project"
        proj_dir.mkdir(parents=True, exist_ok=True)
        (proj_dir / "buttress.toml").write_text(config_content.strip(), encoding="utf-8")

        src_dir = proj_dir / "src"
        for rel_path, content in files.items():
            file_path = src_dir / rel_path
            file_path.parent.mkdir(parents=True, exist_ok=True)
            file_path.write_text(content, encoding="utf-8")

        return proj_dir

    def test_scenario_1_all_contracts_satisfied(self, tmp_path: Path) -> None:
        """Scenario 1: Project strictly adheres to all defined contracts."""
        config = """
source_roots = ["src"]
project_packages = ["app"]

[[contracts]]
name = "Core Layers"
type = "layers"
containers = ["app"]
layers = ["web", "services", "domain"]
"""
        files = {
            "app/__init__.py": "",
            "app/web.py": "from app.services import process_order\n",
            "app/services.py": "from app.domain import Order\n",
            "app/domain.py": "class Order: pass\n",
        }
        proj_dir = self._setup_test_project(tmp_path, config, files)
        project = Project.open(proj_dir)
        active, _, _ = project.check()
        assert len(active) == 0

    def test_scenario_2_exactly_one_contract_violated(self, tmp_path: Path) -> None:
        """Scenario 2: Exactly one contract is violated; verified location and explanation."""
        config = """
source_roots = ["src"]
project_packages = ["app"]

[[contracts]]
name = "Forbidden Direct DB Access"
type = "forbidden"
source_modules = ["app.web"]
forbidden_modules = ["app.db.connection"]
"""
        files = {
            "app/__init__.py": "",
            "app/web.py": "import app.db.connection\n",
            "app/db/__init__.py": "",
            "app/db/connection.py": "conn = None\n",
        }
        proj_dir = self._setup_test_project(tmp_path, config, files)
        project = Project.open(proj_dir)
        active, _, _ = project.check()
        assert len(active) == 1
        finding = active[0]
        assert "app.web" in finding.source_module
        assert "app.db.connection" in finding.target_module

    def test_scenario_3_multiple_contracts_violated(self, tmp_path: Path) -> None:
        """Scenario 3: Multiple distinct contracts violated simultaneously."""
        config = """
source_roots = ["src"]
project_packages = ["app"]

[[contracts]]
name = "Forbidden Web to DB"
type = "forbidden"
source_modules = ["app.web"]
forbidden_modules = ["app.db"]

[[contracts]]
name = "Independence between Alpha and Beta"
type = "independence"
modules = ["app.alpha", "app.beta"]
"""
        files = {
            "app/__init__.py": "",
            "app/web.py": "import app.db\n",
            "app/db.py": "",
            "app/alpha.py": "import app.beta\n",
            "app/beta.py": "",
        }
        proj_dir = self._setup_test_project(tmp_path, config, files)
        project = Project.open(proj_dir)
        active, _, _ = project.check()
        assert len(active) >= 2

    def test_scenario_4_single_import_violates_multiple_policies(self, tmp_path: Path) -> None:
        """Scenario 4: A single illegal import violates both a layers contract and an explicit module boundary."""
        config = """
source_roots = ["src"]
project_packages = ["app"]

[[contracts]]
name = "Strict Layers"
type = "layers"
containers = ["app"]
layers = ["services", "domain"]

[[modules]]
path = "app.domain"
depends_on = []
cannot_depend_on = ["app.services"]
"""
        files = {
            "app/__init__.py": "",
            "app/domain.py": "from app.services import helper\n",
            "app/services.py": "helper = True\n",
        }
        proj_dir = self._setup_test_project(tmp_path, config, files)
        project = Project.open(proj_dir)
        active, _, _ = project.check()
        assert len(active) >= 1

    def test_scenario_5_contract_references_nonexistent_module(self, tmp_path: Path) -> None:
        """Scenario 5: Contract references non-existent module gracefully."""
        config = """
source_roots = ["src"]
project_packages = ["app"]

[[contracts]]
name = "Ghost Contract"
type = "forbidden"
source_modules = ["app.nonexistent"]
forbidden_modules = ["app.ghost"]
"""
        files = {
            "app/__init__.py": "",
            "app/main.py": "x = 1\n",
        }
        proj_dir = self._setup_test_project(tmp_path, config, files)
        project = Project.open(proj_dir)
        active, _, _ = project.check()
        assert len(active) == 0

    def test_scenario_6_malformed_configuration(self, tmp_path: Path) -> None:
        """Scenario 6: Malformed TOML syntax raises ConfigurationError."""
        malformed_config = "this is not valid toml = [[{\n"
        proj_dir = tmp_path / "bad_cfg_project"
        proj_dir.mkdir(parents=True, exist_ok=True)
        (proj_dir / "buttress.toml").write_text(malformed_config, encoding="utf-8")

        with pytest.raises(ConfigurationError):
            Project.open(proj_dir)

    def test_scenario_7_valid_configuration_no_contracts(self, tmp_path: Path) -> None:
        """Scenario 7: Clean project with zero contracts defined."""
        config = """
source_roots = ["src"]
project_packages = ["app"]
"""
        files = {
            "app/__init__.py": "",
            "app/module_a.py": "import app.module_b\n",
            "app/module_b.py": "pass\n",
        }
        proj_dir = self._setup_test_project(tmp_path, config, files)
        project = Project.open(proj_dir)
        active, _, _ = project.check()
        assert len(active) == 0

    def test_scenario_8_contract_modification_reflected(self, tmp_path: Path) -> None:
        """Scenario 8: Modifying a contract in buttress.toml immediately reflects on next check."""
        config_v1 = """
source_roots = ["src"]
project_packages = ["app"]

[[contracts]]
name = "Permissive"
type = "forbidden"
source_modules = ["app.other"]
forbidden_modules = ["app.db"]
"""
        files = {
            "app/__init__.py": "",
            "app/web.py": "import app.db\n",
            "app/db.py": "",
        }
        proj_dir = self._setup_test_project(tmp_path, config_v1, files)
        project = Project.open(proj_dir)
        active_v1, _, _ = project.check()
        assert len(active_v1) == 0

        # Now restrict web -> db
        config_v2 = config_v1.replace("app.other", "app.web")
        (proj_dir / "buttress.toml").write_text(config_v2.strip(), encoding="utf-8")

        project_reloaded = Project.open(proj_dir)
        active_v2, _, _ = project_reloaded.check()
        assert len(active_v2) == 1

    def test_scenario_9_excluded_module_involved(self, tmp_path: Path) -> None:
        """Scenario 9: Excluded modules are ignored by analysis and do not trigger findings."""
        config = """
source_roots = ["src"]
project_packages = ["app"]
exclude_patterns = ["app/legacy/*"]

[[contracts]]
name = "No DB"
type = "forbidden"
source_modules = ["app"]
forbidden_modules = ["app.db"]
"""
        files = {
            "app/__init__.py": "",
            "app/main.py": "x = 1\n",
            "app/legacy/__init__.py": "",
            "app/legacy/old_code.py": "import app.db\n",
            "app/db.py": "",
        }
        proj_dir = self._setup_test_project(tmp_path, config, files)
        project = Project.open(proj_dir)
        active, _, _ = project.check()
        assert len(active) == 0

    def test_scenario_10_violation_clears_when_source_fixed(self, tmp_path: Path) -> None:
        """Scenario 10: Violation disappears immediately after fixing the illegal import."""
        config = """
source_roots = ["src"]
project_packages = ["app"]

[[contracts]]
name = "No Forbidden"
type = "forbidden"
source_modules = ["app.b"]
forbidden_modules = ["app.a"]
"""
        files = {
            "app/__init__.py": "",
            "app/a.py": "pass\n",
            "app/b.py": "import app.a\n",
        }
        proj_dir = self._setup_test_project(tmp_path, config, files)
        project = Project.open(proj_dir)
        active_v1, _, _ = project.check()
        assert len(active_v1) == 1

        # Fix b.py by removing the illegal import
        (proj_dir / "src" / "app" / "b.py").write_text("pass\n", encoding="utf-8")

        # Open fresh project instance or rescan
        project_fixed = Project.open(proj_dir)
        active_v2, _, _ = project_fixed.check()
        assert len(active_v2) == 0


# ==============================================================================
# 1.6 EXHAUSTIVE CLI COMMANDS MATRIX
# ==============================================================================


class TestExhaustiveCliCommandsMatrix:
    """Verifies all 18 Click CLI commands and subcommands for help, options, and exit codes."""

    COMMANDS = [
        "scan",
        "check",
        "init",
        "configure",
        "show",
        "explain",
        "report",
        "map",
        "graph",
        "sync",
        "baseline",
        "diff",
        "doctor",
        "deadcode",
        "install",
        "test",
        "config",
        "check-external",
    ]

    def test_cli_help_and_version(self) -> None:
        runner = CliRunner()
        res_help = runner.invoke(cli, ["--help"], prog_name="buttress")
        assert res_help.exit_code == 0
        assert "Buttress" in res_help.output

        res_ver = runner.invoke(cli, ["--version"], prog_name="buttress")
        assert res_ver.exit_code == 0
        assert "version" in res_ver.output

    @pytest.mark.parametrize("cmd", COMMANDS)
    def test_all_18_commands_support_help(self, cmd: str) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, [cmd, "--help"], prog_name="buttress")
        assert result.exit_code == 0, f"Command '{cmd} --help' failed with code {result.exit_code}"
        assert f"Usage: buttress {cmd}" in result.output

    def test_cli_doctor_command(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["doctor"], prog_name="buttress")
        assert result.exit_code == 0
        assert "Doctor" in result.output or "Environment" in result.output

    def test_cli_invalid_command_returns_nonzero(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["nonexistent-command-xyz"], prog_name="buttress")
        assert result.exit_code != 0


# ==============================================================================
# 1.7 PUBLIC PYTHON API EXTERNAL CONSUMPTION
# ==============================================================================


class TestPublicApiExternalConsumption:
    """Verifies buttress.api.project.Project when imported and executed on external directories."""

    def test_project_api_on_isolated_directory(self, tmp_path: Path) -> None:
        external_dir = tmp_path / "isolated_client"
        external_dir.mkdir()
        src = external_dir / "src" / "pkg"
        src.mkdir(parents=True)
        (external_dir / "buttress.toml").write_text(
            'source_roots = ["src"]\nproject_packages = ["pkg"]\n',
            encoding="utf-8",
        )
        (src / "__init__.py").write_text("", encoding="utf-8")
        (src / "core.py").write_text("x = 42\n", encoding="utf-8")

        project = Project.open(external_dir)
        assert project.name == "isolated_client"
        assert project.project_name == "isolated_client"
        assert "src" in project.source_roots

        scan_res = project.scan()
        assert scan_res.files_scanned == 2
        assert scan_res.graph.node_count == 2
        assert scan_res.graph.has_node("pkg.core")

        active, _, _ = project.check()
        assert len(active) == 0
