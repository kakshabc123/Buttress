"""Registry and factory for architectural contracts and custom plugins."""

from __future__ import annotations

import importlib.metadata
import inspect
import logging
from dataclasses import dataclass
from typing import Any, Optional, Sequence, Type, cast

from buttress.contracts.acyclic_siblings import AcyclicSiblingsContract
from buttress.contracts.base import BaseContract
from buttress.contracts.declarative import DeclarativeContract
from buttress.contracts.forbidden import ForbiddenContract
from buttress.contracts.independence import IndependenceContract
from buttress.contracts.layers import LayersContract
from buttress.contracts.module_policy import ModulePolicyContract
from buttress.contracts.protected import ProtectedContract
from buttress.contracts.public_interface import PublicInterfaceContract
from buttress.domain.exceptions import UnknownContractTypeError
from buttress.domain.finding import Severity

logger = logging.getLogger(__name__)


def iter_contract_entry_points(group: str = "buttress.contracts") -> Sequence[Any]:
    """Return discovered entry points for the given plugin group."""
    raw: Any
    try:
        raw = importlib.metadata.entry_points(group=group)
    except TypeError:
        raw = importlib.metadata.entry_points()
    if hasattr(raw, "select"):
        return tuple(raw.select(group=group))
    if isinstance(raw, dict):
        return tuple(raw.get(group, ()))
    return tuple(raw)


@dataclass(frozen=True)
class ContractMetadata:
    """Introspective metadata describing a built-in or custom contract type."""

    contract_type: str
    contract_cls: Type[BaseContract]
    is_builtin: bool
    description: str = ""
    required_fields: tuple[str, ...] = ()
    optional_fields: tuple[str, ...] = ()
    source: str = "builtin"

    @property
    def class_name(self) -> str:
        return self.contract_cls.__name__

    def to_dict(self) -> dict[str, Any]:
        return {
            "contract_type": self.contract_type,
            "class_name": self.contract_cls.__name__,
            "is_builtin": self.is_builtin,
            "description": self.description,
            "required_fields": list(self.required_fields),
            "optional_fields": list(self.optional_fields),
            "source": self.source,
        }


class ContractRegistry:
    """Central registry for all built-in and plugin-provided contract evaluators."""

    def __init__(self, discover_entrypoints: bool = True) -> None:
        self._registry: dict[str, Type[BaseContract]] = {}
        self._metadata: dict[str, ContractMetadata] = {}
        self._entry_point_errors: dict[str, str] = {}

        # Register standard built-in contracts
        self._register_builtins()

        # Discover entrypoints if enabled
        if discover_entrypoints:
            self._discover_entry_points()

    @property
    def entry_point_errors(self) -> dict[str, str]:
        """Mapping of entry-point plugin identifiers to load/validation error reasons."""
        return dict(self._entry_point_errors)

    def record_entry_point_error(self, name: str, reason: str) -> None:
        """Record a plugin entry-point discovery error for diagnostics reporting."""
        self._entry_point_errors[name] = reason

    def _register_builtins(self) -> None:
        """Register the 7 canonical built-in contracts."""
        builtins: list[tuple[str, Type[BaseContract], str, tuple[str, ...], tuple[str, ...]]] = [
            (
                "forbidden",
                ForbiddenContract,
                "Prohibits direct or indirect dependency relationships from source modules to forbidden targets.",
                ("source_modules", "forbidden_modules"),
                ("allow_indirect", "as_packages", "ignore_imports"),
            ),
            (
                "protected",
                ProtectedContract,
                "Ensures modules within protected packages can only be imported by explicitly authorized clients.",
                ("packages", "allowed_importers"),
                ("ignore_imports",),
            ),
            (
                "layers",
                LayersContract,
                "Enforces strict unidirectional downward architecture flow across declared layers.",
                (),
                ("layers", "dimensions", "containers", "optional_layers", "exhaustive", "closed", "ignore_imports"),
            ),
            (
                "independence",
                IndependenceContract,
                "Enforces mutual isolation among a group of peer packages or domain modules.",
                ("modules",),
                ("ignore_imports",),
            ),
            (
                "acyclic_siblings",
                AcyclicSiblingsContract,
                "Asserts absence of circular dependencies among peer subpackages under a parent package root.",
                ("parent_package",),
                ("recursive", "max_depth", "ignore_imports"),
            ),
            (
                "module_policy",
                ModulePolicyContract,
                "Enforces explicit module boundaries, depends_on allowlists, cannot_depend_on, and visibility.",
                (),
                ("policies", "ignore_imports"),
            ),
            (
                "public_interface",
                PublicInterfaceContract,
                "Restricts cross-module imports to symbols explicitly exported in __all__ or declared interfaces.",
                ("module_path", "public_interface"),
                ("exclusive", "ignore_imports"),
            ),
        ]

        for c_type, cls, desc, req, opt in builtins:
            self.register(
                contract_type=c_type,
                contract_cls=cls,
                is_builtin=True,
                description=desc,
                required_fields=req,
                optional_fields=opt,
                source="builtin",
                allow_override=True,
            )

        # Register generic declarative custom contract builder
        declarative_opts = (
            "capability",
            "source_pattern",
            "forbidden_pattern",
            "source_modules",
            "forbidden_modules",
            "allowed_targets",
            "module_pattern",
            "metric",
            "max_count",
            "required_prefix",
            "required_suffix",
            "regex_pattern",
            "match_target",
            "match_full_path",
            "ownership_map",
            "disallow_cross_boundary",
            "allowed_cross_boundary",
            "restricted_targets",
            "allowed_importers",
            "allow_indirect",
            "as_packages",
            "exceptions",
            "ignore_imports",
        )
        self.register(
            contract_type="custom",
            contract_cls=DeclarativeContract,
            is_builtin=False,
            description="Declarative Custom Contract Builder. Author custom rules (dependency limits, naming, boundaries, allowed/restricted imports) declaratively.",
            required_fields=(),
            optional_fields=declarative_opts,
            source="custom_builder",
            allow_override=True,
        )
        self.register(
            contract_type="declarative",
            contract_cls=DeclarativeContract,
            is_builtin=False,
            description="Declarative Custom Contract Builder. Author custom rules declaratively.",
            required_fields=(),
            optional_fields=declarative_opts,
            source="custom_builder",
            allow_override=True,
        )

    def _discover_entry_points(self) -> None:
        """Discover external custom contract plugins registered via buttress.contracts entry points."""
        self._entry_point_errors.clear()
        try:
            eps = iter_contract_entry_points("buttress.contracts")
        except Exception as exc:
            reason = f"Failed to enumerate 'buttress.contracts' entry points: {exc}"
            self._entry_point_errors["__discovery__"] = reason
            logger.warning(reason)
            return

        for ep in eps:
            existing_meta = self._metadata.get(ep.name)
            if existing_meta and existing_meta.is_builtin:
                continue
            try:
                contract_cls = ep.load()
                if not inspect.isclass(contract_cls) or not issubclass(contract_cls, BaseContract):
                    raise TypeError(
                        f"Entry point '{ep.name}' resolved to {contract_cls!r}, which does not inherit from BaseContract."
                    )
                if inspect.isabstract(contract_cls):
                    raise TypeError(
                        f"Entry point '{ep.name}' references abstract class '{contract_cls.__name__}'."
                    )
                self.register(
                    contract_type=ep.name,
                    contract_cls=contract_cls,
                    is_builtin=False,
                    source=f"entrypoint:{ep.name}",
                )
            except Exception as exc:
                reason = f"Failed to load contract plugin entry point '{ep.name}': {exc}"
                self._entry_point_errors[ep.name] = reason
                logger.warning(reason)

    def register(
        self,
        contract_type: str,
        contract_cls: Type[BaseContract],
        *,
        is_builtin: bool = False,
        description: Optional[str] = None,
        required_fields: Optional[Sequence[str]] = None,
        optional_fields: Optional[Sequence[str]] = None,
        source: str = "custom",
        allow_override: bool = False,
    ) -> None:
        """Register a new built-in or custom contract evaluator class."""
        norm_type = contract_type.strip().lower()
        if not norm_type:
            raise ValueError("Contract type identifier cannot be empty.")

        if not inspect.isclass(contract_cls) or not issubclass(contract_cls, BaseContract):
            cls_label = getattr(contract_cls, "__name__", repr(contract_cls))
            raise TypeError(
                f"Contract class '{cls_label}' must inherit from BaseContract or ContractBase."
            )

        # Duplicate and collision prevention
        if norm_type in self._registry and not allow_override:
            existing_meta = self._metadata.get(norm_type)
            if existing_meta and existing_meta.is_builtin:
                raise ValueError(
                    f"Cannot overwrite built-in contract type '{norm_type}' with custom class '{contract_cls.__name__}'."
                )
            raise ValueError(
                f"Contract type '{norm_type}' is already registered by class '{self._registry[norm_type].__name__}'."
            )

        # Introspect description and fields from class attributes if not explicitly provided
        doc = (contract_cls.__doc__ or "").strip().split("\n")[0]
        desc = description or getattr(contract_cls, "description", "") or doc or f"Contract evaluator for '{norm_type}'"
        req = tuple(required_fields if required_fields is not None else getattr(contract_cls, "required_fields", ()))
        opt = tuple(optional_fields if optional_fields is not None else getattr(contract_cls, "optional_fields", ()))

        meta = ContractMetadata(
            contract_type=norm_type,
            contract_cls=contract_cls,
            is_builtin=is_builtin,
            description=desc,
            required_fields=req,
            optional_fields=opt,
            source=source,
        )

        self._registry[norm_type] = contract_cls
        self._metadata[norm_type] = meta

    def unregister(self, contract_type: str) -> bool:
        """Unregister a custom contract type (for clean isolation). Built-ins cannot be unregistered."""
        norm_type = contract_type.strip().lower()
        if norm_type not in self._registry:
            return False
        meta = self._metadata.get(norm_type)
        if meta and meta.is_builtin:
            raise ValueError(f"Cannot unregister built-in contract type '{norm_type}'.")
        del self._registry[norm_type]
        del self._metadata[norm_type]
        return True

    def get_contract_class(self, contract_type: str) -> Type[BaseContract]:
        """Lookup contract class by type string."""
        cls = self._registry.get(contract_type.lower())
        if not cls:
            raise UnknownContractTypeError(
                contract_type,
                available_types=sorted(self._registry.keys()),
            )
        return cls

    def get_metadata(self, contract_type: str) -> Optional[ContractMetadata]:
        """Lookup metadata for a contract type."""
        return self._metadata.get(contract_type.lower())

    def list_types(self) -> list[str]:
        """Return sorted list of all registered contract types."""
        return sorted(self._registry.keys())

    def list_metadata(self) -> list[ContractMetadata]:
        """Return list of metadata for all registered contract types."""
        return [self._metadata[k] for k in sorted(self._metadata.keys())]

    def is_builtin(self, contract_type: str) -> bool:
        """Return True if contract type is a built-in evaluator."""
        meta = self._metadata.get(contract_type.lower())
        return meta.is_builtin if meta else False

    def is_registered(self, contract_type: str) -> bool:
        """Return True if contract type is registered."""
        return contract_type.lower() in self._registry

    def create_contract(self, config_dict: dict[str, Any]) -> BaseContract:
        """Factory method building a typed contract instance from configuration dictionary."""
        c_type = config_dict.get("type", "").lower()
        cls = self.get_contract_class(c_type)
        meta = self.get_metadata(c_type)

        # Extract common metadata fields
        name = config_dict["name"]
        raw_sev = config_dict.get("severity", "error")
        severity = Severity(raw_sev) if isinstance(raw_sev, str) else raw_sev
        guidance = config_dict.get("guidance")
        rationale = config_dict.get("rationale")
        team_owner = config_dict.get("team_owner")
        ignore_imports = config_dict.get("ignore_imports", [])
        raw_uis = config_dict.get("unmatched_ignore_severity", "warning")
        unmatched_ignore_severity = Severity(raw_uis) if isinstance(raw_uis, str) else raw_uis

        # Validate required fields if specified in metadata
        if meta and meta.required_fields:
            missing = [f for f in meta.required_fields if f not in config_dict]
            if missing:
                raise ValueError(
                    f"Contract '{name}' of type '{c_type}' is missing required field(s): {', '.join(missing)}"
                )

        if c_type == "forbidden":
            return ForbiddenContract(
                name=name,
                source_modules=config_dict["source_modules"],
                forbidden_modules=config_dict["forbidden_modules"],
                allow_indirect=config_dict.get("allow_indirect", False),
                as_packages=config_dict.get("as_packages", True),
                ignore_imports=ignore_imports,
                unmatched_ignore_severity=unmatched_ignore_severity,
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
                unmatched_ignore_severity=unmatched_ignore_severity,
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
                unmatched_ignore_severity=unmatched_ignore_severity,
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
                unmatched_ignore_severity=unmatched_ignore_severity,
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
                unmatched_ignore_severity=unmatched_ignore_severity,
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
        elif c_type == "module_policy":
            return ModulePolicyContract(
                name=name,
                policies=config_dict.get("policies", []),
                severity=severity,
                guidance=guidance,
                rationale=rationale,
                team_owner=team_owner,
            )
        elif c_type in ("custom", "declarative"):
            extra_kwargs = {
                k: v for k, v in config_dict.items()
                if k not in ("name", "type", "severity", "guidance", "rationale", "team_owner", "ignore_imports", "unmatched_ignore_severity")
            }
            return DeclarativeContract(
                name=name,
                contract_type=c_type,
                severity=severity,
                guidance=guidance,
                rationale=rationale,
                team_owner=team_owner,
                ignore_imports=ignore_imports,
                unmatched_ignore_severity=unmatched_ignore_severity,
                **extra_kwargs,
            )

        # Custom / Plugin contract initialization
        extra_kwargs = {
            k: v for k, v in config_dict.items()
            if k not in ("name", "type", "severity", "guidance", "rationale", "team_owner", "ignore_imports")
        }

        # Check if constructor accepts standard metadata kwargs
        factory: Any = cls
        try:
            return cast(
                BaseContract,
                factory(
                    name=name,
                    contract_type=c_type,
                    severity=severity,
                    guidance=guidance,
                    rationale=rationale,
                    team_owner=team_owner,
                    ignore_imports=ignore_imports,
                    **extra_kwargs,
                ),
            )
        except TypeError:
            # Fallback for simpler custom contracts accepting name and custom kwargs
            return cls(name=name, **extra_kwargs)
