"""Abstract base class for all architectural remediation rules."""

from __future__ import annotations

import abc
from pathlib import Path
from typing import Any, Optional, Sequence

from buttress.domain.finding import Finding
from buttress.remediation.models import (
    FileEdit,
    FixabilityStatus,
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

    @abc.abstractmethod
    def can_remediate(self, finding: Finding, context: Any = None) -> bool:
        """Determine whether this rule can potentially address the given finding."""
        pass

    @abc.abstractmethod
    def evaluate(self, finding: Finding, context: Any = None) -> RemediationProposal:
        """Analyze the finding and source file to produce a concrete remediation proposal."""
        pass
