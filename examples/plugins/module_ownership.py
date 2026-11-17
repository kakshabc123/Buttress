"""Example Custom Contract Plugin: Module Ownership and Team Boundary Enforcement.

Demonstrates creating a multi-team governance contract:
maps packages to responsible team owners, verifying that modules owned by one team
cannot import another team's internal modules without an explicit cross-team exception.
"""

from __future__ import annotations

import fnmatch
from typing import Any, Optional, Sequence

from buttress.contracts.base import ContractBase, ContractResult
from buttress.domain.finding import Finding, Severity
from buttress.domain.graph import DependencyGraph


class ModuleOwnershipContract(ContractBase):
    """Enforces team governance boundaries and prevents unauthorized cross-team dependencies."""

    contract_type = "module_ownership"
    description = "Enforces team domain ownership and prevents unauthorized cross-domain coupling."
    required_fields = ("ownership_map",)
    optional_fields = ("cross_team_exceptions", "shared_packages", "severity", "guidance")

    def __init__(
        self,
        name: str,
        ownership_map: dict[str, str],
        cross_team_exceptions: Sequence[str] = (),
        shared_packages: Sequence[str] = (),
        severity: Severity = Severity.ERROR,
        guidance: str = "Cross-team imports must be routed through published public interfaces.",
        **kwargs: Any,
    ) -> None:
        super().__init__(name=name, severity=severity, guidance=guidance, **kwargs)
        self.ownership_map = dict(ownership_map)
        self.cross_team_exceptions = set(cross_team_exceptions)
        self.shared_packages = tuple(shared_packages)

    def _resolve_owner(self, module_name: str) -> Optional[str]:
        """Match module against pattern to determine team owner."""
        for pattern, team in self.ownership_map.items():
            if fnmatch.fnmatch(module_name, pattern):
                return team
        return None

    def _is_shared(self, module_name: str) -> bool:
        """Check if target module belongs to a designated shared or utility package."""
        return any(fnmatch.fnmatch(module_name, pat) for pat in self.shared_packages)

    def evaluate(self, graph: DependencyGraph, context: Any = None) -> ContractResult:
        findings: list[Finding] = []

        for src in sorted(graph.nodes):
            src_team = self._resolve_owner(src)
            if not src_team:
                continue

            for tgt in sorted(graph.direct_dependencies(src)):
                if self._is_shared(tgt):
                    continue

                tgt_team = self._resolve_owner(tgt)
                if not tgt_team or src_team == tgt_team:
                    continue

                # Check if this cross-team dependency is explicitly permitted
                pair_key = f"{src} -> {tgt}"
                pair_wildcard = f"{src_team} -> {tgt_team}"
                if pair_key in self.cross_team_exceptions or pair_wildcard in self.cross_team_exceptions:
                    continue

                findings.append(
                    self.create_finding(
                        message=(
                            f"Unauthorized cross-team dependency: module '{src}' (owned by {src_team}) "
                            f"imports '{tgt}' (owned by {tgt_team})."
                        ),
                        source_module=src,
                        target_module=tgt,
                        severity=self.severity,
                        team_owner=tgt_team,
                        guidance=(
                            f"Team '{src_team}' must not directly depend on private internals of '{tgt_team}'. "
                            f"Use a shared service contract or request an exception."
                        ),
                    )
                )

        return self.create_result(passed=len(findings) == 0, findings=findings)
