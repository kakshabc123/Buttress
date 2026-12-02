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


@pytest.mark.parametrize(
    ("a", "b", "expected"),
    [
        # Zero-width insertion at exact start of multi-line span
        (
            FileEdit(Path("a.py"), 1, 0, 1, 0, "# insert"),
            FileEdit(Path("a.py"), 1, 0, 2, 0, ""),
            True,
        ),
        # Zero-width insertion at exact start of single-line span
        (
            FileEdit(Path("a.py"), 1, 0, 1, 0, "# insert"),
            FileEdit(Path("a.py"), 1, 0, 1, 5, "x"),
            True,
        ),
        # Zero-width insertion strictly inside multi-line span
        (
            FileEdit(Path("a.py"), 1, 5, 1, 5, "# mid"),
            FileEdit(Path("a.py"), 1, 0, 2, 0, ""),
            True,
        ),
        # Zero-width insertion at exact end boundary of half-open span [start, end)
        (
            FileEdit(Path("a.py"), 2, 0, 2, 0, "# after"),
            FileEdit(Path("a.py"), 1, 0, 2, 0, ""),
            False,
        ),
        # Two zero-width insertions at identical position
        (
            FileEdit(Path("a.py"), 3, 4, 3, 4, "# a"),
            FileEdit(Path("a.py"), 3, 4, 3, 4, "# b"),
            True,
        ),
        # Two zero-width insertions at different positions
        (
            FileEdit(Path("a.py"), 3, 4, 3, 4, "# a"),
            FileEdit(Path("a.py"), 3, 5, 3, 5, "# b"),
            False,
        ),
        # Disjoint single-line edits
        (
            FileEdit(Path("a.py"), 2, 0, 2, 4, "a"),
            FileEdit(Path("a.py"), 2, 5, 2, 9, "b"),
            False,
        ),
        # Adjacent single-line edits [0, 4) and [4, 8)
        (
            FileEdit(Path("a.py"), 2, 0, 2, 4, "a"),
            FileEdit(Path("a.py"), 2, 4, 2, 8, "b"),
            False,
        ),
        # Disjoint multi-line edits
        (
            FileEdit(Path("a.py"), 1, 0, 3, 0, ""),
            FileEdit(Path("a.py"), 4, 0, 6, 0, ""),
            False,
        ),
        # Identical non-empty spans
        (
            FileEdit(Path("a.py"), 1, 0, 2, 3, "x"),
            FileEdit(Path("a.py"), 1, 0, 2, 3, "y"),
            True,
        ),
        # Partially overlapping multi-line spans
        (
            FileEdit(Path("a.py"), 1, 0, 3, 5, "x"),
            FileEdit(Path("a.py"), 3, 0, 5, 0, "y"),
            True,
        ),
    ],
)
def test_conflict_detector_edits_overlap_symmetry_and_zero_width_semantics(
    a: FileEdit, b: FileEdit, expected: bool
) -> None:
    assert ConflictDetector._edits_overlap(a, b) is expected
    assert ConflictDetector._edits_overlap(b, a) is expected


def test_conflict_detector_path_normalization_equivalence() -> None:
    assert ConflictDetector._normalize_path("a.py") == "a.py"
    assert ConflictDetector._normalize_path("./a.py") == "a.py"
    assert ConflictDetector._normalize_path("sub/../a.py") == "a.py"
    assert ConflictDetector._normalize_path(r"sub\..\a.py") == "a.py"

    assert ConflictDetector._normalize_path("pkg/sub/./mod.py") == "pkg/sub/mod.py"
    assert ConflictDetector._normalize_path(r"pkg\sub\nested\..\mod.py") == "pkg/sub/mod.py"

    assert ConflictDetector._normalize_path(r"C:\repo\sub\..\a.py") == "C:/repo/a.py"
    assert ConflictDetector._normalize_path("C:/repo/a.py") == "C:/repo/a.py"
    assert ConflictDetector._normalize_path(r"\\server\share\sub\..\a.py") == "//server/share/a.py"
    assert ConflictDetector._normalize_path("/repo/sub/../a.py") == "/repo/a.py"

    # POSIX relative paths containing colons must not be treated as Windows drive paths
    assert ConflictDetector.normalize_path("a:dir/../b.py") == "b.py"
    assert ConflictDetector.normalize_path("a:b.py") == "a:b.py"
    assert ConflictDetector.normalize_path("a:dir/../b.py") != ConflictDetector.normalize_path("a:b.py")
    assert ConflictDetector.normalize_path("a:dir/sub/../b.py") == "a:dir/b.py"

    # Distinct files and case-sensitive POSIX paths remain distinct
    assert ConflictDetector._normalize_path("a.py") != ConflictDetector._normalize_path("b.py")
    assert ConflictDetector._normalize_path("Src/A.py") != ConflictDetector._normalize_path("src/a.py")


def test_conflict_detector_posix_colon_paths_do_not_collide() -> None:
    p_colon_parent = RemediationProposal(
        proposal_id="p_colon_parent",
        finding_id="f_colon_1",
        rule_id="r1",
        rule_name="Rule 1",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Edit a:dir/../b.py",
        file_path="a:dir/../b.py",
        edits=(FileEdit(Path("a:dir/../b.py"), 1, 0, 2, 0, ""),),
    )
    p_colon_direct = RemediationProposal(
        proposal_id="p_colon_direct",
        finding_id="f_colon_2",
        rule_id="r2",
        rule_name="Rule 2",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Edit a:b.py",
        file_path="a:b.py",
        edits=(FileEdit(Path("a:b.py"), 1, 0, 2, 0, ""),),
    )

    assert ConflictDetector.detect_conflicts([p_colon_parent, p_colon_direct]) == []
    assert ConflictDetector.find_conflicting_proposals([p_colon_parent, p_colon_direct]) == {}


def test_conflict_detector_both_apis_detect_conflicts_across_equivalent_paths() -> None:
    p_plain = RemediationProposal(
        proposal_id="p_plain",
        finding_id="f1",
        rule_id="r1",
        rule_name="Zero-width insert",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Insert at start",
        file_path="a.py",
        edits=(FileEdit(Path("a.py"), 1, 0, 1, 0, "# header\n"),),
    )
    p_dot = RemediationProposal(
        proposal_id="p_dot",
        finding_id="f2",
        rule_id="r2",
        rule_name="Dot path edit",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Remove line 1",
        file_path="./a.py",
        edits=(FileEdit(Path("./a.py"), 1, 0, 2, 0, ""),),
    )
    p_parent_posix = RemediationProposal(
        proposal_id="p_parent_posix",
        finding_id="f3",
        rule_id="r3",
        rule_name="Parent posix edit",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Remove line 1",
        file_path="sub/../a.py",
        edits=(FileEdit(Path("sub/../a.py"), 1, 0, 2, 0, ""),),
    )
    p_parent_win = RemediationProposal(
        proposal_id="p_parent_win",
        finding_id="f4",
        rule_id="r4",
        rule_name="Parent win edit",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Remove line 1",
        file_path=r"sub\..\a.py",
        edits=(FileEdit(Path(r"sub\..\a.py"), 1, 0, 2, 0, ""),),
    )
    p_other_file = RemediationProposal(
        proposal_id="p_other",
        finding_id="f5",
        rule_id="r5",
        rule_name="Other file edit",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Edit b.py",
        file_path="b.py",
        edits=(FileEdit(Path("b.py"), 1, 0, 2, 0, ""),),
    )
    p_other_case = RemediationProposal(
        proposal_id="p_case",
        finding_id="f6",
        rule_id="r6",
        rule_name="Case distinct edit",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Edit A.py",
        file_path="A.py",
        edits=(FileEdit(Path("A.py"), 1, 0, 2, 0, ""),),
    )

    proposals = [p_plain, p_dot, p_parent_posix, p_parent_win, p_other_file, p_other_case]
    conflicts = ConflictDetector.detect_conflicts(proposals)
    # 4 equivalent proposals on a.py produce 6 pairwise conflicts; other files do not collide
    assert len(conflicts) == 6
    assert all("Conflict in 'a.py':" in msg for msg in conflicts)

    by_id = ConflictDetector.find_conflicting_proposals(proposals)
    assert set(by_id.keys()) == {"p_plain", "p_dot", "p_parent_posix", "p_parent_win"}
    for pid in ("p_plain", "p_dot", "p_parent_posix", "p_parent_win"):
        assert len(by_id[pid]) == 3
    assert "p_other" not in by_id
    assert "p_case" not in by_id
