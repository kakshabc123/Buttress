"""CLI exit code and error classification helpers for Buttress exceptions."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from rich.console import Console

from buttress.domain.exceptions import (
    ButtressError,
    ConfigurationError,
    ContractEvaluationError,
    ContractViolationError,
    GraphError,
    InfrastructureError,
    ResolutionError,
    SourceAnalysisError,
)

if TYPE_CHECKING:
    from buttress.application.context import ApplicationContext


def get_output_console(
    ctx: Optional[ApplicationContext],
    base_console: Console,
) -> Console:
    """Return base_console normally, or a quiet Console when --quiet is active."""
    if ctx is not None and getattr(ctx, "quiet", False):
        return Console(quiet=True)
    return base_console


def get_exit_code_and_title(exc: ButtressError) -> tuple[int, str]:
    """Map a typed ButtressError into its deterministic CLI exit code and title."""
    if isinstance(exc, ConfigurationError):
        return 3, "Configuration Error"
    if isinstance(exc, ContractViolationError):
        return 1, "Architectural Violation"
    if isinstance(exc, (SourceAnalysisError, ResolutionError, GraphError, ContractEvaluationError)):
        return 4, "Analysis Error"
    if isinstance(exc, InfrastructureError):
        return 5, "Operational Error"
    return 5, "Operational Error"
