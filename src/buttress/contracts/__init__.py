"""Contracts Layer for Buttress.

Provides evaluator implementations for all built-in Import Linter contracts,
Tach modular policies, public interface enforcement, and contract registry.
"""

from buttress.contracts.acyclic_siblings import AcyclicSiblingsContract
from buttress.contracts.base import (
    BaseContract,
    ContractBase,
    IgnoreRule,
    create_unmatched_ignore_findings,
    expand_module_patterns,
)
from buttress.contracts.declarative import DeclarativeCapability, DeclarativeContract
from buttress.contracts.forbidden import ForbiddenContract
from buttress.contracts.independence import IndependenceContract
from buttress.contracts.layers import LayersContract
from buttress.contracts.module_policy import ModulePolicyContract
from buttress.contracts.protected import ProtectedContract
from buttress.contracts.public_interface import PublicInterfaceContract
from buttress.contracts.registry import ContractMetadata, ContractRegistry

__all__ = [
    "BaseContract",
    "ContractBase",
    "IgnoreRule",
    "expand_module_patterns",
    "create_unmatched_ignore_findings",
    "ForbiddenContract",
    "ProtectedContract",
    "LayersContract",
    "IndependenceContract",
    "AcyclicSiblingsContract",
    "ModulePolicyContract",
    "PublicInterfaceContract",
    "DeclarativeContract",
    "DeclarativeCapability",
    "ContractMetadata",
    "ContractRegistry",
]
