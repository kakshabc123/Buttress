"""Tests for Settings persistence, validation, TOML preservation, CLI Help introspection, and About metadata."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Generator

import click
import pytest

from buttress.api.project import Project
from buttress.cli.entrypoint import cli
from buttress.configuration.writer import patch_toml_keys_preserving_comments
from buttress.server.server import ButtressServer
from buttress.version import __version__


def _http_json(url: str, method: str = "GET", body: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Content-Type": "application/json"} if body is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


@pytest.fixture
def temp_toml_server(tmp_path: Path) -> Generator[tuple[ButtressServer, str, Path], None, None]:
    """Create a temporary project with commented buttress.toml and start background server."""
    src = tmp_path / "src"
    pkg = src / "myapp"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")
    (pkg / "web.py").write_text("import myapp.domain\n", encoding="utf-8")
    (pkg / "domain.py").write_text("class Item: pass\n", encoding="utf-8")

    alt_src = tmp_path / "libs"
    alt_src.mkdir()

    toml_file = tmp_path / "buttress.toml"
    toml_file.write_text(
        """# Top-level architecture header comment
source_roots = ["src"]
project_packages = ["myapp"]
strict = true  # Keep strict analysis enabled

[[contracts]]
name = "LayerPolicy"
type = "layers"
containers = ["myapp"]
layers = ["web", "domain"]

[[modules]]
path = "myapp.domain"
depends_on = []

[custom_user_section]
team = "platform"
""",
        encoding="utf-8",
    )

    project = Project.open(tmp_path)
    server = ButtressServer(project, host="127.0.0.1", port=0)
    url = server.start_background()
    yield server, url, tmp_path
    server.stop()


class TestSettingsPersistenceAndValidation:
    """Verify TOML preservation, backend validation, env precedence, and pyproject.toml edits."""

    def test_patch_toml_preserves_comments_and_sections(self) -> None:
        raw = """# Architecture config comment
source_roots = ["src"]
strict = true  # inline explanation

[[contracts]]
name = "Rule1"
type = "forbidden"
source_modules = ["a"]
forbidden_modules = ["b"]

[custom_user_meta]
owner = "core"
"""
        patched = patch_toml_keys_preserving_comments(
            raw,
            {"strict": False, "exclude_patterns": ["tests/**", "vendor/**"]},
            is_pyproject=False,
        )
        assert "# Architecture config comment" in patched
        assert "# inline explanation" in patched
        assert "strict = false  # inline explanation" in patched
        assert "[custom_user_meta]" in patched
        assert 'owner = "core"' in patched
        assert 'name = "Rule1"' in patched
        assert '"vendor/**"' in patched

    def test_get_and_put_settings_persist_and_preserve_comments(
        self, temp_toml_server: tuple[ButtressServer, str, Path]
    ) -> None:
        _, base_url, root = temp_toml_server

        status, initial = _http_json(f"{base_url}api/v1/settings")
        assert status == 200
        assert initial["config_format"] == "buttress.toml"
        assert initial["values"]["strict"] is True
        assert initial["readonly"]["project_name"] == root.name

        status, res = _http_json(
            f"{base_url}api/v1/settings",
            method="PUT",
            body={
                "strict": False,
                "include_type_checking": False,
                "treat_warnings_as_errors": True,
                "source_roots": ["src", "libs"],
                "cache_dir": ".buttress/custom_cache",
                "baseline_file": "config/baseline.json",
                "exclude_patterns": ["tests/**", "build/**"],
            },
        )
        assert status == 200
        assert res["status"] == "saved"
        assert res["rescan_required"] is True

        raw_disk = (root / "buttress.toml").read_text(encoding="utf-8")
        assert "# Top-level architecture header comment" in raw_disk
        assert "# Keep strict analysis enabled" in raw_disk
        assert "[custom_user_section]" in raw_disk
        assert 'team = "platform"' in raw_disk
        assert 'name = "LayerPolicy"' in raw_disk

        # Re-open fresh Project from disk to verify persistence survived reload
        reloaded = Project.open(root)
        assert reloaded.config.strict is False
        assert reloaded.config.include_type_checking is False
        assert reloaded.config.treat_warnings_as_errors is True
        assert reloaded.config.source_roots == ["src", "libs"]
        assert reloaded.config.cache_dir == ".buttress/custom_cache"
        assert reloaded.config.baseline_file == "config/baseline.json"
        assert reloaded.config.exclude_patterns == ["tests/**", "build/**"]

    def test_reject_invalid_and_readonly_settings_without_disk_mutation(
        self, temp_toml_server: tuple[ButtressServer, str, Path]
    ) -> None:
        _, base_url, root = temp_toml_server
        before_text = (root / "buttress.toml").read_text(encoding="utf-8")

        for bad_payload in [
            {"strict": "invalid_bool"},
            {"source_roots": ["missing_directory"]},
            {"cache_dir": "../../outside_repo"},
            {"baseline_file": "../escape.json"},
            {"plugins": ["does_not_exist_plugin.py"]},
            {"project_name": "cannot_edit_derived"},
        ]:
            status, err_body = _http_json(f"{base_url}api/v1/settings", method="PUT", body=bad_payload)
            assert status == 400
            err_msg = err_body.get("error", {}).get("message") or err_body.get("message", "")
            assert err_msg

        assert (root / "buttress.toml").read_text(encoding="utf-8") == before_text

    def test_env_override_precedence_blocks_conflicting_edit(
        self, temp_toml_server: tuple[ButtressServer, str, Path], monkeypatch: pytest.MonkeyPatch
    ) -> None:
        _, base_url, _ = temp_toml_server
        monkeypatch.setenv("BUTTRESS_STRICT", "true")

        status, payload = _http_json(f"{base_url}api/v1/settings")
        assert status == 200
        assert "strict" in payload["env_overrides"]
        assert payload["env_overrides"]["strict"]["env_var"] == "BUTTRESS_STRICT"

        status, rejected = _http_json(f"{base_url}api/v1/settings", method="PUT", body={"strict": False})
        assert status == 400
        rejected_msg = rejected.get("error", {}).get("message") or rejected.get("message", "")
        assert "BUTTRESS_STRICT" in rejected_msg

    def test_pyproject_toml_tool_buttress_persistence(self, tmp_path: Path) -> None:
        src = tmp_path / "src" / "app"
        src.mkdir(parents=True)
        (src / "__init__.py").write_text("", encoding="utf-8")
        pyproj = tmp_path / "pyproject.toml"
        pyproj.write_text(
            """# Project packaging
[project]
name = "sample-pkg"
version = "1.0.0"

[tool.buttress]
source_roots = ["src"]
strict = true
""",
            encoding="utf-8",
        )

        proj = Project.open(tmp_path)
        res = proj.update_settings({"strict": False, "include_external": True})
        assert res["status"] == "saved"
        saved_text = pyproj.read_text(encoding="utf-8")
        assert "# Project packaging" in saved_text
        assert 'name = "sample-pkg"' in saved_text
        assert "strict = false" in saved_text
        assert "include_external = true" in saved_text


class TestHelpAndAboutMetadataEndpoints:
    """Verify dynamic CLI introspection, verified developer/product metadata, and local docs."""

    def test_cli_reference_matches_registered_click_commands(
        self, temp_toml_server: tuple[ButtressServer, str, Path]
    ) -> None:
        _, base_url, _ = temp_toml_server
        status, cli_ref = _http_json(f"{base_url}api/v1/help/cli")
        assert status == 200
        assert cli_ref["version"] == __version__

        # Enumerate actual Click leaf commands to ensure 1:1 fidelity
        actual_cmds: dict[str, click.Command] = {}

        def _collect(group: click.Group, prefix: str) -> None:
            for name, sub in group.commands.items():
                full = f"{prefix} {name}"
                if isinstance(sub, click.Group):
                    _collect(sub, full)
                else:
                    actual_cmds[full] = sub

        _collect(cli, "buttress")
        documented = {c["name"]: c for c in cli_ref["commands"]}
        assert set(documented.keys()) == set(actual_cmds.keys())

        for cmd_name, click_cmd in actual_cmds.items():
            doc_cmd = documented[cmd_name]
            doc_flags = {f for p in doc_cmd["arguments"] + doc_cmd["options"] for f in p["flags"]}
            real_flags = {f for p in click_cmd.params for f in p.opts}
            assert doc_flags == real_flags
            assert doc_cmd["example"].startswith("buttress ")

    def test_about_metadata_uses_only_verified_facts(
        self, temp_toml_server: tuple[ButtressServer, str, Path]
    ) -> None:
        _, base_url, _ = temp_toml_server
        status, about = _http_json(f"{base_url}api/v1/about")
        assert status == 200
        assert about["product"]["name"] == "Buttress"
        assert about["product"]["version"] == __version__
        assert about["product"]["license"] == "MIT"
        assert about["product"]["repository_url"] == "https://github.com/v3ravani/buttress"
        assert about["developer"]["name"] == "viraj ravani"
        assert about["developer"]["email"] == "ravaniviraj@gmail.com"
        assert about["developer"]["github_url"] == "https://github.com/v3ravani"
        assert about["developer"]["linkedin_url"] is None

        # Verify GitHub URLs target main branch new docs (no legacy prd paths) and local doc endpoints respond 200
        assert len(about["docs"]) == 13
        for doc in about["docs"]:
            assert doc["github_url"].startswith("https://github.com/v3ravani/buttress/blob/main/docs/")
            assert "/prd/" not in doc["github_url"]
            if doc["local_available"]:
                doc_status, doc_body = _http_json(f"{base_url}{doc['local_api_url'].lstrip('/')}")
                assert doc_status == 200
                assert len(doc_body["content"]) > 50
