"""Unit tests for the CLI entrypoint and global option handling."""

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
        assert "--root" in result.output
        assert "--no-cache" in result.output
        assert "--verbose" in result.output

