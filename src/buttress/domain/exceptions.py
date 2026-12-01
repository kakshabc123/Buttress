"""Exception hierarchy for Buttress.

This module defines all domain and application exceptions categorized by
subsystem failure mode and mapped cleanly to CLI exit codes.
"""

from __future__ import annotations

from typing import Any, Optional


class ButtressError(Exception):
    """Base exception for all errors raised by Buttress."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "ERR_GENERIC",
        resource: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        remediation: Optional[str] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.error_code = error_code
        self.resource = resource
        self.details = details or {}
        self.remediation = remediation

    def __str__(self) -> str:
        parts = [f"[{self.error_code}] {self.message}"]
        if self.resource:
            parts.append(f"Resource: {self.resource}")
        if self.remediation:
            parts.append(f"Remediation: {self.remediation}")
        return "\n".join(parts)


# ==============================================================================
# Configuration Errors (CFG_xxx)
# ==============================================================================


class ConfigurationError(ButtressError):
    """Base class for configuration errors."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "CFG_INVALID",
        resource: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        remediation: Optional[str] = None,
    ) -> None:
        super().__init__(
            message,
            error_code=error_code,
            resource=resource,
            details=details,
            remediation=remediation,
        )


class MissingConfigurationError(ConfigurationError):
    """Raised when no valid configuration file is discovered."""

    def __init__(
        self,
        message: str = "No configuration file found. Run 'buttress init' to create one.",
        *,
        resource: Optional[str] = None,
        remediation: Optional[str] = "Execute 'buttress init' to generate a configuration.",
    ) -> None:
        super().__init__(
            message,
            error_code="CFG_MISSING",
            resource=resource,
            remediation=remediation,
        )


class UnknownContractTypeError(ConfigurationError):
    """Raised when a contract specifies an unregistered or unknown contract type."""

    def __init__(
        self,
        contract_type: str,
        *,
        available_types: Optional[list[str]] = None,
        resource: Optional[str] = None,
    ) -> None:
        types_msg = f" Available types: {', '.join(available_types)}" if available_types else ""
        super().__init__(
            f"Unknown contract type: '{contract_type}'.{types_msg}",
            error_code="CFG_UNKNOWN_CONTRACT_TYPE",
            resource=resource,
            details={"contract_type": contract_type, "available_types": available_types},
            remediation="Verify the 'type' field in your contract configuration.",
        )


class InvalidModulePatternError(ConfigurationError):
    """Raised when a module pattern or glob is syntactically invalid."""

    def __init__(
        self,
        pattern: str,
        reason: str,
        *,
        resource: Optional[str] = None,
    ) -> None:
        super().__init__(
            f"Invalid module pattern '{pattern}': {reason}",
            error_code="CFG_INVALID_PATTERN",
            resource=resource,
            details={"pattern": pattern, "reason": reason},
            remediation="Use valid Python module naming or standard wildcard patterns (* or **).",
        )


class ConflictingConfigurationError(ConfigurationError):
    """Raised when conflicting configuration settings or contract options are provided."""

    def __init__(
        self,
        message: str,
        *,
        resource: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        remediation: Optional[str] = None,
    ) -> None:
        super().__init__(
            message,
            error_code="CFG_CONFLICT",
            resource=resource,
            details=details,
            remediation=remediation,
        )


class ManifestParseError(ConfigurationError):
    """Raised when a dependency manifest file cannot be read or contains invalid syntax."""

    def __init__(
        self,
        manifest_path: str,
        reason: str,
        *,
        remediation: Optional[str] = "Verify that the manifest file exists, is UTF-8 encoded, and has valid syntax.",
    ) -> None:
        super().__init__(
            f"Failed to parse manifest '{manifest_path}': {reason}",
            error_code="CFG_MANIFEST_INVALID",
            resource=manifest_path,
            details={"manifest_path": manifest_path, "reason": reason},
            remediation=remediation,
        )


# ==============================================================================
# Source Analysis Errors (SRC_xxx)
# ==============================================================================


class SourceAnalysisError(ButtressError):
    """Base class for source code parsing and AST extraction errors."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "SRC_ANALYSIS_FAILED",
        resource: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        remediation: Optional[str] = None,
    ) -> None:
        super().__init__(
            message,
            error_code=error_code,
            resource=resource,
            details=details,
            remediation=remediation,
        )


class PythonSyntaxAnalysisError(SourceAnalysisError):
    """Raised when a Python file has invalid syntax that prevents AST construction."""

    def __init__(
        self,
        file_path: str,
        line: int,
        column: int,
        syntax_error_message: str,
    ) -> None:
        super().__init__(
            f"Syntax error in '{file_path}' at line {line}, col {column}: {syntax_error_message}",
            error_code="SRC_SYNTAX_ERROR",
            resource=file_path,
            details={
                "file_path": file_path,
                "line": line,
                "column": column,
                "syntax_error": syntax_error_message,
            },
            remediation="Fix the syntax error in the source file before running architecture checks.",
        )


class FileEncodingAnalysisError(SourceAnalysisError):
    """Raised when a source file cannot be read due to encoding failures."""

    def __init__(
        self,
        file_path: str,
        encoding: str,
        reason: str,
    ) -> None:
        super().__init__(
            f"Failed to decode '{file_path}' with encoding '{encoding}': {reason}",
            error_code="SRC_ENCODING_ERROR",
            resource=file_path,
            details={"file_path": file_path, "encoding": encoding, "reason": reason},
            remediation="Ensure source files are encoded in UTF-8.",
        )


class UnreadableFileAnalysisError(SourceAnalysisError):
    """Raised when a source file cannot be read from disk."""

    def __init__(
        self,
        file_path: str,
        reason: str,
    ) -> None:
        super().__init__(
            f"Cannot read file '{file_path}': {reason}",
            error_code="SRC_UNREADABLE_FILE",
            resource=file_path,
            details={"file_path": file_path, "reason": reason},
            remediation="Verify file permissions and filesystem availability.",
        )


# ==============================================================================
# Resolution Errors (RES_xxx)
# ==============================================================================


class ResolutionError(ButtressError):
    """Base class for import and module resolution errors."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "RES_FAILED",
        resource: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        remediation: Optional[str] = None,
    ) -> None:
        super().__init__(
            message,
            error_code=error_code,
            resource=resource,
            details=details,
            remediation=remediation,
        )


class UnresolvedModuleError(ResolutionError):
    """Raised when an import cannot be resolved to any local module or external distribution."""

    def __init__(
        self,
        import_string: str,
        source_file: str,
        line: int,
    ) -> None:
        super().__init__(
            f"Cannot resolve import '{import_string}' in '{source_file}' at line {line}",
            error_code="RES_UNRESOLVED_MODULE",
            resource=source_file,
            details={"import_string": import_string, "line": line},
            remediation="Ensure the imported module exists or install the missing external dependency.",
        )


class AmbiguousModuleResolutionError(ResolutionError):
    """Raised when an import matches multiple conflicting modules or source roots."""

    def __init__(
        self,
        import_string: str,
        candidates: list[str],
        source_file: str,
    ) -> None:
        super().__init__(
            f"Ambiguous import '{import_string}' matches multiple modules: {', '.join(candidates)}",
            error_code="RES_AMBIGUOUS_MODULE",
            resource=source_file,
            details={"import_string": import_string, "candidates": candidates},
            remediation="Configure explicit source_roots or resolve name conflicts across packages.",
        )


class InvalidRelativeImportError(ResolutionError):
    """Raised when a relative import attempts to traverse beyond the top-level package."""

    def __init__(
        self,
        import_string: str,
        source_file: str,
        line: int,
        package_depth: int,
        attempted_depth: int,
    ) -> None:
        super().__init__(
            f"Relative import '{import_string}' exceeds package depth "
            f"({attempted_depth} > {package_depth}) in '{source_file}' at line {line}",
            error_code="RES_RELATIVE_OUT_OF_BOUNDS",
            resource=source_file,
            details={
                "import_string": import_string,
                "line": line,
                "package_depth": package_depth,
                "attempted_depth": attempted_depth,
            },
            remediation="Use absolute imports or check the package structure.",
        )


# ==============================================================================
# Graph Errors (GRP_xxx)
# ==============================================================================


class GraphError(ButtressError):
    """Base class for dependency graph query and construction errors."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "GRP_ERROR",
        resource: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        remediation: Optional[str] = None,
    ) -> None:
        super().__init__(
            message,
            error_code=error_code,
            resource=resource,
            details=details,
            remediation=remediation,
        )


class GraphNodeNotFoundError(GraphError):
    """Raised when an operation targets a node that does not exist in the graph."""

    def __init__(self, node_id: str) -> None:
        super().__init__(
            f"Graph node '{node_id}' not found in dependency graph.",
            error_code="GRP_NODE_NOT_FOUND",
            resource=node_id,
            details={"node_id": node_id},
            remediation="Verify that the module was included during scanning.",
        )


class GraphDepthCalculationError(GraphError):
    """Raised when exact dependency depth exceeds the bounded path-search budget."""

    def __init__(self, module: str, component_size: int, max_search_states: int) -> None:
        super().__init__(
            f"Exact dependency depth for '{module}' could not be calculated within the "
            f"{max_search_states}-state search budget for its {component_size}-node "
            "strongly connected component.",
            error_code="GRP_DEPTH_LIMIT",
            resource=module,
            details={
                "module": module,
                "component_size": component_size,
                "max_search_states": max_search_states,
            },
            remediation=(
                "Reduce the cyclic dependency component or its alternative paths and retry."
            ),
        )


class InconsistentGraphStateError(GraphError):
    """Raised when graph invariants are violated."""

    def __init__(self, reason: str) -> None:
        super().__init__(
            f"Inconsistent dependency graph state: {reason}",
            error_code="GRP_INCONSISTENT_STATE",
            details={"reason": reason},
            remediation="Clear the cache with 'buttress cache clear' and re-run.",
        )


class CyclicGraphError(GraphError):
    """Raised when an operation requiring an acyclic graph encounters a directed cycle."""

    def __init__(
        self,
        message: str = "Dependency graph contains directed cycles.",
        *,
        cycles: Optional[list[list[str]]] = None,
        resource: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        remediation: Optional[str] = None,
    ) -> None:
        super().__init__(
            message,
            error_code="GRP_CYCLE_DETECTED",
            resource=resource,
            details={"cycles": cycles or [], **(details or {})},
            remediation=remediation or "Refactor modules to invert or decouple circular dependencies.",
        )
        self.cycles = cycles or []


# ==============================================================================
# Contract Errors (CTR_xxx)
# ==============================================================================


class ContractError(ButtressError):
    """Base class for contract execution and policy errors."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "CTR_ERROR",
        resource: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        remediation: Optional[str] = None,
    ) -> None:
        super().__init__(
            message,
            error_code=error_code,
            resource=resource,
            details=details,
            remediation=remediation,
        )


class ContractEvaluationError(ContractError):
    """Raised when an internal error occurs during contract evaluation."""

    def __init__(
        self,
        contract_name: str,
        reason: str,
        *,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            f"Failed evaluating contract '{contract_name}': {reason}",
            error_code="CTR_EVALUATION_FAILED",
            resource=contract_name,
            details=details,
            remediation="Check the contract configuration for syntax or semantic issues.",
        )


class ContractViolationError(ContractError):
    """Raised when an architectural contract violation occurs in strict enforcement mode."""

    def __init__(
        self,
        contract_name: str,
        violation_count: int,
        *,
        details: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            f"Contract '{contract_name}' violated with {violation_count} finding(s).",
            error_code="CTR_VIOLATION",
            resource=contract_name,
            details=details,
            remediation="Review architectural findings and refactor violating imports.",
        )


class CustomContractError(ContractError):
    """Raised when a third-party or custom contract plugin fails."""

    def __init__(
        self,
        contract_name: str,
        plugin_name: str,
        original_exception: Exception,
    ) -> None:
        super().__init__(
            f"Custom contract '{contract_name}' from plugin '{plugin_name}' failed: {original_exception}",
            error_code="CTR_CUSTOM_PLUGIN_FAILED",
            resource=contract_name,
            details={
                "plugin_name": plugin_name,
                "original_exception": str(original_exception),
            },
            remediation="Contact the plugin author or verify custom contract logic.",
        )


# ==============================================================================
# Infrastructure Errors (INF_xxx)
# ==============================================================================


class InfrastructureError(ButtressError):
    """Base class for infrastructure, cache, and VCS errors."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "INF_ERROR",
        resource: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        remediation: Optional[str] = None,
    ) -> None:
        super().__init__(
            message,
            error_code=error_code,
            resource=resource,
            details=details,
            remediation=remediation,
        )


class CacheError(InfrastructureError):
    """Base class for cache-related errors."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "INF_CACHE_ERROR",
        resource: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        remediation: Optional[str] = None,
    ) -> None:
        super().__init__(
            message,
            error_code=error_code,
            resource=resource,
            details=details,
            remediation=remediation or "Run 'buttress cache clear' to reset cache.",
        )


class CacheCorruptionError(CacheError):
    """Raised when cached metadata or files fail integrity checks."""

    def __init__(self, cache_file: str = "", reason: str = "", cache_path: Optional[str] = None) -> None:
        file_name = cache_path or cache_file
        super().__init__(
            f"Cache corruption detected in '{file_name}': {reason}",
            error_code="INF_CACHE_CORRUPT",
            resource=file_name,
            details={"cache_file": file_name, "reason": reason},
            remediation="Run 'buttress cache clear' to purge corrupt cache entries.",
        )


class LockTimeoutError(InfrastructureError):
    """Raised when a file or cache lock cannot be acquired within the timeout period."""

    def __init__(self, lock_file: str, timeout_seconds: float) -> None:
        super().__init__(
            f"Failed to acquire lock on '{lock_file}' within {timeout_seconds} seconds.",
            error_code="INF_LOCK_TIMEOUT",
            resource=lock_file,
            details={"lock_file": lock_file, "timeout_seconds": timeout_seconds},
            remediation="Ensure no other Buttress process is holding the lock, or remove stale lock files.",
        )


class VcsError(InfrastructureError):
    """Raised when Git or version control operations fail."""

    def __init__(self, command: str, reason: str) -> None:
        super().__init__(
            f"VCS command '{command}' failed: {reason}",
            error_code="INF_VCS_FAILED",
            details={"command": command, "reason": reason},
            remediation="Ensure git is installed and the repository has a valid git history.",
        )


class SecurityTraversalError(InfrastructureError):
    """Raised when a file or directory path attempts to escape the root boundary via traversal."""

    def __init__(self, path: str, base_dir: str = "", reason: str = "") -> None:
        msg = (
            f"Path traversal breach: path '{path}' escapes base directory '{base_dir}': {reason}"
            if base_dir
            else f"Security breach: {path}"
        )
        super().__init__(
            msg,
            error_code="INF_SECURITY_TRAVERSAL",
            details={"path": path, "base_dir": base_dir, "reason": reason},
            remediation="Ensure all referenced file paths reside strictly within the project boundary.",
        )


# ==============================================================================
# Plugin & Custom Contract Errors (PLG_xxx)
# ==============================================================================


class PluginError(ButtressError):
    """Base class for plugin and custom contract loading errors."""

    def __init__(
        self,
        message: str,
        *,
        error_code: str = "PLG_GENERIC",
        plugin_target: Optional[str] = None,
        details: Optional[dict[str, Any]] = None,
        remediation: Optional[str] = None,
    ) -> None:
        super().__init__(
            message,
            error_code=error_code,
            resource=plugin_target,
            details=details,
            remediation=remediation or "Check plugin configuration, file path, and Python code syntax.",
        )


class PluginLoadError(PluginError):
    """Raised when loading a custom contract plugin module or file fails."""

    def __init__(
        self,
        plugin_target: str = "",
        reason: str = "",
        details: Optional[dict[str, Any]] = None,
        *,
        plugin_identifier: Optional[str] = None,
    ) -> None:
        target = plugin_identifier or plugin_target
        super().__init__(
            f"Failed to load contract plugin '{target}': {reason}",
            error_code="PLG_LOAD_FAILED",
            plugin_target=target,
            details=details or {"plugin_target": target, "reason": reason},
            remediation="Verify the plugin path exists, contains valid Python code, and subclasses BaseContract.",
        )


class PluginRegistrationError(PluginError):
    """Raised when registering a custom contract class fails due to invalid interface or collision."""

    def __init__(self, contract_type: str, reason: str) -> None:
        super().__init__(
            f"Failed to register contract type '{contract_type}': {reason}",
            error_code="PLG_REGISTRATION_FAILED",
            plugin_target=contract_type,
            details={"contract_type": contract_type, "reason": reason},
            remediation="Ensure contract types are unique and classes subclass BaseContract.",
        )



