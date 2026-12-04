"""Unit tests for transaction safety, stale preview rejection, backups, and rollback."""

import errno
import hashlib
import json
import multiprocessing
import os
import select
import signal
import threading
from pathlib import Path
from typing import Any

import pytest

from buttress.domain.exceptions import SecurityTraversalError
from buttress.remediation.models import (
    FileEdit,
    FixabilityStatus,
    RemediationPlan,
    RemediationProposal,
    RemediationScope,
    TransactionRecord,
)
from buttress.remediation.transaction import (
    RemediationTransactionError,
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


def _apply_test_transaction(
    project_root: Path, file_paths: tuple[str, ...] = ("app.py",)
) -> TransactionRecord:
    proposals = []
    for index, file_path in enumerate(file_paths):
        source = project_root / file_path
        source.parent.mkdir(parents=True, exist_ok=True)
        original = "import bad_dep\n\nvalue = 1\n"
        source.write_text(original, encoding="utf-8")
        proposals.append(
            RemediationProposal(
                proposal_id=f"p{index}",
                finding_id=f"f{index}",
                rule_id="remove_bad_dep",
                rule_name="Remove bad dependency",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Remove bad dependency",
                file_path=file_path,
                source_hash_before=TransactionManager.compute_file_hash(original),
                edits=(
                    FileEdit(
                        Path(file_path),
                        start_line=1,
                        start_col=0,
                        end_line=2,
                        end_col=0,
                        replacement="",
                    ),
                ),
            )
        )

    manager = TransactionManager(project_root)
    return manager.apply_plan(
        RemediationPlan(
            plan_id="plan_symlink_test",
            created_at=1.0,
            scope=RemediationScope.PROJECT,
            proposals=tuple(proposals),
        )
    )


def _create_symlink_or_skip(link: Path, target: Path) -> None:
    try:
        link.symlink_to(target)
    except (NotImplementedError, OSError) as exc:
        pytest.skip(f"Symlink creation is unavailable on this filesystem: {exc}")


def _create_windows_directory_symlink_or_skip(link: Path, target: Path) -> None:
    if os.name != "nt":
        pytest.skip("This regression test exercises Windows directory reparse handling.")
    try:
        link.symlink_to(target, target_is_directory=True)
    except (NotImplementedError, OSError) as exc:
        pytest.skip(f"Windows directory symlink creation is unavailable: {exc}")


def _make_file_edit_target_proposal(
    project_root: Path,
    proposal_path: str | Path | None,
    edit_path: Path,
    *,
    proposal_id: str = "target-check",
    start_line: int = 1,
    original_text: str = "a = 1",
    replacement: str = "a = 2",
) -> RemediationProposal:
    source = (project_root / "a.py").read_text(encoding="utf-8")
    return RemediationProposal(
        proposal_id=proposal_id,
        finding_id=f"finding-{proposal_id}",
        rule_id="custom-rule",
        rule_name="Custom edit",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Update a source file",
        file_path=str(proposal_path) if proposal_path is not None else None,
        source_hash_before=TransactionManager.compute_file_hash(source),
        edits=(
            FileEdit(
                file_path=edit_path,
                start_line=start_line,
                start_col=0,
                end_line=start_line,
                end_col=5,
                replacement=replacement,
                original_text=original_text,
            ),
        ),
    )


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


def test_rollback_rejects_backup_symlink_to_internal_backup(temp_project: Path) -> None:
    manager = TransactionManager(temp_project)
    record = _apply_test_transaction(temp_project, ("app.py", "other.py"))
    backup_dir = Path(record.backup_path)
    app_backup = backup_dir / "app.py.bak"
    other_backup = backup_dir / "other.py.bak"
    app_backup.unlink()
    _create_symlink_or_skip(app_backup, other_backup)
    modified_contents = {
        name: (temp_project / name).read_bytes() for name in ("app.py", "other.py")
    }

    with pytest.raises(SecurityTraversalError, match="symlink"):
        manager.rollback_transaction(record.tx_id)

    assert (temp_project / "app.py").read_bytes() == modified_contents["app.py"]
    assert (temp_project / "other.py").read_bytes() == modified_contents["other.py"]


def test_rollback_rejects_backup_symlink_outside_transaction_directory(
    temp_project: Path,
) -> None:
    manager = TransactionManager(temp_project)
    record = _apply_test_transaction(temp_project)
    backup_file = Path(record.backup_path) / "app.py.bak"
    outside_backup = temp_project.parent / "outside-backup"
    outside_backup.write_bytes(b"outside transaction backup")
    backup_file.unlink()
    _create_symlink_or_skip(backup_file, outside_backup)
    modified_content = (temp_project / "app.py").read_bytes()

    with pytest.raises(SecurityTraversalError, match="symlink|outside"):
        manager.rollback_transaction(record.tx_id)

    assert (temp_project / "app.py").read_bytes() == modified_content
    assert outside_backup.read_bytes() == b"outside transaction backup"


def test_windows_rollback_rejects_internal_intermediate_directory_symlink(
    temp_project: Path,
) -> None:
    manager = TransactionManager(temp_project)
    record = _apply_test_transaction(temp_project, ("nested/app.py",))
    backup_dir = Path(record.backup_path)
    original_directory = backup_dir / "nested"
    internal_target = backup_dir / "internal-target"
    original_directory.rename(internal_target)
    _create_windows_directory_symlink_or_skip(original_directory, internal_target)
    modified_content = (temp_project / "nested" / "app.py").read_bytes()
    backup_content = (internal_target / "app.py.bak").read_bytes()

    with pytest.raises(SecurityTraversalError, match="reparse-point"):
        manager.rollback_transaction(record.tx_id)

    assert (temp_project / "nested" / "app.py").read_bytes() == modified_content
    assert (internal_target / "app.py.bak").read_bytes() == backup_content


def test_windows_rollback_rejects_external_intermediate_directory_symlink(
    temp_project: Path,
) -> None:
    manager = TransactionManager(temp_project)
    record = _apply_test_transaction(temp_project, ("nested/app.py",))
    backup_dir = Path(record.backup_path)
    original_directory = backup_dir / "nested"
    outside_directory = temp_project.parent / "outside-backup-directory"
    original_directory.rename(outside_directory)
    _create_windows_directory_symlink_or_skip(original_directory, outside_directory)
    modified_content = (temp_project / "nested" / "app.py").read_bytes()
    backup_file = outside_directory / "app.py.bak"
    backup_content = backup_file.read_bytes()

    with pytest.raises(SecurityTraversalError, match="reparse-point"):
        manager.rollback_transaction(record.tx_id)

    assert (temp_project / "nested" / "app.py").read_bytes() == modified_content
    assert backup_file.read_bytes() == backup_content


def test_rollback_rejects_missing_backup_without_changing_source(
    temp_project: Path,
) -> None:
    manager = TransactionManager(temp_project)
    record = _apply_test_transaction(temp_project)
    backup_file = Path(record.backup_path) / "app.py.bak"
    backup_file.unlink()
    modified_content = (temp_project / "app.py").read_bytes()

    with pytest.raises(RemediationTransactionError, match="Missing backup file"):
        manager.rollback_transaction(record.tx_id)

    assert (temp_project / "app.py").read_bytes() == modified_content


def test_rollback_rejects_backup_symlink_swapped_at_open(
    temp_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    if (
        os.name == "nt"
        or not hasattr(os, "O_NOFOLLOW")
        or os.open not in os.supports_dir_fd
    ):
        pytest.skip("Deterministic openat symlink-swap test requires POSIX O_NOFOLLOW and dir_fd.")

    manager = TransactionManager(temp_project)
    record = _apply_test_transaction(temp_project)
    backup_file = Path(record.backup_path) / "app.py.bak"
    outside_backup = temp_project.parent / "outside-backup"
    outside_backup.write_bytes(b"outside transaction backup")
    modified_content = (temp_project / "app.py").read_bytes()
    original_open = os.open
    swapped = False

    def swap_then_open(
        path: str | bytes | os.PathLike[str] | os.PathLike[bytes],
        flags: int,
        mode: int = 0o777,
        *,
        dir_fd: int | None = None,
    ) -> int:
        nonlocal swapped
        if path == backup_file.name and dir_fd is not None and flags & os.O_NOFOLLOW:
            backup_file.unlink()
            _create_symlink_or_skip(backup_file, outside_backup)
            swapped = True
        return original_open(path, flags, mode, dir_fd=dir_fd)

    monkeypatch.setattr(os, "supports_dir_fd", os.supports_dir_fd | {swap_then_open})
    monkeypatch.setattr(os, "open", swap_then_open)
    with pytest.raises(SecurityTraversalError, match="symlink"):
        manager.rollback_transaction(record.tx_id)

    assert swapped
    assert (temp_project / "app.py").read_bytes() == modified_content
    assert outside_backup.read_bytes() == b"outside transaction backup"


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


def test_backup_path_containment_and_canonical_paths(tmp_path: Path):
    """Verify absolute, mixed-separator, traversal, symlink, and sequential backup isolation (Issue #6)."""
    import os

    proj = tmp_path / "proj"
    pkg = proj / "src" / "pkg"
    pkg.mkdir(parents=True)
    target = pkg / "mod.py"
    orig = "import bad_a\nimport bad_b\nx = 1\n"
    target.write_text(orig, encoding="utf-8")

    mgr = TransactionManager(project_root=proj)
    tx_dir = mgr.backup_dir / "tx_probe"
    tx_dir.mkdir(parents=True)

    # 1. Absolute path inside project_root must stay inside tx_dir, never write next to source
    contained_backup = mgr._get_backup_file_path(tx_dir, str(target.resolve()))
    contained_backup.relative_to(tx_dir.resolve())
    assert not (pkg / "mod.py.bak").exists()

    # 2. Traversal outside tx_dir or external absolute paths must be rejected
    outside_src = tmp_path / "outside.py"
    outside_src.write_text("SECRET = 1\n", encoding="utf-8")
    with pytest.raises(SecurityTraversalError):
        mgr._get_backup_file_path(tx_dir, "../../escape.py")
    with pytest.raises(SecurityTraversalError):
        mgr._get_backup_file_path(tx_dir, str(outside_src.resolve()))

    # 3. Direct apply_plan with mixed absolute + backslash-relative proposals deduplicates canonically
    orig_hash = TransactionManager.compute_file_hash(orig)
    p1 = RemediationProposal(
        proposal_id="p_abs",
        finding_id="f1",
        rule_id="r1",
        rule_name="Remove A",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Remove A",
        file_path=str(target.resolve()),
        source_hash_before=orig_hash,
        edits=(FileEdit(target, 1, 0, 2, 0, ""),),
    )
    p2 = RemediationProposal(
        proposal_id="p_win",
        finding_id="f2",
        rule_id="r2",
        rule_name="Remove B",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Remove B",
        file_path="src\\pkg\\..\\pkg\\mod.py",
        source_hash_before=orig_hash,
        edits=(FileEdit(Path("src/pkg/mod.py"), 2, 0, 3, 0, ""),),
    )
    plan1 = RemediationPlan("pl1", 1.0, RemediationScope.PROJECT, proposals=(p1, p2))
    rec1 = mgr.apply_plan(plan1)
    assert rec1.modified_files == ["src/pkg/mod.py"]
    assert target.read_text(encoding="utf-8") == "x = 1\n"
    assert not (pkg / "mod.py.bak").exists()
    assert (Path(rec1.backup_path) / "src" / "pkg" / "mod.py.bak").is_file()

    # 4. Sequential transaction gets an isolated backup dir and does not overwrite tx1's snapshot
    after1 = target.read_text(encoding="utf-8")
    p3 = RemediationProposal(
        proposal_id="p_seq",
        finding_id="f3",
        rule_id="r3",
        rule_name="Update x",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Update x",
        file_path="src/pkg/mod.py",
        source_hash_before=TransactionManager.compute_file_hash(after1),
        edits=(FileEdit(Path("src/pkg/mod.py"), 1, 0, 2, 0, "x = 2\n"),),
    )
    rec2 = mgr.apply_plan(RemediationPlan("pl2", 2.0, RemediationScope.PROJECT, proposals=(p3,)))
    assert rec1.backup_path != rec2.backup_path
    assert (Path(rec1.backup_path) / "src" / "pkg" / "mod.py.bak").read_text(encoding="utf-8") == orig
    assert (Path(rec2.backup_path) / "src" / "pkg" / "mod.py.bak").read_text(encoding="utf-8") == after1

    mgr.rollback_transaction(rec2.tx_id)
    assert target.read_text(encoding="utf-8") == after1
    mgr.rollback_transaction(rec1.tx_id)
    assert target.read_text(encoding="utf-8") == orig

    # 5. Symlink escape inside project or missing file rejected cleanly without orphan tx dir
    from buttress.remediation.transaction import RemediationTransactionError

    missing_p = RemediationProposal(
        proposal_id="p_missing",
        finding_id="f4",
        rule_id="r4",
        rule_name="Missing",
        fixability=FixabilityStatus.AUTOMATIC,
        explanation="Missing",
        file_path="src/pkg/missing.py",
        source_hash_before="deadbeef",
        edits=(FileEdit(Path("src/pkg/missing.py"), 1, 0, 1, 0, "x"),),
    )
    with pytest.raises(RemediationTransactionError, match="does not exist"):
        mgr.apply_plan(RemediationPlan("pl_miss", 3.0, RemediationScope.PROJECT, proposals=(missing_p,)))

    sym_path = pkg / "link_out.py"
    try:
        os.symlink(outside_src, sym_path)
    except OSError:
        pass
    else:
        sym_p = RemediationProposal(
            proposal_id="p_sym",
            finding_id="f5",
            rule_id="r5",
            rule_name="Symlink",
            fixability=FixabilityStatus.AUTOMATIC,
            explanation="Symlink escape",
            file_path="src/pkg/link_out.py",
            source_hash_before="abc",
            edits=(FileEdit(Path("src/pkg/link_out.py"), 1, 0, 1, 0, "x"),),
        )
        with pytest.raises(SecurityTraversalError):
            mgr.apply_plan(RemediationPlan("pl_sym", 4.0, RemediationScope.PROJECT, proposals=(sym_p,)))


def test_apply_plan_rejects_mismatched_file_edit_target_before_side_effects(
    tmp_path: Path,
) -> None:
    project_root = tmp_path / "project"
    project_root.mkdir()
    a_path = project_root / "a.py"
    b_path = project_root / "b.py"
    original_a = b"a = 1\n"
    original_b = b"b = 1\n"
    a_path.write_bytes(original_a)
    b_path.write_bytes(original_b)
    manager = TransactionManager(project_root)
    proposal = _make_file_edit_target_proposal(
        project_root,
        "a.py",
        Path("b.py"),
        original_text="b = 1",
        replacement="b = 2",
    )
    plan = RemediationPlan(
        "plan-mismatched-target",
        1.0,
        RemediationScope.PROJECT,
        proposals=(proposal,),
    )

    with pytest.raises(
        RemediationTransactionError,
        match=r"File edit target 'b\.py'.*does not match proposal target 'a\.py'",
    ):
        manager.apply_plan(plan)

    assert a_path.read_bytes() == original_a
    assert b_path.read_bytes() == original_b
    assert not manager.backup_dir.exists()
    assert not manager.history_file.exists()


def test_apply_plan_rejects_file_edits_without_proposal_target(
    tmp_path: Path,
) -> None:
    project_root = tmp_path / "project"
    project_root.mkdir()
    a_path = project_root / "a.py"
    original = b"a = 1\n"
    a_path.write_bytes(original)
    manager = TransactionManager(project_root)
    proposal = _make_file_edit_target_proposal(
        project_root,
        None,
        Path("a.py"),
    )
    plan = RemediationPlan(
        "plan-missing-target",
        1.0,
        RemediationScope.PROJECT,
        proposals=(proposal,),
    )

    with pytest.raises(RemediationTransactionError, match="file edits but has no target path"):
        manager.apply_plan(plan)

    assert a_path.read_bytes() == original
    assert not manager.backup_dir.exists()
    assert not manager.history_file.exists()


@pytest.mark.parametrize(
    ("proposal_absolute", "edit_absolute"),
    [(False, False), (False, True), (True, False), (True, True)],
    ids=["relative-relative", "relative-absolute", "absolute-relative", "absolute-absolute"],
)
def test_apply_plan_accepts_equivalent_file_edit_paths(
    tmp_path: Path,
    proposal_absolute: bool,
    edit_absolute: bool,
) -> None:
    project_root = tmp_path / "project"
    project_root.mkdir()
    a_path = project_root / "a.py"
    original = b"a = 1\n"
    a_path.write_bytes(original)
    proposal_path = a_path.resolve() if proposal_absolute else Path("a.py")
    edit_path = a_path.resolve() if edit_absolute else Path("a.py")
    manager = TransactionManager(project_root)
    proposal = _make_file_edit_target_proposal(project_root, proposal_path, edit_path)
    plan = RemediationPlan(
        "plan-equivalent-target",
        1.0,
        RemediationScope.PROJECT,
        proposals=(proposal,),
    )

    record = manager.apply_plan(plan)

    assert a_path.read_text(encoding="utf-8") == "a = 2\n"
    expected_record_path = a_path.resolve().as_posix() if proposal_absolute else "a.py"
    assert record.modified_files == [expected_record_path]
    assert (Path(record.backup_path) / "a.py.bak").read_bytes() == original
    manager.rollback_transaction(record.tx_id)
    assert a_path.read_bytes() == original


def test_apply_plan_keeps_multiple_proposals_grouped_by_canonical_target(
    tmp_path: Path,
) -> None:
    project_root = tmp_path / "project"
    project_root.mkdir()
    a_path = project_root / "a.py"
    original = b"a = 1\nb = 1\n"
    a_path.write_bytes(original)
    manager = TransactionManager(project_root)
    proposals = (
        _make_file_edit_target_proposal(
            project_root,
            "a.py",
            Path("a.py"),
            proposal_id="relative",
        ),
        _make_file_edit_target_proposal(
            project_root,
            a_path.resolve(),
            a_path.resolve(),
            proposal_id="absolute",
            start_line=2,
            original_text="b = 1",
            replacement="b = 2",
        ),
    )
    plan = RemediationPlan(
        "plan-grouped-target",
        1.0,
        RemediationScope.PROJECT,
        proposals=proposals,
    )

    record = manager.apply_plan(plan)

    assert a_path.read_text(encoding="utf-8") == "a = 2\nb = 2\n"
    assert record.modified_files == ["a.py"]
    assert len(record.applied_proposals) == 2
    assert (Path(record.backup_path) / "a.py.bak").read_bytes() == original
    manager.rollback_transaction(record.tx_id)
    assert a_path.read_bytes() == original


@pytest.mark.parametrize("edit_path_kind", ["traversal", "absolute"])
def test_apply_plan_rejects_external_file_edit_paths(
    tmp_path: Path,
    edit_path_kind: str,
) -> None:
    project_root = tmp_path / "project"
    project_root.mkdir()
    a_path = project_root / "a.py"
    b_path = project_root / "b.py"
    outside_path = tmp_path / "outside.py"
    original_a = b"a = 1\n"
    original_b = b"b = 1\n"
    original_outside = b"c = 1\n"
    a_path.write_bytes(original_a)
    b_path.write_bytes(original_b)
    outside_path.write_bytes(original_outside)
    edit_path = Path("../outside.py") if edit_path_kind == "traversal" else outside_path.resolve()
    manager = TransactionManager(project_root)
    proposal = _make_file_edit_target_proposal(project_root, "a.py", edit_path)
    plan = RemediationPlan(
        f"plan-external-{edit_path_kind}",
        1.0,
        RemediationScope.PROJECT,
        proposals=(proposal,),
    )

    with pytest.raises(SecurityTraversalError, match="resolves outside project root"):
        manager.apply_plan(plan)

    assert a_path.read_bytes() == original_a
    assert b_path.read_bytes() == original_b
    assert outside_path.read_bytes() == original_outside
    assert not manager.backup_dir.exists()
    assert not manager.history_file.exists()


def test_apply_plan_rejects_symlinked_external_file_edit_path(
    tmp_path: Path,
) -> None:
    project_root = tmp_path / "project"
    project_root.mkdir()
    a_path = project_root / "a.py"
    outside_path = tmp_path / "outside.py"
    original_a = b"a = 1\n"
    original_outside = b"c = 1\n"
    a_path.write_bytes(original_a)
    outside_path.write_bytes(original_outside)
    edit_path = project_root / "linked.py"
    _create_symlink_or_skip(edit_path, outside_path)
    manager = TransactionManager(project_root)
    proposal = _make_file_edit_target_proposal(project_root, "a.py", Path("linked.py"))
    plan = RemediationPlan(
        "plan-symlinked-edit",
        1.0,
        RemediationScope.PROJECT,
        proposals=(proposal,),
    )

    with pytest.raises(SecurityTraversalError, match="resolves outside project root"):
        manager.apply_plan(plan)

    assert a_path.read_bytes() == original_a
    assert outside_path.read_bytes() == original_outside
    assert not manager.backup_dir.exists()
    assert not manager.history_file.exists()


def test_cross_platform_path_normalization_and_foreign_drive_rejection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify POSIX/Windows/mixed-separator normalization, traversal rejection, and foreign drive protection."""
    import buttress.remediation.transaction as tx_mod

    proj = tmp_path / "proj"
    pkg = proj / "src" / "pkg"
    pkg.mkdir(parents=True)
    target = pkg / "mod.py"
    orig = "import a\nimport b\nimport c\nx = 1\n"
    target.write_text(orig, encoding="utf-8")

    mgr = TransactionManager(project_root=proj)
    tx_dir = mgr.backup_dir / "tx_xplat"
    tx_dir.mkdir(parents=True)

    # 1. Mixed separators and '.' / '..' normalization resolve identically to canonical POSIX
    for candidate_path in (
        "src/pkg/mod.py",
        "src\\pkg\\mod.py",
        "src\\pkg/../pkg\\./mod.py",
        "./src/pkg/../pkg/mod.py",
    ):
        resolved, canon = mgr._canonical_relative_path(candidate_path)
        assert resolved == target.resolve()
        assert canon == "src/pkg/mod.py"
        bak = mgr._get_backup_file_path(tx_dir, candidate_path)
        assert bak == (tx_dir / "src" / "pkg" / "mod.py.bak").resolve()
        bak.relative_to(tx_dir.resolve())

    # 2. Traversal, empty, NUL-byte, root-anchored, and drive-relative paths are rejected on all OSes
    for bad_path in (
        "",
        "   ",
        "src/\x00mod.py",
        "../../escape.py",
        "src\\..\\..\\escape.py",
        "/etc/passwd",
        "\\Windows\\System32\\drivers\\etc\\hosts",
        "D:relative.py",
        ".",
    ):
        with pytest.raises(SecurityTraversalError):
            mgr._get_backup_file_path(tx_dir, bad_path)
        if bad_path != ".":
            with pytest.raises(SecurityTraversalError):
                mgr._resolve_safe_path(bad_path)

    # 3. Foreign Windows drive/UNC paths are always rejected on POSIX (never treated as relative dirs)
    monkeypatch.setattr(tx_mod.os, "name", "posix")
    for foreign_win_path in (
        "C:\\outside\\evil.py",
        "C:/outside/evil.py",
        "D:relative.py",
        "\\\\server\\share\\evil.py",
    ):
        with pytest.raises(SecurityTraversalError, match="Foreign Windows|cannot resolve|Drive-relative"):
            mgr._resolve_safe_path(foreign_win_path)
        with pytest.raises(SecurityTraversalError, match="Foreign Windows|cannot resolve|Drive-relative"):
            mgr._get_backup_file_path(tx_dir, foreign_win_path)
    monkeypatch.undo()

    # 4. Canonical grouping across POSIX, Windows-backslash, and mixed-separator proposals
    orig_hash = TransactionManager.compute_file_hash(orig)
    plan = RemediationPlan(
        "pl_xplat",
        1.0,
        RemediationScope.PROJECT,
        proposals=(
            RemediationProposal(
                proposal_id="p_posix",
                finding_id="f1",
                rule_id="r1",
                rule_name="Remove a",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Remove a",
                file_path="src/pkg/mod.py",
                source_hash_before=orig_hash,
                edits=(FileEdit(Path("src/pkg/mod.py"), 1, 0, 2, 0, ""),),
            ),
            RemediationProposal(
                proposal_id="p_win_sep",
                finding_id="f2",
                rule_id="r2",
                rule_name="Remove b",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Remove b",
                file_path="src\\pkg\\..\\pkg\\mod.py",
                source_hash_before=orig_hash,
                edits=(FileEdit(Path("src/pkg/mod.py"), 2, 0, 3, 0, ""),),
            ),
            RemediationProposal(
                proposal_id="p_mixed",
                finding_id="f3",
                rule_id="r3",
                rule_name="Remove c",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Remove c",
                file_path="src\\pkg/./mod.py",
                source_hash_before=orig_hash,
                edits=(FileEdit(Path("src/pkg/mod.py"), 3, 0, 4, 0, ""),),
            ),
        ),
    )
    record = mgr.apply_plan(plan)
    assert record.modified_files == ["src/pkg/mod.py"]
    assert target.read_text(encoding="utf-8") == "x = 1\n"
    assert (Path(record.backup_path) / "src" / "pkg" / "mod.py.bak").is_file()
    mgr.rollback_transaction(record.tx_id)
    assert target.read_text(encoding="utf-8") == orig


def test_apply_plan_rolls_back_source_files_when_history_persist_fails(
    temp_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Bug 1: source files must be rolled back if _append_history() fails after writing."""
    target = temp_project / "app.py"
    orig = target.read_text(encoding="utf-8")
    plan = RemediationPlan(
        plan_id="plan_hist_fail",
        created_at=1.0,
        scope=RemediationScope.PROJECT,
        proposals=(
            RemediationProposal(
                proposal_id="p_hf",
                finding_id="f_hf",
                rule_id="remove_unused_forbidden_import",
                rule_name="Remove unused",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Remove unused",
                file_path="app.py",
                source_hash_before=TransactionManager.compute_file_hash(orig),
                edits=(FileEdit(Path("app.py"), 1, 0, 2, 0, ""),),
            ),
        ),
    )

    mgr = TransactionManager(project_root=temp_project)

    def fail_append(_record: object) -> None:
        raise OSError("disk full while writing history")

    monkeypatch.setattr(mgr, "_append_history", fail_append)

    with pytest.raises(RemediationTransactionError, match="rolled back"):
        mgr.apply_plan(plan)

    assert target.read_text(encoding="utf-8") == orig
    assert list(mgr.backup_dir.glob("tx_*")) == []


def test_apply_plan_preserves_backup_when_write_and_recovery_both_fail(
    temp_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Bug 2: backup directory must NOT be deleted when write recovery fails."""
    file_a = temp_project / "app.py"
    file_b = temp_project / "b.py"
    file_b.write_text("import other_bad\n\ndef helper():\n    return 1\n", encoding="utf-8")
    orig_a = file_a.read_text(encoding="utf-8")
    orig_b = file_b.read_text(encoding="utf-8")

    plan = RemediationPlan(
        plan_id="plan_rb_fail",
        created_at=1.0,
        scope=RemediationScope.PROJECT,
        proposals=(
            RemediationProposal(
                proposal_id="p_a",
                finding_id="f_a",
                rule_id="r",
                rule_name="Edit a",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Edit a",
                file_path="app.py",
                source_hash_before=TransactionManager.compute_file_hash(orig_a),
                edits=(FileEdit(Path("app.py"), 1, 0, 2, 0, ""),),
            ),
            RemediationProposal(
                proposal_id="p_b",
                finding_id="f_b",
                rule_id="r",
                rule_name="Edit b",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Edit b",
                file_path="b.py",
                source_hash_before=TransactionManager.compute_file_hash(orig_b),
                edits=(FileEdit(Path("b.py"), 1, 0, 2, 0, ""),),
            ),
        ),
    )

    import buttress.remediation.transaction as tx_mod

    orig_atomic_write = tx_mod.atomic_write

    def fail_on_second_write(path: Path, content: str, encoding: str = "utf-8") -> None:
        if path.name == "b.py":
            raise OSError("simulated write failure on b.py")
        orig_atomic_write(path, content, encoding=encoding)

    def fail_recovery_bytes(_path: Path, _data: bytes) -> None:
        raise OSError("simulated recovery failure")

    monkeypatch.setattr(tx_mod, "atomic_write", fail_on_second_write)
    monkeypatch.setattr(tx_mod, "atomic_write_bytes", fail_recovery_bytes)

    mgr = TransactionManager(project_root=temp_project)
    with pytest.raises(RemediationTransactionError, match="backup preserved"):
        mgr.apply_plan(plan)

    tx_dirs = list(mgr.backup_dir.glob("tx_*"))
    assert len(tx_dirs) == 1
    assert (tx_dirs[0] / "app.py.bak").is_file()
    assert (tx_dirs[0] / "b.py.bak").is_file()


def test_list_history_raises_on_unreadable_or_corrupt_history(temp_project: Path) -> None:
    """Bug 3: list_history() must raise RemediationTransactionError instead of returning []."""
    mgr = TransactionManager(project_root=temp_project)
    assert mgr.list_history() == []

    mgr.history_file.parent.mkdir(parents=True, exist_ok=True)
    mgr.history_file.write_text("{corrupt json", encoding="utf-8")
    with pytest.raises(RemediationTransactionError, match="Failed to read remediation history"):
        mgr.list_history()

    mgr.history_file.write_text('{"transactions": "not-a-list"}', encoding="utf-8")
    with pytest.raises(RemediationTransactionError, match="'transactions' must be a list"):
        mgr.list_history()


def test_append_history_preserves_corrupt_history_and_rolls_back(temp_project: Path) -> None:
    """Bug 4: _append_history() must not overwrite corrupt existing history."""
    target = temp_project / "app.py"
    orig = target.read_text(encoding="utf-8")

    mgr = TransactionManager(project_root=temp_project)
    mgr.history_file.parent.mkdir(parents=True, exist_ok=True)
    corrupt_payload = '{"version": 1, "transactions": [CORRUPT'
    mgr.history_file.write_text(corrupt_payload, encoding="utf-8")

    plan = RemediationPlan(
        plan_id="plan_corrupt_hist",
        created_at=1.0,
        scope=RemediationScope.PROJECT,
        proposals=(
            RemediationProposal(
                proposal_id="p_ch",
                finding_id="f_ch",
                rule_id="r",
                rule_name="Remove unused",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Remove unused",
                file_path="app.py",
                source_hash_before=TransactionManager.compute_file_hash(orig),
                edits=(FileEdit(Path("app.py"), 1, 0, 2, 0, ""),),
            ),
        ),
    )

    with pytest.raises(RemediationTransactionError, match="rolled back"):
        mgr.apply_plan(plan)

    assert mgr.history_file.read_text(encoding="utf-8") == corrupt_payload
    assert target.read_text(encoding="utf-8") == orig


def test_rollback_raises_and_reverts_when_history_update_fails(
    temp_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Bug 5: _update_history_record() failure must surface and keep state consistent."""
    target = temp_project / "app.py"
    orig = target.read_text(encoding="utf-8")
    plan = RemediationPlan(
        plan_id="plan_upd_fail",
        created_at=1.0,
        scope=RemediationScope.PROJECT,
        proposals=(
            RemediationProposal(
                proposal_id="p_uf",
                finding_id="f_uf",
                rule_id="r",
                rule_name="Remove unused",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Remove unused",
                file_path="app.py",
                source_hash_before=TransactionManager.compute_file_hash(orig),
                edits=(FileEdit(Path("app.py"), 1, 0, 2, 0, ""),),
            ),
        ),
    )

    mgr = TransactionManager(project_root=temp_project)
    record = mgr.apply_plan(plan)
    modified = target.read_text(encoding="utf-8")
    assert modified != orig

    import buttress.remediation.transaction as tx_mod

    def fail_history_write(path: Path, content: str, encoding: str = "utf-8") -> None:
        if path == mgr.history_file:
            raise OSError("history write denied")
        raise AssertionError(f"Unexpected atomic_write target: {path}")

    monkeypatch.setattr(tx_mod, "atomic_write", fail_history_write)

    with pytest.raises(RemediationTransactionError, match="Failed to update remediation history"):
        mgr.rollback_transaction(record.tx_id)

    # Restored file was reverted to pre-rollback state and history still shows rolled_back=False
    assert target.read_text(encoding="utf-8") == modified
    persisted = mgr.get_transaction(record.tx_id)
    assert persisted is not None
    assert persisted.rolled_back is False


def test_rollback_reports_partial_compensating_recovery_failure_and_preserves_backup(
    temp_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When rollback write fails and compensating recovery also fails, surface both and keep backups."""
    file_a = temp_project / "app.py"
    file_b = temp_project / "b.py"
    file_b.write_text("import other_bad\n\ndef helper():\n    return 1\n", encoding="utf-8")
    orig_a = file_a.read_text(encoding="utf-8")
    orig_b = file_b.read_text(encoding="utf-8")

    plan = RemediationPlan(
        plan_id="plan_rb_comp_fail",
        created_at=1.0,
        scope=RemediationScope.PROJECT,
        proposals=(
            RemediationProposal(
                proposal_id="p_ra",
                finding_id="f_ra",
                rule_id="r",
                rule_name="Edit a",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Edit a",
                file_path="app.py",
                source_hash_before=TransactionManager.compute_file_hash(orig_a),
                edits=(FileEdit(Path("app.py"), 1, 0, 2, 0, ""),),
            ),
            RemediationProposal(
                proposal_id="p_rb",
                finding_id="f_rb",
                rule_id="r",
                rule_name="Edit b",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Edit b",
                file_path="b.py",
                source_hash_before=TransactionManager.compute_file_hash(orig_b),
                edits=(FileEdit(Path("b.py"), 1, 0, 2, 0, ""),),
            ),
        ),
    )

    mgr = TransactionManager(project_root=temp_project)
    record = mgr.apply_plan(plan)

    import buttress.remediation.transaction as tx_mod

    orig_write_bytes = tx_mod.atomic_write_bytes
    calls_to_a = 0

    def fail_b_then_fail_compensating_a(path: Path, data: bytes) -> None:
        nonlocal calls_to_a
        if path.name == "b.py":
            raise OSError("simulated rollback write failure on b.py")
        if path.name == "app.py":
            calls_to_a += 1
            if calls_to_a == 1:
                orig_write_bytes(path, data)
                return
            raise OSError("simulated compensating recovery failure on app.py")
        orig_write_bytes(path, data)

    monkeypatch.setattr(tx_mod, "atomic_write_bytes", fail_b_then_fail_compensating_a)

    with pytest.raises(RemediationTransactionError) as exc_info:
        mgr.rollback_transaction(record.tx_id)

    msg = str(exc_info.value)
    assert "compensating recovery incomplete" in msg
    assert "Failed to restore: ['app.py']" in msg
    assert "Reverted: []" in msg
    assert "backups preserved" in msg
    assert Path(record.backup_path).is_dir()
    persisted = mgr.get_transaction(record.tx_id)
    assert persisted is not None
    assert persisted.rolled_back is False


def test_rollback_history_update_and_compensating_recovery_both_fail(
    temp_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """When history update fails and compensating revert fails, report exact failed files and keep backups."""
    target = temp_project / "app.py"
    orig = target.read_text(encoding="utf-8")
    plan = RemediationPlan(
        plan_id="plan_hist_comp_fail",
        created_at=1.0,
        scope=RemediationScope.PROJECT,
        proposals=(
            RemediationProposal(
                proposal_id="p_hcf",
                finding_id="f_hcf",
                rule_id="r",
                rule_name="Remove unused",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Remove unused",
                file_path="app.py",
                source_hash_before=TransactionManager.compute_file_hash(orig),
                edits=(FileEdit(Path("app.py"), 1, 0, 2, 0, ""),),
            ),
        ),
    )

    mgr = TransactionManager(project_root=temp_project)
    record = mgr.apply_plan(plan)

    import buttress.remediation.transaction as tx_mod

    def fail_history_write(path: Path, content: str, encoding: str = "utf-8") -> None:
        if path == mgr.history_file:
            raise OSError("history write denied")
        raise AssertionError(f"Unexpected atomic_write target: {path}")

    orig_write_bytes = tx_mod.atomic_write_bytes
    bytes_calls = 0

    def fail_second_bytes_write(path: Path, data: bytes) -> None:
        nonlocal bytes_calls
        bytes_calls += 1
        if bytes_calls == 1:
            orig_write_bytes(path, data)
            return
        raise OSError("compensating revert denied")

    monkeypatch.setattr(tx_mod, "atomic_write", fail_history_write)
    monkeypatch.setattr(tx_mod, "atomic_write_bytes", fail_second_bytes_write)

    with pytest.raises(RemediationTransactionError) as exc_info:
        mgr.rollback_transaction(record.tx_id)

    msg = str(exc_info.value)
    assert "compensating recovery incomplete" in msg
    assert "Failed to restore: ['app.py']" in msg
    assert "backups preserved" in msg
    assert Path(record.backup_path).is_dir()
    persisted = mgr.get_transaction(record.tx_id)
    assert persisted is not None
    assert persisted.rolled_back is False


def test_concurrent_apply_plan_serializes_and_rejects_stale_second_transaction(
    temp_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test A: Independent managers serialize apply_plan(); second sees updated file and raises StaleFileError."""
    import buttress.remediation.transaction as tx_mod

    target = temp_project / "app.py"
    orig_content = target.read_text(encoding="utf-8")
    orig_hash = TransactionManager.compute_file_hash(orig_content)

    plan1 = RemediationPlan(
        plan_id="plan_concurrent_1",
        created_at=1.0,
        scope=RemediationScope.PROJECT,
        proposals=(
            RemediationProposal(
                proposal_id="p_c1",
                finding_id="f_c1",
                rule_id="r",
                rule_name="First edit",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="First edit",
                file_path="app.py",
                source_hash_before=orig_hash,
                edits=(FileEdit(Path("app.py"), 1, 0, 2, 0, "# first_tx\n"),),
            ),
        ),
    )
    plan2 = RemediationPlan(
        plan_id="plan_concurrent_2",
        created_at=2.0,
        scope=RemediationScope.PROJECT,
        proposals=(
            RemediationProposal(
                proposal_id="p_c2",
                finding_id="f_c2",
                rule_id="r",
                rule_name="Second edit",
                fixability=FixabilityStatus.AUTOMATIC,
                explanation="Second edit",
                file_path="app.py",
                source_hash_before=orig_hash,
                edits=(FileEdit(Path("app.py"), 1, 0, 2, 0, "# second_tx\n"),),
            ),
        ),
    )

    mgr1 = TransactionManager(project_root=temp_project)
    mgr2 = TransactionManager(project_root=temp_project)

    entered_critical = threading.Event()
    release_first = threading.Event()
    second_at_lock = threading.Event()
    critical_entries: list[str] = []
    orig_apply_edits = tx_mod.SourceCodeTransformer.apply_edits
    orig_locked_tx = tx_mod.locked_file_transaction

    def synchronized_locked_tx(file_path: Path, *, timeout: float = 15.0):
        if threading.current_thread().name == "tx-worker-2":
            second_at_lock.set()
        return orig_locked_tx(file_path, timeout=timeout)

    def synchronized_apply_edits(source: str, edits: object) -> str:
        tid = threading.current_thread().name
        critical_entries.append(tid)
        if tid == "tx-worker-1":
            entered_critical.set()
            assert release_first.wait(timeout=10.0)
        return orig_apply_edits(source, edits)  # type: ignore[arg-type]

    monkeypatch.setattr(tx_mod, "locked_file_transaction", synchronized_locked_tx)
    monkeypatch.setattr(tx_mod.SourceCodeTransformer, "apply_edits", synchronized_apply_edits)

    results: dict[str, object] = {}

    def run_first() -> None:
        try:
            results["first"] = mgr1.apply_plan(plan1)
        except Exception as exc:
            results["first_err"] = exc

    def run_second() -> None:
        try:
            results["second"] = mgr2.apply_plan(plan2)
        except Exception as exc:
            results["second_err"] = exc

    t1 = threading.Thread(target=run_first, name="tx-worker-1")
    t2 = threading.Thread(target=run_second, name="tx-worker-2")

    t1.start()
    assert entered_critical.wait(timeout=5.0)
    t2.start()
    assert second_at_lock.wait(timeout=5.0)

    # Worker 2 reached locked_file_transaction() and must remain blocked on the lock
    t2.join(timeout=0.1)
    assert t2.is_alive()
    assert critical_entries == ["tx-worker-1"]

    release_first.set()
    t1.join(timeout=10.0)
    t2.join(timeout=10.0)

    assert not t1.is_alive()
    assert not t2.is_alive()
    assert isinstance(results.get("first"), TransactionRecord)
    assert isinstance(results.get("second_err"), StaleFileError)
    assert "# first_tx" in target.read_text(encoding="utf-8")
    assert "# second_tx" not in target.read_text(encoding="utf-8")

    history = mgr1.list_history()
    assert len(history) == 1
    assert history[0].tx_id == results["first"].tx_id  # type: ignore[attr-defined]


def test_concurrent_rollback_transaction_serializes_and_rejects_second_rollback(
    temp_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test B: Concurrent rollbacks serialize; only one succeeds and the second sees rolled_back=True."""
    import buttress.remediation.transaction as tx_mod

    target = temp_project / "app.py"
    orig_content = target.read_text(encoding="utf-8")
    mgr1 = TransactionManager(project_root=temp_project)
    mgr2 = TransactionManager(project_root=temp_project)

    record = mgr1.apply_plan(
        RemediationPlan(
            plan_id="plan_rb_conc",
            created_at=1.0,
            scope=RemediationScope.PROJECT,
            proposals=(
                RemediationProposal(
                    proposal_id="p_rbc",
                    finding_id="f_rbc",
                    rule_id="r",
                    rule_name="Edit",
                    fixability=FixabilityStatus.AUTOMATIC,
                    explanation="Edit",
                    file_path="app.py",
                    source_hash_before=TransactionManager.compute_file_hash(orig_content),
                    edits=(FileEdit(Path("app.py"), 1, 0, 2, 0, ""),),
                ),
            ),
        )
    )

    entered_rollback = threading.Event()
    release_first = threading.Event()
    second_at_lock = threading.Event()
    orig_write_bytes = tx_mod.atomic_write_bytes
    orig_locked_tx = tx_mod.locked_file_transaction
    write_callers: list[str] = []

    def synchronized_locked_tx(file_path: Path, *, timeout: float = 15.0):
        if threading.current_thread().name == "rb-worker-2":
            second_at_lock.set()
        return orig_locked_tx(file_path, timeout=timeout)

    def synchronized_write_bytes(path: Path, data: bytes) -> None:
        tid = threading.current_thread().name
        write_callers.append(tid)
        if tid == "rb-worker-1":
            entered_rollback.set()
            assert release_first.wait(timeout=10.0)
        orig_write_bytes(path, data)

    monkeypatch.setattr(tx_mod, "locked_file_transaction", synchronized_locked_tx)
    monkeypatch.setattr(tx_mod, "atomic_write_bytes", synchronized_write_bytes)

    results: dict[str, object] = {}

    def run_rb1() -> None:
        try:
            results["rb1"] = mgr1.rollback_transaction(record.tx_id)
        except Exception as exc:
            results["rb1_err"] = exc

    def run_rb2() -> None:
        try:
            results["rb2"] = mgr2.rollback_transaction(record.tx_id)
        except Exception as exc:
            results["rb2_err"] = exc

    t1 = threading.Thread(target=run_rb1, name="rb-worker-1")
    t2 = threading.Thread(target=run_rb2, name="rb-worker-2")

    t1.start()
    assert entered_rollback.wait(timeout=5.0)
    t2.start()
    assert second_at_lock.wait(timeout=5.0)

    t2.join(timeout=0.1)
    assert t2.is_alive()
    assert write_callers == ["rb-worker-1"]

    release_first.set()
    t1.join(timeout=10.0)
    t2.join(timeout=10.0)

    assert not t1.is_alive()
    assert not t2.is_alive()
    assert isinstance(results.get("rb1"), TransactionRecord)
    assert isinstance(results.get("rb2_err"), RemediationTransactionError)
    assert "already been rolled back" in str(results["rb2_err"])
    assert target.read_text(encoding="utf-8") == orig_content

    persisted = mgr1.get_transaction(record.tx_id)
    assert persisted is not None
    assert persisted.rolled_back is True


def test_nested_locked_file_transaction_reuses_os_lock_and_releases_on_exception(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Test C: Nested locked_file_transaction() reuses OS lock, cleans up on error, and blocks other threads."""
    import buttress.utils.atomic_write as aw_mod

    target = tmp_path / "remediation_history.json"
    os_lock_acquisitions = 0
    orig_interprocess_lock = aw_mod.interprocess_file_lock

    def counting_interprocess_lock(lock_path: Path, timeout: float = 15.0, poll_interval: float = 0.02):
        nonlocal os_lock_acquisitions
        os_lock_acquisitions += 1
        return orig_interprocess_lock(lock_path, timeout=timeout, poll_interval=poll_interval)

    monkeypatch.setattr(aw_mod, "interprocess_file_lock", counting_interprocess_lock)

    outer_held = threading.Event()
    release_outer = threading.Event()
    competing_at_lock = threading.Event()
    competing_acquired = threading.Event()
    orig_get_path_lock = aw_mod._get_path_lock

    def instrumented_get_path_lock(path: Path) -> threading.RLock:
        if threading.current_thread().name == "competing-lock-worker":
            competing_at_lock.set()
        return orig_get_path_lock(path)

    monkeypatch.setattr(aw_mod, "_get_path_lock", instrumented_get_path_lock)

    def competing_worker() -> None:
        with aw_mod.locked_file_transaction(target, timeout=5.0):
            competing_acquired.set()

    competing = threading.Thread(target=competing_worker, name="competing-lock-worker")

    with pytest.raises(RuntimeError, match="boom"):
        with aw_mod.locked_file_transaction(target, timeout=5.0):
            outer_held.set()
            competing.start()
            assert competing_at_lock.wait(timeout=5.0)
            # Competing thread must remain blocked while outer lock is held
            assert not competing_acquired.wait(timeout=0.1)
            # Nested acquisition (with relative/parent-traversed path) must not acquire a second OS lock
            nested_alias = target.parent / "." / target.name
            with aw_mod.locked_file_transaction(nested_alias, timeout=5.0):
                assert os_lock_acquisitions == 1
                release_outer.set()
                raise RuntimeError("boom")

    assert release_outer.is_set()
    competing.join(timeout=5.0)
    assert not competing.is_alive()
    assert competing_acquired.is_set()
    # One acquisition for the outer+nested block, one for the competing thread
    assert os_lock_acquisitions == 2


def test_update_toml_transaction_nested_inside_locked_file_transaction_reuses_os_lock(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #106: Nested update_toml_transaction() reuses held OS lock, tracks depth, and cleans up on error."""
    import buttress.utils.atomic_write as aw_mod

    cfg = tmp_path / "buttress.toml"
    cfg.write_text("x = 1\n", encoding="utf-8")
    canonical_key = aw_mod._canonical_lock_key(cfg)

    os_lock_acquisitions = 0
    fd_opens = 0
    orig_interprocess_lock = aw_mod.interprocess_file_lock
    orig_open_fd = aw_mod._open_and_register_lock_fd

    def counting_interprocess_lock(lock_path: Path, timeout: float = 15.0, poll_interval: float = 0.02):
        nonlocal os_lock_acquisitions
        os_lock_acquisitions += 1
        return orig_interprocess_lock(lock_path, timeout=timeout, poll_interval=poll_interval)

    def counting_open_fd(lock_file: Path, flags: int) -> int:
        nonlocal fd_opens
        fd_opens += 1
        return orig_open_fd(lock_file, flags)

    monkeypatch.setattr(aw_mod, "interprocess_file_lock", counting_interprocess_lock)
    monkeypatch.setattr(aw_mod, "_open_and_register_lock_fd", counting_open_fd)

    # 1. Normal standalone update_toml_transaction() still works
    res = aw_mod.update_toml_transaction(cfg, lambda d: d.update({"y": 2}), timeout=1.0)
    assert res == {"x": 1, "y": 2}
    assert os_lock_acquisitions == 1
    assert fd_opens == 1
    assert canonical_key not in aw_mod._get_thread_held_locks()

    # 2-4. Multi-level nesting (locked_file_transaction -> locked_file_transaction -> update_toml_transaction -> nested update_toml_transaction)
    observed_depths: list[int] = []
    alias_cfg = cfg.parent / "." / cfg.name

    with aw_mod.locked_file_transaction(cfg, timeout=1.0):
        observed_depths.append(aw_mod._get_thread_held_locks()[canonical_key])
        with aw_mod.locked_file_transaction(alias_cfg, timeout=1.0):
            observed_depths.append(aw_mod._get_thread_held_locks()[canonical_key])

            def _outer_mod(data: dict[str, Any]) -> None:
                observed_depths.append(aw_mod._get_thread_held_locks()[canonical_key])

                def _inner_mod(inner_data: dict[str, Any]) -> None:
                    observed_depths.append(aw_mod._get_thread_held_locks()[canonical_key])
                    inner_data["inner_only"] = True

                aw_mod.update_toml_transaction(alias_cfg, _inner_mod, timeout=0.5)
                observed_depths.append(aw_mod._get_thread_held_locks()[canonical_key])
                data["outer_only"] = True
                data["z"] = 3

            nested_res = aw_mod.update_toml_transaction(alias_cfg, _outer_mod, timeout=0.5)
            assert nested_res["inner_only"] is True
            assert nested_res["outer_only"] is True
            observed_depths.append(aw_mod._get_thread_held_locks()[canonical_key])
        observed_depths.append(aw_mod._get_thread_held_locks()[canonical_key])

    assert observed_depths == [1, 2, 3, 4, 3, 2, 1]
    assert canonical_key not in aw_mod._get_thread_held_locks()
    assert canonical_key not in aw_mod._get_thread_toml_buffers()
    # Only 1 additional OS lock acquisition and fd open for the entire 4-level nested block
    assert os_lock_acquisitions == 2
    assert fd_opens == 2
    disk_text = cfg.read_text(encoding="utf-8")
    assert "inner_only = true" in disk_text
    assert "outer_only = true" in disk_text
    assert "z = 3" in disk_text

    # 5-6. Modifier raising an exception after inner update rolls back atomically, restores depth, and cleans buffers
    with pytest.raises(RuntimeError, match="modifier boom"):
        with aw_mod.locked_file_transaction(cfg, timeout=1.0):
            assert aw_mod._get_thread_held_locks()[canonical_key] == 1

            def _failing_mod(_data: dict[str, Any]) -> None:
                assert aw_mod._get_thread_held_locks()[canonical_key] == 2
                aw_mod.update_toml_transaction(
                    cfg, lambda inner: inner.update({"uncommitted_inner": True}), timeout=0.5
                )
                raise RuntimeError("modifier boom")

            aw_mod.update_toml_transaction(cfg, _failing_mod, timeout=0.5)

    assert canonical_key not in aw_mod._get_thread_held_locks()
    assert canonical_key not in aw_mod._get_thread_toml_buffers()
    assert "uncommitted_inner" not in cfg.read_text(encoding="utf-8")
    assert os_lock_acquisitions == 3
    after_err = aw_mod.update_toml_transaction(cfg, lambda d: d.update({"recovered": True}), timeout=1.0)
    assert after_err["recovered"] is True
    assert canonical_key not in aw_mod._get_thread_held_locks()
    assert os_lock_acquisitions == 4


def test_update_toml_transaction_competing_thread_waits_and_respects_timeout(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Issue #106: Competing thread waits for held transaction lock and respects timeout."""
    import buttress.utils.atomic_write as aw_mod

    cfg = tmp_path / "buttress.toml"
    cfg.write_text("x = 1\n", encoding="utf-8")

    competing_at_lock = threading.Event()
    competing_entered = threading.Event()
    orig_get_path_lock = aw_mod._get_path_lock

    def instrumented_get_path_lock(path: Path) -> threading.RLock:
        if threading.current_thread().name == "toml-competing-worker":
            competing_at_lock.set()
        return orig_get_path_lock(path)

    monkeypatch.setattr(aw_mod, "_get_path_lock", instrumented_get_path_lock)

    def _competing_worker() -> None:
        aw_mod.update_toml_transaction(cfg, lambda d: d.update({"from_thread": True}), timeout=5.0)
        competing_entered.set()

    worker = threading.Thread(target=_competing_worker, name="toml-competing-worker")
    with aw_mod.locked_file_transaction(cfg, timeout=5.0):
        aw_mod.update_toml_transaction(cfg, lambda d: d.update({"from_outer": True}), timeout=1.0)
        worker.start()
        assert competing_at_lock.wait(timeout=5.0)
        assert not competing_entered.wait(timeout=0.1)

    worker.join(timeout=5.0)
    assert not worker.is_alive()
    assert competing_entered.is_set()
    final_text = cfg.read_text(encoding="utf-8")
    assert "from_outer = true" in final_text
    assert "from_thread = true" in final_text


def _mp_toml_contender(
    cfg_path: Path,
    about_to_acquire_event: Any,
    timeout_error_event: Any,
    entered_event: Any,
) -> None:
    import buttress.utils.atomic_write as aw_mod

    orig_interprocess = aw_mod.interprocess_file_lock

    def signaled_interprocess_lock(lock_path: Path, timeout: float = 15.0, poll_interval: float = 0.02):
        about_to_acquire_event.set()
        return orig_interprocess(lock_path, timeout=timeout, poll_interval=poll_interval)

    aw_mod.interprocess_file_lock = signaled_interprocess_lock  # type: ignore[assignment]
    try:
        aw_mod.update_toml_transaction(cfg_path, lambda d: d.update({"p2": True}), timeout=0.15)
        entered_event.set()
    except TimeoutError:
        timeout_error_event.set()


def test_update_toml_transaction_retains_interprocess_exclusion(tmp_path: Path) -> None:
    """Issue #106: Independent processes remain mutually excluded on update_toml_transaction()."""
    from buttress.utils.atomic_write import locked_file_transaction, update_toml_transaction

    cfg = tmp_path / "buttress.toml"
    cfg.write_text("x = 1\n", encoding="utf-8")

    ctx = multiprocessing.get_context("spawn")
    p2_about_to_acquire = ctx.Event()
    p2_timed_out = ctx.Event()
    p2_entered = ctx.Event()

    p2 = ctx.Process(
        target=_mp_toml_contender,
        args=(cfg, p2_about_to_acquire, p2_timed_out, p2_entered),
    )

    with locked_file_transaction(cfg, timeout=5.0):
        # Same-thread nested update_toml_transaction succeeds while holding OS lock
        update_toml_transaction(cfg, lambda d: d.update({"p1": True}), timeout=1.0)
        p2.start()
        try:
            assert p2_about_to_acquire.wait(timeout=10.0)
            p2.join(timeout=10.0)
            assert p2.exitcode == 0
            assert p2_timed_out.is_set()
            assert not p2_entered.is_set()
        finally:
            if p2.is_alive():
                p2.terminate()
                p2.join(timeout=5.0)

    # Now that outer lock is released, a fresh update_toml_transaction succeeds
    res = update_toml_transaction(cfg, lambda d: d.update({"after": True}), timeout=2.0)
    assert res["p1"] is True
    assert res["after"] is True


def _mp_lock_holder(
    target: Path,
    log_file: Path,
    entered_event: Any,
    release_event: Any,
) -> None:
    from buttress.utils.atomic_write import locked_file_transaction

    with locked_file_transaction(target, timeout=10.0):
        with log_file.open("a", encoding="utf-8") as handle:
            handle.write("p1_enter\n")
        entered_event.set()
        if not release_event.wait(timeout=10.0):
            raise TimeoutError("Timed out waiting for release_event in lock holder")
        with log_file.open("a", encoding="utf-8") as handle:
            handle.write("p1_exit\n")


def _mp_lock_contender(
    target: Path,
    log_file: Path,
    about_to_acquire_event: Any,
    entered_event: Any,
) -> None:
    import buttress.utils.atomic_write as aw_mod

    orig_interprocess = aw_mod.interprocess_file_lock

    def signaled_interprocess_lock(lock_path: Path, timeout: float = 15.0, poll_interval: float = 0.02):
        about_to_acquire_event.set()
        return orig_interprocess(lock_path, timeout=timeout, poll_interval=poll_interval)

    aw_mod.interprocess_file_lock = signaled_interprocess_lock  # type: ignore[assignment]
    with aw_mod.locked_file_transaction(target, timeout=10.0):
        entered_event.set()
        with log_file.open("a", encoding="utf-8") as handle:
            handle.write("p2_enter\n")
            handle.write("p2_exit\n")


def test_interprocess_file_lock_serializes_across_independent_processes(tmp_path: Path) -> None:
    """Test D: Independent OS processes serialize via locked_file_transaction() using IPC events."""
    target = tmp_path / "shared_history.json"
    log_file = tmp_path / "order.log"

    ctx = multiprocessing.get_context("spawn")
    p1_entered = ctx.Event()
    p1_release = ctx.Event()
    p2_about_to_acquire = ctx.Event()
    p2_entered = ctx.Event()

    p1 = ctx.Process(
        target=_mp_lock_holder,
        args=(target, log_file, p1_entered, p1_release),
    )
    p2 = ctx.Process(
        target=_mp_lock_contender,
        args=(target, log_file, p2_about_to_acquire, p2_entered),
    )

    p1.start()
    try:
        assert p1_entered.wait(timeout=10.0)
        p2.start()
        try:
            # Wait until p2 is deterministically right before locked_file_transaction()
            assert p2_about_to_acquire.wait(timeout=10.0)
            assert not p2_entered.wait(timeout=0.15)
            assert p2.is_alive()
            assert log_file.read_text(encoding="utf-8").splitlines() == ["p1_enter"]

            p1_release.set()
            p1.join(timeout=10.0)
            p2.join(timeout=10.0)
            assert p1.exitcode == 0
            assert p2.exitcode == 0
            assert p2_entered.is_set()
        finally:
            if p2.is_alive():
                p2.terminate()
                p2.join(timeout=5.0)
    finally:
        if p1.is_alive():
            p1.terminate()
            p1.join(timeout=5.0)

    assert log_file.read_text(encoding="utf-8").splitlines() == [
        "p1_enter",
        "p1_exit",
        "p2_enter",
        "p2_exit",
    ]


def test_fork_while_holding_locked_file_transaction_does_not_bypass_lock(tmp_path: Path) -> None:
    """POSIX fork() while holding locked_file_transaction() must not let child bypass OS lock."""
    if not hasattr(os, "fork"):
        pytest.skip("POSIX fork() is unavailable on this platform.")

    from buttress.utils.atomic_write import locked_file_transaction

    target = tmp_path / "fork_history.json"
    log_file = tmp_path / "fork_order.log"
    child_ready_r, child_ready_w = os.pipe()
    child_entered_r, child_entered_w = os.pipe()
    pid: int | None = None

    try:
        with locked_file_transaction(target, timeout=10.0):
            with log_file.open("a", encoding="utf-8") as handle:
                handle.write("parent_enter\n")

            pid = os.fork()
            if pid == 0:
                try:
                    import buttress.utils.atomic_write as aw_mod

                    os.close(child_ready_r)
                    os.close(child_entered_r)
                    orig_interprocess = aw_mod.interprocess_file_lock

                    def child_signaled_interprocess(
                        lock_path: Path, timeout: float = 15.0, poll_interval: float = 0.02
                    ):
                        os.write(child_ready_w, b"1")
                        os.close(child_ready_w)
                        return orig_interprocess(lock_path, timeout=timeout, poll_interval=poll_interval)

                    aw_mod.interprocess_file_lock = child_signaled_interprocess  # type: ignore[assignment]
                    with locked_file_transaction(target, timeout=10.0):
                        with log_file.open("a", encoding="utf-8") as handle:
                            handle.write("child_enter\n")
                            handle.write("child_exit\n")
                        os.write(child_entered_w, b"1")
                        os.close(child_entered_w)
                    os._exit(0)
                except BaseException:
                    os._exit(1)

            os.close(child_ready_w)
            os.close(child_entered_w)
            child_ready_w = -1
            child_entered_w = -1

            ready_fds, _, _ = select.select([child_ready_r], [], [], 5.0)
            assert ready_fds == [child_ready_r]
            assert os.read(child_ready_r, 1) == b"1"

            # Child is right before locked_file_transaction(); it must stay blocked while parent holds lock
            entered_fds, _, _ = select.select([child_entered_r], [], [], 0.2)
            assert entered_fds == []
            assert log_file.read_text(encoding="utf-8").splitlines() == ["parent_enter"]

            with log_file.open("a", encoding="utf-8") as handle:
                handle.write("parent_exit\n")

        entered_fds, _, _ = select.select([child_entered_r], [], [], 10.0)
        assert entered_fds == [child_entered_r]
        assert os.read(child_entered_r, 1) == b"1"

        assert pid is not None
        _, status = os.waitpid(pid, 0)
        pid = None
        assert os.waitstatus_to_exitcode(status) == 0

        assert log_file.read_text(encoding="utf-8").splitlines() == [
            "parent_enter",
            "parent_exit",
            "child_enter",
            "child_exit",
        ]
    finally:
        if pid is not None and pid > 0:
            try:
                os.kill(pid, getattr(signal, "SIGKILL", signal.SIGTERM))
            except OSError:
                pass
            try:
                os.waitpid(pid, 0)
            except OSError:
                pass
        for fd in (child_ready_r, child_ready_w, child_entered_r, child_entered_w):
            if fd >= 0:
                try:
                    os.close(fd)
                except OSError:
                    pass


def test_fork_blocked_during_lock_descriptor_open_and_registration(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """POSIX fork() cannot proceed between os.open() and _ACTIVE_LOCK_FDS registration."""
    if not hasattr(os, "fork"):
        pytest.skip("POSIX fork() is unavailable on this platform.")

    import fcntl

    import buttress.utils.atomic_write as aw_mod

    target = tmp_path / "fork_reg_race.json"
    lock_path = target.with_suffix(target.suffix + ".lock").resolve()

    fd_opened = threading.Event()
    allow_registration_finish = threading.Event()
    worker_holds_lock = threading.Event()
    release_worker = threading.Event()
    about_to_fork = threading.Event()
    fork_completed = threading.Event()
    opened_fds: list[int] = []

    orig_os_open = aw_mod.os.open

    def paused_open(path: str | bytes | os.PathLike[str] | os.PathLike[bytes], flags: int, *args: Any) -> int:
        fd = orig_os_open(path, flags, *args)
        if os.fspath(path) == str(lock_path) and threading.current_thread().name == "open-worker":
            opened_fds.append(fd)
            fd_opened.set()
            assert allow_registration_finish.wait(timeout=10.0)
        return fd

    monkeypatch.setattr(aw_mod.os, "open", paused_open)

    worker_errors: list[BaseException] = []

    def lock_worker() -> None:
        try:
            with aw_mod.locked_file_transaction(target, timeout=10.0):
                worker_holds_lock.set()
                assert release_worker.wait(timeout=10.0)
        except BaseException as exc:
            worker_errors.append(exc)

    t_worker = threading.Thread(target=lock_worker, name="open-worker")
    child_result_r, child_result_w = os.pipe()
    child_pid: int | None = None

    try:
        t_worker.start()
        assert fd_opened.wait(timeout=5.0)
        assert len(opened_fds) == 1
        tracked_fd = opened_fds[0]

        def fork_worker() -> None:
            nonlocal child_pid
            about_to_fork.set()
            pid = os.fork()
            if pid == 0:
                try:
                    os.close(child_result_r)
                    try:
                        os.fstat(tracked_fd)
                        fd_closed = False
                    except OSError as exc:
                        fd_closed = exc.errno == errno.EBADF
                    status_byte = b"1" if (fd_closed and len(aw_mod._ACTIVE_LOCK_FDS) == 0) else b"0"
                    os.write(child_result_w, status_byte)
                    os.close(child_result_w)
                    os._exit(0)
                except BaseException:
                    os._exit(1)
            child_pid = pid
            fork_completed.set()

        t_fork = threading.Thread(target=fork_worker, name="fork-worker")
        t_fork.start()
        assert about_to_fork.wait(timeout=5.0)

        # Fork must remain blocked in _before_fork() while open+registration holds _REGISTRY_LOCK
        assert not fork_completed.wait(timeout=0.15)

        allow_registration_finish.set()
        assert fork_completed.wait(timeout=5.0)
        assert worker_holds_lock.wait(timeout=5.0)
        t_fork.join(timeout=5.0)
        assert not t_fork.is_alive()

        os.close(child_result_w)
        child_result_w = -1
        ready_fds, _, _ = select.select([child_result_r], [], [], 5.0)
        assert ready_fds == [child_result_r]
        assert os.read(child_result_r, 1) == b"1"

        assert child_pid is not None
        _, status = os.waitpid(child_pid, 0)
        child_pid = None
        assert os.waitstatus_to_exitcode(status) == 0

        # Parent still holds the OS lock while t_worker is inside locked_file_transaction()
        probe_fd = orig_os_open(str(lock_path), os.O_CREAT | os.O_RDWR)
        try:
            with pytest.raises(BlockingIOError):
                fcntl.flock(probe_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        finally:
            os.close(probe_fd)

        release_worker.set()
        t_worker.join(timeout=5.0)
        assert not t_worker.is_alive()
        assert worker_errors == []

        # After parent releases, lock can be acquired normally
        probe_fd = orig_os_open(str(lock_path), os.O_CREAT | os.O_RDWR)
        try:
            fcntl.flock(probe_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            fcntl.flock(probe_fd, fcntl.LOCK_UN)
        finally:
            os.close(probe_fd)
    finally:
        allow_registration_finish.set()
        release_worker.set()
        if child_pid is not None and child_pid > 0:
            try:
                os.kill(child_pid, getattr(signal, "SIGKILL", signal.SIGTERM))
            except OSError:
                pass
            try:
                os.waitpid(child_pid, 0)
            except OSError:
                pass
        for fd in (child_result_r, child_result_w):
            if fd >= 0:
                try:
                    os.close(fd)
                except OSError:
                    pass
        if t_worker.is_alive():
            t_worker.join(timeout=5.0)


def test_rollback_fails_closed_on_corrupted_history_hash_parity(temp_project: Path) -> None:
    """Test G: Corrupted persisted history with missing file_hashes_after entry fails closed."""
    target = temp_project / "app.py"
    mgr = TransactionManager(project_root=temp_project)
    record = _apply_test_transaction(temp_project)

    # Simulate subsequent user edit that would have been clobbered if parity wasn't checked
    target.write_text("def main():\n    return 999  # user work\n", encoding="utf-8")
    user_bytes = target.read_bytes()

    corrupted_payload = json.loads(mgr.history_file.read_text(encoding="utf-8"))
    corrupted_payload["transactions"][0]["file_hashes_after"].pop("app.py")
    corrupted_text = json.dumps(corrupted_payload, indent=2)
    mgr.history_file.write_text(corrupted_text, encoding="utf-8")

    with pytest.raises(RemediationTransactionError, match="Corrupt transaction entry.*path-set mismatch"):
        mgr.rollback_transaction(record.tx_id)

    assert target.read_bytes() == user_bytes
    assert mgr.history_file.read_text(encoding="utf-8") == corrupted_text
    assert Path(record.backup_path).is_dir()


def test_rollback_defensive_check_rejects_inconsistent_in_memory_record(
    temp_project: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Defensive rollback validation rejects inconsistent modified_files/file_hashes_after even in memory."""
    target = temp_project / "app.py"
    mgr = TransactionManager(project_root=temp_project)
    record = _apply_test_transaction(temp_project)
    modified_bytes = target.read_bytes()

    mismatched = TransactionRecord(
        tx_id=record.tx_id,
        timestamp=record.timestamp,
        scope=record.scope,
        applied_proposals=record.applied_proposals,
        modified_files=["app.py"],
        file_hashes_before=record.file_hashes_before,
        file_hashes_after={},
        backup_path=record.backup_path,
        rolled_back=False,
    )
    monkeypatch.setattr(mgr, "get_transaction", lambda _tx_id: mismatched)

    with pytest.raises(RemediationTransactionError, match="inconsistent path/hash metadata"):
        mgr.rollback_transaction(record.tx_id)

    assert target.read_bytes() == modified_bytes
    assert Path(record.backup_path).is_dir()


def test_revert_rollback_paths_reports_missing_pre_rollback_snapshot_as_failure(
    temp_project: Path,
) -> None:
    """Compensating recovery must never silently skip a restored path missing from pre_rollback_contents."""
    mgr = TransactionManager(project_root=temp_project)
    app_path = (temp_project / "app.py").resolve()
    reverted, failed = mgr._revert_rollback_paths([app_path], {})

    assert reverted == []
    assert failed == ["app.py"]


