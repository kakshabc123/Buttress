"""Remediation rule to migrate deprecated dependencies to configured replacement modules."""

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


class ModulePolicyDeprecationRule(BaseRemediationRule):
    """Replaces imports of deprecated modules with their configured successor modules."""

    rule_id = "module_policy_deprecation"
    name = "Migrate Deprecated Module Dependency"
    description = "Rewrites deprecated module imports to use the configured successor module specified in module policies."
    supported_contract_types = ("module_policy",)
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

    def _extract_replacement(self, finding: Finding) -> Optional[str]:
        text = f"{finding.guidance or ''} {finding.message or ''}"
        match = re.search(r"(?:use|migrate to|replace with)\s+['`\"]([a-zA-Z0-9_\.]+)['`\"]", text, re.IGNORECASE)
        if match:
            return match.group(1)
        return None

    def can_remediate(self, finding: Finding, context: Any = None) -> bool:
        if not finding.location or not finding.location.file_path:
            return False
        replacement = self._extract_replacement(finding)
        return replacement is not None and replacement != finding.target_module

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
            tree = ast.parse(source)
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

        replacement = self._extract_replacement(finding)
        if not replacement or not finding.target_module:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.MANUAL,
                explanation="No successor module specified in deprecation policy guidance.",
            )

        rel_path = finding.location.file_path
        try:
            mod_content, edits = SourceCodeTransformer.replace_module_target(
                file_path=rel_path,
                source=source,
                target_line=finding.location.line,
                old_module=finding.target_module,
                new_module=replacement,
            )
        except Exception as exc:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation=f"Could not rewrite deprecated module target: {exc}",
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
            explanation=f"Migrated deprecated import '{finding.target_module}' to successor module '{replacement}'.",
            safety=self.safety,
            file_path=rel_path.as_posix(),
            source_hash_before=source_hash,
            edits=tuple(edits),
            diff=diff,
        )
