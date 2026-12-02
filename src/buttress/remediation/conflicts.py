"""Conflict detection across multiple remediation proposals for safe Fix All operations."""

from __future__ import annotations

import ntpath
import os
import posixpath
from collections import defaultdict
from pathlib import Path
from typing import Sequence

from buttress.remediation.models import FileEdit, RemediationProposal


class ConflictDetector:
    """Analyzes remediation proposals for line-range overlaps, contradictory edits, and dependencies."""

    @staticmethod
    def normalize_path(file_path: str | Path) -> str:
        """Lexically normalize a file path for cross-platform conflict grouping without filesystem access."""
        raw = os.fspath(file_path)
        if not raw or not raw.strip():
            return raw
        slashed = raw.replace("\\", "/")

        # Distinguish Windows drive-rooted ("C:/...") / bare drive ("C:") and UNC ("//server/share/...")
        # from POSIX relative paths that happen to contain colons (e.g., "a:dir/../b.py").
        is_win_drive = (
            len(slashed) >= 2
            and slashed[0].isalpha()
            and slashed[1] == ":"
            and (len(slashed) == 2 or slashed[2] == "/")
        )
        is_unc = slashed.startswith("//")
        if is_win_drive or is_unc:
            drive, rest = ntpath.splitdrive(slashed)
            if not rest:
                return drive
            return f"{drive}{posixpath.normpath(rest)}"

        return posixpath.normpath(slashed)

    @staticmethod
    def _normalize_path(file_path: str | Path) -> str:
        """Backward-compatible alias for ``normalize_path()``."""
        return ConflictDetector.normalize_path(file_path)

    @staticmethod
    def _group_proposals_by_file(
        proposals: Sequence[RemediationProposal],
    ) -> dict[str, list[RemediationProposal]]:
        """Group proposals with edits by their lexically normalized file path."""
        by_file: dict[str, list[RemediationProposal]] = defaultdict(list)
        for proposal in proposals:
            if proposal.file_path and proposal.edits:
                norm_path = ConflictDetector.normalize_path(proposal.file_path)
                by_file[norm_path].append(proposal)
        return by_file

    @staticmethod
    def detect_conflicts(proposals: Sequence[RemediationProposal]) -> list[str]:
        """Detect conflicting proposals across the same files."""
        conflicts: list[str] = []
        by_file = ConflictDetector._group_proposals_by_file(proposals)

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
        by_file = ConflictDetector._group_proposals_by_file(proposals)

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
        """Check if two file edits overlap symmetrically in line/column spans [start, end)."""
        s1 = (e1.start_line, e1.start_col)
        t1 = (e1.end_line, e1.end_col)
        s2 = (e2.start_line, e2.start_col)
        t2 = (e2.end_line, e2.end_col)

        if s1 == t1 and s2 == t2:
            return s1 == s2
        if s1 == t1:
            return s2 <= s1 < t2
        if s2 == t2:
            return s1 <= s2 < t1
        return s1 < t2 and s2 < t1

    @staticmethod
    def order_file_edits(edits: Sequence[FileEdit]) -> list[FileEdit]:
        """Sort edits in reverse line/column order (bottom-up) to prevent offset drift."""
        return sorted(
            edits,
            key=lambda e: (e.start_line, e.start_col),
            reverse=True,
        )
