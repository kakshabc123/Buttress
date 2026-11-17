"""Remediation rule to clean up obsolete or unmatched '# buttress: ignore' directives."""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any, Optional

from buttress.domain.finding import Finding
from buttress.remediation.diff import DiffGenerator
from buttress.remediation.models import (
    FixabilityStatus,
    RemediationProposal,
    SafetyClassification,
)
from buttress.remediation.rules.base import BaseRemediationRule
from buttress.remediation.transformer import SourceCodeTransformer


class RemoveStaleIgnoreCommentRule(BaseRemediationRule):
    """Removes unused or obsolete '# buttress: ignore' comments that produce audit warnings."""

    rule_id = "remove_stale_ignore_comment"
    name = "Remove Obsolete Ignore Directive"
    description = "Cleans up unnecessary '# buttress: ignore' comments when no active violation is suppressed."
    supported_contract_types = ()  # Matches across any contract generating unmatched ignore warnings
    safety = SafetyClassification.SAFE

    def _get_file_and_source(self, finding: Finding, context: Any) -> tuple[Optional[Path], Optional[str]]:
        if not finding.location or not finding.location.file_path:
            return None, None
        root = getattr(context, "project_root", Path(".")) if context else Path(".")
        full_path = (root / finding.location.file_path).resolve()
        if not full_path.is_file():
            return None, None
        try:
            return full_path, full_path.read_text(encoding="utf-8")
        except Exception:
            return None, None

    def can_remediate(self, finding: Finding, context: Any = None) -> bool:
        if not finding.location or not finding.location.file_path:
            return False
        # Matches unmatched ignore findings
        is_unmatched = (
            "unmatched_ignore" in finding.rule_name.lower()
            or "unmatched ignore" in finding.message.lower()
            or "unused ignore" in finding.message.lower()
        )
        if not is_unmatched:
            return False

        full_path, source = self._get_file_and_source(finding, context)
        if not full_path or not source:
            return False

        lines = source.splitlines()
        if finding.location.line < 1 or finding.location.line > len(lines):
            return False

        return "buttress: ignore" in lines[finding.location.line - 1]

    def evaluate(self, finding: Finding, context: Any = None) -> RemediationProposal:
        full_path, source = self._get_file_and_source(finding, context)
        if not full_path or not source or not finding.location:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation="Source location for finding is missing or inaccessible.",
                blocked_reason="Source file not found on disk.",
            )

        rel_path = finding.location.file_path
        try:
            mod_content, edits = SourceCodeTransformer.remove_ignore_comment(
                file_path=rel_path,
                source=source,
                target_line=finding.location.line,
            )
        except Exception as exc:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation=f"Could not remove ignore comment: {exc}",
                blocked_reason=str(exc),
            )

        diff = DiffGenerator.compute_diff(
            file_path=rel_path.as_posix(),
            original_content=source,
            modified_content=mod_content,
        )
        source_hash = hashlib.sha256(source.encode("utf-8")).hexdigest()

        return RemediationProposal(
            proposal_id=f"prop_{finding.id}_{self.rule_id}",
            finding_id=finding.id,
            rule_id=self.rule_id,
            rule_name=self.name,
            fixability=FixabilityStatus.AUTOMATIC,
            explanation=f"Removed obsolete '# buttress: ignore' comment at line {finding.location.line}.",
            safety=self.safety,
            file_path=rel_path.as_posix(),
            source_hash_before=source_hash,
            edits=tuple(edits),
            diff=diff,
        )
