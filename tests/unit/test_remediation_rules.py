"""Unit tests for built-in architectural remediation rules."""

import ast
from pathlib import Path

import pytest

from buttress.domain.finding import Finding, Severity
from buttress.domain.module import SourceLocation
from buttress.remediation.models import FixabilityStatus
from buttress.remediation.rules.ast_utils import analyze_symbol_usage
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


def test_ast_utils_detects_default_argument_references():
    tree = ast.parse("def create_item(default_cfg=ConfigService.DEFAULT):\n    pass\n")
    usage = analyze_symbol_usage(tree, "ConfigService")
    assert usage.total_references == 1
    assert usage.runtime_references == 1
    assert usage.annotation_references == 0


def test_ast_utils_detects_complex_all_exports():
    # Test BinOp concatenation in __all__
    t1 = ast.parse('__all__ = ["BaseClass"] + ["PublicFacade"]\n')
    u1 = analyze_symbol_usage(t1, "PublicFacade")
    assert u1.total_references == 1
    assert u1.runtime_references == 1

    # Test append method call on __all__
    t2 = ast.parse('__all__.append("ExportedItem")\n')
    u2 = analyze_symbol_usage(t2, "ExportedItem")
    assert u2.total_references == 1
    assert u2.runtime_references == 1

    # Test extend method call on __all__
    t3 = ast.parse('__all__.extend(["ServiceA", "ServiceB"])\n')
    u3 = analyze_symbol_usage(t3, "ServiceB")
    assert u3.total_references == 1
    assert u3.runtime_references == 1


def test_type_checking_guard_splits_multi_symbol_import(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text(
        "from mypkg.models import HeavyModel, calculate_tax\n\n"
        "def process(item: HeavyModel) -> int:\n"
        "    return calculate_tax(item)\n",
        encoding="utf-8",
    )

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f_tc_multi",
        rule_name="forbidden_boundary",
        contract_type="forbidden",
        severity=Severity.ERROR,
        message="Forbidden direct import of 'mypkg.models.HeavyModel'.",
        location=loc,
        import_chain=("pkg.mod", "mypkg.models"),
    )

    rule = WrapTypeCheckingGuardRule()
    assert rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert proposal.diff is not None
    # calculate_tax must remain at the top level
    assert "from mypkg.models import calculate_tax" in proposal.diff.modified_content
    # HeavyModel must be wrapped inside if TYPE_CHECKING: and future annotations must be injected
    assert "from __future__ import annotations" in proposal.diff.modified_content
    assert "if TYPE_CHECKING:\n    from mypkg.models import HeavyModel" in proposal.diff.modified_content


def test_type_checking_guard_splits_multi_module_import(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text(
        "import bad_models, os\n\n"
        "def process(item: bad_models.HeavyModel) -> str:\n"
        "    return os.getcwd()\n",
        encoding="utf-8",
    )

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f_tc_import_multi",
        rule_name="forbidden_boundary",
        contract_type="forbidden",
        severity=Severity.ERROR,
        message="Forbidden import 'bad_models'",
        location=loc,
        import_chain=("pkg.mod", "bad_models"),
    )

    rule = WrapTypeCheckingGuardRule()
    assert rule.can_remediate(finding, mock_context)
    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert proposal.diff is not None
    assert "from __future__ import annotations" in proposal.diff.modified_content
    assert "\nimport os\n" in proposal.diff.modified_content
    assert "if TYPE_CHECKING:\n    import bad_models" in proposal.diff.modified_content


def test_remove_unused_forbidden_import_splits_multi_module_import(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text(
        "import bad_mod, os\n\n"
        "def cwd() -> str:\n"
        "    return os.getcwd()\n",
        encoding="utf-8",
    )

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f_rm_import_multi",
        rule_name="forbidden_boundary",
        contract_type="forbidden",
        severity=Severity.ERROR,
        message="Forbidden import 'bad_mod'",
        location=loc,
        import_chain=("pkg.mod", "bad_mod"),
    )

    rule = RemoveUnusedForbiddenImportRule()
    assert rule.can_remediate(finding, mock_context)
    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert proposal.diff is not None
    assert "import os" in proposal.diff.modified_content
    assert "bad_mod" not in proposal.diff.modified_content


def test_lazy_import_wrapper_multiline_def_and_custom_indentation(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text(
        "import sibling_mod\n\n"
        "def compute(\n"
        "    first_arg: int,\n"
        "    second_arg: int,\n"
        ") -> int:\n"
        "  return first_arg + second_arg + sibling_mod.offset()\n",
        encoding="utf-8",
    )

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f_lazy_multiline",
        rule_name="acyclic_siblings",
        contract_type="acyclic_siblings",
        severity=Severity.ERROR,
        message="Circular sibling cycle on 'sibling_mod'",
        location=loc,
        import_chain=("pkg.mod", "sibling_mod"),
    )

    rule = LazyImportWrapperRule()
    assert rule.can_remediate(finding, mock_context)
    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert proposal.diff is not None
    assert ") -> int:\n  import sibling_mod\n  return first_arg + second_arg" in proposal.diff.modified_content

    # Multi-line signature with an inline single-line body must stay MANUAL
    inline_p = tmp_path / "pkg" / "inline_mod.py"
    inline_p.write_text(
        "import sibling_mod\n\n"
        "def compute(\n"
        "    x: int,\n"
        "): return x + sibling_mod.offset()\n",
        encoding="utf-8",
    )
    inline_finding = Finding(
        id="f_lazy_inline",
        rule_name="acyclic_siblings",
        contract_type="acyclic_siblings",
        severity=Severity.ERROR,
        message="Circular sibling cycle on 'sibling_mod'",
        location=SourceLocation(file_path=Path("pkg/inline_mod.py"), line=1, column=0),
        import_chain=("pkg.inline_mod", "sibling_mod"),
    )
    inline_prop = rule.evaluate(inline_finding, mock_context)
    assert inline_prop.fixability == FixabilityStatus.MANUAL


def test_lazy_import_wrapper_splits_multi_symbol_import(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text(
        "from sibling_mod import util_a, util_b\n\n"
        "def run_a():\n"
        "    return util_a()\n\n"
        "def run_b():\n"
        "    return util_b()\n",
        encoding="utf-8",
    )

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f_lazy_multi",
        rule_name="acyclic_siblings",
        contract_type="acyclic_siblings",
        severity=Severity.ERROR,
        message="Circular sibling cycle on 'util_a'",
        location=loc,
        import_chain=("pkg.mod", "sibling_mod"),
    )

    rule = LazyImportWrapperRule()
    assert rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert proposal.diff is not None
    # util_b must remain at the top level
    assert "from sibling_mod import util_b" in proposal.diff.modified_content
    # util_a must be deferred into run_a
    assert "def run_a():\n    from sibling_mod import util_a\n    return util_a()" in proposal.diff.modified_content


def test_lazy_import_wrapper_supports_class_methods(tmp_path: Path, mock_context):
    file_p = tmp_path / "pkg" / "mod.py"
    file_p.parent.mkdir()
    file_p.write_text(
        "from sibling_mod import compute\n\n"
        "class Processor:\n"
        "    def execute(self):\n"
        "        return compute()\n",
        encoding="utf-8",
    )

    loc = SourceLocation(file_path=Path("pkg/mod.py"), line=1, column=0)
    finding = Finding(
        id="f_lazy_method",
        rule_name="acyclic_siblings",
        contract_type="acyclic_siblings",
        severity=Severity.ERROR,
        message="Circular sibling cycle on 'compute'",
        location=loc,
        import_chain=("pkg.mod", "sibling_mod"),
    )

    rule = LazyImportWrapperRule()
    assert rule.can_remediate(finding, mock_context)

    proposal = rule.evaluate(finding, mock_context)
    assert proposal.fixability == FixabilityStatus.AUTOMATIC
    assert proposal.diff is not None
    assert "        from sibling_mod import compute" in proposal.diff.modified_content
