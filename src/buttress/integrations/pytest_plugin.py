"""Pytest integration plugin for Buttress test impact analysis.

Registers --buttress-impact flag and filters test items based on dependency graph reachability.
Adheres strictly to INTEGRATIONS.md Section 3 and FEATURES.md Section 25.2 (TACH-30).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from buttress.application.test_impact_service import TestImpactService


def pytest_addoption(parser: Any) -> None:
    """Register custom Buttress CLI flags with pytest."""
    group = parser.getgroup("buttress", "Buttress architecture & test impact analysis")
    group.addoption(
        "--buttress-impact",
        action="store_true",
        default=False,
        help="Run only tests impacted by changed Python modules.",
    )
    group.addoption(
        "--buttress-base",
        default="HEAD~1",
        help="Git base reference for test impact analysis (default: HEAD~1).",
    )


def pytest_configure(config: Any) -> None:
    """Register buttress marker."""
    config.addinivalue_line(
        "markers", "buttress: marks tests managed or selected by Buttress impact analysis"
    )


def pytest_collection_modifyitems(
    session: Any,
    config: Any,
    items: list[Any],
) -> None:
    """Filter test collection if --buttress-impact is enabled."""
    if not config.getoption("--buttress-impact", False):
        return

    base_ref = config.getoption("--buttress-base", "HEAD~1")
    root_dir = Path(str(config.rootpath))

    service = TestImpactService()
    result = service.compute_affected_tests(
        repo_dir=root_dir,
        base_ref=base_ref,
        include_uncommitted=True,
    )

    if result.is_full_run_required or not result.affected_test_files:
        # Conservative fallback or no impact detected: keep all items
        return

    affected_posix = {p.resolve().as_posix() for p in result.affected_test_files}

    selected: list[Any] = []
    deselected: list[Any] = []

    for item in items:
        item_path = getattr(item, "path", None) or getattr(item, "fspath", None)
        if item_path and Path(str(item_path)).resolve().as_posix() in affected_posix:
            selected.append(item)
        else:
            deselected.append(item)

    if deselected:
        config.hook.pytest_deselected(items=deselected)
        items[:] = selected
