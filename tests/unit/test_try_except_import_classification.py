"""Regression tests for try/except import classification and strict analysis."""

from pathlib import Path

import pytest

from buttress.analysis.scanner import ProjectScanner, ScanResult
from buttress.application.analysis_service import AnalysisService
from buttress.configuration.models import ButtressConfig
from buttress.domain.exceptions import UnresolvedModuleError

_MISSING_IMPORT = "buttress_issue31_missing_optional"


def _scan_project(tmp_path: Path, source: str) -> tuple[ScanResult, ButtressConfig]:
    package = tmp_path / "src" / "pkg"
    package.mkdir(parents=True)
    (package / "__init__.py").write_text("", encoding="utf-8")
    (package / "app.py").write_text(source, encoding="utf-8")
    config = ButtressConfig(source_roots=["src"], project_packages=["pkg"], strict=True)
    return ProjectScanner().scan(tmp_path, config), config


@pytest.mark.parametrize(
    ("handler", "prelude", "is_conditional"),
    [
        ("ImportError", "", True),
        ("ModuleNotFoundError", "", True),
        ("Exception", "", True),
        ("BaseException", "", True),
        ("", "", True),
        ("(ValueError, ImportError)", "", True),
        ("ValueError", "", False),
        ("(ValueError, OSError)", "", False),
        ("builtins.ImportError", "import builtins\n", True),
        ("custom_errors.ImportError", "", False),
        ("ImportFailure", "from builtins import ImportError as ImportFailure\n", False),
    ],
)
def test_try_body_handler_matching_controls_strict_blocking(
    tmp_path: Path,
    handler: str,
    prelude: str,
    is_conditional: bool,
) -> None:
    clause = f"except {handler}:" if handler else "except:"
    source = f"{prelude}try:\n    import {_MISSING_IMPORT}\n{clause}\n    pass\n"
    scan_result, config = _scan_project(tmp_path, source)
    assert isinstance(scan_result, ScanResult)
    unresolved = next(
        statement
        for statement in scan_result.unresolved_imports
        if statement.target_module == _MISSING_IMPORT
    )
    assert unresolved.is_conditional is is_conditional

    blockers = AnalysisService.find_blocking_unresolved_imports(scan_result, config)
    if is_conditional:
        assert blockers == []
        AnalysisService.enforce_strict_analysis(scan_result, config)
    else:
        assert [statement.target_module for statement in blockers] == [_MISSING_IMPORT]
        with pytest.raises(UnresolvedModuleError, match=_MISSING_IMPORT):
            AnalysisService.enforce_strict_analysis(scan_result, config)


def test_handler_else_and_finally_imports_are_not_protected_by_the_try_handler(
    tmp_path: Path,
) -> None:
    source = f"""
try:
    import {_MISSING_IMPORT}_try
except ImportError:
    import {_MISSING_IMPORT}_handler
else:
    import {_MISSING_IMPORT}_else
finally:
    import {_MISSING_IMPORT}_finally
"""
    scan_result, config = _scan_project(tmp_path, source)
    statements = {
        statement.target_module: statement
        for statement in scan_result.unresolved_imports
    }

    assert statements[f"{_MISSING_IMPORT}_try"].is_conditional is True
    assert statements[f"{_MISSING_IMPORT}_handler"].is_conditional is False
    assert statements[f"{_MISSING_IMPORT}_else"].is_conditional is False
    assert statements[f"{_MISSING_IMPORT}_finally"].is_conditional is False
    blockers = AnalysisService.find_blocking_unresolved_imports(scan_result, config)
    assert [statement.target_module for statement in blockers] == [
        f"{_MISSING_IMPORT}_handler",
        f"{_MISSING_IMPORT}_else",
        f"{_MISSING_IMPORT}_finally",
    ]
    with pytest.raises(UnresolvedModuleError, match=f"{_MISSING_IMPORT}_handler"):
        AnalysisService.enforce_strict_analysis(scan_result, config)


def test_multiple_handlers_and_nested_optional_try_blocks_preserve_context(
    tmp_path: Path,
) -> None:
    source = f"""
try:
    import {_MISSING_IMPORT}_outer
    try:
        import {_MISSING_IMPORT}_inner
    except ValueError:
        import {_MISSING_IMPORT}_inner_handler
    except ModuleNotFoundError:
        import {_MISSING_IMPORT}_inner_fallback
except ValueError:
    pass
except ImportError:
    import {_MISSING_IMPORT}_outer_handler
"""
    scan_result, config = _scan_project(tmp_path, source)
    statements = {
        statement.target_module: statement
        for statement in scan_result.unresolved_imports
    }

    assert statements[f"{_MISSING_IMPORT}_outer"].is_conditional is True
    assert statements[f"{_MISSING_IMPORT}_inner"].is_conditional is True
    assert statements[f"{_MISSING_IMPORT}_inner_handler"].is_conditional is True
    assert statements[f"{_MISSING_IMPORT}_inner_fallback"].is_conditional is True
    assert statements[f"{_MISSING_IMPORT}_outer_handler"].is_conditional is False
    assert [
        statement.target_module
        for statement in AnalysisService.find_blocking_unresolved_imports(scan_result, config)
    ] == [f"{_MISSING_IMPORT}_outer_handler"]


def test_nested_try_inside_exception_handler_does_not_inherit_same_handler(
    tmp_path: Path,
) -> None:
    source = f"""
try:
    import {_MISSING_IMPORT}_outer
except ImportError:
    try:
        import {_MISSING_IMPORT}_handler_body
    except ValueError:
        import {_MISSING_IMPORT}_nested_handler
    else:
        import {_MISSING_IMPORT}_nested_else
    finally:
        import {_MISSING_IMPORT}_nested_finally
"""
    scan_result, config = _scan_project(tmp_path, source)
    statements = {
        statement.target_module: statement
        for statement in scan_result.unresolved_imports
    }

    assert statements[f"{_MISSING_IMPORT}_outer"].is_conditional is True
    for suffix in (
        "handler_body",
        "nested_handler",
        "nested_else",
        "nested_finally",
    ):
        target = f"{_MISSING_IMPORT}_{suffix}"
        assert statements[target].is_conditional is False
    assert {
        statement.target_module
        for statement in AnalysisService.find_blocking_unresolved_imports(scan_result, config)
    } == {
        f"{_MISSING_IMPORT}_handler_body",
        f"{_MISSING_IMPORT}_nested_handler",
        f"{_MISSING_IMPORT}_nested_else",
        f"{_MISSING_IMPORT}_nested_finally",
    }
    with pytest.raises(UnresolvedModuleError, match=f"{_MISSING_IMPORT}_handler_body"):
        AnalysisService.enforce_strict_analysis(scan_result, config)


def test_environment_guard_remains_exempt_and_type_checking_metadata_is_preserved(
    tmp_path: Path,
) -> None:
    source = f"""
import sys
if sys.platform:
    import {_MISSING_IMPORT}_platform

from typing import TYPE_CHECKING
if TYPE_CHECKING:
    import {_MISSING_IMPORT}_type_only
"""
    scan_result, config = _scan_project(tmp_path, source)
    statements = {
        statement.target_module: statement
        for statement in scan_result.unresolved_imports
    }

    assert statements[f"{_MISSING_IMPORT}_platform"].is_conditional is True
    assert statements[f"{_MISSING_IMPORT}_type_only"].is_type_checking is True
    blockers = AnalysisService.find_blocking_unresolved_imports(scan_result, config)
    assert [statement.target_module for statement in blockers] == [
        f"{_MISSING_IMPORT}_type_only"
    ]
    with pytest.raises(UnresolvedModuleError, match=f"{_MISSING_IMPORT}_type_only"):
        AnalysisService.enforce_strict_analysis(scan_result, config)
