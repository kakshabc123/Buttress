"""Central registry for architectural remediation rules."""

from __future__ import annotations

import logging
import sys
from typing import Any, Optional

from buttress.domain.finding import Finding
from buttress.remediation.rules.base import BaseRemediationRule

logger = logging.getLogger(__name__)


class RemediationRuleRegistry:
    """Registry maintaining all active built-in and plugin-provided remediation rules."""

    def __init__(self, discover_entrypoints: bool = False) -> None:
        self._rules: dict[str, BaseRemediationRule] = {}
        if discover_entrypoints:
            self.discover_entry_points()

    def register(self, rule: BaseRemediationRule, allow_override: bool = False) -> None:
        """Register a remediation rule.

        Args:
            rule: Concrete BaseRemediationRule instance.
            allow_override: If True, allow replacing an existing rule with the same ID.

        Raises:
            TypeError: If rule does not inherit from BaseRemediationRule.
            ValueError: If rule_id is already registered and allow_override is False.
        """
        if not isinstance(rule, BaseRemediationRule):
            raise TypeError(f"Expected BaseRemediationRule, got {type(rule)}")
        if not allow_override and rule.rule_id in self._rules:
            raise ValueError(f"Remediation rule '{rule.rule_id}' is already registered.")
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
        finding_cap = finding.details.get("capability") if finding.details else None

        for rule in self.list_rules():
            # Check contract type match (support wildcard '*' to match any contract)
            if rule.supported_contract_types:
                if "*" not in rule.supported_contract_types and finding.contract_type not in rule.supported_contract_types:
                    continue

            # Check capability match if rule restricts to specific capabilities
            rule_caps = getattr(rule, "supported_capabilities", ())
            if rule_caps and (finding.contract_type == "custom" or finding_cap):
                if finding_cap not in rule_caps:
                    continue

            try:
                if rule.can_remediate(finding, context):
                    candidates.append(rule)
            except Exception as exc:
                logger.warning("Error querying rule %s for finding %s: %s", rule.rule_id, finding.id, exc)
        return candidates

    def discover_entry_points(self) -> list[str]:
        """Discover external remediation rule plugins registered via buttress.remediations entry points."""
        discovered: list[str] = []
        try:
            if sys.version_info >= (3, 10):
                from importlib.metadata import entry_points
                eps = entry_points(group="buttress.remediations")
            else:
                import pkg_resources
                eps = [ep for ep in pkg_resources.iter_entry_points("buttress.remediations")]
            for ep in eps:
                try:
                    obj = ep.load()
                    rule_instance = obj() if callable(obj) and not isinstance(obj, BaseRemediationRule) else obj
                    if isinstance(rule_instance, BaseRemediationRule):
                        self.register(rule_instance, allow_override=True)
                        discovered.append(rule_instance.rule_id)
                except Exception as exc:
                    logger.warning("Failed to load remediation entrypoint '%s': %s", ep.name, exc)
        except Exception as exc:
            logger.debug("Error discovering remediation entrypoints: %s", exc)
        return discovered
