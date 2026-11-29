"""Regression tests covering bugs and half-implemented behaviors fixed during the deep audit."""

from __future__ import annotations

import json
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from buttress.api.project import Project
from buttress.cli.entrypoint import cli
from buttress.server.server import ButtressServer


@pytest.fixture
def cli_runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def sample_repo(tmp_path: Path) -> Path:
    src = tmp_path / "src" / "app"
    src.mkdir(parents=True)
    (src / "__init__.py").write_text("", encoding="utf-8")
    (src / "web.py").write_text("import app.domain\n", encoding="utf-8")
    (src / "domain.py").write_text("import app.models\n", encoding="utf-8")
    (src / "models.py").write_text("VALUE = 1\n", encoding="utf-8")
    (src / "orphan.py").write_text("UNUSED = 1\n", encoding="utf-8")

    (tmp_path / "buttress.toml").write_text(
        """source_roots = ["src"]
project_packages = ["app"]

[[contracts]]
name = "LayerRule"
type = "layers"
containers = ["app"]
layers = ["web", "domain", "models"]

[[modules]]
path = "app.web"
depends_on = ["app.stale_dep"]
""",
        encoding="utf-8",
    )
    return tmp_path


class TestCliAuditFixes:
    """Verify CLI argument handling, exit codes, output paths, and flag parity."""

    def test_scan_invalid_workspace_exits_with_code_2(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        res = cli_runner.invoke(cli, ["-r", str(sample_repo), "scan", "--workspace", "nonexistent"])
        assert res.exit_code == 2
        assert "Workspace Error" in res.output

    def test_nested_output_directories_created_cleanly(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        res_dc = cli_runner.invoke(
            cli, ["-r", str(sample_repo), "deadcode", "scan", "-f", "json", "-o", str(sample_repo / "out" / "dc.json")]
        )
        assert res_dc.exit_code == 0
        assert (sample_repo / "out" / "dc.json").is_file()

        res_map = cli_runner.invoke(
            cli, ["-r", str(sample_repo), "map", "-o", str(sample_repo / "nested" / "map.json")]
        )
        assert res_map.exit_code == 0
        assert (sample_repo / "nested" / "map.json").is_file()

        res_rep = cli_runner.invoke(
            cli, ["-r", str(sample_repo), "report", "app.web", "--external", "-o", str(sample_repo / "nested" / "rep.txt")]
        )
        assert res_rep.exit_code == 0
        assert (sample_repo / "nested" / "rep.txt").is_file()
        rep_txt = (sample_repo / "nested" / "rep.txt").read_text(encoding="utf-8")
        assert "External Dependencies" in rep_txt

    def test_sync_add_missing_and_remove_unused_flags_respected_non_interactively(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        # 1. --add-missing keeps existing app.stale_dep while adding app.domain
        res_add = cli_runner.invoke(cli, ["-r", str(sample_repo), "sync", "--add-missing", "--apply"])
        assert res_add.exit_code == 0
        proj = Project.open(sample_repo)
        web_mod = next(m for m in proj.config.modules if m.path == "app.web")
        assert "app.domain" in web_mod.depends_on
        assert "app.stale_dep" in web_mod.depends_on

        # 2. --remove-unused removes app.stale_dep cleanly
        res_rem = cli_runner.invoke(cli, ["-r", str(sample_repo), "sync", "--remove-unused", "--apply"])
        assert res_rem.exit_code == 0
        proj2 = Project.open(sample_repo)
        web_mod2 = next(m for m in proj2.config.modules if m.path == "app.web")
        assert web_mod2.depends_on == ["app.domain"]

    def test_baseline_includes_global_deprecated_dependencies(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        (sample_repo / "buttress.toml").write_text(
            """source_roots = ["src"]
project_packages = ["app"]

[[deprecated_dependencies]]
source = "app.web"
target = "app.domain"
reason = "Use service facade"
""",
            encoding="utf-8",
        )
        res = cli_runner.invoke(cli, ["-r", str(sample_repo), "baseline", "create"])
        assert res.exit_code == 0
        baseline_data = json.loads((sample_repo / "buttress.baseline.json").read_text(encoding="utf-8"))
        assert len(baseline_data["entries"]) >= 1

    def test_contracts_audit_reports_stale_suppressions_in_terminal(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        (sample_repo / "src" / "app" / "web.py").write_text(
            "import app.domain  # buttress: ignore[LayerRule]\n",
            encoding="utf-8",
        )
        res = cli_runner.invoke(cli, ["-r", str(sample_repo), "contracts", "audit"])
        assert res.exit_code == 0
        assert "Stale Inline Suppressions" in res.output
        assert "All contracts are healthy" not in res.output

    def test_show_inherits_root_config_option(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        custom_cfg = sample_repo / "custom_buttress.toml"
        custom_cfg.write_text('source_roots = ["src"]\nproject_packages = ["app"]\n', encoding="utf-8")

        with patch("buttress.cli.commands.show_cmd.start_server") as mock_start:
            res = cli_runner.invoke(
                cli,
                ["-r", str(sample_repo), "-c", str(custom_cfg), "show", "--no-browser"],
            )
            assert res.exit_code == 0
            mock_start.assert_called_once()
            passed_project = mock_start.call_args.kwargs["project"]
            assert passed_project.config_path == custom_cfg.resolve()

    def test_architecture_diff_scans_explicit_head_revision(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        subprocess.run(["git", "init"], cwd=sample_repo, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=sample_repo, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=sample_repo, check=True)
        subprocess.run(["git", "add", "."], cwd=sample_repo, check=True)
        subprocess.run(["git", "commit", "-m", "v1"], cwd=sample_repo, check=True, capture_output=True)
        rev1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=sample_repo, text=True).strip()

        (sample_repo / "src" / "app" / "extra.py").write_text("EXTRA = 1\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=sample_repo, check=True)
        subprocess.run(["git", "commit", "-m", "v2"], cwd=sample_repo, check=True, capture_output=True)
        rev2 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=sample_repo, text=True).strip()

        # Add uncommitted module in working tree; comparing --base rev1 --head rev2 must exclude uncommitted file
        (sample_repo / "src" / "app" / "uncommitted.py").write_text("TEMP = 1\n", encoding="utf-8")
        res = cli_runner.invoke(
            cli,
            ["-r", str(sample_repo), "diff", "--base", rev1, "--head", rev2, "-f", "json"],
        )
        assert res.exit_code == 0
        payload = json.loads(res.output)
        assert payload["added_modules"] == ["app.extra"]


class TestProjectAndApiAuditFixes:
    """Verify state synchronization, contract validation, rename replacement, and baseline check API."""

    def test_project_sync_updates_in_memory_modules(self, sample_repo: Path) -> None:
        proj = Project.open(sample_repo)
        assert proj.config.modules[0].depends_on == ["app.stale_dep"]
        _, changed = proj.sync(dry_run=False)
        assert changed is True
        web_mod = next(m for m in proj.config.modules if m.path == "app.web")
        assert web_mod.depends_on == ["app.domain"]

    def test_contract_api_validates_type_and_handles_rename_and_baseline_check(
        self, sample_repo: Path
    ) -> None:
        # Introduce a violation so baseline filtering can be tested
        (sample_repo / "src" / "app" / "models.py").write_text("import app.web\n", encoding="utf-8")
        proj = Project.open(sample_repo)
        server = ButtressServer(proj, host="127.0.0.1", port=0)
        url = server.start_background()
        try:
            # 1. Empty contract type or invalid severity returns 400 rather than mutating buttress.toml
            req_bad = urllib.request.Request(
                f"{url}api/v1/contracts",
                data=json.dumps({"name": "BadRule", "type": "   ", "severity": "invalid"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with pytest.raises(urllib.error.HTTPError) as exc_bad:
                urllib.request.urlopen(req_bad)
            assert exc_bad.value.code == 400

            # 2. Renaming a contract via PUT replaces old name instead of leaving duplicate
            req_rename = urllib.request.Request(
                f"{url}api/v1/contracts/LayerRule",
                data=json.dumps({
                    "name": "RenamedLayerRule",
                    "type": "layers",
                    "containers": ["app"],
                    "layers": ["web", "domain", "models"],
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="PUT",
            )
            with urllib.request.urlopen(req_rename) as resp_ren:
                assert resp_ren.status == 200

            with urllib.request.urlopen(f"{url}api/v1/contracts") as resp_list:
                names = [c["name"] for c in json.loads(resp_list.read().decode("utf-8"))["contracts"]]
                assert "RenamedLayerRule" in names
                assert "LayerRule" not in names

            # 3. Create baseline and verify POST /api/v1/check supports apply_baseline
            with urllib.request.urlopen(
                urllib.request.Request(f"{url}api/v1/baseline", data=b"{}", method="POST")
            ) as resp_base:
                assert resp_base.status == 200

            with urllib.request.urlopen(
                urllib.request.Request(
                    f"{url}api/v1/check",
                    data=json.dumps({"apply_baseline": True}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
            ) as resp_chk:
                chk_data = json.loads(resp_chk.read().decode("utf-8"))
                assert chk_data["baseline_applied"] is True
                assert chk_data["active_count"] == 0
                assert chk_data["baselined_count"] >= 1

            # 4. Whitespace contract name or invalid severity returns 400
            req_blank = urllib.request.Request(
                f"{url}api/v1/contracts",
                data=json.dumps({"name": "   ", "type": "forbidden"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with pytest.raises(urllib.error.HTTPError) as exc_blank:
                urllib.request.urlopen(req_blank)
            assert exc_blank.value.code == 400
        finally:
            server.stop()

    def test_remediation_rule_blocks_path_traversal_reads(self, tmp_path: Path) -> None:
        from types import SimpleNamespace

        from buttress.domain.finding import Finding, Severity
        from buttress.domain.module import SourceLocation
        from buttress.remediation.rules.builtin.remove_unused_forbidden_import import (
            RemoveUnusedForbiddenImportRule,
        )

        workspace = tmp_path / "workspace"
        workspace.mkdir()
        outside = tmp_path / "outside_secret.py"
        outside.write_text("import os\n", encoding="utf-8")

        finding = Finding(
            id="f1",
            rule_name="TestRule",
            contract_type="forbidden",
            severity=Severity.ERROR,
            message="Forbidden import 'os'",
            location=SourceLocation(file_path=Path("../outside_secret.py"), line=1, column=0),
        )
        rule = RemoveUnusedForbiddenImportRule()
        ctx = SimpleNamespace(project_root=workspace)
        assert rule.can_remediate(finding, ctx) is False
        proposal = rule.evaluate(finding, ctx)
        assert proposal.fixability.value == "blocked"

    def test_discovery_handles_external_source_root(self, tmp_path: Path) -> None:
        from buttress.analysis.discovery import SourceInventoryScanner

        workspace = tmp_path / "workspace"
        workspace.mkdir()
        external_src = tmp_path / "shared_src" / "shared_pkg"
        external_src.mkdir(parents=True)
        (external_src / "__init__.py").write_text("", encoding="utf-8")
        (external_src / "util.py").write_text("X = 1\n", encoding="utf-8")

        scanner = SourceInventoryScanner(
            project_root=workspace,
            source_roots=[tmp_path / "shared_src"],
        )
        proj = scanner.scan_project()
        assert "shared_pkg.util" in proj.modules
