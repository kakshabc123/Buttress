"""Unit tests for transaction safety, stale preview rejection, backups, and rollback."""

import hashlib
import os
from pathlib import Path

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


