"""Base class and utilities for custom architectural remediation rule plugins."""

from __future__ import annotations

import abc
import hashlib
from pathlib import Path
from typing import Any, Optional, Sequence

from buttress.domain.finding import Finding
from buttress.remediation.diff import DiffGenerator
from buttress.remediation.models import (
    FileEdit,
    FixabilityStatus,
    RemediationDiff,
    RemediationProposal,
    SafetyClassification,
)
from buttress.remediation.rules.base import BaseRemediationRule


class CustomRemediationRule(BaseRemediationRule):
    """Extensible base class for developer-defined custom remediation rules.

    Developers inherit from this class to build domain-specific or contract-specific
    architectural transformations, registering them via files, modules, or entry points.
    """

    rule_id: str
    name: str
    description: str
    supported_contract_types: tuple[str, ...] = ("*",)
    supported_capabilities: tuple[str, ...] = ()
    safety: SafetyClassification = SafetyClassification.SAFE

    def __init__(self) -> None:
        super().__init__()
        if not getattr(self, "description", None):
            self.description = f"Custom remediation rule {self.rule_id}."

    def validate_configuration(self) -> list[str]:
        """Validate rule configuration and state. Return list of error strings if any."""
        errors: list[str] = []
        if not self.rule_id or not self.rule_id.strip():
            errors.append("Rule ID must be a non-empty string.")
        if not self.name or not self.name.strip():
            errors.append("Rule name must be a non-empty string.")
        return errors

    def _get_file_and_source(self, finding: Finding, context: Any = None) -> tuple[Optional[Path], Optional[str]]:
        """Helper to resolve the physical source file and read its contents safely."""
        if not finding.location or not finding.location.file_path:
            return None, None
        root = getattr(context, "root", getattr(context, "project_root", Path("."))) if context else Path(".")
        raw_path = Path(finding.location.file_path)
        full_path = raw_path if raw_path.is_absolute() else (Path(root) / raw_path).resolve()
        if not full_path.is_file():
            return None, None
        try:
            return full_path, full_path.read_text(encoding="utf-8")
        except Exception:
            return None, None

    def create_diff(self, original_source: str, modified_source: str, file_path: str | Path) -> str:
        """Generate a standard unified diff between original and modified source code."""
        return DiffGenerator.compute_diff(
            file_path=str(file_path),
            original_content=original_source,
            modified_content=modified_source,
        ).unified_diff

    def build_proposal(
        self,
        finding: Finding,
        original_source: str,
        modified_source: str,
        file_path: str | Path,
        explanation: str,
        fixability: FixabilityStatus = FixabilityStatus.AUTOMATIC,
        safety: Optional[SafetyClassification] = None,
        blocked_reason: Optional[str] = None,
        edits: Optional[Sequence[FileEdit]] = None,
    ) -> RemediationProposal:
        """Construct a validated RemediationProposal with generated unified diff and hash tracking."""
        rem_diff = DiffGenerator.compute_diff(
            file_path=str(file_path),
            original_content=original_source,
            modified_content=modified_source,
        )
        checksum = hashlib.sha256(original_source.encode("utf-8")).hexdigest()

        if edits is None:
            # Default edit replacing full file content if not specified
            orig_lines = original_source.splitlines(keepends=True)
            num_lines = max(1, len(orig_lines))
            last_line_len = len(orig_lines[-1]) if orig_lines else 0
            computed_edits = (
                FileEdit(
                    file_path=Path(file_path),
                    start_line=1,
                    start_col=0,
                    end_line=num_lines,
                    end_col=last_line_len,
                    replacement=modified_source,
                    original_text=original_source,
                ),
            )
        else:
            computed_edits = tuple(edits)

        return RemediationProposal(
            proposal_id=f"prop_{finding.id}_{self.rule_id}",
            finding_id=finding.id,
            rule_id=self.rule_id,
            rule_name=self.name,
            fixability=fixability,
            safety=safety or self.safety,
            file_path=str(file_path),
            explanation=explanation,
            source_hash_before=checksum,
            edits=computed_edits,
            diff=rem_diff,
            blocked_reason=blocked_reason,
        )

    @abc.abstractmethod
    def can_remediate(self, finding: Finding, context: Any = None) -> bool:
        """Determine whether this custom rule can remediate the given architectural finding."""
        pass

    @abc.abstractmethod
    def evaluate(self, finding: Finding, context: Any = None) -> RemediationProposal:
        """Evaluate the finding and generate a concrete RemediationProposal."""
        pass
