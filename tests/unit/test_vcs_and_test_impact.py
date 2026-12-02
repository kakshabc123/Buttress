"""Unit tests for Git VCS adapter and Test Impact Analysis (Milestone 11)."""

import subprocess
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from buttress.application.test_impact_service import TestImpactResult, TestImpactService
from buttress.domain.exceptions import VcsError
from buttress.domain.graph import DependencyGraph
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import (
    Module,
    ModuleId,
    Project,
    SourceFile,
    SourceLocation,
)
from buttress.infrastructure.vcs.git_adapter import GitAdapter, GitFileChange
from buttress.integrations.pytest_plugin import (
    pytest_addoption,
    pytest_collection_modifyitems,
)


class TestGitAdapter:
    def test_is_git_repository_true(self) -> None:
        adapter = GitAdapter()
        assert adapter.is_git_repository(Path.cwd()) is True

    def test_is_git_repository_false(self, tmp_path: Path) -> None:
        adapter = GitAdapter()
        assert adapter.is_git_repository(tmp_path) is False

    def test_get_head_commit(self) -> None:
        adapter = GitAdapter()
        head = adapter.get_head_commit(Path.cwd())
        assert len(head) == 40
        assert all(c in "0123456789abcdefABCDEF" for c in head)

    def test_run_git_requests_utf8_decoding_for_unicode_output(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        output = "src/demo/café.py\0"
        run_git = MagicMock(
            return_value=subprocess.CompletedProcess(
                args=["git", "status"], returncode=0, stdout=output, stderr=""
            )
        )
        monkeypatch.setattr("buttress.infrastructure.vcs.git_adapter.subprocess.run", run_git)

        assert GitAdapter()._run_git(tmp_path, ["status"], strip_output=False) == output
        assert run_git.call_args.kwargs["encoding"] == "utf-8"

    def test_get_changed_files_raises_when_both_diff_strategies_fail(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        adapter = GitAdapter()
        run_git = MagicMock(
            side_effect=[
                VcsError("git diff", "unknown revision"),
                VcsError("git diff", "invalid comparison"),
            ]
        )
        monkeypatch.setattr(adapter, "_run_git", run_git)

        with pytest.raises(VcsError, match="invalid comparison"):
            adapter.get_changed_files(tmp_path, "missing-base", "HEAD")

        assert run_git.call_count == 2

    def test_get_changed_files_returns_empty_for_successful_empty_diff(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        adapter = GitAdapter()
        run_git = MagicMock(return_value="")
        monkeypatch.setattr(adapter, "_run_git", run_git)

        assert adapter.get_changed_files(tmp_path, "HEAD", "HEAD") == []
        run_git.assert_called_once()

    def test_get_uncommitted_file_changes_propagates_status_failure(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        adapter = GitAdapter()
        error = VcsError("git status --porcelain -z", "permission denied")
        monkeypatch.setattr(adapter, "_run_git", MagicMock(side_effect=error))

        with pytest.raises(
            VcsError, match="git status --porcelain -z.*permission denied"
        ):
            adapter.get_uncommitted_file_changes(tmp_path)

    def test_get_uncommitted_file_changes_returns_empty_for_clean_repository(
        self, tmp_path: Path
    ) -> None:
        subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)

        assert GitAdapter().get_uncommitted_file_changes(tmp_path) == []

    def test_parse_uncommitted_rename_preserves_quoted_arrow_and_trailing_space_paths(
        self, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        def preserve_path(path: Path, strict: bool = False) -> Path:
            return path

        monkeypatch.setattr(Path, "resolve", preserve_path)
        repo_root = Path("repository")
        new_name = 'src/demo/new "quoted" -> module.py '
        old_name = 'src/demo/old "quoted" -> module.py '

        changes = GitAdapter._parse_uncommitted_changes(
            f"R  {new_name}\0{old_name}\0", repo_root
        )

        assert changes == [
            GitFileChange("R", repo_root / old_name, repo_root / new_name)
        ]

    def test_map_files_to_modules(self, tmp_path: Path) -> None:
        adapter = GitAdapter()
        file_path = tmp_path / "src" / "myapp" / "core.py"
        s_file = SourceFile(
            path=file_path,
            relative_path=Path("myapp/core.py"),
            module_id=ModuleId("myapp.core"),
            source_root=tmp_path / "src",
            is_package_init=False,
        )
        mod = Module(id=ModuleId("myapp.core"), source_files=(s_file,))
        project = Project(
            root_path=tmp_path,
            source_roots=(tmp_path / "src",),
            modules={"myapp.core": mod},
        )

        # Matching file
        mods = adapter.map_files_to_modules([file_path], project)
        assert mods == {"myapp.core"}

        # Unrelated file
        unrelated = adapter.map_files_to_modules([tmp_path / "README.md"], project)
        assert unrelated == set()

    def test_get_changed_file_changes_resolves_nested_repo_dir_against_git_root(
        self, tmp_path: Path
    ) -> None:
        subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
        subprocess.run(["git", "config", "user.name", "Buttress tests"], cwd=tmp_path, check=True)
        subprocess.run(
            ["git", "config", "user.email", "buttress-tests@example.invalid"],
            cwd=tmp_path,
            check=True,
        )
        subprocess.run(["git", "config", "commit.gpgsign", "false"], cwd=tmp_path, check=True)

        subproj = tmp_path / "subproj"
        mod_file = subproj / "src" / "pkg" / "a.py"
        mod_file.parent.mkdir(parents=True, exist_ok=True)
        mod_file.write_text("VALUE = 1\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
        subprocess.run(["git", "commit", "-m", "initial"], cwd=tmp_path, check=True)

        mod_file.write_text("VALUE = 2\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
        subprocess.run(["git", "commit", "-m", "update a.py"], cwd=tmp_path, check=True)

        adapter = GitAdapter()
        changes = adapter.get_changed_file_changes(subproj, base_ref="HEAD~1", head_ref="HEAD")
        assert changes == [GitFileChange("M", None, mod_file.resolve())]
        assert changes[0].new_path is not None and changes[0].new_path.exists()

    def test_get_uncommitted_file_changes_resolves_nested_repo_dir_against_git_root(
        self, tmp_path: Path
    ) -> None:
        subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
        subprocess.run(["git", "config", "user.name", "Buttress tests"], cwd=tmp_path, check=True)
        subprocess.run(
            ["git", "config", "user.email", "buttress-tests@example.invalid"],
            cwd=tmp_path,
            check=True,
        )
        subprocess.run(["git", "config", "commit.gpgsign", "false"], cwd=tmp_path, check=True)

        subproj = tmp_path / "subproj"
        mod_file = subproj / "src" / "pkg" / "a.py"
        mod_file.parent.mkdir(parents=True, exist_ok=True)
        mod_file.write_text("VALUE = 1\n", encoding="utf-8")
        subprocess.run(["git", "add", "-A"], cwd=tmp_path, check=True)
        subprocess.run(["git", "commit", "-m", "initial"], cwd=tmp_path, check=True)

        mod_file.write_text("VALUE = 2\n", encoding="utf-8")
        untracked = subproj / "src" / "pkg" / "b.py"
        untracked.write_text("OTHER = 1\n", encoding="utf-8")

        adapter = GitAdapter()
        changes = adapter.get_uncommitted_file_changes(subproj)
        assert changes == [
            GitFileChange("M", None, mod_file.resolve()),
            GitFileChange("A", None, untracked.resolve()),
        ]
        assert all(c.new_path is not None and c.new_path.exists() for c in changes)

        s_file = SourceFile(
            path=mod_file.resolve(),
            relative_path=Path("pkg/a.py"),
            module_id=ModuleId("pkg.a"),
            source_root=(subproj / "src").resolve(),
            is_package_init=False,
        )
        project = Project(
            root_path=subproj.resolve(),
            source_roots=((subproj / "src").resolve(),),
            modules={"pkg.a": Module(id=ModuleId("pkg.a"), source_files=(s_file,))},
        )
        assert adapter.map_files_to_modules(adapter.get_uncommitted_changes(subproj), project) == {
            "pkg.a"
        }


class TestTestImpactService:
    def test_non_git_repo_fallback(self, tmp_path: Path) -> None:
        service = TestImpactService()
        tests_dir = tmp_path / "tests"
        tests_dir.mkdir()
        t1 = tests_dir / "test_a.py"
        t1.write_text("def test_ok(): pass\n", encoding="utf-8")

        result = service.compute_affected_tests(repo_dir=tmp_path)
        assert result.is_full_run_required is True
        assert t1 in result.affected_test_files
        assert "not a Git working tree" in result.reason

    def test_failed_git_comparison_falls_back_to_all_tests(self, tmp_path: Path) -> None:
        mock_git = MagicMock()
        mock_git.is_git_repository.return_value = True
        mock_git.get_changed_file_changes.side_effect = VcsError(
            "git diff", "unknown revision: missing-base"
        )

        tests_dir = tmp_path / "tests"
        tests_dir.mkdir()
        test_files = [tests_dir / "test_a.py", tests_dir / "test_b.py"]
        for test_file in test_files:
            test_file.write_text("def test_ok(): pass\n", encoding="utf-8")

        result = TestImpactService(git_adapter=mock_git).compute_affected_tests(
            repo_dir=tmp_path,
            base_ref="missing-base",
        )

        assert result.is_full_run_required is True
        assert result.affected_test_files == test_files
        assert "Git comparison failed" in result.reason
        assert "running all tests conservatively" in result.reason
        mock_git.get_uncommitted_file_changes.assert_not_called()

    def test_failed_git_status_falls_back_to_all_tests(self, tmp_path: Path) -> None:
        mock_git = MagicMock()
        mock_git.is_git_repository.return_value = True
        mock_git.get_changed_file_changes.return_value = []
        mock_git.get_uncommitted_file_changes.side_effect = VcsError(
            "git status --porcelain -z", "permission denied"
        )

        tests_dir = tmp_path / "tests"
        tests_dir.mkdir()
        test_files = [tests_dir / "test_a.py", tests_dir / "test_b.py"]
        for test_file in test_files:
            test_file.write_text("def test_ok(): pass\n", encoding="utf-8")

        result = TestImpactService(git_adapter=mock_git).compute_affected_tests(
            repo_dir=tmp_path,
        )

        assert result.is_full_run_required is True
        assert result.affected_test_files == test_files
        assert result.changed_files == []
        assert "Git status failed" in result.reason
        assert "permission denied" in result.reason

    def test_successful_empty_diff_keeps_no_tests_selected(self, tmp_path: Path) -> None:
        mock_git = MagicMock()
        mock_git.is_git_repository.return_value = True
        mock_git.get_changed_file_changes.return_value = []
        mock_git.get_uncommitted_file_changes.return_value = []

        tests_dir = tmp_path / "tests"
        tests_dir.mkdir()
        (tests_dir / "test_a.py").write_text("def test_ok(): pass\n", encoding="utf-8")

        result = TestImpactService(git_adapter=mock_git).compute_affected_tests(
            repo_dir=tmp_path
        )

        assert result.is_full_run_required is False
        assert result.affected_test_files == []
        assert result.reason == "Zero modified files detected across revisions."

    def test_core_config_change_triggers_full_run(self, tmp_path: Path) -> None:
        mock_git = MagicMock()
        mock_git.is_git_repository.return_value = True
        mock_git.get_changed_file_changes.return_value = [
            GitFileChange("M", None, tmp_path / "buttress.toml")
        ]
        mock_git.get_uncommitted_file_changes.return_value = []

        tests_dir = tmp_path / "tests"
        tests_dir.mkdir()
        t1 = tests_dir / "test_a.py"
        t1.write_text("def test_ok(): pass\n", encoding="utf-8")

        service = TestImpactService(git_adapter=mock_git)
        result = service.compute_affected_tests(repo_dir=tmp_path)
        assert result.is_full_run_required is True
        assert t1 in result.affected_test_files
        assert "buttress.toml" in result.reason

    def test_targeted_test_selection(self, tmp_path: Path) -> None:
        mock_git = MagicMock()
        mock_git.is_git_repository.return_value = True

        src_service = tmp_path / "src" / "service.py"
        mock_git.get_changed_file_changes.return_value = [
            GitFileChange("M", None, src_service)
        ]
        mock_git.get_uncommitted_file_changes.return_value = []

        tests_dir = tmp_path / "tests"
        tests_dir.mkdir()
        test_service = tests_dir / "test_service.py"
        test_other = tests_dir / "test_other.py"
        test_service.write_text("import service\n", encoding="utf-8")
        test_other.write_text("x = 1\n", encoding="utf-8")

        # Mock scanner to return graph: test_service -> service
        mock_scanner = MagicMock()
        loc = SourceLocation(test_service, 1, 0)
        stmt = ImportStatement("test_service", "service", loc, ImportKind.DIRECT)
        mock_graph = DependencyGraph.from_import_statements([stmt])

        mod_service = Module(ModuleId("service"), source_files=(SourceFile(src_service, Path("service.py"), ModuleId("service"), tmp_path / "src", False),))
        mod_test_service = Module(ModuleId("test_service"), source_files=(SourceFile(test_service, Path("test_service.py"), ModuleId("test_service"), tests_dir, False),))
        mod_test_other = Module(ModuleId("test_other"), source_files=(SourceFile(test_other, Path("test_other.py"), ModuleId("test_other"), tests_dir, False),))

        mock_project = Project(
            root_path=tmp_path,
            source_roots=(tmp_path / "src", tests_dir),
            modules={
                "service": mod_service,
                "test_service": mod_test_service,
                "test_other": mod_test_other,
            },
        )
        mock_scan_res = MagicMock()
        mock_scan_res.graph = mock_graph
        mock_scan_res.project = mock_project
        mock_scanner.scan.return_value = mock_scan_res

        service = TestImpactService(git_adapter=mock_git, scanner=mock_scanner)
        result = service.compute_affected_tests(repo_dir=tmp_path)

        assert not result.is_full_run_required
        assert test_service in result.affected_test_files
        assert test_other not in result.affected_test_files

    def test_src_layout_discovers_source_roots_when_config_omits_them(self, tmp_path: Path) -> None:
        src_pkg = tmp_path / "src" / "myapp"
        src_pkg.mkdir(parents=True)
        (src_pkg / "__init__.py").write_text("", encoding="utf-8")
        core_file = src_pkg / "core.py"
        core_file.write_text("VALUE = 1\n", encoding="utf-8")

        tests_dir = tmp_path / "tests"
        tests_dir.mkdir()
        t_core = tests_dir / "core_test.py"
        t_core.write_text("from myapp.core import VALUE\n\ndef test_val(): assert VALUE == 1\n", encoding="utf-8")
        t_other = tests_dir / "test_unrelated.py"
        t_other.write_text("def test_other(): assert True\n", encoding="utf-8")

        mock_git = MagicMock()
        mock_git.is_git_repository.return_value = True
        mock_git.get_changed_file_changes.return_value = [
            GitFileChange("M", None, core_file)
        ]
        mock_git.get_uncommitted_file_changes.return_value = []

        service = TestImpactService(git_adapter=mock_git)
        result = service.compute_affected_tests(repo_dir=tmp_path, config=None)
        assert not result.is_full_run_required
        assert t_core in result.affected_test_files
        assert t_other not in result.affected_test_files

    def test_cli_test_all_includes_suffix_test_files(self, tmp_path: Path) -> None:
        from click.testing import CliRunner

        from buttress.application.context import ApplicationContext
        from buttress.cli.commands.test_cmd import test_cmd

        tests_dir = tmp_path / "tests"
        tests_dir.mkdir()
        (tests_dir / "test_alpha.py").write_text("def test_a(): pass\n", encoding="utf-8")
        (tests_dir / "beta_test.py").write_text("def test_b(): pass\n", encoding="utf-8")

        runner = CliRunner()
        res = runner.invoke(test_cmd, ["--all"], obj=ApplicationContext(project_root=tmp_path))
        assert res.exit_code == 0
        assert "test_alpha.py" in res.output
        assert "beta_test.py" in res.output

    def test_cli_runs_all_tests_when_git_comparison_fails(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        from click.testing import CliRunner

        from buttress.application.context import ApplicationContext
        from buttress.cli.commands.test_cmd import test_cmd

        tests_dir = tmp_path / "tests"
        tests_dir.mkdir()
        (tests_dir / "test_a.py").write_text("def test_a(): pass\n", encoding="utf-8")
        (tests_dir / "test_b.py").write_text("def test_b(): pass\n", encoding="utf-8")

        mock_git = MagicMock()
        mock_git.is_git_repository.return_value = True
        mock_git.get_changed_file_changes.side_effect = VcsError(
            "git diff", "unknown revision"
        )
        service = TestImpactService(git_adapter=mock_git)
        run_pytest = MagicMock()
        run_pytest.return_value.returncode = 0
        service_factory = MagicMock(return_value=service)
        service_factory.discover_test_files = TestImpactService.discover_test_files
        monkeypatch.setattr(
            "buttress.cli.commands.test_cmd.TestImpactService", service_factory
        )
        monkeypatch.setattr(
            "buttress.cli.commands.test_cmd.resolve_project_configuration",
            lambda _ctx: (None, None),
        )
        monkeypatch.setattr("buttress.cli.commands.test_cmd.subprocess.run", run_pytest)

        result = CliRunner().invoke(
            test_cmd,
            ["--run"],
            obj=ApplicationContext(project_root=tmp_path),
        )

        assert result.exit_code == 0
        assert "running all tests conservatively" in result.output
        assert run_pytest.call_args.args[0][3:] == [
            "tests/test_a.py",
            "tests/test_b.py",
        ]


class TestPytestPluginIntegration:
    def test_pytest_addoption(self) -> None:
        parser = MagicMock()
        group = MagicMock()
        parser.getgroup.return_value = group

        pytest_addoption(parser)
        parser.getgroup.assert_called_once_with("buttress", "Buttress architecture & test impact analysis")
        assert group.addoption.call_count == 2

    def test_pytest_collection_modifyitems_deselection(self, tmp_path: Path) -> None:
        config = MagicMock()
        config.getoption.side_effect = lambda opt, default=None: True if opt == "--buttress-impact" else default
        config.rootpath = tmp_path

        t1 = tmp_path / "tests" / "test_affected.py"
        t2 = tmp_path / "tests" / "test_unaffected.py"

        item1 = MagicMock()
        item1.path = t1
        item2 = MagicMock()
        item2.path = t2
        items = [item1, item2]

        # Mock TestImpactService to return only t1 as affected
        with pytest.MonkeyPatch.context() as mp:
            mock_service = MagicMock()
            mock_service.compute_affected_tests.return_value = TestImpactResult(
                changed_files=[],
                changed_modules={"mod_a"},
                affected_modules={"mod_a"},
                affected_test_files=[t1],
                is_full_run_required=False,
            )
            mp.setattr("buttress.integrations.pytest_plugin.TestImpactService", lambda: mock_service)

            pytest_collection_modifyitems(session=MagicMock(), config=config, items=items)

            assert len(items) == 1
            assert items[0] == item1
            config.hook.pytest_deselected.assert_called_once_with(items=[item2])

    def test_collection_keeps_all_items_when_git_comparison_fails(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        config = MagicMock()
        config.getoption.side_effect = (
            lambda option, default=None: True if option == "--buttress-impact" else default
        )
        config.rootpath = tmp_path

        item1 = MagicMock()
        item1.path = tmp_path / "tests" / "test_a.py"
        item2 = MagicMock()
        item2.path = tmp_path / "tests" / "test_b.py"
        items = [item1, item2]

        mock_git = MagicMock()
        mock_git.is_git_repository.return_value = True
        mock_git.get_changed_file_changes.side_effect = VcsError(
            "git diff", "unknown revision"
        )
        service = TestImpactService(git_adapter=mock_git)
        monkeypatch.setattr(
            "buttress.integrations.pytest_plugin.TestImpactService", lambda: service
        )

        pytest_collection_modifyitems(session=MagicMock(), config=config, items=items)

        assert items == [item1, item2]
        config.hook.pytest_deselected.assert_not_called()
