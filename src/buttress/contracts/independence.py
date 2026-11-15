"""Independence contract implementation.

Asserts that defined modules have zero direct or indirect dependencies between each other.
Adheres strictly to CONTRACTS.md Section 5 and FEATURES.md Section 5.4.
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


class IndependenceContract(BaseContract):
    """Enforces mutual independence between a set of modules."""

    def __init__(
        self,
        name: str,
        *,
        modules: Sequence[str],
        ignore_imports: Optional[Sequence[str]] = None,
        unmatched_ignore_severity: Severity = Severity.WARNING,
        severity: Severity = Severity.ERROR,
        guidance: Optional[str] = None,
        rationale: Optional[str] = None,
        team_owner: Optional[str] = None,
    ) -> None:
        super().__init__(
            name,
            contract_type="independence",
            severity=severity,
            guidance=guidance,
            rationale=rationale,
            team_owner=team_owner,
        )
        self.modules = tuple(modules)
        self.ignore_rules = [IgnoreRule(r) for r in (ignore_imports or [])]
        self.unmatched_ignore_severity = unmatched_ignore_severity

    def evaluate(self, graph: DependencyGraph, context: Any = None) -> ContractResult:
        """Evaluate mutual independence rules against the dependency graph."""
        start_time = time.time()
        findings: list[Finding] = []
        all_nodes = set(graph.nodes)

        # Expand each module group
        module_groups: list[set[str]] = [
            expand_module_patterns([mod], all_nodes)
            for mod in self.modules
        ]

        # For every pair of distinct module groups
        for i in range(len(module_groups)):
            for j in range(len(module_groups)):
                if i == j:
                    continue
                group_a = module_groups[i]
                group_b = module_groups[j]

                for mod_a in sorted(group_a):
                    for mod_b in sorted(group_b):
                        chain = graph.find_shortest_chain(mod_a, mod_b)
                        if chain:
                            # Check if ignored
                            is_ignored = False
                            for k in range(len(chain) - 1):
                                if any(rule.matches_edge(chain[k], chain[k + 1]) for rule in self.ignore_rules):
                                    is_ignored = True
                                    break
                            if is_ignored:
                                continue

                            first_edge = graph.get_edge(chain[0], chain[1])
                            loc = first_edge.sites[0].location if first_edge and first_edge.sites else None
                            chain_str = " -> ".join(chain)
                            fp = compute_finding_fingerprint(
                                rule_name=self.name,
                                contract_type=self.contract_type,
                                source_module=mod_a,
                                target_module=mod_b,
                                relative_file_path=loc.file_path.as_posix() if loc else None,
                            )
                            finding = Finding(
                                id=f"independence_{mod_a}_{mod_b}",
                                rule_name=self.name,
                                contract_type=self.contract_type,
                                severity=self.severity,
                                message=f"Independence breach: '{mod_a}' depends on '{mod_b}': {chain_str}",
                                location=loc,
                                import_chain=tuple(chain),
                                guidance=self.guidance or f"Modules '{self.modules[i]}' and '{self.modules[j]}' must remain completely independent.",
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

