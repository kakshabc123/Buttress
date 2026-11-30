"""Baseline management application service.

Handles loading, creating, updating, and comparing findings against buttress.baseline.json.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Optional, Sequence

from buttress.domain.baseline import Baseline, BaselineComparisonResult
from buttress.domain.exceptions import ConfigurationError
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
        except (AttributeError, OSError, json.JSONDecodeError, KeyError, TypeError, ValueError) as exc:
            raise ConfigurationError(
                f"Failed to load baseline file '{baseline_path}': {exc}",
                resource=str(baseline_path),
                remediation="Verify baseline JSON structure or regenerate with 'buttress baseline create'.",
            ) from exc

    def save_baseline(self, baseline: Baseline, baseline_path: Path) -> None:
        """Atomically persist baseline to JSON file."""
        from buttress.utils.atomic_write import atomic_write_json

        baseline_path.parent.mkdir(parents=True, exist_ok=True)
        data = baseline.to_dict()
        atomic_write_json(baseline_path, data, indent=2)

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

