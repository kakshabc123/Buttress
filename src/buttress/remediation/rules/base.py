"""Abstract base class for all architectural remediation rules."""

from __future__ import annotations

import abc
from pathlib import Path
from typing import Any, Optional

from buttress.domain.finding import Finding
from buttress.remediation.models import (
    RemediationProposal,
    SafetyClassification,
)


class BaseRemediationRule(abc.ABC):
    """Abstract interface defining an architectural auto-remediation rule."""

    rule_id: str
    name: str
    description: str
    supported_contract_types: tuple[str, ...] = ()
    safety: SafetyClassification = SafetyClassification.SAFE

    def __init__(self) -> None:
        if not getattr(self, "rule_id", None):
            raise ValueError(f"Remediation rule class {self.__class__.__name__} must define 'rule_id'")
        if not getattr(self, "name", None):
            raise ValueError(f"Remediation rule class {self.__class__.__name__} must define 'name'")

    def _get_file_and_source(self, finding: Finding, context: Any) -> tuple[Optional[Path], Optional[str]]:
        """Resolve finding source path within project_root and read UTF-8 source safely."""
        if not finding.location or not finding.location.file_path:
            return None, None
        root = Path(getattr(context, "project_root", Path(".")) if context else Path(".")).resolve()
        raw_path = Path(finding.location.file_path)
        full_path = raw_path.resolve() if raw_path.is_absolute() else (root / raw_path).resolve()
        # Prevent path traversal outside workspace root during rule analysis
        try:
            full_path.relative_to(root)
        except ValueError:
            return None, None
        if not full_path.is_file():
            return None, None
        try:
            return full_path, full_path.read_text(encoding="utf-8")
        except Exception:
            return None, None

    @abc.abstractmethod
    def can_remediate(self, finding: Finding, context: Any = None) -> bool:
        """Determine whether this rule can potentially address the given finding."""
        pass

    @abc.abstractmethod
    def evaluate(self, finding: Finding, context: Any = None) -> RemediationProposal:
        """Analyze the finding and source file to produce a concrete remediation proposal."""
        pass
