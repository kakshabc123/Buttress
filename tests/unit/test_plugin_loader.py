"""Unit tests for custom contract plugin discovery and local class loader (Milestone M4)."""

from __future__ import annotations

from pathlib import Path
import pytest

from buttress.contracts.base import BaseContract, ContractBase, ContractResult
from buttress.contracts.registry import ContractRegistry
from buttress.domain.exceptions import PluginLoadError, SecurityTraversalError
from buttress.domain.graph import DependencyGraph
from buttress.plugins.loader import PluginLoader


def test_load_valid_file_contract(tmp_path: Path) -> None:
    """Test loading a valid contract class from a python file."""
    plugin_file = tmp_path / "custom_contract.py"
    plugin_file.write_text(
        """from buttress.contracts.base import ContractBase, ContractResult

class NamingRuleContract(ContractBase):
    contract_type = "naming_rule"
    description = "Enforces naming rules on modules"
    required_fields = ("prefix",)

    def __init__(self, name: str, prefix: str = "app_", **kwargs):
        super().__init__(name, **kwargs)
        self.prefix = prefix

    def evaluate(self, graph, context=None):
        return self.create_result(passed=True)
""",
        encoding="utf-8",
    )

    registry = ContractRegistry(discover_entrypoints=False)
    loader = PluginLoader(registry=registry, project_root=tmp_path)

    classes = loader.load_file("custom_contract.py")
    assert len(classes) == 1
    assert classes[0].__name__ == "NamingRuleContract"

    assert registry.is_registered("naming_rule")
    meta = registry.get_metadata("naming_rule")
    assert meta is not None
    assert meta.description == "Enforces naming rules on modules"
    assert meta.required_fields == ("prefix",)
    assert not meta.is_builtin


def test_load_file_with_explicit_class_name(tmp_path: Path) -> None:
    """Test loading a specific class using target_class or path:Class syntax."""
    plugin_file = tmp_path / "multi_contracts.py"
    plugin_file.write_text(
        """from buttress.contracts.base import ContractBase

class FirstContract(ContractBase):
    contract_type = "first_rule"
    def evaluate(self, graph, context=None):
        return self.create_result(passed=True)

class SecondContract(ContractBase):
    contract_type = "second_rule"
    def evaluate(self, graph, context=None):
        return self.create_result(passed=True)
""",
        encoding="utf-8",
    )

    registry = ContractRegistry(discover_entrypoints=False)
    loader = PluginLoader(registry=registry, project_root=tmp_path)

    # Load only SecondContract via load_target("multi_contracts.py:SecondContract")
    classes = loader.load_target("multi_contracts.py:SecondContract")
    assert len(classes) == 1
    assert classes[0].__name__ == "SecondContract"
    assert registry.is_registered("second_rule")
    assert not registry.is_registered("first_rule")


def test_load_file_with_register_contracts_hook(tmp_path: Path) -> None:
    """Test loading a file that declares a register_contracts hook function."""
    plugin_file = tmp_path / "hook_plugin.py"
    plugin_file.write_text(
        """from buttress.contracts.base import ContractBase

class HookedContract(ContractBase):
    def evaluate(self, graph, context=None):
        return self.create_result(passed=True)

def register_contracts(registry):
    registry.register("hooked_rule", HookedContract, description="Registered via hook")
""",
        encoding="utf-8",
    )

    registry = ContractRegistry(discover_entrypoints=False)
    loader = PluginLoader(registry=registry, project_root=tmp_path)

    loader.load_file("hook_plugin.py")
    assert registry.is_registered("hooked_rule")
    meta = registry.get_metadata("hooked_rule")
    assert meta is not None
    assert meta.description == "Registered via hook"


def test_path_traversal_prevention(tmp_path: Path) -> None:
    """Test that attempting to load a plugin outside the project root raises SecurityTraversalError."""
    inside_dir = tmp_path / "project"
    inside_dir.mkdir()
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()

    outside_file = outside_dir / "malicious.py"
    outside_file.write_text("class Evil: pass\n", encoding="utf-8")

    loader = PluginLoader(project_root=inside_dir, allow_external_paths=False)

    with pytest.raises(SecurityTraversalError, match="outside project root"):
        loader.load_file("../outside/malicious.py")


def test_nonexistent_file_raises_plugin_load_error(tmp_path: Path) -> None:
    """Test that loading a non-existent file raises PluginLoadError."""
    loader = PluginLoader(project_root=tmp_path)
    with pytest.raises(PluginLoadError, match="does not exist"):
        loader.load_file("missing_plugin.py")


def test_non_python_extension_raises_plugin_load_error(tmp_path: Path) -> None:
    """Test that loading a non-.py file raises PluginLoadError."""
    txt_file = tmp_path / "rules.txt"
    txt_file.write_text("not python", encoding="utf-8")

    loader = PluginLoader(project_root=tmp_path)
    with pytest.raises(PluginLoadError, match="must have a '.py' extension"):
        loader.load_file("rules.txt")


def test_syntax_error_in_plugin_raises_plugin_load_error(tmp_path: Path) -> None:
    """Test that syntax errors in plugin files raise PluginLoadError with context."""
    bad_file = tmp_path / "broken.py"
    bad_file.write_text("def broken_syntax(:\n", encoding="utf-8")

    loader = PluginLoader(project_root=tmp_path)
    with pytest.raises(PluginLoadError, match="Error executing plugin file"):
        loader.load_file("broken.py")


def test_not_subclass_of_base_contract_raises(tmp_path: Path) -> None:
    """Test that classes not subclassing BaseContract are rejected."""
    bad_file = tmp_path / "not_a_contract.py"
    bad_file.write_text(
        """class PlainObject:
    pass
""",
        encoding="utf-8",
    )

    loader = PluginLoader(project_root=tmp_path)
    with pytest.raises(PluginLoadError, match="No valid concrete BaseContract subclasses"):
        loader.load_file("not_a_contract.py")


def test_abstract_class_raises(tmp_path: Path) -> None:
    """Test that abstract contracts without evaluate cannot be loaded directly."""
    abstract_file = tmp_path / "abstract_plugin.py"
    abstract_file.write_text(
        """from buttress.contracts.base import BaseContract

class IncompleteContract(BaseContract):
    contract_type = "incomplete"
""",
        encoding="utf-8",
    )

    loader = PluginLoader(project_root=tmp_path)
    with pytest.raises(PluginLoadError, match="is abstract"):
        loader.load_file("abstract_plugin.py", target_class="IncompleteContract")


def test_load_all_multiple_targets(tmp_path: Path) -> None:
    """Test loading multiple contract plugins in batch."""
    p1 = tmp_path / "rule_one.py"
    p1.write_text(
        """from buttress.contracts.base import ContractBase
class RuleOne(ContractBase):
    contract_type = "rule_one"
    def evaluate(self, graph, context=None):
        return self.create_result(passed=True)
""",
        encoding="utf-8",
    )

    p2 = tmp_path / "rule_two.py"
    p2.write_text(
        """from buttress.contracts.base import ContractBase
class RuleTwo(ContractBase):
    contract_type = "rule_two"
    def evaluate(self, graph, context=None):
        return self.create_result(passed=True)
""",
        encoding="utf-8",
    )

    registry = ContractRegistry(discover_entrypoints=False)
    loader = PluginLoader(registry=registry, project_root=tmp_path)

    loaded_types = loader.load_all(["rule_one.py", "rule_two.py"])
    assert loaded_types == ["rule_one", "rule_two"]
    assert registry.is_registered("rule_one")
    assert registry.is_registered("rule_two")
