"""Example Custom Contract Plugin: Naming Convention Enforcement.

Demonstrates creating a custom Buttress contract by subclassing ContractBase.
Enforces that modules within specified package patterns adhere to architectural naming rules
(e.g., service modules must end with '_service', internal modules must not start with '_raw').
"""

from __future__ import annotations

import fnmatch
from pathlib import Path
from typing import Any, Sequence

from buttress.contracts.base import ContractBase, ContractResult
from buttress.domain.finding import Finding, Severity, SourceLocation
from buttress.domain.graph import DependencyGraph


class NamingConventionContract(ContractBase):
    """Asserts that all modules matching a package pattern follow strict architectural naming conventions."""

    contract_type = "naming_convention"
    description = "Enforces naming convention suffixes and prohibited prefixes on modules."
    required_fields = ("package_pattern", "allowed_suffixes")
    optional_fields = ("disallowed_prefixes", "severity", "guidance")

    def __init__(
        self,
        name: str,
        package_pattern: str,
        allowed_suffixes: Sequence[str],
        disallowed_prefixes: Sequence[str] = (),
        severity: Severity = Severity.ERROR,
        guidance: str = "Rename the module to adhere to the project architectural naming standard.",
        **kwargs: Any,
    ) -> None:
        super().__init__(name=name, severity=severity, guidance=guidance, **kwargs)
        self.package_pattern = package_pattern
        self.allowed_suffixes = tuple(allowed_suffixes)
        self.disallowed_prefixes = tuple(disallowed_prefixes)

    def evaluate(self, graph: DependencyGraph, context: Any = None) -> ContractResult:
        findings: list[Finding] = []

        for node in sorted(graph.nodes):
            # Check if this node matches the monitored package pattern
            if not fnmatch.fnmatch(node, self.package_pattern):
                continue

            module_basename = node.split(".")[-1]

            # Special case: skip __init__ package root files
            if module_basename == "__init__":
                continue

            # 1. Check allowed suffixes
            if self.allowed_suffixes:
                has_valid_suffix = any(module_basename.endswith(sfx) for sfx in self.allowed_suffixes)
                if not has_valid_suffix:
                    allowed_str = ", ".join(f"'{sfx}'" for sfx in self.allowed_suffixes)
                    findings.append(
                        self.create_finding(
                            message=(
                                f"Module '{node}' violates naming convention: "
                                f"expected name ending in one of [{allowed_str}]."
                            ),
                            source_module=node,
                            severity=self.severity,
                            guidance=f"Rename '{node}' to end with an approved suffix ({allowed_str}).",
                        )
                    )

            # 2. Check disallowed prefixes
            if self.disallowed_prefixes:
                for pfx in self.disallowed_prefixes:
                    if module_basename.startswith(pfx):
                        findings.append(
                            self.create_finding(
                                message=f"Module '{node}' violates naming convention: prohibited prefix '{pfx}'.",
                                source_module=node,
                                severity=self.severity,
                                guidance=f"Remove prohibited prefix '{pfx}' from module '{node}'.",
                            )
                        )

        return self.create_result(passed=len(findings) == 0, findings=findings)
