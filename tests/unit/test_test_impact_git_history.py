"""Git-backed regressions for test impact across deleted and renamed modules."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from buttress.application.test_impact_service import TestImpactResult, TestImpactService
from buttress.configuration.models import ButtressConfig
from buttress.infrastructure.vcs.git_adapter import GitAdapter, GitFileChange

_COAUTHOR = "Co-authored-by: copilot-swe-agent[bot] <198982749+Copilot@users.noreply.github.com>"


def _git(repo: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout.strip()


def _write(repo: Path, relative_path: str, content: str) -> Path:
    path = repo / relative_path
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return path


def _commit(repo: Path, message: str) -> str:
    _git(repo, "add", "-A")
    _git(repo, "commit", "-m", message, "-m", _COAUTHOR)
    return _git(repo, "rev-parse", "HEAD")


def _initialize_repo(repo: Path) -> None:
    _git(repo, "init", "-q")
    _git(repo, "config", "user.name", "Buttress tests")
    _git(repo, "config", "user.email", "buttress-tests@example.invalid")
    _git(repo, "config", "commit.gpgsign", "false")
    _write(repo, "src/demo/__init__.py", "")


def _test_file(repo: Path, name: str, module: str) -> Path:
    return _write(repo, f"tests/test_{name}.py", f"from {module} import VALUE\n")


def _analyze(repo: Path, base_ref: str) -> TestImpactResult:
    return TestImpactService().compute_affected_tests(
        repo_dir=repo,
        base_ref=base_ref,
        head_ref="HEAD",
        config=ButtressConfig(source_roots=["src"], project_packages=["demo"]),
        include_uncommitted=False,
    )


def _analyze_with_uncommitted_changes(
    repo: Path, config: ButtressConfig | None = None
) -> TestImpactResult:
    return TestImpactService().compute_affected_tests(
        repo_dir=repo,
        base_ref="HEAD",
        head_ref="HEAD",
        config=config or ButtressConfig(source_roots=["src"], project_packages=["demo"]),
    )


def test_uncommitted_rename_selects_test_importing_old_module_identity(
    tmp_path: Path,
) -> None:
    _initialize_repo(tmp_path)
    old_module = _write(tmp_path, "src/demo/legacy.py", "VALUE = 1\n")
    old_test = _test_file(tmp_path, "legacy", "demo.legacy")
    _commit(tmp_path, "add legacy module and test")

    new_module = tmp_path / "src/demo/modern.py"
    _git(
        tmp_path,
        "mv",
        old_module.relative_to(tmp_path).as_posix(),
        new_module.relative_to(tmp_path).as_posix(),
    )

    changes = GitAdapter().get_uncommitted_file_changes(tmp_path)
    assert changes == [GitFileChange("R", old_module, new_module)]
    assert GitAdapter().get_uncommitted_changes(tmp_path) == [old_module, new_module]

    result = _analyze_with_uncommitted_changes(tmp_path)

    assert result.changed_files == [old_module, new_module]
    assert result.changed_modules == {"demo.legacy", "demo.modern"}
    assert result.affected_test_files == [old_test]


def test_uncommitted_rename_selects_tests_importing_old_and_new_identities(
    tmp_path: Path,
) -> None:
    _initialize_repo(tmp_path)
    old_module = _write(tmp_path, "src/demo/legacy.py", "VALUE = 1\n")
    old_test = _test_file(tmp_path, "legacy", "demo.legacy")
    new_test = _test_file(tmp_path, "modern", "demo.modern")
    _commit(tmp_path, "add legacy module and dependent tests")

    new_module = tmp_path / "src/demo/modern.py"
    _git(
        tmp_path,
        "mv",
        old_module.relative_to(tmp_path).as_posix(),
        new_module.relative_to(tmp_path).as_posix(),
    )

    result = _analyze_with_uncommitted_changes(tmp_path)

    assert result.changed_files == [old_module, new_module]
    assert result.affected_test_files == [old_test, new_test]


def test_uncommitted_deletion_selects_dependent_test(tmp_path: Path) -> None:
    _initialize_repo(tmp_path)
    old_module = _write(tmp_path, "src/demo/legacy.py", "VALUE = 1\n")
    dependent_test = _test_file(tmp_path, "legacy", "demo.legacy")
    _commit(tmp_path, "add legacy module and test")
    old_module.unlink()

    changes = GitAdapter().get_uncommitted_file_changes(tmp_path)
    assert changes == [GitFileChange("D", old_module, None)]

    result = _analyze_with_uncommitted_changes(tmp_path)

    assert result.changed_files == [old_module]
    assert result.affected_test_files == [dependent_test]


def test_uncommitted_modification_selects_only_dependent_test(tmp_path: Path) -> None:
    _initialize_repo(tmp_path)
    module = _write(tmp_path, "src/demo/service.py", "VALUE = 1\n")
    dependent_test = _test_file(tmp_path, "service", "demo.service")
    unrelated_test = _test_file(tmp_path, "unrelated", "demo.other")
    _commit(tmp_path, "add service and tests")
    module.write_text("VALUE = 2\n", encoding="utf-8")

    changes = GitAdapter().get_uncommitted_file_changes(tmp_path)
    assert changes == [GitFileChange("M", None, module)]

    result = _analyze_with_uncommitted_changes(tmp_path)

    assert result.changed_files == [module]
    assert result.affected_test_files == [dependent_test]
    assert unrelated_test not in result.affected_test_files


def test_uncommitted_rename_with_windows_valid_spaces_and_arrow(
    tmp_path: Path,
) -> None:
    _initialize_repo(tmp_path)
    default_source = tmp_path / "src"
    source_name = "src with spaces \u2192 arrow"
    source_root = tmp_path / source_name
    default_source.rename(source_root)
    old_module = _write(tmp_path, f'{source_name}/demo/legacy.py', "VALUE = 1\n")
    dependent_test = _test_file(tmp_path, "legacy", "demo.legacy")
    _commit(tmp_path, "add source with unusual path and test")

    new_module = source_root / "demo/modern.py"
    _git(
        tmp_path,
        "mv",
        old_module.relative_to(tmp_path).as_posix(),
        new_module.relative_to(tmp_path).as_posix(),
    )

    changes = GitAdapter().get_uncommitted_file_changes(tmp_path)
    assert changes == [GitFileChange("R", old_module, new_module)]

    config = ButtressConfig(source_roots=[source_name], project_packages=["demo"])
    result = _analyze_with_uncommitted_changes(tmp_path, config)

    assert result.changed_files == [old_module, new_module]
    assert result.affected_test_files == [dependent_test]


def test_deleted_module_selects_the_test_that_imported_it(tmp_path: Path) -> None:
    _initialize_repo(tmp_path)
    _write(tmp_path, "src/demo/legacy.py", "VALUE = 1\n")
    test_file = _test_file(tmp_path, "legacy", "demo.legacy")
    base = _commit(tmp_path, "add legacy module and test")

    (tmp_path / "src/demo/legacy.py").unlink()
    _commit(tmp_path, "delete legacy module")

    result = _analyze(tmp_path, base)

    assert result.affected_test_files == [test_file]
    assert result.changed_modules == {"demo.legacy"}


def test_deleted_last_module_uses_source_roots_from_the_previous_revision(
    tmp_path: Path,
) -> None:
    _initialize_repo(tmp_path)
    _write(tmp_path, "src/demo/legacy.py", "VALUE = 1\n")
    test_file = _test_file(tmp_path, "legacy", "demo.legacy")
    base = _commit(tmp_path, "add source root and test")

    (tmp_path / "src/demo/legacy.py").unlink()
    (tmp_path / "src/demo/__init__.py").unlink()
    (tmp_path / "src/demo").rmdir()
    (tmp_path / "src").rmdir()
    _commit(tmp_path, "remove final source root")

    result = TestImpactService().compute_affected_tests(
        repo_dir=tmp_path,
        base_ref=base,
        head_ref="HEAD",
        config=ButtressConfig(project_packages=["demo"]),
        include_uncommitted=False,
    )

    assert result.affected_test_files == [test_file]


def test_deleted_module_selects_every_dependent_test(tmp_path: Path) -> None:
    _initialize_repo(tmp_path)
    _write(tmp_path, "src/demo/legacy.py", "VALUE = 1\n")
    first_test = _test_file(tmp_path, "first", "demo.legacy")
    second_test = _test_file(tmp_path, "second", "demo.legacy")
    base = _commit(tmp_path, "add legacy module and dependent tests")

    (tmp_path / "src/demo/legacy.py").unlink()
    _commit(tmp_path, "delete legacy module")

    result = _analyze(tmp_path, base)

    assert result.affected_test_files == [first_test, second_test]


@pytest.mark.parametrize("substantial_edit", [False, True], ids=["detected-rename", "no-rename-metadata"])
def test_renamed_module_selects_tests_using_old_and_new_paths(
    tmp_path: Path, substantial_edit: bool
) -> None:
    _initialize_repo(tmp_path)
    _write(tmp_path, "src/demo/legacy.py", "VALUE = 1\n")
    old_test = _test_file(tmp_path, "legacy", "demo.legacy")
    new_test = _test_file(tmp_path, "modern", "demo.modern")
    base = _commit(tmp_path, "add legacy module and tests")

    old_path = tmp_path / "src/demo/legacy.py"
    new_path = tmp_path / "src/demo/modern.py"
    old_path.rename(new_path)
    if substantial_edit:
        new_path.write_text(
            "def calculate():\n" + "".join(f"    value_{i} = {i}\n" for i in range(40)),
            encoding="utf-8",
        )
    _commit(tmp_path, "rename source module")

    changes = GitAdapter().get_changed_file_changes(tmp_path, base, "HEAD")
    if substantial_edit:
        assert {change.status for change in changes} == {"A", "D"}
    else:
        assert len(changes) == 1
        assert changes[0].status.startswith("R")

    result = _analyze(tmp_path, base)

    assert result.affected_test_files == [old_test, new_test]
    assert result.changed_modules == {"demo.legacy", "demo.modern"}


def test_unavailable_previous_dependency_graph_selects_all_tests(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _initialize_repo(tmp_path)
    _write(tmp_path, "src/demo/legacy.py", "VALUE = 1\n")
    first_test = _test_file(tmp_path, "first", "demo.legacy")
    second_test = _test_file(tmp_path, "second", "demo.other")
    base = _commit(tmp_path, "add source and tests")

    (tmp_path / "src/demo/legacy.py").unlink()
    _commit(tmp_path, "delete source")
    monkeypatch.setattr(
        "buttress.application.test_impact_service.scan_git_revision",
        lambda *args, **kwargs: None,
    )

    result = _analyze(tmp_path, base)

    assert result.is_full_run_required is True
    assert result.affected_test_files == [first_test, second_test]
    assert "Cannot analyze previous Git revision" in result.reason


def test_deleted_module_with_no_dependent_tests_does_not_force_full_run(
    tmp_path: Path,
) -> None:
    _initialize_repo(tmp_path)
    _write(tmp_path, "src/demo/unused.py", "VALUE = 1\n")
    test_file = _test_file(tmp_path, "unrelated", "demo.other")
    base = _commit(tmp_path, "add unused module and unrelated test")

    (tmp_path / "src/demo/unused.py").unlink()
    _commit(tmp_path, "delete unused module")

    result = _analyze(tmp_path, base)

    assert result.affected_test_files == []
    assert result.is_full_run_required is False
    assert test_file.exists()


def test_modified_module_still_selects_only_its_dependent_test(tmp_path: Path) -> None:
    _initialize_repo(tmp_path)
    module = _write(tmp_path, "src/demo/service.py", "VALUE = 1\n")
    dependent_test = _test_file(tmp_path, "service", "demo.service")
    unrelated_test = _test_file(tmp_path, "unrelated", "demo.other")
    base = _commit(tmp_path, "add service and tests")

    module.write_text("VALUE = 2\n", encoding="utf-8")
    _commit(tmp_path, "modify service")

    result = _analyze(tmp_path, base)

    assert result.affected_test_files == [dependent_test]
    assert result.changed_modules == {"demo.service"}
    assert unrelated_test not in result.affected_test_files


def test_added_module_selects_existing_test_that_imports_it(tmp_path: Path) -> None:
    _initialize_repo(tmp_path)
    dependent_test = _test_file(tmp_path, "new_module", "demo.new_module")
    unrelated_test = _test_file(tmp_path, "unrelated", "demo.other")
    base = _commit(tmp_path, "add tests before module")

    _write(tmp_path, "src/demo/new_module.py", "VALUE = 1\n")
    _commit(tmp_path, "add imported module")

    result = _analyze(tmp_path, base)

    assert result.affected_test_files == [dependent_test]
    assert result.changed_modules == {"demo.new_module"}
    assert unrelated_test not in result.affected_test_files


def test_successful_empty_diff_selects_no_tests(tmp_path: Path) -> None:
    _initialize_repo(tmp_path)
    test_file = _test_file(tmp_path, "unrelated", "demo.other")
    revision = _commit(tmp_path, "add test")

    result = _analyze(tmp_path, revision)

    assert result.affected_test_files == []
    assert result.is_full_run_required is False
    assert test_file.exists()


def test_failed_git_comparison_still_selects_all_tests(tmp_path: Path) -> None:
    _initialize_repo(tmp_path)
    first_test = _test_file(tmp_path, "first", "demo.first")
    second_test = _test_file(tmp_path, "second", "demo.second")
    _commit(tmp_path, "add tests")

    result = _analyze(tmp_path, "missing-base-reference")

    assert result.is_full_run_required is True
    assert result.affected_test_files == [first_test, second_test]
    assert "Git comparison failed" in result.reason
