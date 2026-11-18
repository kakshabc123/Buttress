"""Unit tests for transaction safety, stale preview rejection, backups, and rollback."""

import hashlib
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


def test_transaction_backup_mirrored_paths_no_collision(tmp_path: Path):
    """Verify that file paths with ambiguous flattened names do not collide in backup storage."""
    proj = tmp_path / "collision_project"
    proj.mkdir()
    (proj / "a").mkdir()
    (proj / "a_b").mkdir()

    file1 = proj / "a" / "b_c.py"
    file2 = proj / "a_b" / "c.py"

    content1 = "import bad_a\n\ndef func_a(): pass\n"
    content2 = "import bad_b\n\ndef func_b(): pass\n"

    file1.write_text(content1, encoding="utf-8")
    file2.write_text(content2, encoding="utf-8")

    hash1 = TransactionManager.compute_file_hash(content1)
    hash2 = TransactionManager.compute_file_hash(content2)

    p1 = RemediationProposal(
        proposal_id="p1",
        finding_id="f1",
        rule_id="r1",
        rule_name="Fix A",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Fix file 1",
        file_path="a/b_c.py",
        source_hash_before=hash1,
        edits=(
            FileEdit(Path("a/b_c.py"), start_line=1, start_col=0, end_line=2, end_col=0, replacement=""),
        ),
    )
    p2 = RemediationProposal(
        proposal_id="p2",
        finding_id="f2",
        rule_id="r2",
        rule_name="Fix B",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Fix file 2",
        file_path="a_b/c.py",
        source_hash_before=hash2,
        edits=(
            FileEdit(Path("a_b/c.py"), start_line=1, start_col=0, end_line=2, end_col=0, replacement=""),
        ),
    )

    plan = RemediationPlan(
        plan_id="plan_col",
        created_at=100.0,
        scope=RemediationScope.PROJECT,
        proposals=(p1, p2),
    )

    mgr = TransactionManager(project_root=proj)
    record = mgr.apply_plan(plan)

    backup_dir = Path(record.backup_path)
    # Both distinct backups must exist without collision
    backup1 = backup_dir / "a" / "b_c.py.bak"
    backup2 = backup_dir / "a_b" / "c.py.bak"

    assert backup1.is_file()
    assert backup2.is_file()
    assert backup1.read_text(encoding="utf-8") == content1
    assert backup2.read_text(encoding="utf-8") == content2

    # Verify rollback restores both cleanly
    mgr.rollback_transaction(record.tx_id)
    assert file1.read_text(encoding="utf-8") == content1
    assert file2.read_text(encoding="utf-8") == content2


def test_transaction_cleans_up_orphaned_dir_on_phase1_failure(temp_project: Path):
    src_file = temp_project / "app.py"
    orig_content = src_file.read_text(encoding="utf-8")
    orig_hash = hashlib.sha256(orig_content.encode("utf-8")).hexdigest()

    proposal = RemediationProposal(
        proposal_id="p_fail",
        finding_id="f_fail",
        rule_id="r1",
        rule_name="Remove Bad Import",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Remove import bad_dep",
        file_path="app.py",
        source_hash_before=orig_hash,
        edits=(
            FileEdit(Path("app.py"), start_line=1, start_col=0, end_line=2, end_col=0, replacement=""),
        ),
    )

    plan = RemediationPlan(
        plan_id="plan_fail",
        created_at=100.0,
        scope=RemediationScope.PROJECT,
        proposals=(proposal,),
    )

    # Tamper with file to cause StaleFileError during apply_plan
    src_file.write_text("concurrent edit\n", encoding="utf-8")

    mgr = TransactionManager(project_root=temp_project)
    with pytest.raises(StaleFileError):
        mgr.apply_plan(plan)

    # Verify no orphaned backup directory was left behind
    if mgr.backup_dir.is_dir():
        subdirs = [d for d in mgr.backup_dir.iterdir() if d.is_dir()]
        assert len(subdirs) == 0, f"Expected 0 orphaned backup dirs, found {subdirs}"


def test_transaction_multi_file_partial_write_failure_rolls_back_written_files(tmp_path: Path, monkeypatch):
    """Verify that if writing fails halfway through a multi-file transaction, earlier written files are rolled back."""
    proj_dir = tmp_path / "multi_proj"
    proj_dir.mkdir()
    file1 = proj_dir / "file1.py"
    file2 = proj_dir / "file2.py"
    orig1 = "import bad1\nx = 1\n"
    orig2 = "import bad2\ny = 2\n"
    file1.write_text(orig1, encoding="utf-8")
    file2.write_text(orig2, encoding="utf-8")

    p1 = RemediationProposal(
        proposal_id="p1",
        finding_id="f1",
        rule_id="r1",
        rule_name="Rule 1",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Fix file 1",
        file_path="file1.py",
        source_hash_before=TransactionManager.compute_file_hash(orig1),
        edits=(FileEdit(Path("file1.py"), start_line=1, start_col=0, end_line=2, end_col=0, replacement=""),),
    )
    p2 = RemediationProposal(
        proposal_id="p2",
        finding_id="f2",
        rule_id="r2",
        rule_name="Rule 2",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Fix file 2",
        file_path="file2.py",
        source_hash_before=TransactionManager.compute_file_hash(orig2),
        edits=(FileEdit(Path("file2.py"), start_line=1, start_col=0, end_line=2, end_col=0, replacement=""),),
    )
    plan = RemediationPlan(
        plan_id="plan_multi",
        created_at=100.0,
        scope=RemediationScope.PROJECT,
        proposals=(p1, p2),
    )

    mgr = TransactionManager(project_root=proj_dir)

    import buttress.remediation.transaction as tx_mod
    real_atomic_write = tx_mod.atomic_write

    def mock_atomic_write(path, content, **kwargs):
        if "file2.py" in str(path):
            raise OSError("Disk full simulation")
        return real_atomic_write(path, content, **kwargs)

    monkeypatch.setattr(tx_mod, "atomic_write", mock_atomic_write)

    from buttress.remediation.transaction import RemediationTransactionError
    with pytest.raises(RemediationTransactionError, match="Write operation failed; transaction rolled back"):
        mgr.apply_plan(plan)

    # file1 must be rolled back to orig1
    assert file1.read_text(encoding="utf-8") == orig1
    assert file2.read_text(encoding="utf-8") == orig2

    # Backup directory should be cleaned up
    if mgr.backup_dir.is_dir():
        subdirs = [d for d in mgr.backup_dir.iterdir() if d.is_dir()]
        assert len(subdirs) == 0

