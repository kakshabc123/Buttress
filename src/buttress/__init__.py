"""Buttress — Enterprise-grade Python architecture analysis and enforcement."""

from buttress.domain import (
    BaseContract,
    Baseline,
    ContractResult,
    DependencyEdge,
    DependencyGraph,
    Finding,
    ImportKind,
    ImportSite,
    ImportStatement,
    Module,
    ModuleId,
    ModulePolicy,
    Project,
    Severity,
    SourceFile,
    SourceLocation,
    SourceRoot,
    Suppression,
    SuppressionKind,
    SuppressionManager,
    WorkspaceId,
)
from buttress.version import VERSION, __version__

__all__ = [
    "__version__",
    "VERSION",
    # Domain Models
    "Project",
    "WorkspaceId",
    "SourceRoot",
    "ModuleId",
    "Module",
    "SourceFile",
    "SourceLocation",
    "ImportStatement",
    "ImportKind",
    "ImportSite",
    "DependencyEdge",
    "DependencyGraph",
    "Finding",
    "Severity",
    "BaseContract",
    "ContractResult",
    "ModulePolicy",
    "Suppression",
    "SuppressionKind",
    "SuppressionManager",
    "Baseline",
]

