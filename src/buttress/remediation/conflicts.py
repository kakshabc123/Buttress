"""Conflict detection across multiple remediation proposals for safe Fix All operations."""

from __future__ import annotations

from collections import defaultdict
from typing import Sequence

from buttress.remediation.models import FileEdit, RemediationProposal


class ConflictDetector:
    """Analyzes remediation proposals for line-range overlaps, contradictory edits, and dependencies."""

    @staticmethod
    def detect_conflicts(proposals: Sequence[RemediationProposal]) -> list[str]:
        """Detect conflicting proposals across the same files."""
        conflicts: list[str] = []
        by_file: dict[str, list[RemediationProposal]] = defaultdict(list)

        for p in proposals:
            if p.file_path:
                by_file[p.file_path].append(p)

        for file_path, file_proposals in by_file.items():
            if len(file_proposals) <= 1:
                continue

            # Check pairwise line overlaps among edits
            for i in range(len(file_proposals)):
                p1 = file_proposals[i]
                for j in range(i + 1, len(file_proposals)):
                    p2 = file_proposals[j]

                    for e1 in p1.edits:
                        for e2 in p2.edits:
                            if ConflictDetector._edits_overlap(e1, e2):
                                conflicts.append(
                                    f"Conflict in '{file_path}': proposal '{p1.rule_name}' "
                                    f"(lines {e1.start_line}-{e1.end_line}) overlaps with proposal "
                                    f"'{p2.rule_name}' (lines {e2.start_line}-{e2.end_line})"
                                )

        return conflicts

    @staticmethod
    def _edits_overlap(e1: FileEdit, e2: FileEdit) -> bool:
        """Check if two file edits overlap in line/column spans."""
        # Check line overlap
        if e1.end_line < e2.start_line or e2.end_line < e1.start_line:
            return False

        # If on the same line, check column span
        if e1.start_line == e2.start_line and e1.end_line == e2.end_line:
            return not (e1.end_col <= e2.start_col or e2.end_col <= e1.start_col)

        # Overlapping multi-line ranges
        return True

    @staticmethod
    def order_file_edits(edits: Sequence[FileEdit]) -> list[FileEdit]:
        """Sort edits in reverse line/column order (bottom-up) to prevent offset drift."""
        return sorted(
            edits,
            key=lambda e: (e.start_line, e.start_col),
            reverse=True,
        )
