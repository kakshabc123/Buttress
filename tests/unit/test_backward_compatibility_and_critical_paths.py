"""Backward compatibility and critical-path failure tests."""

from __future__ import annotations

import json
from pathlib import Path

from buttress.api import Project, check_project, scan_project
from buttress.server.api.handlers import register_api_routes
from buttress.server.router import Request, Router


def _create_sample_project(root: Path, use_pyproject: bool = False) -> Path:
    pkg = root / "src" / "sample_app"
    (pkg / "api").mkdir(parents=True, exist_ok=True)
    (pkg / "core").mkdir(parents=True, exist_ok=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "core" / "__init__.py").write_text("VALUE = 1\n", encoding="utf-8")
    (pkg / "api" / "__init__.py").write_text("from sample_app.core import VALUE\n", encoding="utf-8")

    contracts_toml = (
        'source_roots = ["src"]\n'
        'project_packages = ["sample_app"]\n\n'
        "[[contracts]]\n"
        'name = "CoreCannotImportAPI"\n'
        'type = "forbidden"\n'
        'source_modules = ["sample_app.core"]\n'
        'forbidden_modules = ["sample_app.api"]\n'
        'severity = "error"\n'
    )
    if use_pyproject:
        body = "[project]\nname = 'sample_app'\nversion = '0.1.0'\n\n[tool.buttress]\n" + contracts_toml
        (root / "pyproject.toml").write_text(body, encoding="utf-8")
    else:
        (root / "buttress.toml").write_text(contracts_toml, encoding="utf-8")
    return root


def test_public_python_api_backward_compatibility_buttress_toml_and_pyproject(tmp_path: Path) -> None:
    """Verify Project.open, scan_project, and check_project work across both config formats."""
    proj_toml = _create_sample_project(tmp_path / "p1", use_pyproject=False)
    proj_py = _create_sample_project(tmp_path / "p2", use_pyproject=True)

    for root in (proj_toml, proj_py):
        project = Project.open(root=root)
        scan = project.scan()
        assert scan.files_scanned == 3
        findings, warnings, _graph = project.check()
        assert findings == []
        assert warnings == []

        standalone_scan = scan_project(root)
        assert standalone_scan.files_scanned == 3
        standalone_res = check_project(root)
        assert standalone_res.passed
        assert standalone_res.active_findings == ()


def test_corrupt_sqlite_cache_recovers_cleanly_on_scan(tmp_path: Path) -> None:
    """Verify corrupt metadata.sqlite3 is recovered transparently without failing scans."""
    root = _create_sample_project(tmp_path)
    cache_dir = root / ".buttress" / "cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    (cache_dir / "metadata.sqlite3").write_bytes(b"NOT A VALID SQLITE DATABASE HEADER")

    project = Project.open(root=root)
    scan = project.scan()
    assert scan.files_scanned == 3
    findings, _, _ = project.check()
    assert findings == []


def test_server_remediation_history_surfaces_corrupt_history_as_500(tmp_path: Path) -> None:
    """Verify REST API surfaces corrupt remediation history instead of returning empty list."""
    root = _create_sample_project(tmp_path)
    hist_file = root / ".buttress" / "remediation_history.json"
    hist_file.parent.mkdir(parents=True, exist_ok=True)
    hist_file.write_text("{corrupt json", encoding="utf-8")

    project = Project.open(root=root)
    router = Router()
    register_api_routes(router, project)
    res = router.dispatch(
        Request(method="GET", path="/api/v1/remediations/history", query_params={}, headers={}, body_bytes=b"")
    )
    assert res.status_code == 500
    payload = json.loads(res.body.decode("utf-8"))
    assert "Failed to fetch remediation history" in payload["error"]["message"]
