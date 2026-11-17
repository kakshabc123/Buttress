"""Unit tests for built-in architectural remediation rules."""

from pathlib import Path

import pytest

from buttress.domain.finding import Finding, Severity
from buttress.domain.module import SourceLocation
from buttress.remediation.models import FixabilityStatus
from buttress.remediation.rules.builtin import (
    LazyImportWrapperRule,
    ModulePolicyDeprecationRule,
    RemoveStaleIgnoreCommentRule,
    RemoveUnusedForbiddenImportRule,
    ReplaceWithPublicFacadeRule,
    WrapTypeCheckingGuardRule,
)


@pytest.fixture
def mock_context(tmp_path: Path):
    class Ctx:
        project_root = tmp_path
    return Ctx()


def test_remove_unused_forbidden_import_rule_positive(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text("import forbidden_dep\n\ndef run():\n    return 42\n", encoding="utf-8")

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f1",
        rule_name="forbidden_boundary",
        contract_type="forbidden",
        severity=Severity.ERROR,
        message="Forbidden direct import: 'pkg.mod' imports 'forbidden_dep'.",
        location=loc,
        import_chain=("pkg.mod", "forbidden_dep"),
    )

    rule = RemoveUnusedForbiddenImportRule()
    assert rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert proposal.diff is not None
    assert "-import forbidden_dep" in proposal.diff.unified_diff


def test_remove_unused_forbidden_import_rule_negative_when_used(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    # Symbol is referenced at runtime in `forbidden_dep.do_something()`
    file_p.write_text("import forbidden_dep\n\ndef run():\n    return forbidden_dep.do_something()\n", encoding="utf-8")

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f1",
        rule_name="forbidden_boundary",
        contract_type="forbidden",
        severity=Severity.ERROR,
        message="Forbidden direct import",
        location=loc,
        import_chain=("pkg.mod", "forbidden_dep"),
    )

    rule = RemoveUnusedForbiddenImportRule()
    assert not rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.MANUAL
    assert "Cannot be automatically removed without breaking code references" in proposal.explanation


def test_wrap_type_checking_guard_rule_positive(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    # Used ONLY in type annotation
    file_p.write_text("from domain.models import HeavyUser\n\ndef get_name(user: HeavyUser) -> str:\n    return 'ok'\n", encoding="utf-8")

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f2",
        rule_name="layers_rule",
        contract_type="layers",
        severity=Severity.ERROR,
        message="Layer violation",
        location=loc,
        import_chain=("pkg.mod", "domain.models"),
    )

    rule = WrapTypeCheckingGuardRule()
    assert rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert "if TYPE_CHECKING:" in proposal.diff.unified_diff


def test_replace_with_public_facade_rule(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text("from mypkg._internal.crypto import encrypt\n\ndef run(x):\n    return encrypt(x)\n", encoding="utf-8")

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f3",
        rule_name="public_api",
        contract_type="public_interface",
        severity=Severity.ERROR,
        message="Private import: use 'mypkg.crypto' instead",
        guidance="Use 'mypkg.crypto' instead of private module.",
        location=loc,
        import_chain=("pkg.mod", "mypkg._internal.crypto"),
    )

    rule = ReplaceWithPublicFacadeRule()
    assert rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert "from mypkg.crypto import encrypt" in proposal.diff.unified_diff


def test_module_policy_deprecation_rule(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text("import legacy_api\n\ndef call():\n    return legacy_api.run()\n", encoding="utf-8")

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f4",
        rule_name="TachModulePolicies",
        contract_type="module_policy",
        severity=Severity.WARNING,
        message="Module 'legacy_api' is deprecated. Replace with 'modern_api'.",
        guidance="Migrate to 'modern_api'.",
        location=loc,
        import_chain=("pkg.mod", "legacy_api"),
    )

    rule = ModulePolicyDeprecationRule()
    assert rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert "import modern_api" in proposal.diff.unified_diff


def test_remove_stale_ignore_comment_rule(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text("import os  # buttress: ignore[forbidden]\n", encoding="utf-8")

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f5",
        rule_name="unmatched_ignore_warning",
        contract_type="forbidden",
        severity=Severity.WARNING,
        message="Unmatched ignore directive on line 1",
        location=loc,
    )

    rule = RemoveStaleIgnoreCommentRule()
    assert rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert "# buttress: ignore" not in proposal.diff.modified_content


def test_lazy_import_wrapper_rule(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text(
        "import sibling_mod\n\n"
        "def compute_result():\n"
        "    return sibling_mod.calculate()\n",
        encoding="utf-8",
    )

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f6",
        rule_name="acyclic_siblings",
        contract_type="acyclic_siblings",
        severity=Severity.ERROR,
        message="Circular sibling cycle detected",
        location=loc,
        import_chain=("pkg.mod", "sibling_mod"),
    )

    rule = LazyImportWrapperRule()
    assert rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert "    import sibling_mod" in proposal.diff.modified_content


def test_remove_unused_forbidden_import_preserves_string_forward_references(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text(
        "from models import User\n\n"
        "def get_user() -> 'User':\n"
        "    return None\n",
        encoding="utf-8",
    )

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f_user",
        rule_name="forbidden_boundary",
        contract_type="forbidden",
        severity=Severity.ERROR,
        message="Forbidden direct import: 'pkg.mod' imports 'models.User'.",
        location=loc,
        import_chain=("pkg.mod", "models.User"),
    )

    rule = RemoveUnusedForbiddenImportRule()
    # Should NOT be classified as unused because 'User' is referenced in string forward annotation
    assert not rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.MANUAL
    assert "in annotations" in proposal.explanation


def test_remove_unused_forbidden_import_preserves_dunder_all_exports(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text(
        "from models import ExportedClass\n\n"
        "__all__ = ['ExportedClass']\n",
        encoding="utf-8",
    )

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f_export",
        rule_name="forbidden_boundary",
        contract_type="forbidden",
        severity=Severity.ERROR,
        message="Forbidden direct import: 'pkg.mod' imports 'models.ExportedClass'.",
        location=loc,
        import_chain=("pkg.mod", "models.ExportedClass"),
    )

    rule = RemoveUnusedForbiddenImportRule()
    assert not rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.MANUAL
    assert "at runtime" in proposal.explanation


def test_extract_imported_symbol_multi_symbol_matching():
    import ast

    from buttress.remediation.rules.ast_utils import extract_imported_symbol

    source = "from pkg.utils import good_sym, bad_sym\n"
    tree = ast.parse(source)
    node = tree.body[0]

    # Target module matching bad_sym
    sym = extract_imported_symbol(node, target_line=1, target_module="pkg.utils.bad_sym")
    assert sym == "bad_sym"

    # Message mentioning bad_sym
    sym_msg = extract_imported_symbol(
        node,
        target_line=1,
        message="Forbidden import: 'caller' imports 'bad_sym' from 'pkg.utils'",
    )
    assert sym_msg == "bad_sym"


def test_lazy_import_wrapper_rule_rejects_decorator_usage(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text(
        "import sibling_mod\n\n"
        "@sibling_mod.logged\n"
        "def compute_result():\n"
        "    return 42\n",
        encoding="utf-8",
    )

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f_dec",
        rule_name="acyclic_siblings",
        contract_type="acyclic_siblings",
        severity=Severity.ERROR,
        message="Circular sibling cycle detected",
        location=loc,
        import_chain=("pkg.mod", "sibling_mod"),
    )

    rule = LazyImportWrapperRule()
    # Should NOT be remediated lazily because decorator executes at module import time
    assert not rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.MANUAL
    assert "module-level" in proposal.explanation


def test_lazy_import_wrapper_rule_rejects_default_arg_usage(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text(
        "import sibling_mod\n\n"
        "def compute_result(limit=sibling_mod.MAX_ITEMS):\n"
        "    return limit * 2\n",
        encoding="utf-8",
    )

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f_def",
        rule_name="acyclic_siblings",
        contract_type="acyclic_siblings",
        severity=Severity.ERROR,
        message="Circular sibling cycle detected",
        location=loc,
        import_chain=("pkg.mod", "sibling_mod"),
    )

    rule = LazyImportWrapperRule()
    assert not rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.MANUAL
