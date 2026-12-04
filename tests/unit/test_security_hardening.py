"""Security hardening and defensive boundary tests for Buttress."""

from __future__ import annotations

import http.client
import json
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import pytest

from buttress.api.project import Project
from buttress.domain.exceptions import ConfigurationError, SecurityTraversalError, VcsError
from buttress.infrastructure.vcs.git_adapter import GitAdapter
from buttress.remediation.models import TransactionRecord
from buttress.remediation.transaction import TransactionManager
from buttress.server.router import Request, Router
from buttress.server.security import validate_host, validate_origin
from buttress.server.server import ButtressServer


@pytest.fixture
def isolated_project(tmp_path: Path) -> Path:
    """Create a minimal valid Python project in a temporary directory."""
    src = tmp_path / "src"
    pkg = src / "sample_app"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "core.py").write_text("VALUE = 1\n", encoding="utf-8")
    (tmp_path / "buttress.toml").write_text(
        'source_roots = ["src"]\nproject_packages = ["sample_app"]\n',
        encoding="utf-8",
    )
    return tmp_path


class TestHostAndCorsSecurity:
    """Tests for DNS rebinding, CSRF Origin validation, CSP headers, and OPTIONS preflight."""

    def test_validate_host_unit(self) -> None:
        assert validate_host(None, 8765) is True
        assert validate_host("127.0.0.1:8765", 8765) is True
        assert validate_host("127.0.0.2:8765", 8765) is True
        assert validate_host("localhost:8765", 8765) is True
        assert validate_host("LOCALHOST:8765", 8765) is True
        assert validate_host("localhost.localdomain:8765", 8765) is True
        assert validate_host("[::1]:8765", 8765) is True
        assert validate_host("[::1]", 8765) is True
        assert validate_host("[0:0:0:0:0:0:0:1]:8765", 8765) is True
        assert validate_host("127.0.0.1", 8765) is True
        assert validate_host("localhost", 8765) is True
        assert validate_host("127.0.0.1:1", 1) is True
        assert validate_host("127.0.0.1:65535", 65535) is True
        assert validate_host("evil-rebind.attacker.test:8765", 8765) is False
        assert validate_host("127.0.0.1:9999", 8765) is False
        assert validate_host("", 8765) is False

    @pytest.mark.parametrize(
        "malformed_host",
        [
            "evil.com@127.0.0.1:8765",
            "user:pass@127.0.0.1:8765",
            "evil@[::1]:8765",
            "127.0.0.1:8765/evil",
            "127.0.0.1:8765?evil=1",
            "127.0.0.1:8765#evil",
            "127.0.0.1:8765;foo=bar",
            "127.0.0.1:8765\\evil",
            "127.0.0.1:8765,evil.com",
            " 127.0.0.1:8765",
            "127.0.0.1:8765 ",
            "127.0.0.1 :8765",
            "127.0.0.1:8765\x00",
            "127.0.0.1:8765\r\n",
            "127.0.0.1:8765\x7f",
            "   ",
            ":8765",
            "[]",
            "[]:8765",
            "localhost.",
            ".localhost",
            "-localhost",
            "localhost-",
            "local..host",
            "127.0.0.1:",
            "127.0.0.1:abc",
            "127.0.0.1:+8765",
            "127.0.0.1:-1",
            "127.0.0.1:0",
            "127.0.0.1:65536",
            "127.0.0.1:8765:8765",
            "[::1]:",
            "[::1]:abc",
            "[::1]:0",
            "[::1]:65536",
            "127.0.0.256:8765",
            "127.0.0.01:8765",
            "127.0.1:8765",
            "8.8.8.8:8765",
            "::1",
            "[::1",
            "::1]",
            "[127.0.0.1]:8765",
            "[localhost]:8765",
            "[::1]extra",
            "[::g]:8765",
            "[::1%eth0]:8765",
            "[2001:db8::1]:8765",
        ],
    )
    def test_validate_host_rejects_malformed_authorities(self, malformed_host: str) -> None:
        assert validate_host(malformed_host, 8765) is False

    def test_validate_host_rejects_overlong_port_strings_without_raising(self) -> None:
        assert validate_host("127.0.0.1:100000", 8765) is False
        assert validate_host("[::1]:100000", 8765) is False
        assert validate_host(f"127.0.0.1:{'1' * 4305}", 8765) is False
        assert validate_host(f"[::1]:{'9' * 4305}", 8765) is False

    def test_validate_origin_matches_configured_http_authority(self) -> None:
        assert validate_origin(None, "127.0.0.1", 8765) is True
        assert validate_origin("http://127.0.0.1:8765", "127.0.0.1", 8765) is True
        assert validate_origin("http://127.0.0.1", "127.0.0.1", 80) is True
        assert validate_origin("http://localhost:8765", "localhost", 8765) is True
        assert validate_origin("http://[::1]:8765", "::1", 8765) is True
        assert (
            validate_origin("http://[0:0:0:0:0:0:0:1]:8765", "::1", 8765) is True
        )

        assert validate_origin("http://localhost:8765", "127.0.0.1", 8765) is False
        assert validate_origin("http://127.0.0.2:8765", "127.0.0.1", 8765) is False
        assert validate_origin("http://127.0.0.1:9999", "127.0.0.1", 8765) is False
        assert validate_origin("http://127.0.0.1", "127.0.0.1", 8765) is False
        assert validate_origin("http://127.0.0.1:8765", "localhost", 8765) is False

    def test_validate_origin_rejects_unsupported_and_malformed_origins(self) -> None:
        for origin in (
            "",
            "null",
            "https://127.0.0.1:8765",
            "ftp://127.0.0.1:8765",
            "http://127.0.0.1:8765/path",
            "http://127.0.0.1:8765?query",
            "http://127.0.0.1:8765#fragment",
            "http://user@127.0.0.1:8765",
            "http://127.0.0.1:not-a-port",
            "http://127.0.0.1:",
            "http://[::1",
            "http://example.com:8765",
            "http://8.8.8.8:8765",
        ):
            assert validate_origin(origin, "127.0.0.1", 8765) is False

    def test_router_does_not_reflect_unvalidated_preflight_origin(self) -> None:
        router = Router()
        request = Request(
            method="OPTIONS",
            path="/api/v1/project",
            query_params={},
            headers={"Origin": "http://127.0.0.2:8765"},
            body_bytes=b"",
        )

        response = router.dispatch(request)

        assert response is not None
        assert response.headers.get("Access-Control-Allow-Origin") is None

    def test_live_http_security_headers_and_rejections(self, isolated_project: Path) -> None:
        project = Project.open(isolated_project)
        server = ButtressServer(project, host="127.0.0.1", port=0)
        url = server.start_background()
        bound_port = urllib.parse.urlparse(url).port
        try:
            # 1. Valid request includes Content-Security-Policy
            with urllib.request.urlopen(f"{url}api/v1/project") as resp:
                assert resp.status == 200
                csp = resp.headers.get("Content-Security-Policy", "")
                assert "default-src 'self'" in csp
                assert "frame-ancestors 'none'" in csp

            trusted_origin = f"http://127.0.0.1:{bound_port}"
            req_good_origin = urllib.request.Request(
                f"{url}api/v1/project",
                headers={"Origin": trusted_origin},
            )
            with urllib.request.urlopen(req_good_origin) as resp:
                assert resp.status == 200

            req_good_referer = urllib.request.Request(
                f"{url}api/v1/project",
                headers={"Referer": f"{trusted_origin}/ui/page"},
            )
            with urllib.request.urlopen(req_good_referer) as resp:
                assert resp.status == 200

            # 2. Untrusted Host header rejected (DNS rebinding guard)
            req_bad_host = urllib.request.Request(
                f"{url}api/v1/project",
                headers={"Host": f"evil.example:{bound_port}"},
            )
            with pytest.raises(urllib.error.HTTPError) as exc_info:
                urllib.request.urlopen(req_bad_host)
            assert exc_info.value.code == 403

            # 3. Untrusted Origin header rejected (CSRF guard)
            req_bad_origin = urllib.request.Request(
                f"{url}api/v1/check",
                data=b"",
                method="POST",
                headers={"Origin": "https://evil.example"},
            )
            with pytest.raises(urllib.error.HTTPError) as exc_info:
                urllib.request.urlopen(req_bad_origin)
            assert exc_info.value.code == 403
            assert exc_info.value.headers.get("Access-Control-Allow-Origin") is None

            req_bad_loopback_origin = urllib.request.Request(
                f"{url}api/v1/project",
                headers={"Origin": f"http://localhost:{bound_port}"},
            )
            with pytest.raises(urllib.error.HTTPError) as exc_info:
                urllib.request.urlopen(req_bad_loopback_origin)
            assert exc_info.value.code == 403

            # 4. OPTIONS preflight reflects only the validated Origin.
            req_options = urllib.request.Request(
                f"{url}api/v1/project",
                method="OPTIONS",
                headers={"Origin": trusted_origin},
            )
            with urllib.request.urlopen(req_options) as resp:
                assert resp.status == 204
                acao = resp.headers.get("Access-Control-Allow-Origin")
                assert acao == trusted_origin
                assert acao != "*"
                assert resp.headers.get("Vary") == "Origin"

            req_bad_options = urllib.request.Request(
                f"{url}api/v1/project",
                method="OPTIONS",
                headers={"Origin": f"http://localhost:{bound_port}"},
            )
            with pytest.raises(urllib.error.HTTPError) as exc_info:
                urllib.request.urlopen(req_bad_options)
            assert exc_info.value.code == 403
            assert exc_info.value.headers.get("Access-Control-Allow-Origin") is None
        finally:
            server.stop()

    def test_live_http_server_rejects_malformed_host_authorities(
        self, isolated_project: Path
    ) -> None:
        project = Project.open(isolated_project)
        server = ButtressServer(project, host="127.0.0.1", port=0)
        url = server.start_background()
        bound_port = urllib.parse.urlparse(url).port
        assert bound_port is not None
        try:
            for malicious_host in (
                f"evil.com@127.0.0.1:{bound_port}",
                f"127.0.0.1:{bound_port}/evil",
                f"127.0.0.1:{bound_port}?evil=1",
                f"127.0.0.1:{bound_port}#evil",
                "127.0.0.1:",
            ):
                conn = http.client.HTTPConnection("127.0.0.1", bound_port, timeout=5)
                try:
                    conn.request("GET", "/api/v1/project", headers={"Host": malicious_host})
                    resp = conn.getresponse()
                    payload = json.loads(resp.read().decode("utf-8"))
                    assert resp.status == 403, f"Expected 403 for Host={malicious_host!r}"
                    assert payload["error"]["code"] == "FORBIDDEN"
                finally:
                    conn.close()

            conn = http.client.HTTPConnection("127.0.0.1", bound_port, timeout=5)
            try:
                conn.request("GET", "/api/v1/project", headers={"Host": f"127.0.0.1:{bound_port}"})
                resp = conn.getresponse()
                resp.read()
                assert resp.status == 200
            finally:
                conn.close()
        finally:
            server.stop()

    def test_external_manifest_path_traversal_and_invalid_remediation_scope(
        self, isolated_project: Path, tmp_path: Path
    ) -> None:
        outside_file = tmp_path.parent / f"outside_manifest_{isolated_project.name}.toml"
        outside_file.write_text("[project]\nname = 'secret'\n", encoding="utf-8")
        try:
            project = Project.open(isolated_project)
            server = ButtressServer(project, host="127.0.0.1", port=0)
            url = server.start_background()
            try:
                req_trav = urllib.request.Request(
                    f"{url}api/v1/dependencies/external?manifest=../../{outside_file.name}"
                )
                with pytest.raises(urllib.error.HTTPError) as exc_info:
                    urllib.request.urlopen(req_trav)
                assert exc_info.value.code == 403

                # Nested -r traversal inside a project-local requirements.txt must also return 403
                outside_req = tmp_path.parent / f"outside_nested_{isolated_project.name}.txt"
                outside_req.write_text("evil-secret-pkg>=1.0\n", encoding="utf-8")
                local_req = isolated_project / "requirements.txt"
                local_req.write_text(f"-r ../{outside_req.name}\n", encoding="utf-8")
                try:
                    req_nested_trav = urllib.request.Request(
                        f"{url}api/v1/dependencies/external?manifest=requirements.txt"
                    )
                    with pytest.raises(urllib.error.HTTPError) as exc_nested:
                        urllib.request.urlopen(req_nested_trav)
                    assert exc_nested.value.code == 403
                finally:
                    if outside_req.exists():
                        outside_req.unlink()
                    if local_req.exists():
                        local_req.unlink()

                req_bad_scope = urllib.request.Request(
                    f"{url}api/v1/remediations/plan?scope=invalid_scope_value"
                )
                with pytest.raises(urllib.error.HTTPError) as exc_bad_scope:
                    urllib.request.urlopen(req_bad_scope)
                assert exc_bad_scope.value.code == 400
            finally:
                server.stop()
        finally:
            if outside_file.exists():
                outside_file.unlink()


class TestVcsAndTransactionBoundaries:
    """Tests for git ref validation, sandboxed rollback, cache directory wiring, and error states."""

    def test_git_adapter_rejects_flag_injection_refs(self, isolated_project: Path) -> None:
        adapter = GitAdapter()
        with pytest.raises(VcsError):
            adapter.get_changed_files(isolated_project, base_ref="--output=/tmp/pwned")
        with pytest.raises(VcsError):
            adapter.get_changed_files(isolated_project, head_ref="-c")
        with pytest.raises(VcsError):
            adapter.get_changed_files(isolated_project, base_ref="")

    def test_rollback_rejects_tampered_backup_path_outside_sandbox(
        self, isolated_project: Path, tmp_path: Path
    ) -> None:
        target = isolated_project / "src" / "sample_app" / "core.py"
        outside_backup = tmp_path.parent / f"evil_backup_{isolated_project.name}"
        outside_backup.mkdir(exist_ok=True)
        try:
            tm = TransactionManager(isolated_project)
            curr_hash = tm.compute_file_hash(target.read_text(encoding="utf-8"))
            record = TransactionRecord(
                tx_id="tx-tampered",
                timestamp=1.0,
                scope="project",
                applied_proposals=[],
                modified_files=["src/sample_app/core.py"],
                file_hashes_before={"src/sample_app/core.py": "abc"},
                file_hashes_after={"src/sample_app/core.py": curr_hash},
                backup_path=str(outside_backup),
                rolled_back=False,
            )
            tm.history_file.parent.mkdir(parents=True, exist_ok=True)
            tm.history_file.write_text(
                json.dumps({"version": 1, "transactions": [record.to_dict()]}),
                encoding="utf-8",
            )
            with pytest.raises(SecurityTraversalError):
                tm.rollback_transaction("tx-tampered")
            assert target.read_text(encoding="utf-8") == "VALUE = 1\n"
        finally:
            if outside_backup.exists():
                outside_backup.rmdir()

    def test_scan_uses_configured_cache_dir_and_handles_empty_or_malformed_project(
        self, tmp_path: Path
    ) -> None:
        # Custom cache_dir is respected on scan
        empty_proj = tmp_path / "empty_proj"
        empty_proj.mkdir()
        (empty_proj / "pkg").mkdir()
        (empty_proj / "pkg" / "__init__.py").write_text("", encoding="utf-8")
        (empty_proj / "buttress.toml").write_text(
            'source_roots = ["."]\ncache_dir = ".custom_cache"\n',
            encoding="utf-8",
        )
        project = Project.open(empty_proj)
        res = project.scan(force=True)
        assert res.files_scanned >= 1
        assert (empty_proj / ".custom_cache").exists()

        # Malformed TOML raises ConfigurationError cleanly
        bad_proj = tmp_path / "bad_toml"
        bad_proj.mkdir()
        (bad_proj / "buttress.toml").write_text("source_roots = [unclosed\n", encoding="utf-8")
        with pytest.raises(ConfigurationError):
            Project.open(bad_proj)
