"""Unified diff generator and diff statistic calculator."""

from __future__ import annotations

import difflib

from buttress.remediation.models import RemediationDiff


class DiffGenerator:
    """Computes line-level unified diffs with exact addition and deletion counts."""

    @staticmethod
    def compute_diff(
        file_path: str,
        original_content: str,
        modified_content: str,
        context_lines: int = 3,
    ) -> RemediationDiff:
        """Generate a standard unified diff and calculate added/removed line statistics."""
        # Split into lines preserving line structure
        orig_lines = original_content.splitlines(keepends=True)
        mod_lines = modified_content.splitlines(keepends=True)

        diff_lines = list(
            difflib.unified_diff(
                orig_lines,
                mod_lines,
                fromfile=f"a/{file_path}",
                tofile=f"b/{file_path}",
                n=context_lines,
            )
        )

        unified_diff_str = "".join(diff_lines)

        added = sum(1 for line in diff_lines if line.startswith("+") and not line.startswith("+++"))
        removed = sum(1 for line in diff_lines if line.startswith("-") and not line.startswith("---"))

        return RemediationDiff(
            file_path=file_path,
            original_content=original_content,
            modified_content=modified_content,
            unified_diff=unified_diff_str,
            added_lines=added,
            removed_lines=removed,
        )

    @classmethod
    def generate_diff(
        cls,
        original: str,
        modified: str,
        file_path: str = "file.py",
        context_lines: int = 3,
    ) -> str:
        """Convenience method returning the unified diff string."""
        return cls.compute_diff(
            file_path=file_path,
            original_content=original,
            modified_content=modified,
            context_lines=context_lines,
        ).unified_diff
