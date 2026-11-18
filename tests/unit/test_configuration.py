"""Unit tests for configuration discovery, loading, semantic validation, and schema generation."""

import json
from pathlib import Path

import pytest

from buttress.application.context import ApplicationContext
from buttress.configuration.discovery import (
    discover_project_packages,
    discover_source_roots,
    find_config_file,
)
from buttress.configuration.loader import load_config
from buttress.configuration.models import ButtressConfig
from buttress.configuration.precedence import resolve_project_configuration
from buttress.configuration.schema import export_json_schema, generate_json_schema
from buttress.configuration.validator import validate_configuration_semantics
from buttress.domain.exceptions import (
    ConflictingConfigurationError,
    MissingConfigurationError,
    UnknownContractTypeError,
)


class TestConfigurationDiscovery:
    def test_find_standalone_buttress_toml(self, tmp_path: Path) -> None:
        cfg = tmp_path / "buttress.toml"
        cfg.write_text("source_roots = ['src']\n", encoding="utf-8")

        found = find_config_file(tmp_path)
        assert found == cfg

    def test_find_pyproject_toml(self, tmp_path: Path) -> None:
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text("[tool.buttress]\nsource_roots = ['src']\n", encoding="utf-8")

        found = find_config_file(tmp_path)
        assert found == pyproject

    def test_find_explicit_config(self, tmp_path: Path) -> None:
        custom = tmp_path / "custom.toml"
        custom.write_text("source_roots = ['lib']\n", encoding="utf-8")

        found = find_config_file(tmp_path, explicit_path=custom)
        assert found == custom

    def test_explicit_config_missing_raises_error(self, tmp_path: Path) -> None:
        non_existent = tmp_path / "does_not_exist.toml"
        with pytest.raises(MissingConfigurationError):
            find_config_file(tmp_path, explicit_path=non_existent)

    def test_discover_source_roots_src_layout(self, tmp_path: Path) -> None:
        src = tmp_path / "src"
        src.mkdir()
        pkg = src / "myapp"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")

        roots = discover_source_roots(tmp_path)
        assert roots == [src]
        packages = discover_project_packages(roots)
        assert packages == ["myapp"]

    def test_discover_source_roots_flat_layout(self, tmp_path: Path) -> None:
        pkg = tmp_path / "myflatpkg"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")

        roots = discover_source_roots(tmp_path)
        assert roots == [tmp_path]
        packages = discover_project_packages(roots)
        assert packages == ["myflatpkg"]


class TestConfigurationLoader:
    def test_load_standalone_buttress_toml(self, tmp_path: Path) -> None:
        cfg_file = tmp_path / "buttress.toml"
        cfg_file.write_text(
            """
source_roots = ["src"]
project_packages = ["app"]

[[contracts]]
name = "App Layers"
type = "layers"
layers = ["api", "domain", "db"]
""",
            encoding="utf-8",
        )

        config = load_config(cfg_file)
        assert config.source_roots == ["src"]
        assert config.project_packages == ["app"]
        assert len(config.contracts) == 1
        assert config.contracts[0]["name"] == "App Layers"

    def test_load_pyproject_toml(self, tmp_path: Path) -> None:
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text(
            """
[tool.buttress]
source_roots = ["src"]

[[tool.buttress.modules]]
path = "app.domain"
depends_on = ["app.utils"]
""",
            encoding="utf-8",
        )

        config = load_config(pyproject)
        assert config.source_roots == ["src"]
        assert len(config.modules) == 1
        assert config.modules[0].path == "app.domain"
        assert config.modules[0].depends_on == ["app.utils"]

    def test_load_with_includes(self, tmp_path: Path) -> None:
        extra_file = tmp_path / "extra_contracts.toml"
        extra_file.write_text(
            """
[[contracts]]
name = "Extra Rule"
type = "forbidden"
source_modules = ["a"]
forbidden_modules = ["b"]
""",
            encoding="utf-8",
        )

        main_file = tmp_path / "buttress.toml"
        main_file.write_text(
            f"""
includes = ["{extra_file.name}"]

[[contracts]]
name = "Main Rule"
type = "forbidden"
source_modules = ["c"]
forbidden_modules = ["d"]
""",
            encoding="utf-8",
        )

        config = load_config(main_file)
        assert len(config.contracts) == 2
        names = {c["name"] for c in config.contracts}
        assert names == {"Extra Rule", "Main Rule"}

    def test_load_with_profile(self, tmp_path: Path) -> None:
        cfg_file = tmp_path / "buttress.toml"
        cfg_file.write_text(
            """
strict = false

[profiles.ci]
strict = true
treat_warnings_as_errors = true
""",
            encoding="utf-8",
        )

        config_dev = load_config(cfg_file)
        assert not config_dev.strict
        assert not config_dev.treat_warnings_as_errors

        config_ci = load_config(cfg_file, profile="ci")
        assert config_ci.strict
        assert config_ci.treat_warnings_as_errors


class TestSemanticValidation:
    def test_duplicate_contract_names_rejected(self) -> None:
        config = ButtressConfig(
            contracts=[
                {"name": "RuleA", "type": "independence", "modules": ["x", "y"]},
                {"name": "RuleA", "type": "independence", "modules": ["a", "b"]},
            ]
        )
        with pytest.raises(ConflictingConfigurationError, match="Duplicate contract name"):
            validate_configuration_semantics(config)

    def test_unknown_contract_type_rejected(self) -> None:
        config = ButtressConfig(
            contracts=[
                {"name": "Mystery", "type": "non_existent_type"},
            ]
        )
        with pytest.raises(UnknownContractTypeError):
            validate_configuration_semantics(config)

    def test_layers_contract_minimum_count(self) -> None:
        config = ButtressConfig(
            contracts=[
                {"name": "OneLayer", "type": "layers", "layers": ["single_layer"]},
            ]
        )
        with pytest.raises(ConflictingConfigurationError, match="at least 2 layers"):
            validate_configuration_semantics(config)

    def test_duplicate_layer_names_rejected(self) -> None:
        config = ButtressConfig(
            contracts=[
                {"name": "DupLayers", "type": "layers", "layers": ["api", "domain", "api"]},
            ]
        )
        with pytest.raises(ConflictingConfigurationError, match="duplicate layer names"):
            validate_configuration_semantics(config)

    def test_conflicting_module_depends_and_cannot_depend(self) -> None:
        from buttress.configuration.models import ModuleConfig

        config = ButtressConfig(
            modules=[
                ModuleConfig(
                    path="app.domain",
                    depends_on=["app.infra"],
                    cannot_depend_on=["app.infra"],
                )
            ]
        )
        with pytest.raises(ConflictingConfigurationError, match="conflicting declarations"):
            validate_configuration_semantics(config)


    def test_custom_contract_semantic_validation_valid(self) -> None:
        config = ButtressConfig(
            contracts=[
                {
                    "name": "CustomRule",
                    "type": "custom",
                    "capability": "forbidden_dependencies",
                    "source_modules": ["app.web"],
                    "forbidden_modules": ["app.db"],
                }
            ]
        )
        # Should not raise
        validate_configuration_semantics(config)

    def test_custom_contract_semantic_validation_unknown_capability(self) -> None:
        config = ButtressConfig(
            contracts=[
                {
                    "name": "InvalidRule",
                    "type": "custom",
                    "capability": "non_existent_capability",
                }
            ]
        )
        with pytest.raises(ConflictingConfigurationError, match="unknown capability"):
            validate_configuration_semantics(config)

    def test_custom_contract_semantic_validation_missing_fields(self) -> None:
        config = ButtressConfig(
            contracts=[
                {
                    "name": "IncompleteRule",
                    "type": "custom",
                    "capability": "forbidden_dependencies",
                    "source_modules": ["app.web"],
                    # missing forbidden_modules/forbidden_pattern
                }
            ]
        )
        with pytest.raises(ConflictingConfigurationError, match="requires source pattern/modules and forbidden"):
            validate_configuration_semantics(config)

    def test_contracts_table_array_normalization(self) -> None:
        # Test dict structure parsing from [[contracts.forbidden]] or [[contracts.custom]]
        config = ButtressConfig(
            contracts={  # type: ignore[arg-type]
                "forbidden": [
                    {"name": "NoLegacy", "source_modules": ["app.api"], "forbidden_modules": ["app.legacy"]}
                ],
                "layers": [
                    {"name": "LayersRule", "layers": ["ui", "service", "repo"]}
                ],
            }
        )
        assert isinstance(config.contracts, list)
        assert len(config.contracts) == 2
        assert config.contracts[0]["name"] == "NoLegacy"
        assert config.contracts[0]["type"] == "forbidden"
        assert config.contracts[1]["name"] == "LayersRule"
        assert config.contracts[1]["type"] == "layers"


class TestJsonSchemaAndPrecedence:
    def test_generate_json_schema(self) -> None:
        schema = generate_json_schema()
        assert "$defs" in schema or "properties" in schema
        assert "source_roots" in schema["properties"]
        assert "contracts" in schema["properties"]

    def test_export_json_schema(self, tmp_path: Path) -> None:
        out = tmp_path / "schema.json"
        export_json_schema(out)
        assert out.is_file()
        content = json.loads(out.read_text(encoding="utf-8"))
        assert "title" in content or "properties" in content

    def test_resolve_project_configuration(self, tmp_path: Path) -> None:
        src = tmp_path / "src"
        src.mkdir()
        pkg = src / "demo"
        pkg.mkdir()
        (pkg / "__init__.py").write_text("", encoding="utf-8")

        ctx = ApplicationContext(project_root=tmp_path)
        config, path = resolve_project_configuration(ctx)
        assert config.source_roots == ["src"]
        assert config.project_packages == ["demo"]

