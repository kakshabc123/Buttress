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
    SafetyClassification,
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
