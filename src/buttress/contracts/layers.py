"""Layered architecture contract implementation.

Enforces downward-only dependency relationships between architectural layers.
Supports containers, optional layers, exhaustive layer validation, and composite layers.
Adheres strictly to CONTRACTS.md Section 4 and FEATURES.md Section 5.3.
"""

from __future__ import annotations

import time
from typing import Any, Optional, Sequence, Union

from buttress.contracts.base import (
    IgnoreRule,
    create_unmatched_ignore_findings,
    expand_module_patterns,
)
from buttress.domain.contract import BaseContract, ContractResult
from buttress.domain.finding import Finding, Severity, compute_finding_fingerprint
from buttress.domain.graph import DependencyGraph


class LayerDefinition:
    """Represents a single layer entry which may consist of multiple sibling submodules."""

    def __init__(self, index: int, raw_layer: Union[str, Sequence[str]]) -> None:
        self.index = index
        if isinstance(raw_layer, str):
            self.modules: tuple[str, ...] = (raw_layer.strip(),)
        else:
            self.modules = tuple(m.strip() for m in raw_layer)

    @property
    def display_name(self) -> str:
        if len(self.modules) == 1:
            return self.modules[0]
        return f"({', '.join(self.modules)})"

    @property
    def name(self) -> str:
        return self.display_name

    def contains(self, module_name: str) -> bool:
        """Check if module_name matches any module pattern in this layer."""
        for mod in self.modules:
            if module_name == mod or module_name.startswith(f"{mod}."):
                return True
        return False


class LayersContract(BaseContract):
    """Enforces downward-only architectural layers."""

    def __init__(
        self,
        name: str,
        *,
        layers: Sequence[Union[str, Sequence[str]]],
        containers: Optional[Sequence[str]] = None,
        optional_layers: Optional[Sequence[str]] = None,
        exhaustive: bool = False,
        exhaustive_ignores: Optional[Sequence[str]] = None,
        ignore_imports: Optional[Sequence[str]] = None,
        unmatched_ignore_severity: Severity = Severity.WARNING,
        severity: Severity = Severity.ERROR,
        guidance: Optional[str] = None,
        rationale: Optional[str] = None,
        team_owner: Optional[str] = None,
    ) -> None:
        super().__init__(
            name,
            contract_type="layers",
            severity=severity,
            guidance=guidance,
            rationale=rationale,
            team_owner=team_owner,
        )
        self.layer_defs = [LayerDefinition(idx, lyr) for idx, lyr in enumerate(layers)]
        self.containers = tuple(containers or ())
        self.optional_layers = set(optional_layers or ())
        self.exhaustive = exhaustive
        self.exhaustive_ignores = set(exhaustive_ignores or ())
        self.ignore_rules = [IgnoreRule(r) for r in (ignore_imports or [])]
        self.unmatched_ignore_severity = unmatched_ignore_severity

    @property
    def layers(self) -> list[str]:
        """Return list of declared layer names."""
        return [ld.name for ld in self.layer_defs]

    def evaluate(self, graph: DependencyGraph, context: Any = None) -> ContractResult:
        """Evaluate layered architecture rules against the dependency graph."""
        start_time = time.time()
        findings: list[Finding] = []
        all_nodes = set(graph.nodes)

        # 1. Resolve layers per container
        container_list = list(self.containers) if self.containers else [""]

        for container in container_list:
            prefix = f"{container}." if container else ""

            # Check optional layers existence if requested
            for l_def in self.layer_defs:
                for mod_stem in l_def.modules:
                    full_name = f"{prefix}{mod_stem}"
                    matched = expand_module_patterns([full_name], all_nodes)
                    if not matched and mod_stem not in self.optional_layers:
                        # Non-optional layer is missing
                        fp = compute_finding_fingerprint(
                            rule_name=self.name,
                            contract_type=self.contract_type,
                            source_module=full_name,
                        )
                        findings.append(
                            Finding(
                                id=f"missing_layer_{full_name}",
                                rule_name=self.name,
                                contract_type=self.contract_type,
                                severity=self.severity,
                                message=f"Required layer module '{full_name}' was not found in the project.",
                                guidance="Create the layer module or mark it as an optional layer.",
                                fingerprint=fp,
                            )
                        )

            # Map active nodes to their assigned layer index
            node_to_layer_index: dict[str, int] = {}
            for l_def in self.layer_defs:
                for mod_stem in l_def.modules:
                    full_pattern = f"{prefix}{mod_stem}"
                    matched_nodes = expand_module_patterns([full_pattern], all_nodes)
                    for n in matched_nodes:
                        node_to_layer_index[n] = l_def.index

            # Check exhaustive coverage within container
            if self.exhaustive and container:
                container_nodes = {
                    n for n in all_nodes
                    if n.startswith(f"{container}.")
                }
                for c_node in sorted(container_nodes):
                    # Check top-level subpackage under container
                    rel = c_node[len(container) + 1 :]
                    top_submod = rel.split(".")[0]
                    full_submod = f"{container}.{top_submod}"

                    if (
                        full_submod not in node_to_layer_index
                        and top_submod not in self.exhaustive_ignores
                        and full_submod not in self.exhaustive_ignores
                    ):
                        fp = compute_finding_fingerprint(
                            rule_name=self.name,
                            contract_type=self.contract_type,
                            source_module=full_submod,
                        )
                        findings.append(
                            Finding(
                                id=f"unassigned_layer_{full_submod}",
                                rule_name=self.name,
                                contract_type=self.contract_type,
                                severity=self.severity,
                                message=f"Exhaustive layer breach: module '{full_submod}' does not belong to any configured layer in container '{container}'.",
                                guidance="Assign the module to a layer or add it to exhaustive_ignores.",
                                fingerprint=fp,
                            )
                        )

            # Evaluate dependency directions between layers
            for src_node, src_idx in node_to_layer_index.items():
                dependencies = graph.direct_dependencies(src_node)
                for tgt_node in sorted(dependencies):
                    tgt_idx = node_to_layer_index.get(tgt_node)
                    if tgt_idx is None:
                        continue

                    # If tgt_idx <= src_idx: upward or same-layer import!
                    # Higher layers (lower index, e.g. 0) can import lower layers (higher index, e.g. 2)
                    # Downward only means: src_idx < tgt_idx
                    if tgt_idx <= src_idx:
                        # Check if ignored
                        if any(rule.matches_edge(src_node, tgt_node) for rule in self.ignore_rules):
                            continue

                        # Check if both modules belong to the same composite layer definition
                        src_layer_def = self.layer_defs[src_idx]
                        tgt_layer_def = self.layer_defs[tgt_idx]

                        edge = graph.get_edge(src_node, tgt_node)
                        loc = edge.sites[0].location if edge and edge.sites else None

                        if tgt_idx == src_idx:
                            # Sibling import within the same layer index
                            # Permitted only if explicitly defined within the same composite layer
                            if src_layer_def != tgt_layer_def or len(src_layer_def.modules) == 1:
                                fp = compute_finding_fingerprint(
                                    rule_name=self.name,
                                    contract_type=self.contract_type,
                                    source_module=src_node,
                                    target_module=tgt_node,
                                    relative_file_path=loc.file_path.as_posix() if loc else None,
                                )
                                findings.append(
                                    Finding(
                                        id=f"layer_sibling_{src_node}_{tgt_node}",
                                        rule_name=self.name,
                                        contract_type=self.contract_type,
                                        severity=self.severity,
                                        message=f"Layer violation: '{src_node}' imports sibling '{tgt_node}' within the same layer '{src_layer_def.display_name}'.",
                                        location=loc,
                                        import_chain=(src_node, tgt_node),
                                        guidance=self.guidance or "Sibling modules within the same layer cannot depend on each other unless defined as a composite layer.",
                                        rationale=self.rationale,
                                        team_owner=self.team_owner,
                                        fingerprint=fp,
                                    )
                                )
                        else:
                            # Upward import: tgt_idx < src_idx
                            fp = compute_finding_fingerprint(
                                rule_name=self.name,
                                contract_type=self.contract_type,
                                source_module=src_node,
                                target_module=tgt_node,
                                relative_file_path=loc.file_path.as_posix() if loc else None,
                            )
                            findings.append(
                                Finding(
                                    id=f"layer_upward_{src_node}_{tgt_node}",
                                    rule_name=self.name,
                                    contract_type=self.contract_type,
                                    severity=self.severity,
                                    message=f"Layer breach: lower layer module '{src_node}' ({src_layer_def.display_name}) illegally imports from higher layer '{tgt_node}' ({tgt_layer_def.display_name}).",
                                    location=loc,
                                    import_chain=(src_node, tgt_node),
                                    guidance=self.guidance or f"Dependencies must flow downward only: {tgt_layer_def.display_name} -> {src_layer_def.display_name}.",
                                    rationale=self.rationale,
                                    team_owner=self.team_owner,
                                    fingerprint=fp,
                                )
                            )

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

