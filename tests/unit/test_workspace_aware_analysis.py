"""Unit and CLI tests for monorepo workspace-aware static analysis."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner

from buttress.application.analysis_service import AnalysisService
from buttress.application.context import ApplicationContext
from buttress.cli.entrypoint import cli
from buttress.configuration.models import ButtressConfig, WorkspaceConfig


@pytest.fixture
def monorepo_env(tmp_path: Path):
    """Create a synthetic monorepo with two workspaces: 'billing' and 'auth'."""
    repo = tmp_path / "monorepo"
    repo.mkdir()

    # Workspace 1: packages/billing
    ws_billing = repo / "packages" / "billing"
    (ws_billing / "src" / "billing").mkdir(parents=True)
    (ws_billing / "src" / "billing" / "__init__.py").write_text("from billing.invoices import get_invoice\n")
    (ws_billing / "src" / "billing" / "invoices.py").write_text("def get_invoice(): pass\n")
    (ws_billing / "pyproject.toml").write_text("""[project]
name = "billing"
version = "0.1.0"
dependencies = ["requests>=2.0"]
""")

    # Workspace 2: packages/auth
    ws_auth = repo / "packages" / "auth"
    (ws_auth / "src" / "auth").mkdir(parents=True)
    (ws_auth / "src" / "auth" / "__init__.py").write_text("def login(): pass\n")
    (ws_auth / "pyproject.toml").write_text("""[project]
name = "auth"
version = "0.1.0"
dependencies = ["pyjwt>=2.0"]
""")

    # Root config
    (repo / "buttress.toml").write_text("""
[[workspaces]]
name = "billing"
path = "packages/billing"
source_roots = ["src"]
packages = ["billing"]

[[workspaces]]
name = "auth"
path = "packages/auth"
source_roots = ["src"]
packages = ["auth"]

[[contracts]]
name = "billing_rules"
type = "forbidden"
source_modules = ["billing.invoices"]
forbidden_modules = ["auth"]
""")

    return repo


class TestWorkspaceAwareAnalysis:
    """Verify workspace scoping logic in AnalysisService."""

    def test_workspace_not_configured_raises(self, tmp_path: Path) -> None:
        service = AnalysisService()
        ctx = ApplicationContext(project_root=tmp_path)
        config = ButtressConfig(workspaces=[])

        with pytest.raises(ValueError, match="No workspaces defined in configuration"):
            service.scan_project(ctx, config, workspace="nonexistent")

    def test_workspace_unknown_name_raises(self, monorepo_env: Path) -> None:
        service = AnalysisService()
        ctx = ApplicationContext(project_root=monorepo_env)
        config = ButtressConfig(
            workspaces=[
                WorkspaceConfig(name="billing", path="packages/billing"),
            ]
        )

        with pytest.raises(ValueError, match="Workspace 'unknown' not found in configuration"):
            service.scan_project(ctx, config, workspace="unknown")

    def test_workspace_nonexistent_directory_raises(self, monorepo_env: Path) -> None:
        service = AnalysisService()
        ctx = ApplicationContext(project_root=monorepo_env)
        config = ButtressConfig(
            workspaces=[
                WorkspaceConfig(name="ghost", path="packages/ghost"),
            ]
        )

        with pytest.raises(ValueError, match="root path 'packages/ghost' does not exist"):
            service.scan_project(ctx, config, workspace="ghost")

    def test_workspace_scoping_isolates_modules(self, monorepo_env: Path) -> None:
        service = AnalysisService()
        ctx = ApplicationContext(project_root=monorepo_env)
        config = ButtressConfig(
            workspaces=[
                WorkspaceConfig(name="billing", path="packages/billing", source_roots=["src"], packages=["billing"]),
                WorkspaceConfig(name="auth", path="packages/auth", source_roots=["src"], packages=["auth"]),
            ]
        )

        # Scan only billing workspace
        res_billing = service.scan_project(ctx, config, workspace="billing")
        assert "billing" in res_billing.graph.nodes
        assert "billing.invoices" in res_billing.graph.nodes
        assert "auth" not in res_billing.graph.nodes

        # Scan only auth workspace
        res_auth = service.scan_project(ctx, config, workspace="auth")
        assert "auth" in res_auth.graph.nodes
        assert "billing" not in res_auth.graph.nodes


class TestWorkspaceCli:
    """Verify CLI commands supporting --workspace."""

    def test_check_workspace_valid(self, monorepo_env: Path) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["--root", str(monorepo_env), "check", "--workspace", "billing"])
        assert result.exit_code == 0
        assert "billing" in result.output.lower() or "passed" in result.output.lower()

    def test_check_workspace_unknown(self, monorepo_env: Path) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["--root", str(monorepo_env), "check", "--workspace", "missing_ws"])
        assert result.exit_code == 2
        assert "Workspace Error" in result.output

    def test_scan_workspace(self, monorepo_env: Path) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["--root", str(monorepo_env), "scan", "--workspace", "auth"])
        assert result.exit_code == 0
        assert "Scan completed successfully" in result.output

    def test_check_external_workspace(self, monorepo_env: Path) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["--root", str(monorepo_env), "check-external", "--workspace", "billing"])
        assert result.exit_code == 0
        assert "All external imports are installed and declared" in result.output

    def test_sync_workspace_preserves_out_of_workspace_modules(self, monorepo_env: Path) -> None:
        cfg_file = monorepo_env / "buttress.toml"
        original_cfg = cfg_file.read_text(encoding="utf-8")
        cfg_file.write_text(
            original_cfg
            + '\n[[modules]]\npath = "auth"\ndepends_on = ["external_core"]\n'
            + '\n[[modules]]\npath = "billing"\ndepends_on = ["stale_dep"]\n',
            encoding="utf-8",
        )

        runner = CliRunner()
        result = runner.invoke(cli, ["--root", str(monorepo_env), "sync", "--workspace", "billing", "--apply"])
        assert result.exit_code == 0

        from buttress.configuration.loader import load_config

        updated = load_config(cfg_file)
        deps_by_path = {m.path: m.depends_on for m in updated.modules}
        assert deps_by_path["auth"] == ["external_core"]
        assert deps_by_path["billing"] == []
