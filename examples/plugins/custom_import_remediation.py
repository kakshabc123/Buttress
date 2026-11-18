"""Example Custom Remediation Plugin: Rewrite Restricted Imports.

Demonstrates creating a production-grade custom remediation rule plugin in Buttress.
Inherits from CustomRemediationRule, uses AST analysis to detect restricted or prohibited
import statements, and generates an automated surgical code transformation with unified diffs.
"""

from __future__ import annotations

import ast
from typing import Any

from buttress.domain.finding import Finding
from buttress.remediation.models import (
    FixabilityStatus,
    RemediationProposal,
    SafetyClassification,
)
from buttress.remediation.rules.custom import CustomRemediationRule


class RewriteRestrictedImportRule(CustomRemediationRule):
    """Custom remediation rule that transforms direct prohibited/restricted imports into safe facades."""

    rule_id = "rewrite_restricted_import"
    name = "Rewrite Restricted Import to Architecture Facade"
    description = "Rewrites direct imports of restricted modules into approved architectural facade imports."
    supported_contract_types = ("custom", "declarative", "forbidden")
    supported_capabilities = ("restricted_imports", "forbidden_dependencies")
    safety = SafetyClassification.SAFE

    def can_remediate(self, finding: Finding, context: Any = None) -> bool:
        """Check if finding targets a restricted/forbidden import in accessible source code."""
        full_path, source = self._get_file_and_source(finding, context)
        if not full_path or not source or not finding.location or not finding.location.line:
            return False

        try:
            tree = ast.parse(source)
        except SyntaxError:
            return False

        # Look for import statement matching the line number
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                if getattr(node, "lineno", None) == finding.location.line:
                    return True
        return False

    def evaluate(self, finding: Finding, context: Any = None) -> RemediationProposal:
        """Generate surgical code transformation replacing direct import with facade."""
        full_path, source = self._get_file_and_source(finding, context)
        if not full_path or not source or not finding.location or not finding.location.line:
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}_{self.rule_id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation="Source location for finding is missing or inaccessible.",
                blocked_reason="Source file not found on disk.",
            )

        lines = source.splitlines(keepends=True)
        target_line_idx = finding.location.line - 1

        if target_line_idx < 0 or target_line_idx >= len(lines):
            return RemediationProposal(
                proposal_id=f"prop_{finding.id}_{self.rule_id}",
                finding_id=finding.id,
                rule_id=self.rule_id,
                rule_name=self.name,
                fixability=FixabilityStatus.BLOCKED,
                explanation="Target line index outside file range.",
                blocked_reason="Line number out of bounds.",
            )

        original_line = lines[target_line_idx]
        target_mod = finding.target_module or "restricted_module"

        # Safe surgical replacement: wrap in comment and import approved facade
        indent = original_line[: len(original_line) - len(original_line.lstrip())]
        replacement = (
            f"{indent}# BUTTRESS REMEDIATION: Redirected restricted import '{target_mod}'\n"
            f"{indent}from app.core.facades import safe_proxy as {target_mod.split('.')[-1]}\n"
        )

        modified_lines = list(lines)
        modified_lines[target_line_idx] = replacement
        modified_source = "".join(modified_lines)

        return self.build_proposal(
            finding=finding,
            original_source=source,
            modified_source=modified_source,
            file_path=full_path,
            explanation=f"Replaced direct prohibited import of '{target_mod}' with approved architectural facade proxy.",
            fixability=FixabilityStatus.AUTOMATIC,
            safety=self.safety,
        )


def register_remediation_rules(registry: Any) -> None:
    """Optional plugin registration hook for custom remediation rules."""
    registry.register(RewriteRestrictedImportRule(), allow_override=True)
