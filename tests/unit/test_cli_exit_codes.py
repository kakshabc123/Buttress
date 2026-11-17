"""Regression tests for CLI exit code mapping and exception translation.

Verifies adherence to docs/prd/CLI.md Section 23:
- Exit 0: Success
- Exit 1: Architecture violations
- Exit 2: Invalid CLI usage or arguments
- Exit 3: Configuration error
- Exit 4: Analysis incomplete or failed
- Exit 5: Operational error / infrastructure failure
- Exit 130: User interrupted execution
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest
from click.testing import CliRunner

from buttress.cli.entrypoint import cli, main
from buttress.domain.exceptions import (
    ConfigurationError,
    ContractEvaluationError,
    ContractViolationError,
    InfrastructureError,
    ResolutionError,
    SecurityTraversalError,
    SourceAnalysisError,
)


def test_cli_exit_0_success():
    """Exit code 0: Successful command execution."""
    runner = CliRunner()
    result = runner.invoke(cli, ["--version"])
    assert result.exit_code == 0
    assert "buttress version" in result.output


def test_cli_exit_2_invalid_flag():
    """Exit code 2: Invalid CLI option / flag."""
    runner = CliRunner()
    result = runner.invoke(cli, ["--non-existent-flag"])
    assert result.exit_code == 2
    assert "Error: No such option" in result.output


def test_cli_exit_2_invalid_subcommand():
    """Exit code 2: Invalid subcommand name."""
    runner = CliRunner()
    result = runner.invoke(cli, ["invalid-subcommand"])
    assert result.exit_code == 2
    assert "Error: No such command" in result.output


def test_cli_exit_3_configuration_error(tmp_path: Path):
    """Exit code 3: Configuration error when parsing invalid TOML syntax."""
    bad_toml = tmp_path / "buttress.toml"
    bad_toml.write_text("[contracts\nfoo = bar", encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(cli, ["--config", str(bad_toml), "check"])
    assert result.exit_code == 3
    assert "Configuration Error [CFG_INVALID]" in result.output
    assert "Remediation:" in result.output
    # Ensure raw Python traceback is NOT dumped in non-verbose mode
    assert "Traceback (most recent call last):" not in result.output


def test_cli_exit_3_verbose_includes_traceback(tmp_path: Path):
    """Exit code 3 with -v / --verbose includes diagnostic traceback."""
    bad_toml = tmp_path / "buttress.toml"
    bad_toml.write_text("[contracts\nfoo = bar", encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(cli, ["-v", "--config", str(bad_toml), "check"])
    assert result.exit_code == 3
    assert "Configuration Error [CFG_INVALID]" in result.output
    assert "Diagnostic Traceback:" in result.output


def test_cli_exit_1_architectural_violation(tmp_path: Path):
    """Exit code 1: Architecture contract violation detected during check."""
    src_dir = tmp_path / "pkg"
    src_dir.mkdir()
    (src_dir / "__init__.py").write_text("", encoding="utf-8")
    (src_dir / "a.py").write_text("import pkg.b\n", encoding="utf-8")
    (src_dir / "b.py").write_text("", encoding="utf-8")

    cfg_file = tmp_path / "buttress.toml"
    cfg_file.write_text("""packages = ["pkg"]

[[contracts]]
name = "no_a_to_b"
type = "forbidden"
source_modules = ["pkg.a"]
forbidden_modules = ["pkg.b"]
""", encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(cli, ["--root", str(tmp_path), "--config", str(cfg_file), "check"])
    assert result.exit_code == 1
    assert "VIOLATION" in result.output or "Violations" in result.output or "no_a_to_b" in result.output


def test_cli_exit_4_analysis_incomplete_strict(tmp_path: Path):
    """Exit code 4: Analysis incomplete due to unresolved imports under --strict-analysis."""
    src_dir = tmp_path / "pkg"
    src_dir.mkdir()
    (src_dir / "__init__.py").write_text("", encoding="utf-8")
    (src_dir / "app.py").write_text("import completely_non_existent_module_xyz\n", encoding="utf-8")

    cfg_file = tmp_path / "buttress.toml"
    cfg_file.write_text('packages = ["pkg"]\n', encoding="utf-8")

    runner = CliRunner()
    result = runner.invoke(cli, ["--root", str(tmp_path), "--config", str(cfg_file), "check", "--strict-analysis"])
    assert result.exit_code == 4
    assert "Analysis Incomplete" in result.output


def test_cli_subprocess_console_script_exit_3(tmp_path: Path):
    """Verify the actual console script or subprocess invocation maps exit code 3."""
    bad_toml = tmp_path / "buttress.toml"
    bad_toml.write_text("[contracts\nfoo = bar", encoding="utf-8")

    proc = subprocess.run(
        [sys.executable, "-m", "buttress", "--config", str(bad_toml), "check"],
        capture_output=True,
        text=True,
    )
    assert proc.returncode == 3
    assert "Configuration Error" in proc.stderr or "Configuration Error" in proc.stdout
    assert "Traceback" not in proc.stderr
