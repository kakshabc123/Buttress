"""Base class and utilities for custom architectural remediation rule plugins."""

from __future__ import annotations

import abc
import difflib
import hashlib
from pathlib import Path
from typing import Any, Optional, Sequence

from buttress.domain.exceptions import SecurityTraversalError
from buttress.domain.finding import Finding
from buttress.remediation.diff import DiffGenerator
from buttress.remediation.models import (
    FileEdit,
    FixabilityStatus,
    RemediationProposal,
    SafetyClassification,
)
from buttress.remediation.rules.base import BaseRemediationRule
from buttress.utils.path_utils import validate_safe_path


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
        """Helper to resolve the physical source file within project root and read its contents safely."""
        if not finding.location or not finding.location.file_path:
            return None, None
        root_val = (
            getattr(context, "root", None) or getattr(context, "project_root", None) or Path(".")
            if context
            else Path(".")
        )
        root = Path(root_val).resolve()
        raw_path = Path(finding.location.file_path)
        candidate = raw_path if raw_path.is_absolute() else (root / raw_path)
        try:
            full_path = validate_safe_path(candidate, root)
        except SecurityTraversalError:
            return None, None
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
            # Surgically compute line-level edits aligned with apply_edits() (\n split/join)
            orig_lines = original_source.replace("\r\n", "\n").split("\n")
            mod_lines = modified_source.replace("\r\n", "\n").split("\n")
            matcher = difflib.SequenceMatcher(None, orig_lines, mod_lines)
            computed_edits_list: list[FileEdit] = []
            for tag, i1, i2, j1, j2 in matcher.get_opcodes():
                if tag == "equal":
                    continue
                rep_lines = mod_lines[j1:j2]
                orig_slice = orig_lines[i1:i2]
                orig_text = "\n".join(orig_slice)

                if i1 == i2:
                    # Pure insertion before 0-indexed line i1
                    if i1 < len(orig_lines):
                        s_line = i1 + 1
                        s_col = 0
                        e_line = s_line
                        e_col = 0
                        rep_text = "\n".join(rep_lines) + "\n"
                    else:
                        # Appending after the final line when no trailing newline existed
                        anchor_idx = max(0, len(orig_lines) - 1)
                        s_line = anchor_idx + 1
                        s_col = len(orig_lines[anchor_idx])
                        e_line = s_line
                        e_col = s_col
                        rep_text = "\n" + "\n".join(rep_lines)
                elif j1 == j2:
                    # Pure deletion of orig_lines[i1:i2]
                    rep_text = ""
                    if i2 < len(orig_lines):
                        s_line = i1 + 1
                        s_col = 0
                        e_line = i2 + 1
                        e_col = 0
                    elif i1 > 0:
                        s_line = i1
                        s_col = len(orig_lines[i1 - 1])
                        e_line = i2
                        e_col = len(orig_lines[i2 - 1])
                    else:
                        s_line = 1
                        s_col = 0
                        e_line = i2
                        e_col = len(orig_lines[i2 - 1])
                else:
                    # Replacement of orig_lines[i1:i2] with mod_lines[j1:j2]
                    s_line = i1 + 1
                    s_col = 0
                    e_line = i2
                    e_col = len(orig_lines[i2 - 1])
                    rep_text = "\n".join(rep_lines)

                computed_edits_list.append(
                    FileEdit(
                        file_path=Path(file_path),
                        start_line=s_line,
                        start_col=s_col,
                        end_line=e_line,
                        end_col=e_col,
                        replacement=rep_text,
                        original_text=orig_text,
                    )
                )
            computed_edits = tuple(computed_edits_list)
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

    def rewrite_import_at_finding(
        self,
        finding: Finding,
        old_module: str,
        new_module: str,
        symbol: Optional[str] = None,
        new_symbol: Optional[str] = None,
        context: Any = None,
        rewrite_references: bool = True,
        strict_verify: bool = False,
        comment: Optional[str] = None,
    ) -> RemediationProposal:
        """Surgically and semantically rewrite an import at finding's exact location."""
        full_path, source = self._get_file_and_source(finding, context)
        if not full_path or not source or not finding.location or not finding.location.line:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}_{self.rule_id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation="Source location for finding is missing or inaccessible.",
                blocked_reason="Source file not found on disk or invalid line.",
            )

        project_root = getattr(context, "root", getattr(context, "project_root", None)) if context else None

        from buttress.remediation.transformer import SemanticImportTransformer

        result = SemanticImportTransformer.transform(
            file_path=full_path,
            source=source,
            target_line=finding.location.line,
            old_module=old_module,
            new_module=new_module,
            symbol=symbol,
            new_symbol=new_symbol,
            project_root=project_root,
            rewrite_references=rewrite_references,
            strict_match=True,
            strict_verify=strict_verify,
            comment=comment,
        )

        if result.fixability == FixabilityStatus.BLOCKED:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}_{self.rule_id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation=result.explanation,
                blocked_reason=result.blocked_reason or result.explanation,
            )

        return self.build_proposal(
            finding=finding,
            original_source=source,
            modified_source=result.modified_source,
            file_path=full_path,
            explanation=result.explanation,
            fixability=result.fixability,
            safety=result.safety,
            edits=result.edits,
        )

    @abc.abstractmethod
    def can_remediate(self, finding: Finding, context: Any = None) -> bool:
        """Determine whether this custom rule can remediate the given architectural finding."""
        pass

    @abc.abstractmethod
    def evaluate(self, finding: Finding, context: Any = None) -> RemediationProposal:
        """Evaluate the finding and generate a concrete RemediationProposal."""
        pass
