"""Baseline management application service.

Handles loading, creating, updating, and comparing findings against buttress.baseline.json.
Adheres strictly to FEATURES.md Section 16 and CLI.md Section 11.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, Sequence

from buttress.domain.baseline import Baseline, BaselineComparisonResult
from buttress.domain.finding import Finding


class BaselineService:
    """Application service for gradual adoption baselines and architectural drift."""

    def load_baseline(self, baseline_path: Path) -> Optional[Baseline]:
        """Load baseline from disk if it exists."""
        if not baseline_path.is_file():
            return None
        try:
            content = json.loads(baseline_path.read_text(encoding="utf-8"))
            return Baseline.from_dict(content, file_path=baseline_path)
        except (OSError, json.JSONDecodeError):
            return None

    def save_baseline(self, baseline: Baseline, baseline_path: Path) -> None:
        """Atomically persist baseline to JSON file."""
        baseline_path.parent.mkdir(parents=True, exist_ok=True)
        data = baseline.to_dict()
        tmp_file = baseline_path.with_suffix(".tmp")
        tmp_file.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp_file.replace(baseline_path)

    def create_or_update_baseline(
        self,
        findings: Sequence[Finding],
        baseline_path: Path,
    ) -> Baseline:
        """Create a fresh baseline snapshot and save to disk."""
        baseline = Baseline.from_findings(findings, file_path=baseline_path)
        self.save_baseline(baseline, baseline_path)
        return baseline

    def compare_findings(
        self,
        findings: Sequence[Finding],
        baseline_path: Path,
    ) -> Optional[BaselineComparisonResult]:
        """Compare current findings against existing baseline."""
        baseline = self.load_baseline(baseline_path)
        if not baseline:
            return None
        return baseline.compare_with_findings(findings)

