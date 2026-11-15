"""Mermaid diagram exporter.

Generates Markdown-compatible Mermaid flowchart diagrams from DependencyGraph.
Adheres to CLI.md Section 8 and INTEGRATIONS.md.
"""

from __future__ import annotations

import re

from buttress.domain.graph import DependencyGraph


def _sanitize_id(name: str) -> str:
    """Convert dotted module name to safe Mermaid identifier."""
    return "m_" + re.sub(r"[^a-zA-Z0-9_]", "_", name)


def export_mermaid(
    graph: DependencyGraph,
    *,
    direction: str = "TD",
    include_edge_weights: bool = True,
) -> str:
    """Serialize DependencyGraph into a Mermaid flowchart string."""
    lines: list[str] = [f"flowchart {direction}"]

    # Declare node labels
    for node in sorted(graph.nodes):
        node_id = _sanitize_id(node)
        escaped_label = node.replace('"', '\\"')
        lines.append(f'    {node_id}["{escaped_label}"]')

    # Declare edges
    for src in sorted(graph.nodes):
        direct_deps = sorted(graph.direct_dependencies(src))
        src_id = _sanitize_id(src)
        for tgt in direct_deps:
            tgt_id = _sanitize_id(tgt)
            edge = graph.get_edge(src, tgt)

            if edge and edge.is_type_checking_only:
                lines.append(f"    {src_id} -.-> {tgt_id}")
            elif edge and include_edge_weights and edge.count > 1:
                lines.append(f'    {src_id} -- "{edge.count}" --> {tgt_id}')
            else:
                lines.append(f"    {src_id} --> {tgt_id}")

    return "\n".join(lines) + "\n"

