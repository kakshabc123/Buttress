"""Comprehensive unit and integration tests for external dependency discovery and validation.

Validates ManifestParser (pyproject.toml PEP 621, Poetry, Flit, requirements.txt, setup.cfg),
canonical distribution/import mapping, undeclared/uninstalled package diagnostics, and CLI check-external.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from click.testing import CliRunner

from buttress.analysis.manifest_parser import (
    ManifestParser,
)
from buttress.application.analysis_service import AnalysisService
from buttress.application.context import ApplicationContext
from buttress.cli.commands.check_external_cmd import check_external_cmd
from buttress.domain.exceptions import SecurityTraversalError
from buttress.domain.graph import DependencyGraph
from buttress.domain.import_statement import ImportKind, ImportStatement
from buttress.domain.module import Project, SourceLocation


def _make_stmt(src: str, tgt: str, is_cond: bool = False) -> ImportStatement:
    return ImportStatement(
        source_module=src,
        target_module=tgt,
        location=SourceLocation(Path(f"{src.replace('.', '/')}.py"), 1, 0),
        kind=ImportKind.DIRECT,
        is_conditional=is_cond,
    )


class TestManifestParser:
    """Test suite for ManifestParser across different manifest formats."""

    def test_parse_pep_621_pyproject(self, tmp_path: Path) -> None:
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text(
            """
[project]
name = "my-app"
version = "1.0.0"
dependencies = [
    "requests >= 2.28.0",
    "PyYAML >= 6.0",
    "click[extra] ~= 8.0",
]

[project.optional-dependencies]
dev = ["pytest >= 7.0", "ruff"]
docs = ["sphinx"]
""",
            encoding="utf-8",
        )

        parser = ManifestParser(tmp_path)
        deps = parser.parse_pyproject(pyproject)

        assert "requests" in deps.production
        assert "pyyaml" in deps.production
        assert "click" in deps.production
        assert "pytest" in deps.development
        assert "ruff" in deps.development
        assert "sphinx" in deps.optional

        # Check normalization
        assert deps.contains("pyyaml")
        assert deps.contains("yaml")  # Import mapping
        assert deps.contains("requests")
        assert not deps.contains("pandas")

    def test_parse_poetry_pyproject(self, tmp_path: Path) -> None:
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text(
            """
[tool.poetry]
name = "poetry-app"

[tool.poetry.dependencies]
python = "^3.10"
fastapi = "^0.100.0"
pillow = "^10.0.0"

[tool.poetry.group.dev.dependencies]
mypy = "^1.0.0"
""",
            encoding="utf-8",
        )

        parser = ManifestParser(tmp_path)
        deps = parser.parse_pyproject(pyproject)

        assert "fastapi" in deps.production
        assert "pillow" in deps.production
        assert "python" not in deps.production
        assert "mypy" in deps.development

        # PIL mapping
        assert deps.contains("PIL")

    def test_parse_requirements_file_with_nested_includes(self, tmp_path: Path) -> None:
        base_req = tmp_path / "base.txt"
        base_req.write_text("requests>=2.0\n# comment\nurllib3<2.0\n", encoding="utf-8")

        main_req = tmp_path / "requirements.txt"
        main_req.write_text("-r base.txt\nclick\n", encoding="utf-8")

        parser = ManifestParser(tmp_path)
        deps = parser.parse_requirements_file(main_req)

        assert "requests" in deps.production
        assert "urllib3" in deps.production
        assert "click" in deps.production

    def test_parse_requirements_file_rejects_nested_traversal_outside_workspace(
        self, tmp_path: Path
    ) -> None:
        ws = tmp_path / "project"
        ws.mkdir()
        outside = tmp_path / "outside_secret.txt"
        outside.write_text("evil-secret-pkg>=1.0\n", encoding="utf-8")

        for directive in (
            "-r ../outside_secret.txt\n",
            "--requirement ../outside_secret.txt\n",
            "--requirement=../outside_secret.txt\n",
            '-r "../outside_secret.txt" # comment\n',
            f"-r {outside}\n",
            "-r../outside_secret.txt\n",
        ):
            req_file = ws / "requirements.txt"
            req_file.write_text(f"{directive}requests>=2.0\n", encoding="utf-8")

            parser = ManifestParser(ws)
            with pytest.raises(SecurityTraversalError):
                parser.parse_requirements_file(req_file)
            with pytest.raises(SecurityTraversalError):
                parser.parse_all()

    def test_parse_requirements_file_allows_intra_workspace_parent_includes(
        self, tmp_path: Path
    ) -> None:
        ws = tmp_path / "project"
        req_dir = ws / "requirements"
        req_dir.mkdir(parents=True)
        (ws / "requirements.txt").write_text("requests>=2.0\n", encoding="utf-8")
        dev_req = req_dir / "dev.txt"
        dev_req.write_text("-r ../requirements.txt\n# -r ../outside.txt\npytest>=8.0\n", encoding="utf-8")

        parser = ManifestParser(ws)
        deps = parser.parse_requirements_file(dev_req)
        assert "requests" in deps.production
        assert "pytest" in deps.development

    def test_parse_setup_cfg(self, tmp_path: Path) -> None:
        setup_cfg = tmp_path / "setup.cfg"
        setup_cfg.write_text(
            """
[options]
install_requires =
    scikit-learn>=1.0
    networkx

[options.extras_require]
test =
    pytest
""",
            encoding="utf-8",
        )

        parser = ManifestParser(tmp_path)
        deps = parser.parse_setup_cfg(setup_cfg)

        assert "scikit-learn" in deps.production
        assert "networkx" in deps.production
        assert "pytest" in deps.development
        # sklearn mapping
        assert deps.contains("sklearn")


class TestExternalDependencyValidation:
    """Test suite for AnalysisService.check_external_dependencies."""

    def test_declared_dependency_passes(self, tmp_path: Path) -> None:
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text(
            '[project]\nname="test"\nversion="0.1"\ndependencies=["click", "rich"]\n',
            encoding="utf-8",
        )

        service = AnalysisService()
        proj = Project(root_path=tmp_path, source_roots=(tmp_path,), modules={})

        # Simulated imports
        ext_stmts = [
            _make_stmt("app.cli", "click"),
            _make_stmt("app.ui", "rich.table"),
        ]

        from buttress.analysis.scanner import ScanResult
        scan_res = ScanResult(
            project=proj,
            imports=[],
            suppressions=[],
            graph=DependencyGraph.from_import_statements([]),
            external_imports=ext_stmts,
        )

        result = service.check_external_dependencies(scan_res, workspace_root=tmp_path)
        assert len(result.undeclared_modules) == 0
        assert "click" in result.used_external_modules
        assert "rich" in result.used_external_modules

    def test_undeclared_dependency_fails(self, tmp_path: Path) -> None:
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text(
            '[project]\nname="test"\nversion="0.1"\ndependencies=["click"]\n',
            encoding="utf-8",
        )

        service = AnalysisService()
        proj = Project(root_path=tmp_path, source_roots=(tmp_path,), modules={})

        ext_stmts = [
            _make_stmt("app.cli", "click"),
            _make_stmt("app.db", "psycopg2"),  # undeclared
        ]

        from buttress.analysis.scanner import ScanResult
        scan_res = ScanResult(
            project=proj,
            imports=[],
            suppressions=[],
            graph=DependencyGraph.from_import_statements([]),
            external_imports=ext_stmts,
        )

        result = service.check_external_dependencies(scan_res, workspace_root=tmp_path)
        assert "psycopg2" in result.undeclared_modules
        assert "click" not in result.undeclared_modules
        assert "psycopg2" in result.occurrences

    def test_name_mismatch_and_alias_mapping(self, tmp_path: Path) -> None:
        pyproject = tmp_path / "pyproject.toml"
        pyproject.write_text(
            '[project]\nname="test"\nversion="0.1"\ndependencies=["PyYAML", "Pillow"]\n',
            encoding="utf-8",
        )

        service = AnalysisService()
        proj = Project(root_path=tmp_path, source_roots=(tmp_path,), modules={})

        # Code imports yaml and PIL
        ext_stmts = [
            _make_stmt("app.parser", "yaml"),
            _make_stmt("app.img", "PIL.Image"),
        ]

        from buttress.analysis.scanner import ScanResult
        scan_res = ScanResult(
            project=proj,
            imports=[],
            suppressions=[],
            graph=DependencyGraph.from_import_statements([]),
            external_imports=ext_stmts,
        )

        result = service.check_external_dependencies(scan_res, workspace_root=tmp_path)
        assert len(result.undeclared_modules) == 0


class TestCliCheckExternal:
    """Test suite for CLI check-external command."""

    def test_cli_check_external_clean_project(self, tmp_path: Path) -> None:
        (tmp_path / "pyproject.toml").write_text(
            '[project]\nname="sample"\nversion="0.1"\ndependencies=["click"]\n',
            encoding="utf-8",
        )
        (tmp_path / "buttress.toml").write_text('packages = ["sample"]\n', encoding="utf-8")
        src_dir = tmp_path / "sample"
        src_dir.mkdir()
        (src_dir / "__init__.py").write_text("", encoding="utf-8")
        (src_dir / "main.py").write_text("import click\n", encoding="utf-8")

        ctx = ApplicationContext(project_root=tmp_path)
        runner = CliRunner()
        result = runner.invoke(check_external_cmd, obj=ctx)
        assert result.exit_code == 0
        assert "All external imports are installed and declared" in result.output

    def test_cli_check_external_undeclared_failure(self, tmp_path: Path) -> None:
        (tmp_path / "pyproject.toml").write_text(
            '[project]\nname="sample"\nversion="0.1"\ndependencies=[]\n',
            encoding="utf-8",
        )
        (tmp_path / "buttress.toml").write_text('packages = ["sample"]\n', encoding="utf-8")
        src_dir = tmp_path / "sample"
        src_dir.mkdir()
        (src_dir / "__init__.py").write_text("", encoding="utf-8")
        (src_dir / "main.py").write_text("import click\n", encoding="utf-8")

        ctx = ApplicationContext(project_root=tmp_path)
        runner = CliRunner()
        result = runner.invoke(check_external_cmd, obj=ctx)
        assert result.exit_code == 1
        assert "Undeclared Modules" in result.output
        assert "click" in result.output

    def test_cli_check_external_manifest_respects_flags_and_setup_cfg(self, tmp_path: Path) -> None:
        (tmp_path / "pyproject.toml").write_text(
            '[project]\nname="sample"\nversion="0.1"\n'
            'dependencies=["click"]\n'
            '[project.optional-dependencies]\nextra=["requests"]\n'
            '[dependency-groups]\ndev=["pytest"]\n',
            encoding="utf-8",
        )
        (tmp_path / "setup.cfg").write_text(
            "[options]\ninstall_requires =\n    click\n[options.extras_require]\ndev =\n    pytest\n",
            encoding="utf-8",
        )
        (tmp_path / "buttress.toml").write_text('packages = ["sample"]\n', encoding="utf-8")
        src_dir = tmp_path / "sample"
        src_dir.mkdir()
        (src_dir / "__init__.py").write_text("", encoding="utf-8")
        (src_dir / "main.py").write_text("import click\nimport requests\nimport pytest\n", encoding="utf-8")

        ctx = ApplicationContext(project_root=tmp_path)
        runner = CliRunner()

        # --manifest pyproject.toml --no-optional must flag 'requests' and 'pytest' as undeclared
        res_no_opt = runner.invoke(
            check_external_cmd,
            ["--manifest", str(tmp_path / "pyproject.toml"), "--no-optional", "--no-dev"],
            obj=ctx,
        )
        assert res_no_opt.exit_code == 1
        assert "requests" in res_no_opt.output
        assert "pytest" in res_no_opt.output

        # --manifest pyproject.toml --include-dev must declare pytest too
        res_with_dev = runner.invoke(
            check_external_cmd,
            ["--manifest", str(tmp_path / "pyproject.toml"), "--include-dev"],
            obj=ctx,
        )
        assert res_with_dev.exit_code == 0

        # --manifest setup.cfg must parse setup.cfg directly (NOT fallback to parse_all picking up pyproject extras)
        res_cfg = runner.invoke(
            check_external_cmd,
            ["--manifest", str(tmp_path / "setup.cfg"), "--no-dev"],
            obj=ctx,
        )
        assert res_cfg.exit_code == 1
        assert "requests" in res_cfg.output
        assert "pytest" in res_cfg.output
