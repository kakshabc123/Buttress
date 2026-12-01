"""Immutable unified dependency graph engine and graph algorithms."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from buttress.domain.exceptions import CyclicGraphError, GraphDepthCalculationError
from buttress.domain.import_statement import ImportStatement
from buttress.domain.module import SourceLocation

_MAX_SCC_PATH_STATES = 100_000


@dataclass(frozen=True)
class ImportSite:
    """A specific source file location where an import edge was formed."""

    location: SourceLocation
    symbol: Optional[str] = None
    alias: Optional[str] = None
    is_type_checking: bool = False
    is_lazy: bool = False
    is_dynamic: bool = False
    is_conditional: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "location": self.location.to_dict(),
            "symbol": self.symbol,
            "alias": self.alias,
            "is_type_checking": self.is_type_checking,
            "is_lazy": self.is_lazy,
            "is_dynamic": self.is_dynamic,
            "is_conditional": self.is_conditional,
        }


@dataclass(frozen=True)
class DependencyEdge:
    """A directed dependency relationship from a source module to a target module."""

    source: str
    target: str
    sites: tuple[ImportSite, ...] = field(default_factory=tuple)

    @property
    def count(self) -> int:
        """Number of individual import occurrences forming this edge."""
        return len(self.sites)

    @property
    def is_type_checking_only(self) -> bool:
        """True if every import site on this edge is guarded by TYPE_CHECKING."""
        return bool(self.sites) and all(s.is_type_checking for s in self.sites)

    @property
    def is_lazy_only(self) -> bool:
        """True if every import site on this edge is a lazy import."""
        return bool(self.sites) and all(s.is_lazy for s in self.sites)

    def to_dict(self) -> dict[str, Any]:
        return {
            "source": self.source,
            "target": self.target,
            "count": self.count,
            "is_type_checking_only": self.is_type_checking_only,
            "sites": [s.to_dict() for s in self.sites],
        }


class DependencyGraph:
    """An immutable, directed dependency graph representing Python module relationships.

    Provides high-performance forward/reverse adjacency queries, transitive closures,
    shortest-path import chains, and Tarjan cycle detection.
    """

    def __init__(
        self,
        nodes: Optional[set[str]] = None,
        edges: Optional[dict[str, dict[str, DependencyEdge]]] = None,
        module_paths: Optional[dict[str, Path]] = None,
    ) -> None:
        self._nodes: frozenset[str] = frozenset(nodes or set())
        # Forward adjacency: source -> {target -> edge}
        self._forward: dict[str, dict[str, DependencyEdge]] = edges or {}
        # Reverse adjacency: target -> {source -> edge}
        self._reverse: dict[str, dict[str, DependencyEdge]] = {}
        self._module_paths: dict[str, Path] = dict(module_paths or {})
        self._total_sites: int = 0

        for src, targets in self._forward.items():
            for tgt, edge in targets.items():
                self._reverse.setdefault(tgt, {})[src] = edge
                self._total_sites += edge.count

    @classmethod
    def from_import_statements(
        cls,
        statements: list[ImportStatement],
        extra_nodes: Optional[set[str]] = None,
        module_paths: Optional[dict[str, Path]] = None,
    ) -> DependencyGraph:
        """Build an immutable DependencyGraph from a collection of resolved ImportStatements."""
        nodes: set[str] = set(extra_nodes or set())
        edges_map: dict[str, dict[str, list[ImportSite]]] = {}
        resolved_paths: dict[str, Path] = dict(module_paths or {})

        for stmt in statements:
            nodes.add(stmt.source_module)
            nodes.add(stmt.target_module)
            resolved_paths.setdefault(stmt.source_module, stmt.location.file_path)

            site = ImportSite(
                location=stmt.location,
                symbol=stmt.imported_symbol,
                alias=stmt.alias,
                is_type_checking=stmt.is_type_checking,
                is_lazy=stmt.is_lazy,
                is_dynamic=stmt.is_dynamic,
                is_conditional=stmt.is_conditional,
            )

            edges_map.setdefault(stmt.source_module, {}).setdefault(
                stmt.target_module, []
            ).append(site)

        final_edges: dict[str, dict[str, DependencyEdge]] = {}
        for src, tgt_dict in edges_map.items():
            final_edges[src] = {}
            for tgt, sites in tgt_dict.items():
                final_edges[src][tgt] = DependencyEdge(
                    source=src,
                    target=tgt,
                    sites=tuple(sites),
                )

        return cls(nodes=nodes, edges=final_edges, module_paths=resolved_paths)

    def get_module_location(self, module_name: str, line: int = 1) -> Optional[SourceLocation]:
        """Return a source file location for module-level findings when source file path is known."""
        mod_path = self._module_paths.get(module_name)
        if mod_path is None:
            return None
        return SourceLocation(file_path=mod_path, line=line, column=0)

    @property
    def nodes(self) -> frozenset[str]:
        """Set of all module names present in the graph."""
        return self._nodes

    @property
    def node_count(self) -> int:
        return len(self._nodes)

    @property
    def edge_count(self) -> int:
        return sum(len(tgts) for tgts in self._forward.values())

    @property
    def import_count(self) -> int:
        return self._total_sites

    def has_node(self, module: str) -> bool:
        return module in self._nodes

    def has_edge(self, source: str, target: str) -> bool:
        return source in self._forward and target in self._forward[source]

    def get_edge(self, source: str, target: str) -> Optional[DependencyEdge]:
        """Return the directed edge between source and target, or None if absent."""
        return self._forward.get(source, {}).get(target)

    def direct_dependencies(
        self,
        module: str,
        *,
        include_type_checking: bool = True,
    ) -> set[str]:
        """Return modules that `module` directly imports."""
        if module not in self._forward:
            return set()
        if include_type_checking:
            return set(self._forward[module].keys())
        return {
            tgt for tgt, edge in self._forward[module].items()
            if not edge.is_type_checking_only
        }

    def direct_dependents(
        self,
        module: str,
        *,
        include_type_checking: bool = True,
    ) -> set[str]:
        """Return modules that directly import `module`."""
        if module not in self._reverse:
            return set()
        if include_type_checking:
            return set(self._reverse[module].keys())
        return {
            src for src, edge in self._reverse[module].items()
            if not edge.is_type_checking_only
        }

    def afferent_coupling(self, module: str, *, include_type_checking: bool = True) -> int:
        """Return afferent coupling (Ca): count of incoming dependents importing this module."""
        return len(self.direct_dependents(module, include_type_checking=include_type_checking))

    def efferent_coupling(self, module: str, *, include_type_checking: bool = True) -> int:
        """Return efferent coupling (Ce): count of outgoing dependencies this module imports."""
        return len(self.direct_dependencies(module, include_type_checking=include_type_checking))

    def instability(self, module: str, *, include_type_checking: bool = True) -> float:
        """Return Martin's instability index: I = Ce / (Ca + Ce). Range [0.0, 1.0]."""
        ca = self.afferent_coupling(module, include_type_checking=include_type_checking)
        ce = self.efferent_coupling(module, include_type_checking=include_type_checking)
        total = ca + ce
        if total == 0:
            return 0.0
        return round(ce / total, 3)

    def _compute_reachable_sccs(
        self,
        start: str,
        *,
        include_type_checking: bool,
    ) -> list[list[str]]:
        """Run iterative Tarjan SCC from `start`, returning SCCs in bottom-up (sink-first) order."""
        index = 0
        indices: dict[str, int] = {start: 0}
        lowlinks: dict[str, int] = {start: 0}
        index = 1
        stack: list[str] = [start]
        on_stack: set[str] = {start}
        sccs: list[list[str]] = []

        call_stack: list[tuple[str, Any]] = [
            (start, iter(sorted(self.direct_dependencies(start, include_type_checking=include_type_checking))))
        ]

        while call_stack:
            node, neighbors = call_stack[-1]
            try:
                neighbor = next(neighbors)
                if neighbor not in self._nodes or neighbor == node:
                    continue
                if neighbor not in indices:
                    indices[neighbor] = lowlinks[neighbor] = index
                    index += 1
                    stack.append(neighbor)
                    on_stack.add(neighbor)
                    call_stack.append((
                        neighbor,
                        iter(sorted(self.direct_dependencies(neighbor, include_type_checking=include_type_checking))),
                    ))
                elif neighbor in on_stack:
                    lowlinks[node] = min(lowlinks[node], indices[neighbor])
            except StopIteration:
                call_stack.pop()
                if lowlinks[node] == indices[node]:
                    scc: list[str] = []
                    while True:
                        w = stack.pop()
                        on_stack.remove(w)
                        scc.append(w)
                        if w == node:
                            break
                    sccs.append(scc)
                if call_stack:
                    parent, _ = call_stack[-1]
                    lowlinks[parent] = min(lowlinks[parent], lowlinks[node])

        return sccs

    def _compute_scc_node_depths(
        self,
        scc: list[str],
        depths: dict[str, int],
        *,
        include_type_checking: bool,
        requested_module: str,
    ) -> None:
        """Compute deterministic longest simple-path depths for nodes in a non-trivial SCC."""
        scc_set = set(scc)
        sorted_scc = sorted(scc)
        exit_base: dict[str, int] = {}
        internal_adj: dict[str, list[str]] = {}

        for u in sorted_scc:
            best_exit = 0
            in_nbrs: list[str] = []
            for v in sorted(self.direct_dependencies(u, include_type_checking=include_type_checking)):
                if v not in self._nodes or v == u:
                    continue
                if v in scc_set:
                    in_nbrs.append(v)
                elif v in depths:
                    best_exit = max(best_exit, 1 + depths[v])
            exit_base[u] = best_exit
            internal_adj[u] = in_nbrs

        starts = [requested_module] if requested_module in scc_set else sorted_scc
        if len(sorted_scc) <= 8:
            # Exact iterative longest simple-path search inside small SCCs
            for start in starts:
                best = exit_base[start]
                small_visited: set[str] = {start}
                small_dfs_stack: list[tuple[str, int]] = [(start, 0)]
                while small_dfs_stack:
                    curr, idx = small_dfs_stack[-1]
                    nbrs = internal_adj[curr]
                    if idx < len(nbrs):
                        small_dfs_stack[-1] = (curr, idx + 1)
                        nxt = nbrs[idx]
                        if nxt not in small_visited:
                            small_visited.add(nxt)
                            path_len = len(small_visited) - 1
                            best = max(best, path_len + exit_base[nxt])
                            small_dfs_stack.append((nxt, 0))
                    else:
                        small_dfs_stack.pop()
                        small_visited.discard(curr)
                depths[start] = best
            return

        # Longest simple paths are exponential in the general case. Search exactly
        # with a bounded number of explored paths instead of returning BFS distances.
        explored_states = 0
        exit_bases = sorted(exit_base.values(), reverse=True)
        highest_exit_base = exit_bases[0]
        highest_exit_count = exit_bases.count(highest_exit_base)
        second_exit_base = next(
            (base for base in exit_bases if base < highest_exit_base),
            0,
        )
        for start in starts:
            best = exit_base[start]
            max_future_exit_base = (
                second_exit_base
                if exit_base[start] == highest_exit_base and highest_exit_count == 1
                else highest_exit_base
            )
            visited: set[str] = {start}
            dfs_stack: list[tuple[str, int, int, bool]] = [(start, 0, 0, False)]
            while dfs_stack:
                curr, idx, path_len, entered = dfs_stack[-1]
                if not entered:
                    if explored_states >= _MAX_SCC_PATH_STATES:
                        raise GraphDepthCalculationError(
                            requested_module,
                            len(sorted_scc),
                            _MAX_SCC_PATH_STATES,
                        )
                    explored_states += 1
                    best = max(best, path_len + exit_base[curr])
                    max_possible = (
                        path_len
                        + len(sorted_scc)
                        - len(visited)
                        + max_future_exit_base
                    )
                    if max_possible <= best:
                        dfs_stack.pop()
                        visited.remove(curr)
                        continue
                    dfs_stack[-1] = (curr, idx, path_len, True)
                    continue

                if idx < len(internal_adj[curr]):
                    nxt = internal_adj[curr][idx]
                    dfs_stack[-1] = (curr, idx + 1, path_len, True)
                    if nxt not in visited:
                        visited.add(nxt)
                        dfs_stack.append((nxt, 0, path_len + 1, False))
                    continue

                dfs_stack.pop()
                visited.remove(curr)
            depths[start] = best

    def dependency_depth(self, module: str, *, include_type_checking: bool = True) -> int:
        """Calculate the maximum length of directed dependency paths originating from module (iterative)."""
        if module not in self._nodes:
            return 0

        sccs = self._compute_reachable_sccs(module, include_type_checking=include_type_checking)
        depths: dict[str, int] = {}

        for scc in sccs:
            if len(scc) == 1:
                u = scc[0]
                max_d = 0
                for nbr in sorted(self.direct_dependencies(u, include_type_checking=include_type_checking)):
                    if nbr in self._nodes and nbr != u and nbr in depths:
                        max_d = max(max_d, 1 + depths[nbr])
                depths[u] = max_d
            else:
                self._compute_scc_node_depths(
                    scc,
                    depths,
                    include_type_checking=include_type_checking,
                    requested_module=module,
                )

        return depths.get(module, 0)

    def topological_sort(self, *, include_type_checking: bool = True) -> list[str]:
        """Compute a topological ordering of nodes (u appears before v if u imports v).

        Raises:
            CyclicGraphError: If the graph contains one or more directed cycles or self-loops.
        """
        in_degree: dict[str, int] = {n: 0 for n in self._nodes}
        self_loops: set[str] = set()
        for u in self._nodes:
            for v in self.direct_dependencies(u, include_type_checking=include_type_checking):
                if v == u:
                    self_loops.add(u)
                elif v in in_degree:
                    in_degree[v] += 1

        if self_loops:
            cycles = [[n, n] for n in sorted(self_loops)]
            raise CyclicGraphError(
                f"Graph contains self-loop cycles: {cycles}",
                cycles=cycles,
            )

        # Nodes with in_degree == 0 have no incoming edges from within the node set
        queue: deque[str] = deque(sorted([n for n, deg in in_degree.items() if deg == 0]))
        order: list[str] = []

        while queue:
            u = queue.popleft()
            order.append(u)
            for v in sorted(self.direct_dependencies(u, include_type_checking=include_type_checking)):
                if v in in_degree and v != u:
                    in_degree[v] -= 1
                    if in_degree[v] == 0:
                        queue.append(v)

        if len(order) < len(self._nodes):
            cycles = self.find_cycles(include_type_checking=include_type_checking)
            raise CyclicGraphError(
                f"Graph contains cycles; topological sort not possible ({len(order)} of {len(self._nodes)} nodes resolved)",
                cycles=cycles,
            )

        return order

    def reverse_topological_sort(self, *, include_type_checking: bool = True) -> list[str]:
        """Compute build / bottom-up order (leaves with 0 outgoing dependencies appear first).

        Raises:
            CyclicGraphError: If the graph contains one or more directed cycles.
        """
        top_order = self.topological_sort(include_type_checking=include_type_checking)
        return list(reversed(top_order))

    def transitive_dependencies(
        self,
        module: str,
        *,
        include_type_checking: bool = True,
    ) -> set[str]:
        """Return transitive closure of modules reachable from `module`."""
        visited: set[str] = set()
        queue: deque[str] = deque([module])

        while queue:
            curr = queue.popleft()
            for neighbor in self.direct_dependencies(
                curr, include_type_checking=include_type_checking
            ):
                if neighbor not in visited and neighbor != module:
                    visited.add(neighbor)
                    queue.append(neighbor)

        return visited

    def transitive_dependents(
        self,
        module: str,
        *,
        include_type_checking: bool = True,
    ) -> set[str]:
        """Return transitive closure of modules that can reach `module`."""
        visited: set[str] = set()
        queue: deque[str] = deque([module])

        while queue:
            curr = queue.popleft()
            for neighbor in self.direct_dependents(
                curr, include_type_checking=include_type_checking
            ):
                if neighbor not in visited and neighbor != module:
                    visited.add(neighbor)
                    queue.append(neighbor)

        return visited

    def find_shortest_chain(
        self,
        source: str,
        target: str,
        *,
        include_type_checking: bool = True,
    ) -> Optional[list[str]]:
        """Breadth-First Search finding the shortest import chain from source to target."""
        if source == target:
            return [source]

        queue: deque[tuple[str, list[str]]] = deque([(source, [source])])
        visited: set[str] = {source}

        while queue:
            curr, path = queue.popleft()
            for neighbor in sorted(
                self.direct_dependencies(curr, include_type_checking=include_type_checking)
            ):
                if neighbor == target:
                    return path + [target]
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))

        return None

    def find_shortest_chains_to_targets(
        self,
        source: str,
        targets: set[str],
        *,
        include_type_checking: bool = True,
    ) -> dict[str, list[str]]:
        """Breadth-First Search finding shortest import chains from source to multiple targets in a single pass."""
        if not targets or source not in self._nodes:
            return {}

        found: dict[str, list[str]] = {}
        remaining_targets = set(targets)
        if source in remaining_targets:
            found[source] = [source]
            remaining_targets.remove(source)
            if not remaining_targets:
                return found

        queue: deque[tuple[str, list[str]]] = deque([(source, [source])])
        visited: set[str] = {source}

        while queue and remaining_targets:
            curr, path = queue.popleft()
            for neighbor in sorted(
                self.direct_dependencies(curr, include_type_checking=include_type_checking)
            ):
                if neighbor in remaining_targets:
                    found[neighbor] = path + [neighbor]
                    remaining_targets.remove(neighbor)
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((neighbor, path + [neighbor]))

        return found

    def find_all_chains(
        self,
        source: str,
        target: str,
        *,
        max_depth: int = 5,
        include_type_checking: bool = True,
    ) -> list[list[str]]:
        """Find all simple import chains from source to target up to max_depth."""
        results: list[list[str]] = []

        def dfs(current: str, current_path: list[str]) -> None:
            if len(current_path) > max_depth + 1:
                return
            if current == target and len(current_path) > 1:
                results.append(list(current_path))
                return
            for neighbor in self.direct_dependencies(
                current, include_type_checking=include_type_checking
            ):
                if neighbor not in current_path:
                    current_path.append(neighbor)
                    dfs(neighbor, current_path)
                    current_path.pop()

        dfs(source, [source])
        return results

    def find_cycles(
        self,
        *,
        include_type_checking: bool = True,
        all_scc_cycles: bool = False,
    ) -> list[list[str]]:
        """Detect and return elementary circular dependency cycles using Tarjan's SCC algorithm (iterative)."""
        index = 0
        indices: dict[str, int] = {}
        lowlinks: dict[str, int] = {}
        stack: list[str] = []
        on_stack: set[str] = set()
        sccs: list[list[str]] = []

        for n in sorted(self._nodes):
            if n in indices:
                continue

            call_stack: list[tuple[str, Any]] = [
                (n, iter(sorted(self.direct_dependencies(n, include_type_checking=include_type_checking))))
            ]
            indices[n] = lowlinks[n] = index
            index += 1
            stack.append(n)
            on_stack.add(n)

            while call_stack:
                node, neighbors = call_stack[-1]
                try:
                    neighbor = next(neighbors)
                    if neighbor not in self._nodes:
                        continue
                    if neighbor not in indices:
                        indices[neighbor] = lowlinks[neighbor] = index
                        index += 1
                        stack.append(neighbor)
                        on_stack.add(neighbor)
                        call_stack.append((
                            neighbor,
                            iter(sorted(self.direct_dependencies(neighbor, include_type_checking=include_type_checking)))
                        ))
                    elif neighbor in on_stack:
                        lowlinks[node] = min(lowlinks[node], indices[neighbor])
                except StopIteration:
                    call_stack.pop()
                    if lowlinks[node] == indices[node]:
                        scc: list[str] = []
                        while True:
                            w = stack.pop()
                            on_stack.remove(w)
                            scc.append(w)
                            if w == node:
                                break
                        if len(scc) > 1 or (
                            len(scc) == 1
                            and self.has_edge(scc[0], scc[0])
                        ):
                            sccs.append(scc)
                    if call_stack:
                        parent, _ = call_stack[-1]
                        lowlinks[parent] = min(lowlinks[parent], lowlinks[node])

        # Extract canonicalized closed cycles for each non-trivial SCC
        cycles: list[list[str]] = []
        seen_canonical: set[tuple[str, ...]] = set()
        for scc in sccs:
            scc_set = set(scc)
            anchors = sorted(scc) if all_scc_cycles else [min(scc)]
            for start in anchors:
                cycle_path = self._find_cycle_path(start, scc_set, include_type_checking)
                if not cycle_path:
                    continue
                core = tuple(cycle_path[:-1]) if len(cycle_path) > 1 and cycle_path[0] == cycle_path[-1] else tuple(cycle_path)
                if not core:
                    continue
                min_idx = min(range(len(core)), key=lambda idx: core[idx])
                canonical = core[min_idx:] + core[:min_idx] + (core[min_idx],)
                if canonical in seen_canonical:
                    continue
                seen_canonical.add(canonical)
                cycles.append(list(canonical))

        return cycles

    def cycles(
        self,
        *,
        include_type_checking: bool = True,
    ) -> list[list[str]]:
        """Alias for find_cycles."""
        return self.find_cycles(include_type_checking=include_type_checking)

    def _find_cycle_path(
        self,
        start: str,
        allowed_nodes: set[str],
        include_type_checking: bool,
    ) -> Optional[list[str]]:
        """Find a directed path from start returning to start within allowed_nodes deterministically."""
        queue: deque[tuple[str, list[str]]] = deque()
        for neighbor in sorted(
            self.direct_dependencies(start, include_type_checking=include_type_checking)
        ):
            if neighbor in allowed_nodes:
                if neighbor == start:
                    return [start, start]
                queue.append((neighbor, [start, neighbor]))

        visited: set[str] = set()
        while queue:
            curr, path = queue.popleft()
            if curr == start:
                return path
            if curr in visited:
                continue
            visited.add(curr)
            for neighbor in sorted(
                self.direct_dependencies(curr, include_type_checking=include_type_checking)
            ):
                if neighbor in allowed_nodes:
                    if neighbor == start:
                        return path + [start]
                    if neighbor not in visited:
                        queue.append((neighbor, path + [neighbor]))

        return None

    def subgraph(self, modules: set[str]) -> DependencyGraph:
        """Return an immutable subgraph restricted to the specified module set."""
        filtered_nodes = self._nodes.intersection(modules)
        filtered_edges: dict[str, dict[str, DependencyEdge]] = {}

        for src, tgts in self._forward.items():
            if src in filtered_nodes:
                matched_tgts = {
                    tgt: edge for tgt, edge in tgts.items()
                    if tgt in filtered_nodes
                }
                if matched_tgts:
                    filtered_edges[src] = matched_tgts

        filtered_paths = {
            mod: path for mod, path in self._module_paths.items() if mod in filtered_nodes
        }
        return DependencyGraph(nodes=set(filtered_nodes), edges=filtered_edges, module_paths=filtered_paths)

    def to_dict(self) -> dict[str, Any]:
        """Serialize graph to dictionary for JSON export."""
        nodes_list = sorted(self._nodes)
        edges_list: list[dict[str, Any]] = []
        for src in sorted(self._forward.keys()):
            for tgt in sorted(self._forward[src].keys()):
                edges_list.append(self._forward[src][tgt].to_dict())

        return {
            "node_count": self.node_count,
            "edge_count": self.edge_count,
            "import_count": self.import_count,
            "nodes": nodes_list,
            "edges": edges_list,
        }

