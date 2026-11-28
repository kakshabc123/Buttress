"""Remediation rule to replace private or non-exported imports with public interface facades."""

from __future__ import annotations

import ast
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


class ReplaceWithPublicFacadeRule(BaseRemediationRule):
    """Replaces imports targeting private submodules with designated public package facades."""

    rule_id = "replace_with_public_facade"
    name = "Replace with Public Facade"
    description = "Rewrites private or internal module imports to use the declared public package interface or API facade."
    supported_contract_types = ("public_interface", "forbidden", "protected", "custom")
    supported_capabilities = ("forbidden_dependencies", "restricted_imports")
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

    def _extract_suggested_target(self, finding: Finding) -> Optional[str]:
        """Extract recommended target from finding guidance or rationale."""
        text = f"{finding.guidance or ''} {finding.message or ''}"
        # Matches "Use 'foo.bar' instead", "Use `foo.bar`", "Import from 'foo.bar'"
        match = re.search(r"(?:use|import from)\s+['`\"]([a-zA-Z0-9_\.]+)['`\"]", text, re.IGNORECASE)
        if match:
            return match.group(1)

        # If targeting a private module like mypkg._internal -> mypkg
        target = finding.target_module
        if target and "._" in target:
            # candidate is the parent before ._
            parts = target.split("._")
            return parts[0]
        return None

    def can_remediate(self, finding: Finding, context: Any = None) -> bool:
        if not finding.location or not finding.location.file_path:
            return False
        suggested = self._extract_suggested_target(finding)
        return suggested is not None and suggested != finding.target_module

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

        try:
            ast.parse(source)
        except SyntaxError as exc:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation=f"Source file contains syntax errors: {exc.msg}",
                blocked_reason=f"Python syntax error on line {exc.lineno}",
            )

        suggested = self._extract_suggested_target(finding)
        if not suggested or not finding.target_module:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.MANUAL,
                explanation="No public interface alternative could be automatically deduced.",
            )

        rel_path = finding.location.file_path
        try:
            mod_content, edits = SourceCodeTransformer.replace_module_target(
                file_path=rel_path,
                source=source,
                target_line=finding.location.line,
                old_module=finding.target_module,
                new_module=suggested,
            )
        except Exception as exc:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation=f"Could not rewrite module target: {exc}",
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
            explanation=f"Rewrote import of internal module '{finding.target_module}' to public interface '{suggested}'.",
            safety=self.safety,
            file_path=rel_path.as_posix(),
            source_hash_before=source_hash,
            edits=tuple(edits),
            diff=diff,
        )
