"""Public Python baseline management API functions.

Adheres strictly to API.md Section 8 and FEATURES.md Section 16.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional, Sequence

from buttress.application.baseline_service import BaselineService
from buttress.domain.baseline import Baseline, BaselineComparisonResult
from buttress.domain.finding import Finding


def generate_baseline(
    findings: Sequence[Finding],
    output_path: str | Path,
) -> Baseline:
    """Capture findings into a baseline JSON file."""
    service = BaselineService()
    return service.create_or_update_baseline(findings, Path(output_path).resolve())


def compare_baseline(
    findings: Sequence[Finding],
    baseline_path: str | Path,
) -> Optional[BaselineComparisonResult]:
    """Compare findings against an established baseline JSON file."""
    service = BaselineService()
    return service.compare_findings(findings, Path(baseline_path).resolve())

