"""Registry and factory for architectural contracts and custom plugins.

Adheres strictly to CONTRACTS.md Section 9 and ARCHITECTURE.md Layer 6.
"""

from __future__ import annotations

from typing import Any, Type

from buttress.contracts.acyclic_siblings import AcyclicSiblingsContract
from buttress.contracts.base import BaseContract
from buttress.contracts.forbidden import ForbiddenContract
from buttress.contracts.independence import IndependenceContract
from buttress.contracts.layers import LayersContract
from buttress.contracts.module_policy import ModulePolicyContract
from buttress.contracts.protected import ProtectedContract
from buttress.contracts.public_interface import PublicInterfaceContract
from buttress.domain.exceptions import UnknownContractTypeError
from buttress.domain.finding import Severity


class ContractRegistry:
    """Central registry for all built-in and plugin-provided contract evaluators."""

    def __init__(self) -> None:
        self._registry: dict[str, Type[BaseContract]] = {
            "forbidden": ForbiddenContract,
            "protected": ProtectedContract,
            "layers": LayersContract,
            "independence": IndependenceContract,
            "acyclic_siblings": AcyclicSiblingsContract,
            "module_policy": ModulePolicyContract,
            "public_interface": PublicInterfaceContract,
        }
        self._discover_entry_points()

    def _discover_entry_points(self) -> None:
        """Discover external custom contract plugins registered via buttress.contracts entry points."""
        try:
            import sys
            if sys.version_info >= (3, 10):
                from importlib.metadata import entry_points
                eps = entry_points(group="buttress.contracts")
            else:
                import pkg_resources
                eps = [ep for ep in pkg_resources.iter_entry_points("buttress.contracts")]
            for ep in eps:
                try:
                    contract_cls = ep.load()
                    if issubclass(contract_cls, BaseContract):
                        self.register(ep.name, contract_cls)
                except Exception:
                    pass
        except Exception:
            pass

    def register(self, contract_type: str, contract_cls: Type[BaseContract]) -> None:
        """Register a new built-in or custom contract type."""
        self._registry[contract_type.lower()] = contract_cls

    def get_contract_class(self, contract_type: str) -> Type[BaseContract]:
        """Lookup contract class by type string."""
        cls = self._registry.get(contract_type.lower())
        if not cls:
            raise UnknownContractTypeError(
                contract_type,
                available_types=sorted(self._registry.keys()),
            )
        return cls

    def create_contract(self, config_dict: dict[str, Any]) -> BaseContract:
        """Factory method building a typed contract instance from configuration dictionary."""
        c_type = config_dict.get("type", "").lower()
        cls = self.get_contract_class(c_type)

        # Extract common metadata fields
        name = config_dict["name"]
        raw_sev = config_dict.get("severity", "error")
        severity = Severity(raw_sev) if isinstance(raw_sev, str) else raw_sev
        guidance = config_dict.get("guidance")
        rationale = config_dict.get("rationale")
        team_owner = config_dict.get("team_owner")
        ignore_imports = config_dict.get("ignore_imports", [])

        if c_type == "forbidden":
            return ForbiddenContract(
                name=name,
                source_modules=config_dict["source_modules"],
                forbidden_modules=config_dict["forbidden_modules"],
                allow_indirect=config_dict.get("allow_indirect", False),
                as_packages=config_dict.get("as_packages", True),
                ignore_imports=ignore_imports,
                severity=severity,
                guidance=guidance,
                rationale=rationale,
                team_owner=team_owner,
            )
        elif c_type == "protected":
            return ProtectedContract(
                name=name,
                packages=config_dict["packages"],
                allowed_importers=config_dict["allowed_importers"],
                ignore_imports=ignore_imports,
                severity=severity,
                guidance=guidance,
                rationale=rationale,
                team_owner=team_owner,
            )
        elif c_type == "layers":
            return LayersContract(
                name=name,
                layers=config_dict.get("layers", []),
                containers=config_dict.get("containers"),
                optional_layers=config_dict.get("optional_layers"),
                exhaustive=config_dict.get("exhaustive", False),
                exhaustive_ignores=config_dict.get("exhaustive_ignores"),
                closed=config_dict.get("closed", False),
                dimensions=config_dict.get("dimensions"),
                ignore_imports=ignore_imports,
                severity=severity,
                guidance=guidance,
                rationale=rationale,
                team_owner=team_owner,
            )
        elif c_type == "independence":
            return IndependenceContract(
                name=name,
                modules=config_dict["modules"],
                ignore_imports=ignore_imports,
                severity=severity,
                guidance=guidance,
                rationale=rationale,
                team_owner=team_owner,
            )
        elif c_type == "acyclic_siblings":
            return AcyclicSiblingsContract(
                name=name,
                parent_package=config_dict["parent_package"],
                recursive=config_dict.get("recursive", True),
                max_depth=config_dict.get("max_depth"),
                ignore_imports=ignore_imports,
                severity=severity,
                guidance=guidance,
                rationale=rationale,
                team_owner=team_owner,
            )
        elif c_type == "public_interface":
            return PublicInterfaceContract(
                name=name,
                module_path=config_dict["module_path"],
                public_interface=config_dict["public_interface"],
                exclusive=config_dict.get("exclusive", True),
                severity=severity,
                guidance=guidance,
                rationale=rationale,
                team_owner=team_owner,
            )

        # Fallback for generic/plugin contracts
        extra_kwargs = {k: v for k, v in config_dict.items() if k not in ("name", "type")}
        return cls(name=name, **extra_kwargs)

