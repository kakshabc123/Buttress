"""Contract execution and policy evaluation application service.

Coordinates contract instantiation, evaluation, suppression filtering, and summary aggregation.
Adheres strictly to ARCHITECTURE.md Layer 2.
"""

from __future__ import annotations

import time
from typing import Any, Optional, Sequence

from buttress.contracts.module_policy import ModulePolicyContract
from buttress.contracts.registry import ContractRegistry
from buttress.domain.contract import BaseContract, ContractResult, EvaluationSummary
from buttress.domain.finding import Finding
from buttress.domain.graph import DependencyGraph
from buttress.domain.policy import ModulePolicy
from buttress.domain.suppression import Suppression, SuppressionManager


class ContractService:
    """Application service for contract loading and policy evaluation."""

    def __init__(self, registry: Optional[ContractRegistry] = None) -> None:
        self.registry = registry or ContractRegistry()

    def build_contracts(
        self,
        contract_dicts: Sequence[dict[str, Any]],
        module_policies: Optional[Sequence[Any]] = None,
        contract_filter: Optional[Sequence[str]] = None,
    ) -> list[BaseContract]:
        """Instantiate configured contracts and module policy contracts."""
        contracts: list[BaseContract] = []
        filter_set = set(contract_filter) if contract_filter else None

        # Build declared contracts
        for c_dict in contract_dicts:
            c_name = c_dict.get("name", "")
            if filter_set and c_name not in filter_set:
                continue
            contract = self.registry.create_contract(c_dict)
            contracts.append(contract)

        # Build module policy contract if modules are defined
        if module_policies:
            if not filter_set or "TachModulePolicies" in filter_set or "modules" in filter_set:
                policies = [
                    ModulePolicy(
                        path=m.path,
                        depends_on=tuple(m.depends_on),
                        cannot_depend_on=tuple(m.cannot_depend_on),
                        visibility=tuple(m.visibility),
                        is_utility=m.is_utility,
                        is_unchecked=m.is_unchecked,
                        public_interface=tuple(m.public_interface) if m.public_interface else None,
                        exclusive_interface=m.exclusive_interface,
                        domain=m.domain,
                    )
                    for m in module_policies
                ]
                contracts.append(ModulePolicyContract(policies=policies))

        return contracts

    def evaluate_all(
        self,
        graph: DependencyGraph,
        contracts: Sequence[BaseContract],
        suppressions: Optional[Sequence[Suppression]] = None,
    ) -> tuple[list[Finding], list[Finding], EvaluationSummary]:
        """Evaluate all contracts, filter suppressions, and return active findings and summary."""
        start_time = time.time()
        results: list[ContractResult] = []
        raw_findings: list[Finding] = []

        for contract in contracts:
            res = contract.evaluate(graph)
            results.append(res)
            raw_findings.extend(res.findings)

        total_time = time.time() - start_time

        # Filter suppressions (inline comments, config ignores)
        supp_mgr = SuppressionManager(list(suppressions or []))
        active_findings, suppressed_findings = supp_mgr.filter_findings(raw_findings)

        summary = EvaluationSummary(
            results=results,
            total_execution_time_seconds=total_time,
        )

        return active_findings, suppressed_findings, summary
