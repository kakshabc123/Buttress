"""Unit tests for transaction safety, stale preview rejection, backups, and rollback."""

from pathlib import Path
import pytest

from buttress.domain.exceptions import SecurityTraversalError
from buttress.remediation.models import (
    FileEdit,
    FixabilityStatus,
    RemediationPlan,
    RemediationProposal,
    RemediationScope,
)
from buttress.remediation.transaction import (
    RollbackConflictError,
    StaleFileError,
    TransactionManager,
)


@pytest.fixture
def temp_project(tmp_path: Path):
    proj_dir = tmp_path / "my_project"
    proj_dir.mkdir()
    src_file = proj_dir / "app.py"
    src_file.write_text("import bad_dep\n\ndef main():\n    return 0\n", encoding="utf-8")
    return proj_dir


def test_transaction_atomic_apply_and_backup(temp_project: Path):
    src_file = temp_project / "app.py"
    orig_content = src_file.read_text(encoding="utf-8")
    orig_hash = TransactionManager.compute_file_hash(orig_content)

    proposal = RemediationProposal(
        proposal_id="p1",
        finding_id="f1",
        rule_id="r1",
        rule_name="Remove Bad Dep",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Removing bad dependency",
        file_path="app.py",
        source_hash_before=orig_hash,
        edits=(
            FileEdit(
                file_path=Path("app.py"),
                start_line=1,
                start_col=0,
                end_line=2,
                end_col=0,
                replacement="",
                original_text="import bad_dep\n",
            ),
        ),
    )

    plan = RemediationPlan(
        plan_id="plan_1",
        created_at=100.0,
        scope=RemediationScope.PROJECT,
        proposals=(proposal,),
    )

    mgr = TransactionManager(project_root=temp_project)
    record = mgr.apply_plan(plan)

    assert record.tx_id.startswith("tx_")
    assert not record.rolled_back
    assert "app.py" in record.modified_files

    # On-disk file should be modified
    new_content = src_file.read_text(encoding="utf-8")
    assert "import bad_dep" not in new_content
    assert "def main():" in new_content

    # Backup should exist
    backup_dir = Path(record.backup_path)
    assert backup_dir.is_dir()
    backup_file = backup_dir / "app.py.bak"
    assert backup_file.is_file()
    assert backup_file.read_text(encoding="utf-8") == orig_content

    # Undo / rollback
    restored_record = mgr.rollback_transaction(record.tx_id)
    assert restored_record.rolled_back
    assert src_file.read_text(encoding="utf-8") == orig_content


def test_transaction_detects_stale_previews(temp_project: Path):
    src_file = temp_project / "app.py"
    orig_content = src_file.read_text(encoding="utf-8")
    orig_hash = TransactionManager.compute_file_hash(orig_content)

    proposal = RemediationProposal(
        proposal_id="p1",
        finding_id="f1",
        rule_id="r1",
        rule_name="Remove Bad Dep",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Removing bad dependency",
        file_path="app.py",
        source_hash_before=orig_hash,
        edits=(
            FileEdit(
                file_path=Path("app.py"),
                start_line=1,
                start_col=0,
                end_line=2,
                end_col=0,
                replacement="",
            ),
        ),
    )

    plan = RemediationPlan(
        plan_id="plan_1",
        created_at=100.0,
        scope=RemediationScope.PROJECT,
        proposals=(proposal,),
    )

    # Developer edits file concurrently after proposal generation
    src_file.write_text("import bad_dep\n# User edit\ndef main():\n    return 1\n", encoding="utf-8")

    mgr = TransactionManager(project_root=temp_project)
    with pytest.raises(StaleFileError, match="modified after preview generation"):
        mgr.apply_plan(plan)


def test_transaction_prevents_path_traversal(temp_project: Path):
    proposal = RemediationProposal(
        proposal_id="p1",
        finding_id="f1",
        rule_id="r1",
        rule_name="Escape Project",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Attack outside root",
        file_path="../../system_file.py",
        source_hash_before="somehash",
        edits=(
            FileEdit(Path("../../system_file.py"), 1, 0, 1, 0, "# escape"),
        ),
    )

    plan = RemediationPlan(
        plan_id="plan_1",
        created_at=100.0,
        scope=RemediationScope.PROJECT,
        proposals=(proposal,),
    )

    mgr = TransactionManager(project_root=temp_project)
    with pytest.raises(SecurityTraversalError, match="resolves outside project root"):
        mgr.apply_plan(plan)


def test_rollback_rejects_subsequent_user_edits(temp_project: Path):
    src_file = temp_project / "app.py"
    orig_content = src_file.read_text(encoding="utf-8")
    orig_hash = TransactionManager.compute_file_hash(orig_content)

    proposal = RemediationProposal(
        proposal_id="p1",
        finding_id="f1",
        rule_id="r1",
        rule_name="Remove Bad Dep",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Removing bad dependency",
        file_path="app.py",
        source_hash_before=orig_hash,
        edits=(
            FileEdit(
                file_path=Path("app.py"),
                start_line=1,
                start_col=0,
                end_line=2,
                end_col=0,
                replacement="",
                original_text="import bad_dep\n",
            ),
        ),
    )

    plan = RemediationPlan(plan_id="plan_1", created_at=100.0, scope=RemediationScope.PROJECT, proposals=(proposal,))
    mgr = TransactionManager(project_root=temp_project)
    record = mgr.apply_plan(plan)

    # User modifies file *after* remediation
    src_file.write_text("def main():\n    return 999  # subsequent work\n", encoding="utf-8")

    # Rollback must be rejected to prevent destroying newer user work!
    with pytest.raises(RollbackConflictError, match="modified after this transaction was applied"):
        mgr.rollback_transaction(record.tx_id)
