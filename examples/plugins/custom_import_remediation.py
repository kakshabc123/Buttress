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
from buttress.remediation.transformer import SourceCodeTransformer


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

        node = SourceCodeTransformer.find_import_node_at_line(tree, finding.location.line)
        if not node:
            return False

        target_mod = finding.target_module or (finding.import_chain[-1] if finding.import_chain else None)
        if not target_mod:
            return True

        if isinstance(node, ast.Import):
            return any(
                a.name == target_mod
                or a.name.startswith(target_mod + ".")
                or target_mod in a.name.split(".")
                for a in node.names
            )
        elif isinstance(node, ast.ImportFrom):
            node_mod = ("." * (node.level or 0)) + (node.module or "")
            if node_mod == target_mod or node_mod.startswith(target_mod + "."):
                return True
            leaf = target_mod.split(".")[-1]
            return any(a.name == leaf or a.asname == leaf for a in node.names)
        return False

    def evaluate(self, finding: Finding, context: Any = None) -> RemediationProposal:
        """Generate surgical code transformation replacing direct import with facade."""
        target_mod = finding.target_module or (finding.import_chain[-1] if finding.import_chain else "restricted_module")
        facade_module = "app.core.facades"
        facade_symbol = "safe_proxy"

        return self.rewrite_import_at_finding(
            finding=finding,
            old_module=target_mod,
            new_module=facade_module,
            symbol=facade_symbol,
            context=context,
            strict_verify=False,
            comment=f"# BUTTRESS REMEDIATION: Redirected restricted import '{target_mod}'",
        )


def register_remediation_rules(registry: Any) -> None:
    """Optional plugin registration hook for custom remediation rules."""
    registry.register(RewriteRestrictedImportRule(), allow_override=True)
