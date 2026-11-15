"""Custom contract plugin discovery, loading, and registration engine.

Discovers third-party contract extensions via Python packaging entry points (group 'buttress.contracts'),
and supports explicit dynamic contract factory registration.
Adheres strictly to CONTRACTS.md Section 18, FEATURES.md Section 25.1 (IL-22), and CR-10.
"""

from __future__ import annotations

import importlib
import importlib.metadata
import inspect
import sys
from typing import Optional, Sequence, Type

from buttress.contracts.base import BaseContract
from buttress.contracts.registry import ContractRegistry
from buttress.domain.exceptions import ButtressError


class PluginLoadError(ButtressError):
    """Raised when a custom contract plugin fails to load or does not conform to BaseContract."""

    def __init__(self, plugin_identifier: str, reason: str) -> None:
        super().__init__(
            message=f"Failed to load contract plugin '{plugin_identifier}': {reason}",
            error_code="PLUGIN_LOAD_ERROR",
            remediation="Ensure the plugin is installed in the current environment and exports a valid BaseContract subclass.",
        )


class PluginManager:
    """Manages discovery and dynamic loading of custom contract plugins."""

    ENTRY_POINT_GROUP = "buttress.contracts"

    def __init__(self, registry: Optional[ContractRegistry] = None) -> None:
        self.registry = registry or ContractRegistry()

    def discover_entry_points(self) -> list[str]:
        """Discover and register plugins advertised via the buttress.contracts entry point."""
        loaded_names: list[str] = []
        try:
            if sys.version_info >= (3, 10):
                eps = importlib.metadata.entry_points(group=self.ENTRY_POINT_GROUP)
            else:
                all_eps = importlib.metadata.entry_points()
                eps = all_eps.get(self.ENTRY_POINT_GROUP, [])

            for ep in eps:
                try:
                    contract_cls = ep.load()
                    self.register_contract_class(contract_cls, name=ep.name)
                    loaded_names.append(ep.name)
                except Exception as exc:
                    raise PluginLoadError(
                        plugin_identifier=ep.name,
                        reason=f"Failed to import entry point '{ep.value}': {exc}",
                    ) from exc
        except Exception as exc:
            if isinstance(exc, PluginLoadError):
                raise
            # If metadata lookup itself fails unexpectedly
            pass

        return loaded_names

    def load_from_string(self, target: str) -> Type[BaseContract]:
        """Dynamically import a contract class from a dot-path or module:attribute string."""
        if not target or not isinstance(target, str):
            raise PluginLoadError(str(target), "Target specification must be a non-empty string.")

        if ":" in target:
            module_name, attr_name = target.split(":", 1)
        else:
            parts = target.rsplit(".", 1)
            if len(parts) == 2:
                module_name, attr_name = parts
            else:
                raise PluginLoadError(
                    target,
                    "Invalid target format. Expected 'module.submodule.ClassName' or 'module.submodule:ClassName'.",
                )

        try:
            mod = importlib.import_module(module_name)
        except Exception as exc:
            raise PluginLoadError(target, f"Could not import module '{module_name}': {exc}") from exc

        try:
            cls = getattr(mod, attr_name)
        except AttributeError:
            raise PluginLoadError(target, f"Module '{module_name}' has no attribute '{attr_name}'.")

        self.validate_contract_class(cls, target)
        return cls

    def register_contract_class(
        self,
        contract_cls: Type[BaseContract],
        name: Optional[str] = None,
    ) -> str:
        """Register a validated custom contract class with the ContractRegistry."""
        self.validate_contract_class(contract_cls, str(contract_cls))

        # Use contract_type attribute or class name if not specified
        c_type = name
        if not c_type:
            # Check if class has default contract_type attribute or instantiate a temporary dummy
            c_type = getattr(contract_cls, "contract_type", None)
            if not c_type or not isinstance(c_type, str):
                c_type = contract_cls.__name__.lower()
                if c_type.endswith("contract"):
                    c_type = c_type[:-8]

        self.registry.register(c_type, contract_cls)
        return c_type

    def load_and_register_all(self, plugin_paths: Sequence[str]) -> list[str]:
        """Load and register multiple contract plugins from strings."""
        registered: list[str] = []
        for path in plugin_paths:
            cls = self.load_from_string(path)
            c_type = self.register_contract_class(cls)
            registered.append(c_type)
        return registered

    def validate_contract_class(self, cls: Any, identifier: str) -> None:
        """Verify that cls is a concrete class implementing BaseContract."""
        if not inspect.isclass(cls):
            raise PluginLoadError(identifier, f"Target '{cls}' is not a class.")

        if not issubclass(cls, BaseContract):
            raise PluginLoadError(
                identifier,
                f"Class '{cls.__name__}' must inherit from buttress.contracts.base.BaseContract.",
            )

        if inspect.isabstract(cls):
            raise PluginLoadError(
                identifier,
                f"Class '{cls.__name__}' is abstract and cannot be directly registered as a contract evaluator.",
            )

