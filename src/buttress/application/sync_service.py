"""Dependency synchronization application service.

Synchronizes declared module dependencies with actual source code dependencies.
Adheres strictly to FEATURES.md Section 8 and CLI.md Section 8 (buttress sync).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Optional

import tomli_w

from buttress.configuration.loader import extract_buttress_section, load_raw_toml
from buttress.configuration.models import ButtressConfig, ModuleConfig
from buttress.domain.graph import DependencyGraph
from buttress.domain.module import Project


class SyncService:
    """Application service for automatic dependency synchronization (buttress sync)."""

    def compute_sync_proposals(
        self,
        project: Project,
        graph: DependencyGraph,
        config: ButtressConfig,
    ) -> dict[str, list[str]]:
        """Compute the actual dependencies for each declared module in the project."""
        proposals: dict[str, list[str]] = {}

        # If modules are declared in config, use them
        target_paths = [m.path for m in config.modules] if config.modules else list(project.modules.keys())

        for mod_path in target_paths:
            # Find all nodes in graph belonging to this module
            governed_nodes = [
                n for n in graph.nodes
                if n == mod_path or n.startswith(f"{mod_path}.")
            ]

            actual_deps: set[str] = set()
            for src_node in governed_nodes:
                for tgt_node in graph.direct_dependencies(src_node):
                    # Exclude internal dependencies
                    if tgt_node == mod_path or tgt_node.startswith(f"{mod_path}."):
                        continue
                    # Find root package or top module for dependency
                    actual_deps.add(tgt_node)

            proposals[mod_path] = sorted(actual_deps)

        return proposals

    def apply_sync(
        self,
        config_path: Path,
        proposals: dict[str, list[str]],
        *,
        dry_run: bool = False,
    ) -> tuple[dict[str, list[str]], bool]:
        """Apply proposed dependencies back to configuration file."""
        if not config_path.is_file():
            return proposals, False

        raw_data = load_raw_toml(config_path)
        is_pyproject = config_path.name == "pyproject.toml"

        target_dict = raw_data.setdefault("tool", {}).setdefault("buttress", {}) if is_pyproject else raw_data

        existing_modules = target_dict.get("modules", [])
        existing_by_path = {m.get("path"): m for m in existing_modules if isinstance(m, dict)}

        changed = False
        new_modules_list: list[dict[str, Any]] = []

        for path, new_deps in sorted(proposals.items()):
            if path in existing_by_path:
                entry = existing_by_path[path].copy()
                old_deps = sorted(entry.get("depends_on", []))
                if old_deps != new_deps:
                    entry["depends_on"] = new_deps
                    changed = True
                new_modules_list.append(entry)
            else:
                # Add new module declaration
                new_modules_list.append({"path": path, "depends_on": new_deps})
                changed = True

        if changed and not dry_run:
            target_dict["modules"] = new_modules_list
            tmp_path = config_path.with_suffix(".tmp")
            with tmp_path.open("wb") as f:
                tomli_w.dump(raw_data, f)
            tmp_path.replace(config_path)

        return proposals, changed

