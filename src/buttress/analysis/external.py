"""External third-party dependency detection and distribution mapping.

Queries importlib.metadata to associate imported modules with installed distributions.
"""

from __future__ import annotations

import functools
import sys
from importlib import metadata
from typing import Optional


@functools.lru_cache(maxsize=1)
def get_distribution_map() -> dict[str, list[str]]:
    """Return mapping of top-level import package name to distribution name(s).

    Example: {'yaml': ['PyYAML'], 'PIL': ['pillow'], 'click': ['click']}
    """
    mapping: dict[str, list[str]] = {}
    if hasattr(metadata, "packages_distributions"):
        try:
            mapping = dict(metadata.packages_distributions())
        except Exception:
            mapping = {}

    # In Python 3.11+, stdlib packages_distributions() inspects RECORD files and is complete.
    if sys.version_info >= (3, 11) and mapping:
        return mapping

    # Python 3.10 stdlib packages_distributions() only checked top_level.txt,
    # which is omitted by modern wheel builders (bpo-46382). Augment with
    # package discovery from distribution files and names.
    try:
        for dist in metadata.distributions():
            meta = dist.metadata
            dist_name = meta["Name"] if meta and "Name" in meta else getattr(dist, "name", "")
            if not dist_name:
                continue

            top_levels: set[str] = set()
            top_txt = dist.read_text("top_level.txt")
            if top_txt:
                top_levels.update(top_txt.split())

            if dist.files:
                for file_path in dist.files:
                    parts = file_path.parts
                    if len(parts) > 1 and parts[0] != "..":
                        top_levels.add(parts[0])
                    elif len(parts) == 1 and parts[0].endswith(".py") and parts[0] != "__init__.py":
                        top_levels.add(parts[0][:-3])

            norm = dist_name.replace("-", "_").lower()
            top_levels.add(norm)

            for top in top_levels:
                if top.endswith(".dist-info") or top.endswith(".egg-info") or top == "__pycache__":
                    continue
                if top not in mapping:
                    mapping[top] = [dist_name]
                elif dist_name not in mapping[top]:
                    mapping[top].append(dist_name)
    except Exception:
        pass

    return mapping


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

