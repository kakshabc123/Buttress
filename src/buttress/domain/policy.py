"""Tach-compatible modular policy and boundary definitions.

Adheres strictly to CONTRACTS.md Section 7 and FEATURES.md Section 6.
"""

from __future__ import annotations

import fnmatch
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass(frozen=True)
class DeprecatedDependency:
    """Declared deprecated dependency relationship between source and target modules."""

    source: str
    target: str
    reason: Optional[str] = None
    remove_by: Optional[str] = None  # Format: YYYY-MM-DD
    guidance: Optional[str] = None

    def is_expired(self, current_date: Optional[str] = None) -> bool:
        """Check if remove_by deadline has passed."""
        if not self.remove_by:
            return False
        import datetime
        now_str = current_date or datetime.date.today().isoformat()
        return now_str > self.remove_by

    def matches(self, source_mod: str, target_mod: str) -> bool:
        """Check if source and target match this deprecation directive."""
        src_match = (
            self.source == "*"
            or self.source == source_mod
            or source_mod.startswith(f"{self.source}.")
            or fnmatch.fnmatch(source_mod, self.source)
        )
        if not src_match:
            return False

        tgt_match = (
            self.target == "*"
            or self.target == target_mod
            or target_mod.startswith(f"{self.target}.")
            or fnmatch.fnmatch(target_mod, self.target)
        )
        return tgt_match


@dataclass(frozen=True)
class ModulePolicy:
    """Explicit modular boundary configuration for a Python module or package."""

    path: str
    depends_on: tuple[str, ...] = field(default_factory=tuple)
    cannot_depend_on: tuple[str, ...] = field(default_factory=tuple)
    visibility: tuple[str, ...] = field(default_factory=lambda: ("*",))
    is_utility: bool = False
    is_unchecked: bool = False
    public_interface: Optional[tuple[str, ...]] = None
    exclusive_interface: bool = False
    domain: Optional[str] = None
    deprecated_dependencies: tuple[DeprecatedDependency, ...] = field(default_factory=tuple)

    def matches_source(self, module_name: str) -> bool:
        """Check if module_name is governed by this policy (exact or subpackage)."""
        if self.path == "*" or self.path == "**":
            return True
        if module_name == self.path:
            return True
        return module_name.startswith(f"{self.path}.")

    def allows_dependency(self, target_module: str) -> bool:
        """Check if target_module is in the allowed depends_on set."""
        if self.is_unchecked:
            return True
        # Prohibited dependencies take precedence
        if self.forbids_dependency(target_module):
            return False
        # If depends_on contains wildcard "*", all are allowed
        for allowed in self.depends_on:
            if allowed == "*" or allowed == "**":
                return True
            if allowed == target_module or target_module.startswith(f"{allowed}."):
                return True
            if fnmatch.fnmatch(target_module, allowed):
                return True
        return False

    def forbids_dependency(self, target_module: str) -> bool:
        """Check if target_module matches cannot_depend_on."""
        for forbidden in self.cannot_depend_on:
            if forbidden == target_module or target_module.startswith(f"{forbidden}."):
                return True
            if fnmatch.fnmatch(target_module, forbidden):
                return True
        return False

    def allows_dependent(self, dependent_module: str) -> bool:
        """Check if dependent_module is allowed to depend on this module by visibility."""
        if "*" in self.visibility or "**" in self.visibility:
            return True
        for vis in self.visibility:
            if vis == dependent_module or dependent_module.startswith(f"{vis}."):
                return True
            if fnmatch.fnmatch(dependent_module, vis):
                return True
        return False

    def to_dict(self) -> dict[str, Any]:
        """Serialize policy to dictionary."""
        return {
            "path": self.path,
            "depends_on": list(self.depends_on),
            "cannot_depend_on": list(self.cannot_depend_on),
            "visibility": list(self.visibility),
            "is_utility": self.is_utility,
            "is_unchecked": self.is_unchecked,
            "public_interface": list(self.public_interface) if self.public_interface else None,
            "exclusive_interface": self.exclusive_interface,
            "domain": self.domain,
            "deprecated_dependencies": [
                {
                    "source": d.source,
                    "target": d.target,
                    "reason": d.reason,
                    "remove_by": d.remove_by,
                    "guidance": d.guidance,
                }
                for d in self.deprecated_dependencies
            ],
        }

