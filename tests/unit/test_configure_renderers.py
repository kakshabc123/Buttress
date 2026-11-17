"""Unit tests for buttress configure Rich table renderers."""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner

from buttress.cli.entrypoint import cli


@pytest.fixture
def sample_config_repo(tmp_path: Path):
    repo = tmp_path / "project"
    repo.mkdir()

    (repo / "buttress.toml").write_text("""
source_roots = ["src"]
project_packages = ["app"]

[[modules]]
path = "app.presentation"
depends_on = ["app.domain"]
cannot_depend_on = ["app.data"]
public_interface = ["render_view", "get_handler"]
exclusive_interface = true
domain = "frontend"

[[modules]]
path = "app.utils"
is_utility = true

[[contracts]]
name = "strict_layers"
type = "layers"
layers = ["app.presentation", "app.domain", "app.data"]
containers = ["app"]
closed = true
severity = "error"

[[contracts]]
name = "multidim_layers"
type = "layers"

[contracts.dimensions.technical]
layers = ["presentation", "domain", "data"]
containers = ["app"]

[contracts.dimensions.domain]
layers = ["billing", "common"]
containers = ["app"]

[[contracts]]
name = "no_data_in_web"
type = "forbidden"
source_modules = ["app.presentation"]
forbidden_modules = ["app.data"]
allow_indirect = false
as_packages = true
severity = "error"
""")
    return repo


class TestConfigureRenderers:
    """Verify table rendering for all configure sections."""

    def test_configure_modules(self, sample_config_repo: Path) -> None:
        runner = CliRunner(env={"COLUMNS": "200"})
        res = runner.invoke(cli, ["--root", str(sample_config_repo), "configure", "--section", "modules", "--non-interactive"])
        assert res.exit_code == 0
        assert "Configured Modules and Policies" in res.output
        assert "app.presentation" in res.output
        assert "app.domain" in res.output
        assert "frontend" in res.output

    def test_configure_contracts(self, sample_config_repo: Path) -> None:
        runner = CliRunner(env={"COLUMNS": "200"})
        res = runner.invoke(cli, ["--root", str(sample_config_repo), "configure", "--section", "contracts", "--non-interactive"])
        assert res.exit_code == 0
        assert "Configured Architectural Contracts" in res.output
        assert "strict_layers" in res.output
        assert "multidim_layers" in res.output
        assert "no_data_in_web" in res.output

    def test_configure_layers(self, sample_config_repo: Path) -> None:
        runner = CliRunner(env={"COLUMNS": "200"})
        res = runner.invoke(cli, ["--root", str(sample_config_repo), "configure", "--section", "layers", "--non-interactive"])
        assert res.exit_code == 0
        assert "Layer Hierarchy: 'strict_layers'" in res.output
        assert "app.presentation" in res.output
        assert "app.domain" in res.output
        assert "Layer Hierarchy: 'multidim_layers'" in res.output
        assert "technical" in res.output
        assert "domain" in res.output

    def test_configure_interfaces(self, sample_config_repo: Path) -> None:
        runner = CliRunner(env={"COLUMNS": "200"})
        res = runner.invoke(cli, ["--root", str(sample_config_repo), "configure", "--section", "interfaces", "--non-interactive"])
        assert res.exit_code == 0
        assert "Configured Public Module Interfaces" in res.output
        assert "app.presentation" in res.output
        assert "render_view, get_handler" in res.output
        assert "Yes" in res.output  # exclusive_interface

    def test_configure_forbidden(self, sample_config_repo: Path) -> None:
        runner = CliRunner(env={"COLUMNS": "200"})
        res = runner.invoke(cli, ["--root", str(sample_config_repo), "configure", "--section", "forbidden", "--non-interactive"])
        assert res.exit_code == 0
        assert "Forbidden Dependency Rules" in res.output
        assert "no_data_in_web" in res.output
        assert "app.presentation" in res.output
        assert "app.data" in res.output

    def test_configure_dimensions(self, sample_config_repo: Path) -> None:
        runner = CliRunner(env={"COLUMNS": "200"})
        res = runner.invoke(cli, ["--root", str(sample_config_repo), "configure", "--section", "dimensions", "--non-interactive"])
        assert res.exit_code == 0
        assert "Orthogonal Architectural Dimensions" in res.output
        assert "multidim_layers" in res.output
        assert "technical" in res.output
        assert "presentation -> domain -> data" in res.output
