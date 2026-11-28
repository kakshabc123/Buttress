"""Semantic validator for Buttress configuration models.

Verifies contract integrity, prevents cyclic layer definitions, and detects policy conflicts.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Optional

from buttress.configuration.models import ButtressConfig, ContractType
from buttress.contracts.declarative import DeclarativeCapability
from buttress.domain.exceptions import (
    ConflictingConfigurationError,
    InvalidModulePatternError,
    UnknownContractTypeError,
)

if TYPE_CHECKING:
    from buttress.contracts.registry import ContractRegistry


def validate_configuration_semantics(
    config: ButtressConfig,
    config_path: Optional[Path] = None,
    registry: Optional[ContractRegistry] = None,
) -> None:
    """Execute deep semantic validation on resolved ButtressConfig."""
    res_str = str(config_path) if config_path else None

    # Resolve contract registry and discover any configured plugins
    if registry is None:
        from buttress.contracts.registry import ContractRegistry
        registry = ContractRegistry(discover_entrypoints=True)
        if config.plugins:
            from buttress.plugins.loader import PluginLoader
            loader = PluginLoader(registry=registry, project_root=config_path.parent if config_path else None)
            loader.load_all(config.plugins)

    valid_types = set(registry.list_types())

    # 1. Validate contract name uniqueness and specific contract rules
    contract_names: set[str] = set()

    for contract_dict in config.contracts:
        name = contract_dict.get("name")
        c_type = contract_dict.get("type")

        if not name or not isinstance(name, str):
            raise ConflictingConfigurationError(
                "Every contract must have a non-empty 'name' string.",
                resource=res_str,
            )

        if name in contract_names:
            raise ConflictingConfigurationError(
                f"Duplicate contract name detected: '{name}'. Contract names must be unique.",
                resource=res_str,
                details={"duplicate_name": name},
            )
        contract_names.add(name)

        if not c_type or not isinstance(c_type, str):
            raise ConflictingConfigurationError(
                f"Contract '{name}' is missing a valid 'type' field.",
                resource=res_str,
            )

        # Validate built-in and plugin contract types
        if c_type not in valid_types:
            raise UnknownContractTypeError(
                c_type,
                available_types=sorted(valid_types),
                resource=res_str,
            )

        # Validate required fields from contract metadata
        meta = registry.get_metadata(c_type)
        if meta and meta.required_fields:
            for req in meta.required_fields:
                if req not in contract_dict:
                    raise ConflictingConfigurationError(
                        f"Contract '{name}' of type '{c_type}' requires field '{req}'.",
                        resource=res_str,
                        details={"contract": name, "contract_type": c_type, "missing_field": req},
                    )

        if c_type == ContractType.LAYERS.value:
            dimensions = contract_dict.get("dimensions")
            if dimensions is not None:
                if isinstance(dimensions, dict):
                    if len(dimensions) < 1:
                        raise ConflictingConfigurationError(
                            f"Multi-dimensional layers contract '{name}' must define at least 1 dimension.",
                            resource=res_str,
                        )
                    for dim_name, dim_data in dimensions.items():
                        d_layers = dim_data.get("layers", []) if isinstance(dim_data, dict) else dim_data
                        if not isinstance(d_layers, list) or len(d_layers) < 2:
                            raise ConflictingConfigurationError(
                                f"Dimension '{dim_name}' in layers contract '{name}' must define at least 2 layers.",
                                resource=res_str,
                            )
                elif isinstance(dimensions, list):
                    if len(dimensions) < 1:
                        raise ConflictingConfigurationError(
                            f"Multi-dimensional layers contract '{name}' must define at least 1 dimension.",
                            resource=res_str,
                        )
                    for idx, dim_item in enumerate(dimensions):
                        dim_name = dim_item.get("name", f"#{idx}") if isinstance(dim_item, dict) else getattr(dim_item, "name", f"#{idx}")
                        d_layers = dim_item.get("layers", []) if isinstance(dim_item, dict) else getattr(dim_item, "layers", [])
                        if not isinstance(d_layers, list) or len(d_layers) < 2:
                            raise ConflictingConfigurationError(
                                f"Dimension '{dim_name}' in layers contract '{name}' must define at least 2 layers.",
                                resource=res_str,
                            )
                else:
                    raise ConflictingConfigurationError(
                        f"Layers contract '{name}' has invalid 'dimensions' structure.",
                        resource=res_str,
                    )
            else:
                layers = contract_dict.get("layers", [])
                if not isinstance(layers, list) or len(layers) < 2:
                    raise ConflictingConfigurationError(
                        f"Layers contract '{name}' must define at least 2 layers or configure 'dimensions'.",
                        resource=res_str,
                        details={"layers": layers},
                    )
                # Check for duplicate layer names
                flattened_layers: list[str] = []
                for item in layers:
                    if isinstance(item, list):
                        flattened_layers.extend(item)
                    else:
                        flattened_layers.append(item)
                if len(flattened_layers) != len(set(flattened_layers)):
                    raise ConflictingConfigurationError(
                        f"Layers contract '{name}' contains duplicate layer names: {flattened_layers}",
                        resource=res_str,
                    )

        elif c_type == ContractType.INDEPENDENCE.value:
            modules = contract_dict.get("modules", [])
            if not isinstance(modules, list) or len(modules) < 2:
                raise ConflictingConfigurationError(
                    f"Independence contract '{name}' must define at least 2 independent modules.",
                    resource=res_str,
                    details={"modules": modules},
                )

        elif c_type == ContractType.FORBIDDEN.value:
            sources = contract_dict.get("source_modules", [])
            forbidden = contract_dict.get("forbidden_modules", [])
            if not sources or not forbidden:
                raise ConflictingConfigurationError(
                    f"Forbidden contract '{name}' requires non-empty 'source_modules' and 'forbidden_modules'.",
                    resource=res_str,
                )

        elif c_type == ContractType.PROTECTED.value:
            packages = contract_dict.get("packages", [])
            importers = contract_dict.get("allowed_importers", [])
            if not packages or not importers:
                raise ConflictingConfigurationError(
                    f"Protected contract '{name}' requires non-empty 'packages' and 'allowed_importers'.",
                    resource=res_str,
                )

        elif c_type == ContractType.ACYCLIC_SIBLINGS.value:
            parent = contract_dict.get("parent_package")
            if not parent or not isinstance(parent, str):
                raise ConflictingConfigurationError(
                    f"Acyclic siblings contract '{name}' requires a non-empty 'parent_package' string.",
                    resource=res_str,
                )

        elif c_type in (ContractType.CUSTOM.value, ContractType.DECLARATIVE.value):
            cap_val = contract_dict.get("capability", "forbidden_dependencies")
            valid_caps = {c.value for c in DeclarativeCapability}
            if cap_val not in valid_caps:
                raise ConflictingConfigurationError(
                    f"Custom contract '{name}' has unknown capability '{cap_val}'. Valid capabilities: {sorted(valid_caps)}.",
                    resource=res_str,
                    details={"contract": name, "invalid_capability": cap_val},
                )
            if cap_val == DeclarativeCapability.FORBIDDEN_DEPENDENCIES.value:
                has_src = bool(contract_dict.get("source_pattern") or contract_dict.get("source_modules"))
                has_forb = bool(contract_dict.get("forbidden_pattern") or contract_dict.get("forbidden_modules"))
                if not has_src or not has_forb:
                    raise ConflictingConfigurationError(
                        f"Custom contract '{name}' with capability 'forbidden_dependencies' requires source pattern/modules and forbidden pattern/modules.",
                        resource=res_str,
                    )
            elif cap_val == DeclarativeCapability.ALLOWED_DEPENDENCIES.value:
                has_src = bool(contract_dict.get("source_pattern") or contract_dict.get("source_modules"))
                has_allowed = bool(contract_dict.get("allowed_targets"))
                if not has_src or not has_allowed:
                    raise ConflictingConfigurationError(
                        f"Custom contract '{name}' with capability 'allowed_dependencies' requires source pattern/modules and 'allowed_targets'.",
                        resource=res_str,
                    )
            elif cap_val == DeclarativeCapability.MAX_DEPENDENCY_LIMIT.value:
                if contract_dict.get("max_count") is None or not isinstance(contract_dict.get("max_count"), int):
                    raise ConflictingConfigurationError(
                        f"Custom contract '{name}' with capability 'max_dependency_limit' requires integer 'max_count'.",
                        resource=res_str,
                    )
            elif cap_val == DeclarativeCapability.NAMING_CONVENTION.value:
                has_rule = bool(contract_dict.get("required_prefix") or contract_dict.get("required_suffix") or contract_dict.get("regex_pattern"))
                if not has_rule:
                    raise ConflictingConfigurationError(
                        f"Custom contract '{name}' with capability 'naming_convention' requires at least one of 'required_prefix', 'required_suffix', or 'regex_pattern'.",
                        resource=res_str,
                    )
            elif cap_val == DeclarativeCapability.MODULE_OWNERSHIP.value:
                if not contract_dict.get("ownership_map"):
                    raise ConflictingConfigurationError(
                        f"Custom contract '{name}' with capability 'module_ownership' requires non-empty 'ownership_map'.",
                        resource=res_str,
                    )
            elif cap_val == DeclarativeCapability.RESTRICTED_IMPORTS.value:
                has_rest = bool(contract_dict.get("restricted_targets"))
                has_imp = bool(contract_dict.get("allowed_importers"))
                if not has_rest or not has_imp:
                    raise ConflictingConfigurationError(
                        f"Custom contract '{name}' with capability 'restricted_imports' requires 'restricted_targets' and 'allowed_importers'.",
                        resource=res_str,
                    )

    # 2. Validate Tach module policies
    seen_module_paths: set[str] = set()

    for mod in config.modules:
        if not mod.path or not isinstance(mod.path, str):
            raise InvalidModulePatternError(
                str(mod.path),
                "Module path must be a non-empty string.",
                resource=res_str,
            )

        if mod.path in seen_module_paths:
            raise ConflictingConfigurationError(
                f"Duplicate module declaration for path '{mod.path}'.",
                resource=res_str,
            )
        seen_module_paths.add(mod.path)

        # Check for conflicting depends_on and cannot_depend_on
        conflict = set(mod.depends_on).intersection(set(mod.cannot_depend_on))
        if conflict:
            raise ConflictingConfigurationError(
                f"Module '{mod.path}' has conflicting declarations in both 'depends_on' and 'cannot_depend_on': {conflict}",
                resource=res_str,
                details={"conflicting_modules": list(conflict)},
            )

