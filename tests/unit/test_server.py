"""Unit and integration tests for Buttress local HTTP API server and security controls."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path

import pytest

from buttress.api.project import Project
from buttress.server.security import is_loopback_host, validate_origin
from buttress.server.server import ButtressServer


@pytest.fixture(scope="module")
def running_server(tmp_path_factory: pytest.TempPathFactory) -> tuple[ButtressServer, str]:
    """Start ButtressServer in a background thread for testing against current project."""
    project_root = Path.cwd().resolve()
    cfg_existed = (project_root / "buttress.toml").exists()
    project = Project.open(root=project_root)
    server = ButtressServer(project=project, host="127.0.0.1", port=0)
    url = server.start_background()
    yield server, url
    server.stop()
    if not cfg_existed and (project_root / "buttress.toml").exists():
        try:
            (project_root / "buttress.toml").unlink()
        except OSError:
            pass


class TestServerSecurity:
    """Tests for loopback binding and security validation."""

    def test_loopback_host_validation(self) -> None:
        assert is_loopback_host("127.0.0.1") is True
        assert is_loopback_host("localhost") is True
        assert is_loopback_host("::1") is True
        assert is_loopback_host("192.168.1.5") is False
        assert is_loopback_host("example.com") is False
        assert is_loopback_host("") is False

    def test_origin_validation(self) -> None:
        # Same-origin (no Origin header) allowed
        assert validate_origin(None, "127.0.0.1", 8765) is True

        # Valid loopback origins
        assert validate_origin("http://127.0.0.1:8765", "127.0.0.1", 8765) is True
        assert validate_origin("http://localhost:8765", "localhost", 8765) is True

        # Malicious external origin rejected
        assert validate_origin("https://evil-attacker.com", "127.0.0.1", 8765) is False
        assert validate_origin("http://192.168.1.100:8765", "127.0.0.1", 8765) is False

        # Wrong port rejected
        assert validate_origin("http://127.0.0.1:9999", "127.0.0.1", 8765) is False


class TestServerEndpoints:
    """Tests for static file serving and REST API endpoints."""

    def test_serve_index_html(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(base_url)
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            content = resp.read().decode("utf-8")
            assert "<title>Buttress | Architecture Governance</title>" in content
            assert resp.headers.get("Content-Type", "").startswith("text/html")

    def test_serve_static_css(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}css/tokens.css")
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            content = resp.read().decode("utf-8")
            assert "--bg-canvas" in content
            assert resp.headers.get("Content-Type", "").startswith("text/css")

    def test_api_get_project(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}api/v1/project")
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert data["project_name"] == "buttress"
            assert data["total_modules"] > 0
            assert "buttress" in data["packages"]
            assert data["cycles_count"] == 0

    def test_api_post_scan(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}api/v1/scan", data=b"", method="POST")
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert data["status"] == "success"
            assert data["total_modules"] > 0

    def test_api_get_graph(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}api/v1/graph")
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "nodes" in data
            assert "edges" in data
            assert len(data["nodes"]) > 0

    def test_api_get_module_details(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        mod_id = "buttress.domain.graph"
        req = urllib.request.Request(f"{base_url}api/v1/modules/{mod_id}")
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert data["module_id"] == mod_id
            assert "direct_imports" in data
            assert "direct_dependents" in data

    def test_api_get_cycles(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}api/v1/cycles")
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "cycles" in data
            assert data["count"] == 0

    def test_api_get_contracts(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}api/v1/contracts")
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "contracts" in data

    def test_api_post_check(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}api/v1/check", data=b"", method="POST")
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "passed" in data
            assert data["active_count"] == 0

    def test_api_get_health(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}api/v1/health")
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "package_instability" in data
            assert "cycle_density" in data
            assert data["cycle_density"] == 0.0

    def test_api_get_reports_export(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        for fmt in ("json", "dot", "mermaid", "plain"):
            req = urllib.request.Request(f"{base_url}api/v1/reports/export?format={fmt}")
            with urllib.request.urlopen(req) as resp:
                assert resp.status == 200
                content = resp.read().decode("utf-8")
                assert len(content) > 0

    def test_path_traversal_forbidden(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}../../pyproject.toml")
        try:
            with urllib.request.urlopen(req) as resp:
                content = resp.read().decode("utf-8")
                assert "[project]" not in content
        except urllib.error.HTTPError as exc:
            assert exc.code in (403, 404)

    def test_api_contracts_crud(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        # 1. Create a contract via POST
        payload = json.dumps({
            "name": "TestDynamicContract",
            "type": "forbidden",
            "description": "Dynamic testing contract",
            "severity": "warning",
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{base_url}api/v1/contracts",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 201
            data = json.loads(resp.read().decode("utf-8"))
            assert data["status"] == "created"
            assert data["contract"]["name"] == "TestDynamicContract"

        # 2. Verify it is returned by GET /api/v1/contracts
        req_get = urllib.request.Request(f"{base_url}api/v1/contracts")
        with urllib.request.urlopen(req_get) as resp_get:
            assert resp_get.status == 200
            data_get = json.loads(resp_get.read().decode("utf-8"))
            names = [c["name"] for c in data_get["contracts"]]
            assert "TestDynamicContract" in names

        # 3. Delete it via DELETE
        req_del = urllib.request.Request(
            f"{base_url}api/v1/contracts/TestDynamicContract",
            method="DELETE",
        )
        with urllib.request.urlopen(req_del) as resp_del:
            assert resp_del.status == 200
            data_del = json.loads(resp_del.read().decode("utf-8"))
            assert data_del["status"] == "deleted"

    def test_api_method_not_allowed(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        # PUT /api/v1/project is not allowed (only GET is supported)
        req = urllib.request.Request(f"{base_url}api/v1/project", data=b"{}", method="PUT")
        try:
            with urllib.request.urlopen(req) as resp:
                raise AssertionError(f"Expected 405 Method Not Allowed, got {resp.status}")
        except urllib.error.HTTPError as exc:
            assert exc.code == 405
            data = json.loads(exc.read().decode("utf-8"))
            assert data["error"]["code"] == "METHOD_NOT_ALLOWED"

    def test_api_trailing_slash_normalization(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        # Trailing slash should match normalized route
        req = urllib.request.Request(f"{base_url}api/v1/project/")
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "project_name" in data

    def test_static_encoded_traversal_rejection(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}%2e%2e/%2e%2e/pyproject.toml")
        try:
            with urllib.request.urlopen(req) as resp:
                content = resp.read().decode("utf-8")
                assert "[project]" not in content
        except urllib.error.HTTPError as exc:
            assert exc.code in (403, 404)

    def test_static_null_byte_rejection(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}index.html%00.png")
        try:
            with urllib.request.urlopen(req):
                raise AssertionError("Expected HTTP error for null byte injection")
        except urllib.error.HTTPError as exc:
            assert exc.code == 400

    def test_api_security_headers_present(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}api/v1/project")
        with urllib.request.urlopen(req) as resp:
            assert resp.headers.get("X-Content-Type-Options") == "nosniff"
            assert resp.headers.get("X-Frame-Options") == "DENY"
            assert resp.headers.get("Referrer-Policy") == "no-referrer"

    def test_api_module_not_found_404(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}api/v1/modules/nonexistent.module.id")
        try:
            with urllib.request.urlopen(req):
                raise AssertionError("Expected 404 for nonexistent module")
        except urllib.error.HTTPError as exc:
            assert exc.code == 404
            data = json.loads(exc.read().decode("utf-8"))
            assert data["error"]["code"] == "NOT_FOUND"

    def test_api_invalid_content_length(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(
            f"{base_url}api/v1/check",
            data=b"{}",
            headers={"Content-Length": "not-a-number"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req):
                raise AssertionError("Expected 400 for invalid Content-Length")
        except urllib.error.HTTPError as exc:
            assert exc.code == 400
            data = json.loads(exc.read().decode("utf-8"))
            assert data["error"]["code"] == "BAD_REQUEST"

    def test_api_put_contract(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        payload = json.dumps({
            "name": "PutContractTest",
            "type": "forbidden",
            "description": "Updated via PUT",
            "severity": "info",
        }).encode("utf-8")
        req = urllib.request.Request(
            f"{base_url}api/v1/contracts/PutContractTest",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="PUT",
        )
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert data["status"] == "updated"
            assert data["contract"]["name"] == "PutContractTest"

        # Fetch single contract via GET
        req_get = urllib.request.Request(f"{base_url}api/v1/contracts/PutContractTest")
        with urllib.request.urlopen(req_get) as resp_get:
            assert resp_get.status == 200
            data_get = json.loads(resp_get.read().decode("utf-8"))
            assert data_get["name"] == "PutContractTest"

        # Clean up
        req_del = urllib.request.Request(f"{base_url}api/v1/contracts/PutContractTest", method="DELETE")
        with urllib.request.urlopen(req_del) as resp_del:
            assert resp_del.status == 200

    def test_api_get_single_contract_not_found(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}api/v1/contracts/NonExistentContractName")
        try:
            with urllib.request.urlopen(req):
                raise AssertionError("Expected 404 for nonexistent contract")
        except urllib.error.HTTPError as exc:
            assert exc.code == 404
            data = json.loads(exc.read().decode("utf-8"))
            assert data["error"]["code"] == "NOT_FOUND"

    def test_api_remediations_endpoints(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        # 1. Rules list
        req_rules = urllib.request.Request(f"{base_url}api/v1/remediations/rules")
        with urllib.request.urlopen(req_rules) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "rules" in data
            assert data["count"] >= 5

        # 2. Plan evaluation
        req_plan = urllib.request.Request(f"{base_url}api/v1/remediations/plan")
        with urllib.request.urlopen(req_plan) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "proposals" in data

        # 3. History
        req_hist = urllib.request.Request(f"{base_url}api/v1/remediations/history")
        with urllib.request.urlopen(req_hist) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "transactions" in data

        # 4. Undo without tx_id should return 400
        req_undo = urllib.request.Request(
            f"{base_url}api/v1/remediations/undo",
            data=b"{}",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req_undo):
                raise AssertionError("Expected 400 for undo without tx_id")
        except urllib.error.HTTPError as exc:
            assert exc.code == 400
            data = json.loads(exc.read().decode("utf-8"))
            assert data["error"]["code"] == "BAD_REQUEST"

        # 5. Undo with non-object JSON body should return 400
        req_undo_invalid = urllib.request.Request(
            f"{base_url}api/v1/remediations/undo",
            data=b"[\"invalid_array\"]",
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req_undo_invalid):
                raise AssertionError("Expected 400 for undo with non-object body")
        except urllib.error.HTTPError as exc:
            assert exc.code == 400
            data = json.loads(exc.read().decode("utf-8"))
            assert data["error"]["code"] == "BAD_REQUEST"
            assert "JSON object" in data["error"]["message"]

    def test_api_baseline_and_sync_and_impact(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        # Baseline
        req_bl = urllib.request.Request(f"{base_url}api/v1/baseline")
        with urllib.request.urlopen(req_bl) as resp:
            assert resp.status == 200

        # Baseline diff
        req_diff = urllib.request.Request(f"{base_url}api/v1/baseline/diff")
        with urllib.request.urlopen(req_diff) as resp:
            assert resp.status == 200

        # Sync preview
        req_sync = urllib.request.Request(f"{base_url}api/v1/sync/preview")
        with urllib.request.urlopen(req_sync) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "proposals" in data

        # Test impact
        req_impact = urllib.request.Request(f"{base_url}api/v1/test-impact")
        with urllib.request.urlopen(req_impact) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "is_git" in data

    def test_api_oversized_payload_rejected(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        # Craft an HTTP request declaring a Content-Length exceeding the 10MB limit
        req = urllib.request.Request(
            f"{base_url}api/v1/contracts",
            data=b"{}",
            headers={"Content-Length": str(15 * 1024 * 1024), "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req):
                raise AssertionError("Expected 413 for oversized request payload")
        except urllib.error.HTTPError as exc:
            assert exc.code == 413
            data = json.loads(exc.read().decode("utf-8"))
            assert data["error"]["code"] == "PAYLOAD_TOO_LARGE"

    def test_api_contracts_audit_and_external_dependencies(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server

        # 1. Audit contracts endpoint
        req_audit = urllib.request.Request(f"{base_url}api/v1/contracts/audit")
        with urllib.request.urlopen(req_audit) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "conflicts" in data
            assert "ineffective" in data
            assert "healthy" in data

        # 2. External dependencies endpoint
        req_ext = urllib.request.Request(f"{base_url}api/v1/dependencies/external")
        with urllib.request.urlopen(req_ext) as resp:
            assert resp.status == 200
            data = json.loads(resp.read().decode("utf-8"))
            assert "declared_dependencies" in data
            assert "used_external_modules" in data
            assert "status" in data



