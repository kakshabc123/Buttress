"""Acyclic siblings contract implementation.

Prohibits circular dependencies among sibling subpackages of a common parent package.
Adheres strictly to CONTRACTS.md Section 6 and FEATURES.md Section 5.5.
"""

from __future__ import annotations

import time
from typing import Any, Optional, Sequence

from buttress.contracts.base import (
    IgnoreRule,
    create_unmatched_ignore_findings,
)
from buttress.domain.contract import BaseContract, ContractResult
from buttress.domain.finding import Finding, Severity, compute_finding_fingerprint
from buttress.domain.graph import DependencyGraph, DependencyEdge


class AcyclicSiblingsContract(BaseContract):
    """Enforces that direct subpackages of a parent package do not form dependency cycles."""

    def __init__(
        self,
        name: str,
        *,
        parent_package: str,
        ignore_imports: Optional[Sequence[str]] = None,
        unmatched_ignore_severity: Severity = Severity.WARNING,
        severity: Severity = Severity.ERROR,
        guidance: Optional[str] = None,
        rationale: Optional[str] = None,
        team_owner: Optional[str] = None,
    ) -> None:
        super().__init__(
            name,
            contract_type="acyclic_siblings",
            severity=severity,
            guidance=guidance,
            rationale=rationale,
            team_owner=team_owner,
        )
        self.parent_package = parent_package.strip().strip(".")
        self.ignore_rules = [IgnoreRule(r) for r in (ignore_imports or [])]
        self.unmatched_ignore_severity = unmatched_ignore_severity

    def evaluate(self, graph: DependencyGraph, context: Any = None) -> ContractResult:
        """Detect and report circular dependencies between sibling subpackages."""
        start_time = time.time()
        findings: list[Finding] = []
        all_nodes = set(graph.nodes)

        prefix = f"{self.parent_package}."
        # Discover all direct sibling subpackage roots under parent
        sibling_packages: set[str] = set()
        for node in all_nodes:
            if node.startswith(prefix):
                rel = node[len(prefix) :]
                top_sibling = rel.split(".")[0]
                sibling_packages.add(f"{self.parent_package}.{top_sibling}")

        # Build collapsed sibling graph
        sibling_edges: dict[str, dict[str, DependencyEdge]] = {}
        for src_node in all_nodes:
            if not src_node.startswith(prefix):
                continue
            src_sibling = f"{self.parent_package}.{src_node[len(prefix):].split('.')[0]}"

            for tgt_node in graph.direct_dependencies(src_node):
                if not tgt_node.startswith(prefix):
                    continue
                tgt_sibling = f"{self.parent_package}.{tgt_node[len(prefix):].split('.')[0]}"

                if src_sibling != tgt_sibling:
                    # Check if ignored
                    if any(rule.matches_edge(src_node, tgt_node) for rule in self.ignore_rules):
                        continue
                    if any(rule.matches_edge(src_sibling, tgt_sibling) for rule in self.ignore_rules):
                        continue

                    edge = graph.get_edge(src_node, tgt_node)
                    if edge:
                        sibling_edges.setdefault(src_sibling, {})[tgt_sibling] = edge

        collapsed_graph = DependencyGraph(
            nodes=sibling_packages,
            edges=sibling_edges,
        )

        cycles = collapsed_graph.find_cycles()
        for cycle in cycles:
            cycle_str = " -> ".join(cycle)
            first_edge = collapsed_graph.get_edge(cycle[0], cycle[1])
            loc = first_edge.sites[0].location if first_edge and first_edge.sites else None
            fp = compute_finding_fingerprint(
                rule_name=self.name,
                contract_type=self.contract_type,
                source_module=cycle[0],
                target_module=cycle[1],
                relative_file_path=loc.file_path.as_posix() if loc else None,
            )
            finding = Finding(
                id=f"acyclic_siblings_{cycle[0]}_{cycle[1]}",
                rule_name=self.name,
                contract_type=self.contract_type,
                severity=self.severity,
                message=f"Circular dependency between sibling packages in '{self.parent_package}': {cycle_str}",
                location=loc,
                import_chain=tuple(cycle),
                guidance=self.guidance or f"Break the circular dependency between sibling packages: {cycle_str}",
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

