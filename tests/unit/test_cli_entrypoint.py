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


class TestCliArgReorderingQuietAndScanOutput:
    """Issue #19: grammar-aware global arg reordering, --quiet suppression, and scan -o terminal export."""

    def test_reorder_respects_subcommand_options_values_and_double_dash(self) -> None:
        from buttress.cli.entrypoint import _reorder_global_args

        # check -c <contract> must NOT be hoisted as root --config, while trailing --root IS hoisted
        assert _reorder_global_args(["check", "-c", "NoAtoB", "--root", "proj"]) == [
            "--root",
            "proj",
            "check",
            "-c",
            "NoAtoB",
        ]
        # Global --config alongside check -c <contract>
        assert _reorder_global_args(["check", "--config", "cfg.toml", "-c", "NoAtoB"]) == [
            "--config",
            "cfg.toml",
            "check",
            "-c",
            "NoAtoB",
        ]
        # Subcommand option value that matches a global flag (-v after --pytest-args) must NOT be hoisted
        assert _reorder_global_args(["test", "--pytest-args", "-v", "--root", "proj"]) == [
            "--root",
            "proj",
            "test",
            "--pytest-args",
            "-v",
        ]
        # POSIX -- halts global reordering
        assert _reorder_global_args(["check", "--", "-v", "--root", "x"]) == [
            "check",
            "--",
            "-v",
            "--root",
            "x",
        ]

    def test_check_contract_short_flag_and_test_pytest_args_integration(self, tmp_path: Path) -> None:
        pkg = tmp_path / "pkg"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "a.py").write_text("import pkg.b\n", encoding="utf-8")
        (pkg / "b.py").write_text("import pkg.c\n", encoding="utf-8")
        (pkg / "c.py").write_text("VAL = 1\n", encoding="utf-8")
        (tmp_path / "buttress.toml").write_text(
            'packages = ["pkg"]\n'
            '[[contracts]]\nname = "NoAtoB"\ntype = "forbidden"\nsource_modules = ["pkg.a"]\nforbidden_modules = ["pkg.b"]\n'
            '[[contracts]]\nname = "NoBtoC"\ntype = "forbidden"\nsource_modules = ["pkg.b"]\nforbidden_modules = ["pkg.c"]\n',
            encoding="utf-8",
        )

        runner = CliRunner()
        res_filtered = runner.invoke(cli, ["check", "-c", "NoAtoB", "--root", str(tmp_path), "--json"])
        assert res_filtered.exit_code == 1
        assert "NoAtoB" in res_filtered.output
        assert "NoBtoC" not in res_filtered.output

        # test --pytest-args -v must not fail exit 2 (missing argument for --pytest-args)
        (tmp_path / "tests").mkdir()
        (tmp_path / "tests" / "test_ok.py").write_text("def test_one():\n    assert True\n", encoding="utf-8")
        res_test = runner.invoke(cli, ["test", "--pytest-args", "-v", "--root", str(tmp_path)])
        assert res_test.exit_code == 0

    def test_quiet_suppresses_passing_info_but_keeps_violations(self, tmp_path: Path) -> None:
        pkg = tmp_path / "pkg"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "a.py").write_text("x = 1\n", encoding="utf-8")
        (pkg / "b.py").write_text("y = 2\n", encoding="utf-8")
        (tmp_path / "buttress.toml").write_text(
            'packages = ["pkg"]\n'
            '[[contracts]]\nname = "NoAtoB"\ntype = "forbidden"\nsource_modules = ["pkg.a"]\nforbidden_modules = ["pkg.b"]\n',
            encoding="utf-8",
        )

        runner = CliRunner()

        # Passing check / scan / doctor / cache verify under --quiet must suppress non-essential stdout
        res_check_pass = runner.invoke(cli, ["--quiet", "--root", str(tmp_path), "check"])
        assert res_check_pass.exit_code == 0
        assert res_check_pass.output.strip() == ""

        res_scan_quiet = runner.invoke(cli, ["scan", "-q", "--root", str(tmp_path)])
        assert res_scan_quiet.exit_code == 0
        assert res_scan_quiet.output.strip() == ""

        res_doc_quiet = runner.invoke(cli, ["--quiet", "--root", str(tmp_path), "doctor"])
        assert res_doc_quiet.exit_code == 0
        assert res_doc_quiet.output.strip() == ""

        res_cache_quiet = runner.invoke(cli, ["--quiet", "--root", str(tmp_path), "cache", "verify"])
        assert res_cache_quiet.exit_code == 0
        assert res_cache_quiet.output.strip() == ""

        # Failing check under --quiet must STILL exit 1 and display the violation!
        (pkg / "a.py").write_text("import pkg.b\n", encoding="utf-8")
        res_check_fail = runner.invoke(cli, ["--quiet", "--root", str(tmp_path), "check"])
        assert res_check_fail.exit_code == 1
        assert "NoAtoB" in res_check_fail.output

    def test_scan_terminal_and_quiet_output_file(self, tmp_path: Path) -> None:
        import json

        pkg = tmp_path / "pkg"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "a.py").write_text("import pkg.b\n", encoding="utf-8")
        (pkg / "b.py").write_text("VAL = 1\n", encoding="utf-8")
        (tmp_path / "buttress.toml").write_text('packages = ["pkg"]\n', encoding="utf-8")

        runner = CliRunner()
        txt_out = tmp_path / "reports" / "scan_out.txt"
        res_txt = runner.invoke(cli, ["--root", str(tmp_path), "scan", "-o", str(txt_out)])
        assert res_txt.exit_code == 0
        assert txt_out.is_file()
        txt_content = txt_out.read_text(encoding="utf-8")
        assert "Files scanned:" in txt_content
        assert "Dependency graph modules" in txt_content

        json_out = tmp_path / "reports" / "scan_quiet.json"
        res_quiet_json = runner.invoke(cli, ["-q", "--root", str(tmp_path), "scan", "-o", str(json_out)])
        assert res_quiet_json.exit_code == 0
        assert res_quiet_json.output.strip() == ""
        assert json_out.is_file()
        parsed = json.loads(json_out.read_text(encoding="utf-8"))
        assert parsed["files_scanned"] >= 2

