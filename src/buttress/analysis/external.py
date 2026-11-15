"""External third-party dependency detection and distribution mapping.

Queries importlib.metadata to associate imported modules with installed distributions.
"""

from __future__ import annotations

import sys
from importlib import metadata
from typing import Optional


def get_distribution_map() -> dict[str, list[str]]:
    """Return mapping of top-level import package name to distribution name(s).

    Example: {'yaml': ['PyYAML'], 'PIL': ['pillow'], 'click': ['click']}
    """
    if hasattr(metadata, "packages_distributions"):
        try:
            return metadata.packages_distributions()
        except Exception:
            pass
    return {}


class ExternalDependencyResolver:
    """Classifies external modules and resolves distribution package names."""

    def __init__(self) -> None:
        self._dist_map: dict[str, list[str]] = get_distribution_map()

    def is_installed_external(self, module_name: str) -> bool:
        """Return True if root package corresponds to an installed third-party package."""
        if not module_name:
            return False
        root = module_name.split(".")[0]
        return root in self._dist_map

    def get_distribution_name(self, module_name: str) -> Optional[str]:
        """Return the installed PyPI distribution name for module_name if known."""
        if not module_name:
            return None
        root = module_name.split(".")[0]
        dists = self._dist_map.get(root)
        if dists:
            return dists[0]
        return None

