"""Graphviz DOT graph exporter.

Generates DOT format representations of DependencyGraph for rendering in Graphviz or tools.
Adheres to CLI.md Section 8 and INTEGRATIONS.md.
"""

from __future__ import annotations

from buttress.domain.graph import DependencyGraph


def export_graphviz_dot(
    graph: DependencyGraph,
    *,
    graph_name: str = "ButtressDependencyGraph",
    include_edge_weights: bool = True,
) -> str:
    """Serialize DependencyGraph to Graphviz DOT string."""
    lines: list[str] = [
        f"digraph {graph_name} {{",
        '    node [shape=box, style="rounded,filled", fillcolor="#f0f4f8", fontname="Helvetica"];',
        '    edge [color="#4a5568", fontname="Helvetica", fontsize=10];',
    ]

    # Declare nodes
    for node in sorted(graph.nodes):
        escaped_node = node.replace('"', '\\"')
        lines.append(f'    "{escaped_node}";')

    # Declare edges
    for src in sorted(graph.nodes):
        direct_deps = sorted(graph.direct_dependencies(src))
        for tgt in direct_deps:
            edge = graph.get_edge(src, tgt)
            escaped_src = src.replace('"', '\\"')
            escaped_tgt = tgt.replace('"', '\\"')

            attrs: list[str] = []
            if edge and edge.is_type_checking_only:
                attrs.append('style="dashed"')
                attrs.append('color="#a0aec0"')
            elif edge and include_edge_weights and edge.count > 1:
                attrs.append(f'label="{edge.count}"')

            attr_str = f" [{', '.join(attrs)}]" if attrs else ""
            lines.append(f'    "{escaped_src}" -> "{escaped_tgt}"{attr_str};')

    lines.append("}")
    return "\n".join(lines) + "\n"

