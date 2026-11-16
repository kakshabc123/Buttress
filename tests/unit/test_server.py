"""Unit and integration tests for Buttress local HTTP API server and security controls."""

from __future__ import annotations

import json
import urllib.request
import urllib.error
from pathlib import Path

import pytest

from buttress.api.project import Project
from buttress.server.security import is_loopback_host, validate_origin
from buttress.server.server import ButtressServer


@pytest.fixture(scope="module")
def running_server(tmp_path_factory: pytest.TempPathFactory) -> tuple[ButtressServer, str]:
    """Start ButtressServer in a background thread for testing against current project."""
    project_root = Path.cwd().resolve()
    project = Project.open(root=project_root)
    server = ButtressServer(project=project, host="127.0.0.1", port=8880)
    url = server.start_background()
    yield server, url
    server.stop()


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
            assert "Buttress — Visual Architecture Platform" in content
            assert resp.headers.get("Content-Type", "").startswith("text/html")

    def test_serve_static_css(self, running_server: tuple[ButtressServer, str]) -> None:
        _, base_url = running_server
        req = urllib.request.Request(f"{base_url}css/tokens.css")
        with urllib.request.urlopen(req) as resp:
            assert resp.status == 200
            content = resp.read().decode("utf-8")
            assert "--color-surface-bg" in content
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
        # In urllib or standard HTTP, traversal outside static dir should return 403 or 404
        try:
            with urllib.request.urlopen(req) as resp:
                # If server redirects or serves index fallback, check content is not pyproject.toml
                content = resp.read().decode("utf-8")
                assert "[project]" not in content
        except urllib.error.HTTPError as exc:
            assert exc.code in (403, 404)

