"""Example Custom Contract Plugin: Maximum Coupling / Dependency Threshold.

Demonstrates creating a custom Buttress contract to enforce software quality boundaries:
restricts the maximum number of direct dependencies (efferent coupling Ce) a module may import,
preventing monolithic "God modules" and spaghetti architecture.
"""

from __future__ import annotations

import fnmatch
from typing import Any, Sequence

from buttress.contracts.base import ContractBase, ContractResult
from buttress.domain.finding import Finding, Severity
from buttress.domain.graph import DependencyGraph


class MaxDependenciesContract(ContractBase):
    """Enforces an upper limit on direct dependencies (efferent coupling) per module."""

    contract_type = "max_dependencies"
    description = "Enforces an upper threshold on direct dependencies per module to limit coupling."
    required_fields = ("max_imports",)
    optional_fields = ("monitored_packages", "exempt_modules", "severity", "guidance")

    def __init__(
        self,
        name: str,
        max_imports: int,
        monitored_packages: Sequence[str] = (),
        exempt_modules: Sequence[str] = (),
        severity: Severity = Severity.WARNING,
        guidance: str = "Refactor this module into smaller cohesive components to reduce coupling.",
        **kwargs: Any,
    ) -> None:
        super().__init__(name=name, severity=severity, guidance=guidance, **kwargs)
        self.max_imports = int(max_imports)
        self.monitored_packages = tuple(monitored_packages)
        self.exempt_modules = set(exempt_modules)

    def evaluate(self, graph: DependencyGraph, context: Any = None) -> ContractResult:
        findings: list[Finding] = []

        for node in sorted(graph.nodes):
            if node in self.exempt_modules:
                continue

            # Filter by monitored packages if specified
            if self.monitored_packages:
                if not any(fnmatch.fnmatch(node, pat) for pat in self.monitored_packages):
                    continue

            direct_deps = sorted(list(graph.direct_dependencies(node)))
            dep_count = len(direct_deps)

            if dep_count > self.max_imports:
                findings.append(
                    self.create_finding(
                        message=(
                            f"Module '{node}' exceeds dependency threshold: imports {dep_count} "
                            f"modules (limit: {self.max_imports})."
                        ),
                        source_module=node,
                        severity=self.severity,
                        guidance=(
                            f"Module '{node}' is tightly coupled to {dep_count} dependencies. "
                            f"Consider splitting it into specialized helper modules."
                        ),
                    )
                )

        return self.create_result(passed=len(findings) == 0, findings=findings)
