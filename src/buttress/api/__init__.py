"""Public Python API for Buttress.

Provides programmatic access to project discovery, static analysis, graph queries,
contract evaluation, baseline management, and dependency synchronization.
Adheres strictly to API.md.
"""

from __future__ import annotations

from buttress.analysis.scanner import ScanResult
from buttress.api.analysis import (
    build_dependency_graph,
    check_external_dependencies,
    scan_project,
)
from buttress.api.baselines import (
    compare_baseline,
    generate_baseline,
)
from buttress.api.contracts import (
    CheckResult,
    check_project,
    evaluate_contracts,
)
from buttress.api.project import Project
from buttress.api.synchronization import synchronize_dependencies
from buttress.application.analysis_service import ExternalCheckResult
from buttress.contracts.base import BaseContract, ContractBase
from buttress.contracts.registry import ContractMetadata, ContractRegistry
from buttress.domain.baseline import Baseline, BaselineComparisonResult
from buttress.domain.contract import (
    ContractResult,
    EvaluationSummary,
)
from buttress.domain.exceptions import (
    ButtressError,
    ConfigurationError,
    ContractViolationError,
    PluginError,
    PluginLoadError,
    PluginRegistrationError,
    SourceAnalysisError,
)
from buttress.domain.finding import Finding, Severity
from buttress.domain.graph import DependencyGraph, ImportSite
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import Module, ModuleId, SourceLocation
from buttress.domain.policy import ModulePolicy
from buttress.domain.suppression import Suppression, SuppressionKind
from buttress.plugins.loader import PluginLoader
from buttress.plugins.manager import PluginManager
from buttress.remediation.models import (
    FileEdit,
    FixabilityStatus,
    RemediationDiff,
    RemediationOption,
    RemediationPlan,
    RemediationProposal,
    RemediationScope,
    SafetyClassification,
    TransactionRecord,
    VerificationResult,
    VerificationStatus,
)
from buttress.remediation.rules.base import BaseRemediationRule
from buttress.remediation.rules.registry import RemediationRuleRegistry
from buttress.remediation.service import RemediationService

__all__ = [
    # High-level entrypoints
    "check_project",
    "scan_project",
    "build_dependency_graph",
    "evaluate_contracts",
    "generate_baseline",
    "compare_baseline",
    "synchronize_dependencies",
    "check_external_dependencies",
    "Project",
    "CheckResult",
    "ScanResult",
    "ExternalCheckResult",
    # Domain entities
    "Finding",
    "Severity",
    "DependencyGraph",
    "ImportSite",
    "ImportStatement",
    "ImportKind",
    "Module",
    "ModuleId",
    "SourceLocation",
    "ModulePolicy",
    "BaseContract",
    "ContractBase",
    "ContractMetadata",
    "ContractRegistry",
    "PluginLoader",
    "PluginManager",
    "ContractResult",
    "EvaluationSummary",
    "Baseline",
    "BaselineComparisonResult",
    "Suppression",
    "SuppressionKind",
    # Remediation Engine
    "FileEdit",
    "FixabilityStatus",
    "RemediationDiff",
    "RemediationOption",
    "RemediationPlan",
    "RemediationProposal",
    "RemediationScope",
    "SafetyClassification",
    "TransactionRecord",
    "VerificationResult",
    "VerificationStatus",
    "RemediationService",
    "BaseRemediationRule",
    "RemediationRuleRegistry",
    # Exception types
    "ButtressError",
    "ConfigurationError",
    "ContractViolationError",
    "PluginError",
    "PluginLoadError",
    "PluginRegistrationError",
    "SourceAnalysisError",
]

