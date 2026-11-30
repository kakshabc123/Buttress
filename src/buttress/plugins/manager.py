"""Custom contract plugin discovery, loading, and registration engine.

Discovers third-party contract extensions via Python packaging entry points (group 'buttress.contracts'),
and supports explicit dynamic contract factory registration.
"""

from __future__ import annotations

import importlib
import inspect
import logging
from typing import Any, Optional, Sequence, Type, cast

from buttress.contracts.base import BaseContract
from buttress.contracts.registry import ContractRegistry, iter_contract_entry_points
from buttress.domain.exceptions import PluginLoadError

logger = logging.getLogger(__name__)


class PluginManager:
    """Manages discovery and dynamic loading of custom contract plugins."""

    ENTRY_POINT_GROUP = "buttress.contracts"

    def __init__(self, registry: Optional[ContractRegistry] = None) -> None:
        self.registry = registry or ContractRegistry()
        self._discovery_errors: dict[str, str] = dict(self.registry.entry_point_errors)

    @property
    def discovery_errors(self) -> dict[str, str]:
        """Return entry-point discovery failures keyed by plugin identifier."""
        return dict(self._discovery_errors)

    def discover_entry_points(self, *, strict: bool = False) -> list[str]:
        """Discover and register plugins advertised via the buttress.contracts entry point.

        Broken plugins are isolated and logged so healthy plugins continue loading.
        Pass ``strict=True`` to raise ``PluginLoadError`` if any plugin failed to load.
        """
        loaded_names: list[str] = []
        self._discovery_errors.clear()
        errors: list[PluginLoadError] = []

        try:
            eps = iter_contract_entry_points(self.ENTRY_POINT_GROUP)
        except Exception as exc:
            reason = f"Failed to enumerate '{self.ENTRY_POINT_GROUP}' entry points: {exc}"
            self._discovery_errors["__discovery__"] = reason
            self.registry.record_entry_point_error("__discovery__", reason)
            logger.warning(reason)
            if strict:
                raise PluginLoadError("__discovery__", reason) from exc
            return loaded_names

        for ep in eps:
            existing_meta = self.registry.get_metadata(ep.name)
            if existing_meta and existing_meta.is_builtin:
                continue
            try:
                contract_cls = ep.load()
                self.register_contract_class(
                    contract_cls,
                    name=ep.name,
                    allow_override=(existing_meta is not None and not existing_meta.is_builtin),
                )
                loaded_names.append(ep.name)
            except Exception as exc:
                if isinstance(exc, PluginLoadError):
                    err = exc
                    reason = str(exc)
                else:
                    reason = f"Failed to import entry point '{getattr(ep, 'value', ep.name)}': {exc}"
                    err = PluginLoadError(plugin_identifier=ep.name, reason=reason)
                self._discovery_errors[ep.name] = reason
                self.registry.record_entry_point_error(ep.name, reason)
                logger.warning("Skipping invalid contract plugin '%s': %s", ep.name, reason)
                errors.append(err)

        if strict and errors:
            raise errors[0]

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
        except AttributeError as exc:
            raise PluginLoadError(target, f"Module '{module_name}' has no attribute '{attr_name}'.") from exc

        self.validate_contract_class(cls, target)
        return cast(Type[BaseContract], cls)

    def register_contract_class(
        self,
        contract_cls: Type[BaseContract],
        name: Optional[str] = None,
        allow_override: bool = False,
    ) -> str:
        """Register a validated custom contract class with the ContractRegistry."""
        self.validate_contract_class(contract_cls, str(contract_cls))

        # Use explicit contract_type attribute (ignoring default 'custom') or class name
        c_type = name
        if not c_type:
            raw_type = getattr(contract_cls, "contract_type", None)
            if isinstance(raw_type, str) and raw_type.strip() and raw_type != "custom":
                c_type = raw_type.strip()
            else:
                c_type = contract_cls.__name__.lower()
                if c_type.endswith("contract"):
                    c_type = c_type[:-8]

        self.registry.register(c_type, contract_cls, allow_override=allow_override)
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

