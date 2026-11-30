"""Unit tests for Git VCS adapter and Test Impact Analysis (Milestone 11)."""

from pathlib import Path
from unittest.mock import MagicMock

import pytest

from buttress.application.test_impact_service import TestImpactResult, TestImpactService
from buttress.domain.graph import DependencyGraph
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import (
    Module,
    ModuleId,
    Project,
    SourceFile,
    SourceLocation,
)
from buttress.infrastructure.vcs.git_adapter import GitAdapter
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

    def test_core_config_change_triggers_full_run(self, tmp_path: Path) -> None:
        mock_git = MagicMock()
        mock_git.is_git_repository.return_value = True
        mock_git.get_changed_files.return_value = [tmp_path / "buttress.toml"]
        mock_git.get_uncommitted_changes.return_value = []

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
        mock_git.get_changed_files.return_value = [src_service]
        mock_git.get_uncommitted_changes.return_value = []
        mock_git.map_files_to_modules.return_value = {"service"}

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
        mock_git.get_changed_files.return_value = [core_file]
        mock_git.get_uncommitted_changes.return_value = []

        def fake_map(files, proj):
            return ["myapp.core"] if any(f == core_file for f in files) else []

        mock_git.map_files_to_modules.side_effect = fake_map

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
