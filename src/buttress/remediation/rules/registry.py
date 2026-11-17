"""Central registry for architectural remediation rules."""

from __future__ import annotations

import logging
from typing import Any, Optional, Sequence

from buttress.domain.finding import Finding
from buttress.remediation.rules.base import BaseRemediationRule

logger = logging.getLogger(__name__)


class RemediationRuleRegistry:
    """Registry maintaining all active built-in and plugin-provided remediation rules."""

    def __init__(self) -> None:
        self._rules: dict[str, BaseRemediationRule] = {}

    def register(self, rule: BaseRemediationRule) -> None:
        """Register a remediation rule."""
        if not isinstance(rule, BaseRemediationRule):
            raise TypeError(f"Expected BaseRemediationRule, got {type(rule)}")
        self._rules[rule.rule_id] = rule

    def unregister(self, rule_id: str) -> bool:
        """Remove a rule by ID."""
        if rule_id in self._rules:
            del self._rules[rule_id]
            return True
        return False

    def get_rule(self, rule_id: str) -> Optional[BaseRemediationRule]:
        """Look up rule by ID."""
        return self._rules.get(rule_id)

    def list_rules(self) -> list[BaseRemediationRule]:
        """Return all registered rules in stable order."""
        return [self._rules[k] for k in sorted(self._rules.keys())]

    def find_candidates(self, finding: Finding, context: Any = None) -> list[BaseRemediationRule]:
        """Find all registered rules capable of addressing the given finding."""
        candidates: list[BaseRemediationRule] = []
        for rule in self.list_rules():
            # Check contract type match
            if rule.supported_contract_types and finding.contract_type not in rule.supported_contract_types:
                continue
            try:
                if rule.can_remediate(finding, context):
                    candidates.append(rule)
            except Exception as exc:
                logger.warning("Error querying rule %s for finding %s: %s", rule.rule_id, finding.id, exc)
        return candidates
