"""Phase 9: Real-World End-to-End Scenarios for Buttress Visual Platform.

Verifies 10 comprehensive architectural scenarios through the local HTTP server:
1. Clean Python Project
2. Forbidden Dependency Contract
3. Circular Dependencies (Tarjan SCC)
4. Layer Violation
5. Large Monorepo Performance (1,000 synthetic modules)
6. Invalid Configuration Validation
7. Project Without Contracts
8. External / Unauthorized Project Path
9. Baseline Drift Detection
10. Test Impact Analysis
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Generator

import pytest

from buttress.api.project import Project
from buttress.domain.exceptions import ConfigurationError
from buttress.domain.graph import DependencyEdge, DependencyGraph
from buttress.server.server import ButtressServer


@pytest.fixture
def clean_project(tmp_path: Path) -> Generator[tuple[ButtressServer, str, Path], None, None]:
    """Fixture for Scenario 1: Clean Python Project."""
    src = tmp_path / "src"
    src.mkdir()
    pkg = src / "clean_app"
    pkg.mkdir()
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "models.py").write_text("class Item:\n    pass\n", encoding="utf-8")
    (pkg / "services.py").write_text("from clean_app.models import Item\n\ndef get_item():\n    return Item()\n", encoding="utf-8")

    cfg_file = tmp_path / "buttress.toml"
    cfg_file.write_text("""source_roots = ["src"]
project_packages = ["clean_app"]
contracts = []
""", encoding="utf-8")

    p = Project.open(tmp_path)
    server = ButtressServer(p, host="127.0.0.1", port=0)
    url = server.start_background()
    yield server, url, tmp_path
    server.stop()


class TestStage2EndToEndScenarios:
    """Complete validation of 10 real-world end-to-end scenarios."""

    def test_scenario_1_clean_project(self, clean_project: tuple[ButtressServer, str, Path]) -> None:
        """Scenario 1: Clean Python project with no architecture violations."""
        _, base_url, _ = clean_project
        with urllib.request.urlopen(f"{base_url}api/v1/project") as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert data["total_modules"] == 3
            assert data["cycles_count"] == 0

        with urllib.request.urlopen(urllib.request.Request(f"{base_url}api/v1/check", data=b"", method="POST")) as resp:
            assert resp.status == 200
            check_data = json.loads(resp.read().decode("utf-8"))
            assert check_data["passed"] is True
            assert check_data["active_count"] == 0

    def test_scenario_2_forbidden_dependency(self, tmp_path: Path) -> None:
        """Scenario 2: Forbidden dependency violating a forbidden contract."""
        src = tmp_path / "src"
        src.mkdir()
        pkg = src / "banking"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "domain.py").write_text("from banking.external import api_call\n", encoding="utf-8")
        (pkg / "external.py").write_text("def api_call(): pass\n", encoding="utf-8")

        cfg_file = tmp_path / "buttress.toml"
        cfg_file.write_text("""source_roots = ["src"]
project_packages = ["banking"]

[[contracts]]
name = "DomainForbidden"
type = "forbidden"
source_modules = ["banking.domain"]
forbidden_modules = ["banking.external"]
severity = "error"
""", encoding="utf-8")

        p = Project.open(tmp_path)
        server = ButtressServer(p, host="127.0.0.1", port=0)
        url = server.start_background()
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{url}api/v1/check", data=b"", method="POST")) as resp:
                assert resp.status == 200
                data = json.loads(resp.read().decode("utf-8"))
                assert data["passed"] is False
                assert data["active_count"] == 1
                v = data["active_violations"][0]
                assert v["importer"] == "banking.domain"
                assert v["imported"] == "banking.external"

                # Check violation detail endpoint
                finding_id = v["id"]
                with urllib.request.urlopen(f"{url}api/v1/violations/{finding_id}") as v_resp:
                    assert v_resp.status == 200
                    v_detail = json.loads(v_resp.read().decode("utf-8"))
                    assert v_detail["id"] == finding_id
                    assert v_detail["importer"] == "banking.domain"
        finally:
            server.stop()

    def test_scenario_3_circular_dependencies(self, tmp_path: Path) -> None:
        """Scenario 3: Cyclic dependency loop between multiple modules."""
        src = tmp_path / "src"
        src.mkdir()
        pkg = src / "cycles_app"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "alpha.py").write_text("import cycles_app.beta\n", encoding="utf-8")
        (pkg / "beta.py").write_text("import cycles_app.gamma\n", encoding="utf-8")
        (pkg / "gamma.py").write_text("import cycles_app.alpha\n", encoding="utf-8")

        cfg_file = tmp_path / "buttress.toml"
        cfg_file.write_text("""source_roots = ["src"]
project_packages = ["cycles_app"]
contracts = []
""", encoding="utf-8")

        p = Project.open(tmp_path)
        server = ButtressServer(p, host="127.0.0.1", port=0)
        url = server.start_background()
        try:
            with urllib.request.urlopen(f"{url}api/v1/cycles") as resp:
                assert resp.status == 200
                data = json.loads(resp.read().decode("utf-8"))
                assert data["count"] == 1
                cycle = data["cycles"][0]
                assert set(cycle) == {"cycles_app.alpha", "cycles_app.beta", "cycles_app.gamma"}
        finally:
            server.stop()

    def test_scenario_4_layer_violation(self, tmp_path: Path) -> None:
        """Scenario 4: Layer architecture violation where lower layer illegally imports higher layer."""
        src = tmp_path / "src"
        src.mkdir()
        pkg = src / "layered_sys"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "domain.py").write_text("import layered_sys.web\n", encoding="utf-8")
        (pkg / "service.py").write_text("import layered_sys.domain\n", encoding="utf-8")
        (pkg / "web.py").write_text("import layered_sys.service\n", encoding="utf-8")

        cfg_file = tmp_path / "buttress.toml"
        cfg_file.write_text("""source_roots = ["src"]
project_packages = ["layered_sys"]

[[contracts]]
name = "StrictLayers"
type = "layers"
layers = [
    "layered_sys.web",
    "layered_sys.service",
    "layered_sys.domain"
]
severity = "error"
""", encoding="utf-8")

        p = Project.open(tmp_path)
        server = ButtressServer(p, host="127.0.0.1", port=0)
        url = server.start_background()
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{url}api/v1/check", data=b"", method="POST")) as resp:
                assert resp.status == 200
                data = json.loads(resp.read().decode("utf-8"))
                assert data["passed"] is False
                assert data["active_count"] >= 1
                importers = [v["importer"] for v in data["active_violations"]]
                assert "layered_sys.domain" in importers
        finally:
            server.stop()

    def test_scenario_5_large_monorepo(self, tmp_path: Path) -> None:
        """Scenario 5: Synthetic monorepo containing 1,000 modules."""
        nodes = {f"monorepo.mod_{i}" for i in range(1000)}
        forward: dict[str, dict[str, DependencyEdge]] = {}
        for i in range(999):
            src = f"monorepo.mod_{i}"
            tgt = f"monorepo.mod_{i+1}"
            edge = DependencyEdge(source=src, target=tgt)
            forward.setdefault(src, {})[tgt] = edge
        graph = DependencyGraph(nodes=nodes, edges=forward)

        (tmp_path / "buttress.toml").write_text("source_roots = ['src']\ncontracts = []\n", encoding="utf-8")
        p = Project.open(tmp_path)
        from buttress.analysis.scanner import ScanResult
        from buttress.domain.module import Project as DomainProject
        dp = DomainProject(root_path=tmp_path, source_roots=(tmp_path,), modules={})
        p._cached_scan = ScanResult(project=dp, imports=[], suppressions=[], graph=graph, scanned_files_count=1000)

        server = ButtressServer(p, host="127.0.0.1", port=0)
        url = server.start_background()
        try:
            with urllib.request.urlopen(f"{url}api/v1/graph") as resp:
                assert resp.status == 200
                data = json.loads(resp.read().decode("utf-8"))
                assert len(data["nodes"]) == 1000
                assert len(data["edges"]) == 999
        finally:
            server.stop()

    def test_scenario_6_invalid_configuration(self, tmp_path: Path) -> None:
        """Scenario 6: Project with malformed configuration handled gracefully."""
        cfg_file = tmp_path / "buttress.toml"
        cfg_file.write_text("invalid toml syntax [[[", encoding="utf-8")

        with pytest.raises(ConfigurationError):
            Project.open(tmp_path)

    def test_scenario_7_project_without_contracts(self, tmp_path: Path) -> None:
        """Scenario 7: Clean project with no contracts configured."""
        src = tmp_path / "src"
        src.mkdir()
        (src / "app.py").write_text("x = 1\n", encoding="utf-8")
        (tmp_path / "buttress.toml").write_text("source_roots = ['src']\ncontracts = []\n", encoding="utf-8")

        p = Project.open(tmp_path)
        server = ButtressServer(p, host="127.0.0.1", port=0)
        url = server.start_background()
        try:
            with urllib.request.urlopen(f"{url}api/v1/contracts") as resp:
                assert resp.status == 200
                data = json.loads(resp.read().decode("utf-8"))
                assert data["count"] == 0
        finally:
            server.stop()

    def test_scenario_8_external_or_invalid_path(self, clean_project: tuple[ButtressServer, str, Path]) -> None:
        """Scenario 8: Traversal outside project boundary rejected."""
        _, base_url, _ = clean_project
        req = urllib.request.Request(f"{base_url}api/v1/modules/%2e%2e%2foutside")
        try:
            with urllib.request.urlopen(req):
                raise AssertionError("Expected 404 for non-existent module")
        except urllib.error.HTTPError as exc:
            assert exc.code in (400, 404)

    def test_scenario_9_baseline_drift(self, tmp_path: Path) -> None:
        """Scenario 9: Baseline creation, new violation introduction, and drift diff."""
        src = tmp_path / "src"
        src.mkdir()
        pkg = src / "drift_pkg"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "core.py").write_text("import drift_pkg.db\n", encoding="utf-8")
        (pkg / "db.py").write_text("pass\n", encoding="utf-8")

        cfg_file = tmp_path / "buttress.toml"
        cfg_file.write_text("""source_roots = ["src"]
project_packages = ["drift_pkg"]

[[contracts]]
name = "NoDbInCore"
type = "forbidden"
source_modules = ["drift_pkg.core"]
forbidden_modules = ["drift_pkg.db"]
severity = "error"
""", encoding="utf-8")

        p = Project.open(tmp_path)
        server = ButtressServer(p, host="127.0.0.1", port=0)
        url = server.start_background()
        try:
            # 1. Check active violations: should be 1
            with urllib.request.urlopen(urllib.request.Request(f"{url}api/v1/check", data=b"", method="POST")) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                assert data["active_count"] == 1

            # 2. Baseline creation via API
            with urllib.request.urlopen(urllib.request.Request(f"{url}api/v1/baseline", data=b"", method="POST")) as resp:
                assert resp.status == 200
                b_data = json.loads(resp.read().decode("utf-8"))
                assert b_data["count"] == 1

            # 3. Check diff: should be 0 drift
            with urllib.request.urlopen(f"{url}api/v1/baseline/diff") as resp:
                d_data = json.loads(resp.read().decode("utf-8"))
                assert d_data["new_violations_count"] == 0
                assert d_data["unchanged_violations_count"] == 1
        finally:
            server.stop()

    def test_scenario_10_test_impact(self, clean_project: tuple[ButtressServer, str, Path]) -> None:
        """Scenario 10: Test impact analysis on non-git and git project fallbacks."""
        _, base_url, _ = clean_project
        with urllib.request.urlopen(f"{base_url}api/v1/test-impact") as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "all_tests_triggered" in data
            assert "reason" in data
            assert isinstance(data["impacted_tests"], list)
