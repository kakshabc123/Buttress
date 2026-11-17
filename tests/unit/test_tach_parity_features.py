"""Unit and integration tests for Tach parity features: buttress mod, sync interactive, and public interface diagnostics."""

from __future__ import annotations

from pathlib import Path
import pytest
from click.testing import CliRunner

from buttress.cli.entrypoint import cli
from buttress.contracts.module_policy import ModulePolicyContract
from buttress.domain.graph import DependencyGraph
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import SourceLocation
from buttress.domain.policy import ModulePolicy


def _make_stmt_with_symbol(src: str, tgt: str, symbol: str | None = None) -> ImportStatement:
    return ImportStatement(
        source_module=src,
        target_module=tgt,
        location=SourceLocation(Path(f"{src.replace('.', '/')}.py"), 1, 0),
        kind=ImportKind.DIRECT,
        imported_symbol=symbol,
    )


class TestTachModCommand:
    """Validate buttress mod CLI for managing module boundaries."""

    def test_mod_declare_and_list(self, tmp_path: Path) -> None:
        runner = CliRunner()
        (tmp_path / "buttress.toml").write_text("", encoding="utf-8")

        # Declare a new module
        res = runner.invoke(
            cli,
            [
                "--root", str(tmp_path),
                "mod", "app.billing",
                "--depends-on", "app.common",
                "--cannot-depend-on", "app.presentation",
                "--public-interface", "create_invoice",
                "--public-interface", "get_balance",
                "--exclusive",
                "--domain", "finance",
            ],
        )
        assert res.exit_code == 0
        assert "Successfully configured module boundary 'app.billing'" in res.output

        # List declared modules
        res_list = runner.invoke(cli, ["--root", str(tmp_path), "mod", "--list"])
        assert res_list.exit_code == 0
        assert "app.billing" in res_list.output
        assert "app.common" in res_list.output
        assert "finance" in res_list.output

    def test_mod_conflict_rejected(self, tmp_path: Path) -> None:
        runner = CliRunner()
        (tmp_path / "buttress.toml").write_text("", encoding="utf-8")

        # Conflicting depends_on and cannot_depend_on
        res = runner.invoke(
            cli,
            [
                "--root", str(tmp_path),
                "mod", "app.billing",
                "--depends-on", "app.common",
                "--cannot-depend-on", "app.common",
            ],
        )
        assert res.exit_code == 1
        assert "Configuration Conflict" in res.output

    def test_mod_delete(self, tmp_path: Path) -> None:
        runner = CliRunner()
        (tmp_path / "buttress.toml").write_text("""
[[modules]]
path = "app.temporary"
depends_on = []
""", encoding="utf-8")

        res = runner.invoke(cli, ["--root", str(tmp_path), "mod", "app.temporary", "--delete"])
        assert res.exit_code == 0
        assert "Successfully removed module boundary" in res.output


class TestTachSyncInteractive:
    """Validate buttress sync interactive approvals."""

    def test_sync_interactive_accept(self, tmp_path: Path) -> None:
        repo = tmp_path / "repo"
        repo.mkdir()
        src_dir = repo / "src" / "pkg"
        src_dir.mkdir(parents=True)
        (src_dir / "__init__.py").write_text("import pkg.b\n", encoding="utf-8")
        (src_dir / "b.py").write_text("X = 1\n", encoding="utf-8")

        (repo / "buttress.toml").write_text("""
source_roots = ["src"]
project_packages = ["pkg"]

[[modules]]
path = "pkg"
depends_on = []
""", encoding="utf-8")

        runner = CliRunner()
        # Non-interactive dry run
        res_dry = runner.invoke(cli, ["--root", str(repo), "sync", "--dry-run"])
        assert res_dry.exit_code == 0
        assert "No configuration changes were applied" in res_dry.output

        # Interactive with simulated inputs
        res_interactive = runner.invoke(cli, ["--root", str(repo), "sync", "--interactive"], input="y\n")
        assert res_interactive.exit_code == 0


class TestPublicInterfaceDiagnostics:
    """Validate public interface enforcement and private symbol diagnostics in ModulePolicyContract."""

    def test_public_interface_unexposed_symbol_breach(self) -> None:
        # app.presentation imports internal_helper from app.billing
        stmts = [_make_stmt_with_symbol("app.presentation", "app.billing", "internal_helper")]
        graph = DependencyGraph.from_import_statements(stmts)

        policy_billing = ModulePolicy(
            path="app.billing",
            depends_on=("*",),
            public_interface=("create_invoice", "get_balance"),
            exclusive_interface=True,
        )
        policy_presentation = ModulePolicy(
            path="app.presentation",
            depends_on=("app.billing",),
        )

        contract = ModulePolicyContract(policies=[policy_billing, policy_presentation])
        res = contract.evaluate(graph)

        assert not res.passed
        assert len(res.findings) == 1
        assert "Public interface violation" in res.findings[0].message
        assert "internal_helper" in res.findings[0].message

    def test_private_symbol_underscore_breach(self) -> None:
        # app.presentation imports _secret_fn from app.billing (no explicit public_interface)
        stmts = [_make_stmt_with_symbol("app.presentation", "app.billing", "_secret_fn")]
        graph = DependencyGraph.from_import_statements(stmts)

        policy_billing = ModulePolicy(
            path="app.billing",
            depends_on=("*",),
        )
        policy_presentation = ModulePolicy(
            path="app.presentation",
            depends_on=("app.billing",),
        )

        contract = ModulePolicyContract(policies=[policy_billing, policy_presentation])
        res = contract.evaluate(graph)

        # Finding severity is WARNING, contract result depends on severity threshold
        assert any(
            "Private symbol access" in f.message and "_secret_fn" in f.message
            for f in res.findings
        )
