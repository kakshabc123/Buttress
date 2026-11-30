"""Unit tests for the CLI entrypoint and global option handling."""

from pathlib import Path

from click.testing import CliRunner

from buttress.cli.entrypoint import cli
from buttress.version import __version__


class TestCliEntrypoint:
    def test_version_flag(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["--version"])
        assert result.exit_code == 0
        assert f"buttress version {__version__}" in result.output

    def test_help_flag(self) -> None:
        runner = CliRunner()
        result = runner.invoke(cli, ["--help"])
        assert result.exit_code == 0
        assert "Buttress" in result.output
        assert "--config" in result.output
        assert "--profile" in result.output
        assert "--root" in result.output
        assert "--no-cache" in result.output
        assert "--verbose" in result.output


class TestCliProfileSelection:
    """Comprehensive tests for global CLI --profile option, precedence, and error handling (#2)."""

    def test_profile_activation_before_and_after_subcommand(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.delenv("BUTTRESS_STRICT", raising=False)
        pkg = tmp_path / "pkg"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "app.py").write_text("import missing_dep_xyz\n", encoding="utf-8")

        cfg = tmp_path / "buttress.toml"
        cfg.write_text(
            """
packages = ["pkg"]
strict = false

[profiles.ci]
strict = true

[profiles.dev]
strict = false
""",
            encoding="utf-8",
        )

        runner = CliRunner()

        # Base config (strict=false) passes
        res_base = runner.invoke(cli, ["--root", str(tmp_path), "check"])
        assert res_base.exit_code == 0

        # --profile ci before subcommand fails strict check (exit 4)
        res_ci_before = runner.invoke(cli, ["--root", str(tmp_path), "--profile", "ci", "check"])
        assert res_ci_before.exit_code == 4
        assert "Analysis Incomplete" in res_ci_before.output

        # --profile ci after subcommand & --profile=ci syntax both work equivalently
        res_ci_after = runner.invoke(cli, ["check", "--root", str(tmp_path), "--profile", "ci"])
        assert res_ci_after.exit_code == 4

        res_ci_eq = runner.invoke(cli, ["check", "--root", str(tmp_path), "--profile=ci"])
        assert res_ci_eq.exit_code == 4

        # --profile dev activates dev overlay (strict=false) -> passes
        res_dev = runner.invoke(cli, ["check", "--profile", "dev", "--root", str(tmp_path)])
        assert res_dev.exit_code == 0

        # `config show` reflects effective profile configuration
        import json

        res_show = runner.invoke(cli, ["--root", str(tmp_path), "--profile", "ci", "config", "show"])
        assert res_show.exit_code == 0
        payload = json.loads(res_show.output[res_show.output.find("{") : res_show.output.rfind("}") + 1])
        assert payload["strict"] is True

        # `config validate` validates profile overlay
        res_val = runner.invoke(cli, ["--root", str(tmp_path), "--profile", "ci", "config", "validate"])
        assert res_val.exit_code == 0

        # `doctor` reports active profile cleanly
        res_doc = runner.invoke(cli, ["--root", str(tmp_path), "--profile", "ci", "doctor"])
        assert res_doc.exit_code == 0
        assert "profile='ci'" in res_doc.output

    def test_profile_works_with_pyproject_includes_and_precedence(self, tmp_path: Path, monkeypatch) -> None:
        monkeypatch.delenv("BUTTRESS_STRICT", raising=False)
        pkg = tmp_path / "pkg"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "app.py").write_text("import missing_dep_xyz\n", encoding="utf-8")

        base_inc = tmp_path / "base.toml"
        base_inc.write_text('packages = ["pkg"]\nstrict = false\n', encoding="utf-8")

        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text(
            """
[project]
name = "sample-proj"
version = "0.1.0"

[tool.buttress]
includes = ["base.toml"]

[tool.buttress.profiles.ci]
strict = true
""",
            encoding="utf-8",
        )

        runner = CliRunner()
        res_base = runner.invoke(cli, ["--root", str(tmp_path), "check"])
        assert res_base.exit_code == 0

        res_ci = runner.invoke(cli, ["--root", str(tmp_path), "--profile", "ci", "check"])
        assert res_ci.exit_code == 4

        # Environment override beats profile overlay
        monkeypatch.setenv("BUTTRESS_STRICT", "false")
        res_env_override = runner.invoke(cli, ["--root", str(tmp_path), "--profile", "ci", "check"])
        assert res_env_override.exit_code == 0

        # Explicit CLI flag beats environment override
        res_cli_override = runner.invoke(
            cli, ["--root", str(tmp_path), "--profile", "ci", "check", "--strict-analysis"]
        )
        assert res_cli_override.exit_code == 4

    def test_profile_error_cases(self, tmp_path: Path) -> None:
        runner = CliRunner()

        # 1. No config file available when --profile selected -> exit 3
        empty_dir = tmp_path / "no_cfg"
        empty_dir.mkdir()
        res_nocfg = runner.invoke(cli, ["--root", str(empty_dir), "--profile", "ci", "check"])
        assert res_nocfg.exit_code == 3
        assert "no configuration file was found" in res_nocfg.output

        # 2. Empty or whitespace profile name -> exit 3
        cfg = tmp_path / "buttress.toml"
        cfg.write_text('packages = []\n\n[profiles.ci]\nstrict = true\n', encoding="utf-8")
        res_empty = runner.invoke(cli, ["--root", str(tmp_path), "--config", str(cfg), "--profile", "", "check"])
        assert res_empty.exit_code == 3
        assert "cannot be empty" in res_empty.output

        # 3. Missing profile name -> exit 3 with available profile hint
        res_missing = runner.invoke(
            cli, ["--root", str(tmp_path), "--config", str(cfg), "--profile", "staging", "check"]
        )
        assert res_missing.exit_code == 3
        assert "staging" in res_missing.output

        # 4. Non-table profile definition -> exit 3
        bad_type = tmp_path / "bad_type.toml"
        bad_type.write_text('packages = []\n\n[profiles]\nci = "invalid"\n', encoding="utf-8")
        res_bad_type = runner.invoke(
            cli, ["--root", str(tmp_path), "--config", str(bad_type), "--profile", "ci", "check"]
        )
        assert res_bad_type.exit_code == 3

        # 5. Profile containing invalid configuration field values -> exit 3
        bad_val = tmp_path / "bad_val.toml"
        bad_val.write_text('packages = []\n\n[profiles.ci]\nstrict = ["not_bool"]\n', encoding="utf-8")
        res_bad_val = runner.invoke(
            cli, ["--root", str(tmp_path), "--config", str(bad_val), "--profile", "ci", "check"]
        )
        assert res_bad_val.exit_code == 3

        # 6. `contracts list` with invalid --profile surfaces exit 3 cleanly
        res_contracts = runner.invoke(
            cli, ["--root", str(tmp_path), "--config", str(cfg), "--profile", "missing", "contracts", "list"]
        )
        assert res_contracts.exit_code == 3

