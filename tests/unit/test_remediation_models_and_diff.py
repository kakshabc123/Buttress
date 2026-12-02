"""Unit tests for remediation domain models, diff generator, and conflict detector."""

from pathlib import Path

import pytest

from buttress.remediation.conflicts import ConflictDetector
from buttress.remediation.diff import DiffGenerator
from buttress.remediation.models import (
    FileEdit,
    FixabilityStatus,
    RemediationPlan,
    RemediationProposal,
    RemediationScope,
    TransactionRecord,
)


def test_file_edit_validation():
    # Valid edit
    edit = FileEdit(
        file_path=Path("pkg/module.py"),
        start_line=10,
        start_col=0,
        end_line=12,
        end_col=15,
        replacement="# replaced",
    )
    assert edit.start_line == 10
    assert edit.end_line == 12

    # Invalid line coordinates
    with pytest.raises(ValueError, match="start_line must be >= 1"):
        FileEdit(file_path=Path("p.py"), start_line=0, start_col=0, end_line=1, end_col=0, replacement="")

    with pytest.raises(ValueError, match="end_line .* cannot be less than start_line"):
        FileEdit(file_path=Path("p.py"), start_line=5, start_col=0, end_line=4, end_col=0, replacement="")


def test_diff_generator_statistics():
    orig = "def foo():\n    return 1\n\nimport forbidden\n"
    mod = "def foo():\n    return 1\n"

    diff = DiffGenerator.compute_diff("pkg/foo.py", orig, mod)
    assert diff.file_path == "pkg/foo.py"
    assert diff.removed_lines >= 1
    assert diff.added_lines == 0
    assert "--- a/pkg/foo.py" in diff.unified_diff
    assert "+++ b/pkg/foo.py" in diff.unified_diff
    assert "-import forbidden" in diff.unified_diff


def test_conflict_detector_overlapping_lines():
    p1 = RemediationProposal(
        proposal_id="p1",
        finding_id="f1",
        rule_id="r1",
        rule_name="Rule 1",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Fix 1",
        file_path="src/a.py",
        edits=(
            FileEdit(Path("src/a.py"), start_line=5, start_col=0, end_line=7, end_col=10, replacement=""),
        ),
    )
    # Overlapping edit: lines 6-8
    p2 = RemediationProposal(
        proposal_id="p2",
        finding_id="f2",
        rule_id="r2",
        rule_name="Rule 2",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Fix 2",
        file_path="src/a.py",
        edits=(
            FileEdit(Path("src/a.py"), start_line=6, start_col=0, end_line=8, end_col=10, replacement=""),
        ),
    )

    conflicts = ConflictDetector.detect_conflicts([p1, p2])
    assert len(conflicts) == 1
    assert "overlaps with proposal" in conflicts[0]


def test_conflict_detector_non_overlapping():
    p1 = RemediationProposal(
        proposal_id="p1",
        finding_id="f1",
        rule_id="r1",
        rule_name="Rule 1",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Fix 1",
        file_path="src/a.py",
        edits=(
            FileEdit(Path("src/a.py"), start_line=1, start_col=0, end_line=2, end_col=0, replacement=""),
        ),
    )
    p2 = RemediationProposal(
        proposal_id="p2",
        finding_id="f2",
        rule_id="r2",
        rule_name="Rule 2",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Fix 2",
        file_path="src/a.py",
        edits=(
            FileEdit(Path("src/a.py"), start_line=10, start_col=0, end_line=11, end_col=0, replacement=""),
        ),
    )

    conflicts = ConflictDetector.detect_conflicts([p1, p2])
    assert len(conflicts) == 0

    plan = RemediationPlan(
        plan_id="plan_1",
        created_at=100.0,
        scope=RemediationScope.PROJECT,
        proposals=(p1, p2),
        conflicts=tuple(conflicts),
    )
    assert not plan.has_conflicts
    assert plan.total_files == 1
    assert plan.total_violations == 2


def test_conflict_detector_cross_platform_path_normalization():
    p1 = RemediationProposal(
        proposal_id="p1",
        finding_id="f1",
        rule_id="r1",
        rule_name="Rule 1",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Fix 1",
        file_path="src\\a.py",  # Windows backslash path
        edits=(
            FileEdit(Path("src/a.py"), start_line=5, start_col=0, end_line=7, end_col=10, replacement=""),
        ),
    )
    p2 = RemediationProposal(
        proposal_id="p2",
        finding_id="f2",
        rule_id="r2",
        rule_name="Rule 2",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Fix 2",
        file_path="src/a.py",  # Forward slash path
        edits=(
            FileEdit(Path("src/a.py"), start_line=6, start_col=0, end_line=8, end_col=10, replacement=""),
        ),
    )

    conflicts = ConflictDetector.detect_conflicts([p1, p2])
    assert len(conflicts) == 1
    assert "overlaps with proposal" in conflicts[0]


def test_conflict_detector_adjacent_lines_no_false_positive():
    """Verify that adjacent consecutive line edits do NOT register as overlapping conflicts."""
    p1 = RemediationProposal(
        proposal_id="p1",
        finding_id="f1",
        rule_id="r1",
        rule_name="Rule 1",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Delete line 1",
        file_path="src/a.py",
        edits=(
            FileEdit(Path("src/a.py"), start_line=1, start_col=0, end_line=2, end_col=0, replacement=""),
        ),
    )
    p2 = RemediationProposal(
        proposal_id="p2",
        finding_id="f2",
        rule_id="r2",
        rule_name="Rule 2",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Delete line 2",
        file_path="src/a.py",
        edits=(
            FileEdit(Path("src/a.py"), start_line=2, start_col=0, end_line=3, end_col=0, replacement=""),
        ),
    )

    conflicts = ConflictDetector.detect_conflicts([p1, p2])
    assert len(conflicts) == 0

    conflicts_by_id = ConflictDetector.find_conflicting_proposals([p1, p2])
    assert len(conflicts_by_id) == 0


def test_conflict_detector_find_conflicting_proposals_mapping():
    """Verify find_conflicting_proposals returns proposal IDs mapped to detailed conflict reasons."""
    p1 = RemediationProposal(
        proposal_id="p1",
        finding_id="f1",
        rule_id="r1",
        rule_name="Rule 1",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Overlap edit 1",
        file_path="src/a.py",
        edits=(
            FileEdit(Path("src/a.py"), start_line=5, start_col=0, end_line=8, end_col=0, replacement=""),
        ),
    )
    p2 = RemediationProposal(
        proposal_id="p2",
        finding_id="f2",
        rule_id="r2",
        rule_name="Rule 2",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Overlap edit 2",
        file_path="src/a.py",
        edits=(
            FileEdit(Path("src/a.py"), start_line=7, start_col=0, end_line=10, end_col=0, replacement=""),
        ),
    )

    conflicts_by_id = ConflictDetector.find_conflicting_proposals([p1, p2])
    assert "p1" in conflicts_by_id
    assert "p2" in conflicts_by_id
    assert any("p2" in msg for msg in conflicts_by_id["p1"])
    assert any("p1" in msg for msg in conflicts_by_id["p2"])


def test_transaction_record_from_dict_rejects_missing_hash_entry() -> None:
    record = TransactionRecord(
        tx_id="tx_1",
        timestamp=1.0,
        scope="project",
        applied_proposals=[],
        modified_files=["a.py", "b.py"],
        file_hashes_before={"a.py": "ha0", "b.py": "hb0"},
        file_hashes_after={"a.py": "ha1", "b.py": "hb1"},
    )
    payload = record.to_dict()
    payload["file_hashes_after"].pop("b.py")

    with pytest.raises(ValueError, match="path-set mismatch.*missing_hashes=\\['b\\.py'\\]"):
        TransactionRecord.from_dict(payload)


def test_transaction_record_from_dict_rejects_extra_hash_entry() -> None:
    record = TransactionRecord(
        tx_id="tx_2",
        timestamp=1.0,
        scope="project",
        applied_proposals=[],
        modified_files=["a.py"],
        file_hashes_before={"a.py": "ha0"},
        file_hashes_after={"a.py": "ha1"},
    )
    payload = record.to_dict()
    payload["file_hashes_after"]["extra.py"] = "hextra"

    with pytest.raises(ValueError, match="path-set mismatch.*extra_hashes=\\['extra\\.py'\\]"):
        TransactionRecord.from_dict(payload)


def test_transaction_record_from_dict_rejects_malformed_types() -> None:
    base = {
        "tx_id": "tx_3",
        "timestamp": 1.0,
        "scope": "project",
        "modified_files": ["a.py"],
        "file_hashes_after": {"a.py": "ha1"},
    }
    bad_files = dict(base, modified_files="a.py")
    with pytest.raises(ValueError, match="modified_files"):
        TransactionRecord.from_dict(bad_files)

    bad_hashes = dict(base, file_hashes_after=["a.py"])
    with pytest.raises(ValueError, match="file_hashes_after"):
        TransactionRecord.from_dict(bad_hashes)
