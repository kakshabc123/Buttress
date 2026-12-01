"""Domain Layer for Buttress.

Exports core business models, graph abstractions, contracts, findings,
policies, and the complete exception hierarchy.
"""

from buttress.domain.baseline import (
    Baseline,
    BaselineComparisonResult,
    BaselineEntry,
)
from buttress.domain.contract import (
    BaseContract,
    ContractResult,
    EvaluationSummary,
)
from buttress.domain.exceptions import (
    AmbiguousModuleResolutionError,
    ButtressError,
    CacheCorruptionError,
    CacheError,
    ConfigurationError,
    ConflictingConfigurationError,
    ContractError,
    ContractEvaluationError,
    ContractViolationError,
    CustomContractError,
    FileEncodingAnalysisError,
    GraphDepthCalculationError,
    GraphError,
    GraphNodeNotFoundError,
    InconsistentGraphStateError,
    InfrastructureError,
    InvalidModulePatternError,
    InvalidRelativeImportError,
    LockTimeoutError,
    ManifestParseError,
    MissingConfigurationError,
    PythonSyntaxAnalysisError,
    ResolutionError,
    SecurityTraversalError,
    SourceAnalysisError,
    UnknownContractTypeError,
    UnreadableFileAnalysisError,
    UnresolvedModuleError,
    VcsError,
)
from buttress.domain.finding import (
    Finding,
    Severity,
    compute_finding_fingerprint,
)
from buttress.domain.graph import (
    DependencyEdge,
    DependencyGraph,
    ImportSite,
)
from buttress.domain.import_statement import (
    ImportKind,
    ImportStatement,
)
from buttress.domain.module import (
    Module,
    ModuleId,
    Project,
    SourceFile,
    SourceLocation,
    SourceRoot,
    WorkspaceId,
)
from buttress.domain.policy import ModulePolicy
from buttress.domain.suppression import (
    Suppression,
    SuppressionKind,
    SuppressionManager,
)

__all__ = [
    # Module & Project
    "SourceLocation",
    "ModuleId",
    "SourceFile",
    "Module",
    "SourceRoot",
    "WorkspaceId",
    "Project",
    # Imports
    "ImportKind",
    "ImportStatement",
    # Graph
    "ImportSite",
    "DependencyEdge",
    "DependencyGraph",
    # Findings & Fingerprints
    "Severity",
    "Finding",
    "compute_finding_fingerprint",
    # Contracts & Policies
    "BaseContract",
    "ContractResult",
    "EvaluationSummary",
    "ModulePolicy",
    # Suppressions & Baselines
    "SuppressionKind",
    "Suppression",
    "SuppressionManager",
    "BaselineEntry",
    "BaselineComparisonResult",
    "Baseline",
    # Exceptions
    "ButtressError",
    "ConfigurationError",
    "MissingConfigurationError",
    "UnknownContractTypeError",
    "InvalidModulePatternError",
    "ConflictingConfigurationError",
    "ManifestParseError",
    "SourceAnalysisError",
    "PythonSyntaxAnalysisError",
    "FileEncodingAnalysisError",
    "UnreadableFileAnalysisError",
    "ResolutionError",
    "UnresolvedModuleError",
    "AmbiguousModuleResolutionError",
    "InvalidRelativeImportError",
    "GraphError",
    "GraphDepthCalculationError",
    "GraphNodeNotFoundError",
    "InconsistentGraphStateError",
    "ContractError",
    "ContractEvaluationError",
    "ContractViolationError",
    "CustomContractError",
    "InfrastructureError",
    "CacheError",
    "CacheCorruptionError",
    "LockTimeoutError",
    "VcsError",
    "SecurityTraversalError",
]

