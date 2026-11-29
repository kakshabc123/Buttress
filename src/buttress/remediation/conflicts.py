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
            if p.file_path and p.edits:
                norm_path = str(p.file_path).replace("\\", "/")
                by_file[norm_path].append(p)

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
    def find_conflicting_proposals(proposals: Sequence[RemediationProposal]) -> dict[str, list[str]]:
        """Identify which proposals conflict with other proposals by proposal_id."""
        conflicts_by_id: dict[str, list[str]] = defaultdict(list)
        by_file: dict[str, list[RemediationProposal]] = defaultdict(list)

        for p in proposals:
            if p.file_path and p.edits:
                norm_path = str(p.file_path).replace("\\", "/")
                by_file[norm_path].append(p)

        for file_path, file_proposals in by_file.items():
            if len(file_proposals) <= 1:
                continue

            for i in range(len(file_proposals)):
                p1 = file_proposals[i]
                for j in range(i + 1, len(file_proposals)):
                    p2 = file_proposals[j]

                    for e1 in p1.edits:
                        for e2 in p2.edits:
                            if ConflictDetector._edits_overlap(e1, e2):
                                msg1 = (
                                    f"Conflict in '{file_path}': proposal '{p1.proposal_id}' ({p1.rule_name}, lines {e1.start_line}-{e1.end_line}) "
                                    f"overlaps with proposal '{p2.proposal_id}' ({p2.rule_name}, lines {e2.start_line}-{e2.end_line})"
                                )
                                msg2 = (
                                    f"Conflict in '{file_path}': proposal '{p2.proposal_id}' ({p2.rule_name}, lines {e2.start_line}-{e2.end_line}) "
                                    f"overlaps with proposal '{p1.proposal_id}' ({p1.rule_name}, lines {e1.start_line}-{e1.end_line})"
                                )
                                conflicts_by_id[p1.proposal_id].append(msg1)
                                conflicts_by_id[p2.proposal_id].append(msg2)

        return dict(conflicts_by_id)

    @staticmethod
    def _edits_overlap(e1: FileEdit, e2: FileEdit) -> bool:
        """Check if two file edits overlap in line/column spans [start, end)."""
        # Normalize so e1 starts before or at e2
        if (e1.start_line, e1.start_col) > (e2.start_line, e2.start_col):
            e1, e2 = e2, e1

        # If e1 ends before e2 starts
        if e1.end_line < e2.start_line:
            return False

        # If e1 ends on the same line that e2 starts
        if e1.end_line == e2.start_line:
            if (
                e1.start_line == e1.end_line
                and e2.start_line == e2.end_line
                and e1.start_col == e1.end_col == e2.start_col == e2.end_col
            ):
                return True
            return e1.end_col > e2.start_col

        # e1 ends on a line strictly after e2 starts -> overlap
        return True

    @staticmethod
    def order_file_edits(edits: Sequence[FileEdit]) -> list[FileEdit]:
        """Sort edits in reverse line/column order (bottom-up) to prevent offset drift."""
        return sorted(
            edits,
            key=lambda e: (e.start_line, e.start_col),
            reverse=True,
        )
