"""Protected modules contract implementation.

Enforces that defined packages can only be imported by explicitly authorized modules.
"""

from __future__ import annotations

import time
from typing import Any, Optional, Sequence

from buttress.contracts.base import (
    IgnoreRule,
    create_unmatched_ignore_findings,
    expand_module_patterns,
)
from buttress.domain.contract import BaseContract, ContractResult
from buttress.domain.finding import Finding, Severity, compute_finding_fingerprint
from buttress.domain.graph import DependencyGraph


class ProtectedContract(BaseContract):
    """Protects internal packages from unauthorized external imports."""

    def __init__(
        self,
        name: str,
        *,
        packages: Sequence[str],
        allowed_importers: Sequence[str],
        ignore_imports: Optional[Sequence[str]] = None,
        unmatched_ignore_severity: Severity = Severity.WARNING,
        severity: Severity = Severity.ERROR,
        guidance: Optional[str] = None,
        rationale: Optional[str] = None,
        team_owner: Optional[str] = None,
    ) -> None:
        super().__init__(
            name,
            contract_type="protected",
            severity=severity,
            guidance=guidance,
            rationale=rationale,
            team_owner=team_owner,
        )
        self.packages = tuple(packages)
        self.allowed_importers = tuple(allowed_importers)
        self.ignore_rules = [IgnoreRule(r) for r in (ignore_imports or [])]
        self.unmatched_ignore_severity = unmatched_ignore_severity

    def evaluate(self, graph: DependencyGraph, context: Any = None) -> ContractResult:
        """Evaluate protected package rules against the dependency graph."""
        start_time = time.time()
        findings: list[Finding] = []
        for rule in self.ignore_rules:
            rule.matched = False
        all_nodes = set(graph.nodes)

        protected_nodes = expand_module_patterns(self.packages, all_nodes)
        allowed_nodes = expand_module_patterns(self.allowed_importers, all_nodes)
        protected_groups = [expand_module_patterns((pkg,), all_nodes) for pkg in self.packages]

        for target in sorted(protected_nodes):
            importers = graph.direct_dependents(target)
            for importer in sorted(importers):
                # An importer inside the same protected package/glob is allowed
                is_internal = any(
                    (importer in group and target in group)
                    for group in protected_groups
                ) or any(
                    (importer == pkg or importer.startswith(f"{pkg}."))
                    and (target == pkg or target.startswith(f"{pkg}."))
                    for pkg in self.packages
                )
                if is_internal:
                    continue

                # Check if importer is authorized
                if importer in allowed_nodes:
                    continue

                # Check if ignored (evaluate all rules so overlapping rules record matches)
                is_ignored = False
                for rule in self.ignore_rules:
                    if rule.matches_edge(importer, target):
                        is_ignored = True
                if is_ignored:
                    continue

                edge = graph.get_edge(importer, target)
                loc = edge.sites[0].location if edge and edge.sites else None
                fp = compute_finding_fingerprint(
                    rule_name=self.name,
                    contract_type=self.contract_type,
                    source_module=importer,
                    target_module=target,
                    relative_file_path=loc.file_path.as_posix() if loc else None,
                )
                finding = Finding(
                    id=f"protected_{importer}_{target}",
                    rule_name=self.name,
                    contract_type=self.contract_type,
                    severity=self.severity,
                    message=f"Unauthorized import of protected package '{target}' by '{importer}'.",
                    location=loc,
                    import_chain=(importer, target),
                    guidance=self.guidance or f"Module '{importer}' must not import protected module '{target}'.",
                    rationale=self.rationale,
                    team_owner=self.team_owner,
                    fingerprint=fp,
                )
                findings.append(finding)

        # Append unmatched ignore findings
        unmatched_findings = create_unmatched_ignore_findings(
            self.ignore_rules,
            contract_name=self.name,
            contract_type=self.contract_type,
            severity=self.unmatched_ignore_severity,
        )
        findings.extend(unmatched_findings)

        elapsed = time.time() - start_time
        has_error = any(f.severity == Severity.ERROR for f in findings)

        return ContractResult(
            contract_name=self.name,
            contract_type=self.contract_type,
            passed=not has_error,
            findings=tuple(findings),
            execution_time_seconds=elapsed,
        )

