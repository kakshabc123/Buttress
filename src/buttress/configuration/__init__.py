"""Configuration Layer for Buttress.

Provides models, loaders, discovery, semantic validators, and schema generation.
"""

from buttress.configuration.discovery import (
    discover_project_packages,
    discover_source_roots,
    find_config_file,
)
from buttress.configuration.loader import (
    load_config,
    load_raw_toml,
)
from buttress.configuration.models import (
    AcyclicSiblingsContractConfig,
    BaseContractConfig,
    ButtressConfig,
    ContractType,
    ForbiddenContractConfig,
    IndependenceContractConfig,
    LayersContractConfig,
    ModuleConfig,
    ProtectedContractConfig,
)
from buttress.configuration.precedence import resolve_project_configuration
from buttress.configuration.schema import export_json_schema, generate_json_schema
from buttress.configuration.validator import validate_configuration_semantics

__all__ = [
    # Models
    "ButtressConfig",
    "ModuleConfig",
    "ContractType",
    "BaseContractConfig",
    "ForbiddenContractConfig",
    "ProtectedContractConfig",
    "LayersContractConfig",
    "IndependenceContractConfig",
    "AcyclicSiblingsContractConfig",
    # Discovery
    "find_config_file",
    "discover_source_roots",
    "discover_project_packages",
    # Loader & Precedence
    "load_config",
    "load_raw_toml",
    "resolve_project_configuration",
    # Validation & Schema
    "validate_configuration_semantics",
    "generate_json_schema",
    "export_json_schema",
    # Domain & Migration
    "DomainConfig",
    "DomainConfigDiscovery",
    "migrate_import_linter_ini",
    "migrate_tach_toml",
    "render_to_toml_string",
]

from buttress.configuration.domain import DomainConfig, DomainConfigDiscovery
from buttress.configuration.migration import (
    migrate_import_linter_ini,
    migrate_tach_toml,
    render_to_toml_string,
)

