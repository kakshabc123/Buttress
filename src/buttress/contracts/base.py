"""Base contract evaluation infrastructure and helper utilities.

Adheres strictly to CONTRACTS.md and ARCHITECTURE.md Layer 3/5.
"""

from __future__ import annotations

import fnmatch
import re
from abc import ABC, abstractmethod
from typing import Any, Optional, Sequence

from buttress.domain.contract import BaseContract, ContractResult
from buttress.domain.finding import Finding, Severity, compute_finding_fingerprint
from buttress.domain.graph import DependencyGraph
from buttress.domain.module import SourceLocation


class IgnoreRule:
    """Represents an import ignore pattern, e.g. 'pkg.a -> pkg.b' or 'pkg.* -> pkg.db'."""

    def __init__(self, raw_rule: str) -> None:
        self.raw_rule = raw_rule.strip()
        self.matched = False

        if "->" in self.raw_rule:
            parts = self.raw_rule.split("->", 1)
            self.source_pattern = parts[0].strip()
            self.target_pattern = parts[1].strip()
        else:
            self.source_pattern = self.raw_rule
            self.target_pattern = "*"

    def matches_edge(self, source: str, target: str) -> bool:
        """Check if (source, target) dependency matches this ignore rule."""
        if not self._match_pattern(source, self.source_pattern):
            return False
        if not self._match_pattern(target, self.target_pattern):
            return False
        self.matched = True
        return True

    def _match_pattern(self, text: str, pattern: str) -> bool:
        if pattern == "*" or pattern == "**":
            return True
        if pattern == text:
            return True
        if "**" in pattern:
            regex = "^" + re.escape(pattern).replace(r"\*\*", ".*").replace(r"\*", r"[^.]+") + "$"
            return bool(re.match(regex, text))
        return fnmatch.fnmatch(text, pattern)


def expand_module_patterns(
    patterns: Sequence[str],
    available_nodes: set[str],
    as_packages: bool = True,
) -> set[str]:
    """Expand a list of module names or glob patterns against known graph nodes.

    When as_packages is True, package descendants are automatically included.
    When as_packages is False, only exact module matches or explicit wildcards are matched.
    """
    matched: set[str] = set()

    for pattern in patterns:
        pat = pattern.strip()
        if not pat:
            continue

        if pat == "*" or pat == "**":
            matched.update(available_nodes)
            continue

        has_wildcard = "*" in pat
        for node in available_nodes:
            if node == pat:
                matched.add(node)
            elif as_packages and node.startswith(f"{pat}."):
                matched.add(node)
            elif has_wildcard:
                if "**" in pat:
                    regex = "^" + re.escape(pat).replace(r"\*\*", ".*").replace(r"\*", r"[^.]+") + "$"
                    if re.match(regex, node):
                        matched.add(node)
                elif fnmatch.fnmatch(node, pat):
                    matched.add(node)

    return matched


def create_unmatched_ignore_findings(
    ignore_rules: Sequence[IgnoreRule],
    contract_name: str,
    contract_type: str,
    severity: Severity = Severity.WARNING,
) -> list[Finding]:
    """Generate findings for configured ignore rules that did not match any active imports."""
    findings: list[Finding] = []
    for rule in ignore_rules:
        if not rule.matched:
            fp = compute_finding_fingerprint(
                rule_name=contract_name,
                contract_type=contract_type,
                source_module=rule.raw_rule,
            )
            finding = Finding(
                id=f"unmatched_ignore_{rule.raw_rule}",
                rule_name=contract_name,
                contract_type=contract_type,
                severity=severity,
                message=f"Configured ignore rule '{rule.raw_rule}' did not match any imported dependencies.",
                guidance="Remove the unused ignore rule from the contract configuration to keep rules clean.",
                fingerprint=fp,
            )
            findings.append(finding)
    return findings

