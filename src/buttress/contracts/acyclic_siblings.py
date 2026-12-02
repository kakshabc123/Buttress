"""Acyclic siblings contract implementation.

Prohibits circular dependencies among sibling subpackages of a common parent package,
with complete recursive generational sibling cycle detection.
"""

from __future__ import annotations

import time
from typing import Any, Optional, Sequence, Set, Tuple

from buttress.contracts.base import (
    IgnoreRule,
    create_unmatched_ignore_findings,
)
from buttress.domain.contract import BaseContract, ContractResult
from buttress.domain.finding import Finding, Severity, compute_finding_fingerprint
from buttress.domain.graph import DependencyEdge, DependencyGraph


class AcyclicSiblingsContract(BaseContract):
    """Enforces that sibling subpackages under a parent package do not form dependency cycles."""

    def __init__(
        self,
        name: str,
        *,
        parent_package: str,
        recursive: bool = True,
        max_depth: Optional[int] = None,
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
        self.recursive = recursive
        self.max_depth = max_depth
        self.ignore_rules = [IgnoreRule(r) for r in (ignore_imports or [])]
        self.unmatched_ignore_severity = unmatched_ignore_severity

    def evaluate(self, graph: DependencyGraph, context: Any = None) -> ContractResult:
        """Detect and report circular dependencies between sibling packages recursively."""
        start_time = time.time()
        findings: list[Finding] = []
        for rule in self.ignore_rules:
            rule.matched = False
        all_nodes = set(graph.nodes)

        # 1. Discover all parent packages to inspect
        parents_to_check: set[str] = {self.parent_package}

        if self.recursive:
            parent_prefix = f"{self.parent_package}."
            parent_dot_count = self.parent_package.count(".")

            for node in all_nodes:
                if node.startswith(parent_prefix):
                    parts = node.split(".")
                    # Generate all subpackage prefixes from parent_package up to the second-to-last segment
                    for i in range(len(self.parent_package.split(".")), len(parts)):
                        prefix_candidate = ".".join(parts[:i])
                        depth = prefix_candidate.count(".") - parent_dot_count
                        if self.max_depth is not None and depth > self.max_depth:
                            continue
                        parents_to_check.add(prefix_candidate)

        # Sort parents from deepest to shallowest to report most specific cycles first
        sorted_parents = sorted(
            parents_to_check,
            key=lambda p: (p.count("."), p),
            reverse=True,
        )

        seen_normalized_cycles: Set[Tuple[str, ...]] = set()

        for parent in sorted_parents:
            prefix = f"{parent}."
            # Discover direct sibling package roots under this parent
            sibling_packages: set[str] = set()
            for node in all_nodes:
                if node.startswith(prefix):
                    rel = node[len(prefix) :]
                    top_sibling = rel.split(".")[0]
                    sibling_packages.add(f"{parent}.{top_sibling}")

            # Need at least 2 siblings to have an inter-sibling cycle
            if len(sibling_packages) < 2:
                continue

            # Build collapsed quotient graph for this parent
            sibling_edges: dict[str, dict[str, DependencyEdge]] = {}
            for src_node in sorted(all_nodes):
                if not src_node.startswith(prefix):
                    continue
                src_sibling = f"{parent}.{src_node[len(prefix):].split('.')[0]}"

                for tgt_node in sorted(graph.direct_dependencies(src_node)):
                    if not tgt_node.startswith(prefix):
                        continue
                    tgt_sibling = f"{parent}.{tgt_node[len(prefix):].split('.')[0]}"

                    if src_sibling != tgt_sibling:
                        # Check ignore rules across both concrete and sibling edges without short-circuiting
                        is_ignored = False
                        for rule in self.ignore_rules:
                            if rule.matches_edge(src_node, tgt_node):
                                is_ignored = True
                            if rule.matches_edge(src_sibling, tgt_sibling):
                                is_ignored = True
                        if is_ignored:
                            continue

                        edge = graph.get_edge(src_node, tgt_node)
                        if edge and (src_sibling not in sibling_edges or tgt_sibling not in sibling_edges[src_sibling]):
                            sibling_edges.setdefault(src_sibling, {})[tgt_sibling] = edge

            if not sibling_edges:
                continue

            collapsed_graph = DependencyGraph(
                nodes=sibling_packages,
                edges=sibling_edges,
            )

            cycles = collapsed_graph.find_cycles(all_scc_cycles=True)
            for cycle in cycles:
                # Normalize cycle to canonical form to avoid duplicates
                canonical = tuple(cycle[:-1]) if len(cycle) > 1 and cycle[0] == cycle[-1] else tuple(cycle)
                if not canonical:
                    continue
                min_idx = min(range(len(canonical)), key=lambda idx: canonical[idx])
                normalized = canonical[min_idx:] + canonical[:min_idx] + (canonical[min_idx],)

                if normalized in seen_normalized_cycles:
                    continue
                seen_normalized_cycles.add(normalized)

                cycle_str = " -> ".join(normalized)
                first_edge = collapsed_graph.get_edge(normalized[0], normalized[1])
                loc = first_edge.sites[0].location if first_edge and first_edge.sites else None
                cycle_id = "__".join(normalized[:-1])
                fp = compute_finding_fingerprint(
                    rule_name=self.name,
                    contract_type=self.contract_type,
                    source_module=normalized[0],
                    target_module="->".join(normalized[1:]),
                    relative_file_path=loc.file_path.as_posix() if loc else None,
                )
                finding = Finding(
                    id=f"acyclic_siblings_{cycle_id}",
                    rule_name=self.name,
                    contract_type=self.contract_type,
                    severity=self.severity,
                    message=f"Circular dependency between sibling packages in '{parent}': {cycle_str}",
                    location=loc,
                    import_chain=normalized,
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
