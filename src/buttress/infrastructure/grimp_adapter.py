"""Adapter for the Grimp import graph library.

Encapsulates Grimp 3.20 internals and converts Grimp ImportGraphs into Buttress DependencyGraphs.
Adheres strictly to ARCHITECTURE.md Section 5.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence

import grimp

from buttress.domain.exceptions import SourceAnalysisError
from buttress.domain.graph import DependencyEdge, DependencyGraph, ImportSite
from buttress.domain.module import SourceLocation


class GrimpAdapter:
    """Isolates and wraps Grimp graph construction."""

    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root.resolve()

    def build_graph(
        self,
        package_names: Sequence[str],
        *,
        include_external_packages: bool = False,
        cache_dir: Optional[Path] = None,
    ) -> DependencyGraph:
        """Invoke Grimp to build an import graph and convert to Buttress DependencyGraph."""
        try:
            grimp_graph = grimp.build_graph(
                *package_names,
                include_external_packages=include_external_packages,
                cache_dir=str(cache_dir) if cache_dir else None,
            )
        except Exception as exc:
            raise SourceAnalysisError(
                f"Grimp failed to build import graph for packages {list(package_names)}: {exc}",
                resource=str(self.project_root),
                details={"packages": list(package_names)},
            ) from exc

        return self._convert_grimp_graph(grimp_graph)

    def _convert_grimp_graph(self, grimp_graph: grimp.ImportGraph) -> DependencyGraph:
        """Translate Grimp ImportGraph nodes and edges into Buttress DependencyGraph."""
        nodes: set[str] = set(grimp_graph.modules)
        forward_edges: dict[str, dict[str, DependencyEdge]] = {}

        for src in grimp_graph.modules:
            direct_imports = grimp_graph.find_downstream_modules(src)
            if not direct_imports:
                continue

            forward_edges[src] = {}
            for tgt in direct_imports:
                nodes.add(tgt)
                details = grimp_graph.get_import_details(importer=src, imported=tgt)
                sites: list[ImportSite] = []

                for d in details:
                    # Grimp details dict: line_number, importer, imported
                    line_no = d.get("line_number", 1)
                    loc = SourceLocation(
                        file_path=self.project_root,  # Will be enriched by AST metadata
                        line=line_no,
                        column=0,
                    )
                    sites.append(ImportSite(location=loc))

                forward_edges[src][tgt] = DependencyEdge(
                    source=src,
                    target=tgt,
                    sites=tuple(sites),
                )

        return DependencyGraph(nodes=nodes, edges=forward_edges)

