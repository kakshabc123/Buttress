"""Unit tests for Milestone M3: Contract Registry & Custom Registration."""

import pytest
from buttress.contracts.base import ContractBase
from buttress.contracts.registry import ContractMetadata, ContractRegistry
from buttress.domain.exceptions import UnknownContractTypeError
from buttress.domain.finding import Severity
from buttress.domain.graph import DependencyGraph


class DummyNamingRule(ContractBase):
    contract_type = "dummy_naming"
    description = "Enforce naming rules."
    required_fields = ("naming_pattern",)
    optional_fields = ("strict_mode",)

    def __init__(self, name: str, *, naming_pattern: str, strict_mode: bool = False, **kwargs):
        super().__init__(name, **kwargs)
        self.naming_pattern = naming_pattern
        self.strict_mode = strict_mode

    def evaluate(self, graph: DependencyGraph, context=None):
        return self.create_result(passed=True)


def test_registry_initialization_builtins():
    registry = ContractRegistry(discover_entrypoints=False)
    types = registry.list_types()

    # 7 built-ins present
    assert "forbidden" in types
    assert "layers" in types
    assert "independence" in types
    assert "protected" in types
    assert "acyclic_siblings" in types
    assert "module_policy" in types
    assert "public_interface" in types
    assert registry.is_builtin("forbidden")
    assert registry.is_builtin("layers")


def test_custom_contract_registration_and_metadata():
    registry = ContractRegistry(discover_entrypoints=False)
    registry.register(
        contract_type="dummy_naming",
        contract_cls=DummyNamingRule,
        source="local:test",
    )

    assert registry.is_registered("dummy_naming")
    assert not registry.is_builtin("dummy_naming")

    meta = registry.get_metadata("dummy_naming")
    assert meta is not None
    assert meta.contract_type == "dummy_naming"
    assert meta.class_name == "DummyNamingRule"
    assert meta.required_fields == ("naming_pattern",)
    assert meta.optional_fields == ("strict_mode",)
    assert meta.source == "local:test"
    assert meta.description == "Enforce naming rules."


def test_duplicate_registration_rejected():
    registry = ContractRegistry(discover_entrypoints=False)
    registry.register("dummy_naming", DummyNamingRule)

    # Re-registering without allow_override raises ValueError
    with pytest.raises(ValueError, match="already registered"):
        registry.register("dummy_naming", DummyNamingRule)


def test_builtin_overwrite_rejected():
    registry = ContractRegistry(discover_entrypoints=False)
    with pytest.raises(ValueError, match="Cannot overwrite built-in"):
        registry.register("forbidden", DummyNamingRule)


def test_invalid_class_rejected():
    registry = ContractRegistry(discover_entrypoints=False)
    class NotAContract:
        pass

    with pytest.raises(TypeError, match="must inherit from BaseContract"):
        registry.register("invalid", NotAContract)  # type: ignore


def test_unregister_custom_and_builtin_protection():
    registry = ContractRegistry(discover_entrypoints=False)
    registry.register("dummy_naming", DummyNamingRule)
    assert registry.is_registered("dummy_naming")

    # Built-in cannot be unregistered
    with pytest.raises(ValueError, match="Cannot unregister built-in"):
        registry.unregister("forbidden")

    # Custom can be unregistered
    assert registry.unregister("dummy_naming") is True
    assert not registry.is_registered("dummy_naming")


def test_create_custom_contract_success():
    registry = ContractRegistry(discover_entrypoints=False)
    registry.register("dummy_naming", DummyNamingRule)

    contract = registry.create_contract({
        "name": "CheckServiceNaming",
        "type": "dummy_naming",
        "naming_pattern": "*_service",
        "strict_mode": True,
        "severity": "warning",
        "guidance": "Follow naming conventions",
    })

    assert isinstance(contract, DummyNamingRule)
    assert contract.name == "CheckServiceNaming"
    assert contract.naming_pattern == "*_service"
    assert contract.strict_mode is True
    assert contract.severity == Severity.WARNING
    assert contract.guidance == "Follow naming conventions"


def test_create_custom_contract_missing_required_field():
    registry = ContractRegistry(discover_entrypoints=False)
    registry.register("dummy_naming", DummyNamingRule)

    with pytest.raises(ValueError, match="missing required field"):
        registry.create_contract({
            "name": "CheckServiceNaming",
            "type": "dummy_naming",
            # missing naming_pattern
        })


def test_unknown_contract_type_error():
    registry = ContractRegistry(discover_entrypoints=False)
    with pytest.raises(UnknownContractTypeError):
        registry.get_contract_class("nonexistent_type")
