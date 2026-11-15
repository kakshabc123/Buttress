"""Pytest integration plugin for Buttress test impact analysis.

Registers --buttress-impact flag and filters test items based on dependency graphs.
"""

from __future__ import annotations

from typing import Any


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


def pytest_collection_modifyitems(config: Any, items: list[Any]) -> None:
    """Filter test collection if --buttress-impact is enabled."""
    if not config.getoption("--buttress-impact", False):
        return

    # In Milestone 11, this delegates to TestImpactService.
    # If not active or no changed files, keep items intact.

