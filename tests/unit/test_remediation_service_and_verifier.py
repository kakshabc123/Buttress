"""Integration test for RemediationService and PostFixVerifier on a real Python project."""

from pathlib import Path
import pytest

from buttress.api.project import Project
from buttress.remediation.models import FixabilityStatus, VerificationStatus


@pytest.fixture
def test_repo(tmp_path: Path):
    root = tmp_path / "sample_app"
    root.mkdir()

    # Source files
    pkg = root / "src" / "sample"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text("", encoding="utf-8")

    # core.py has an unused import of forbidden.py
    (pkg / "core.py").write_text(
        "import sample.forbidden\n\n"
        "def run_core():\n"
        "    return 'core_ok'\n",
        encoding="utf-8",
    )

    (pkg / "forbidden.py").write_text(
        "def secret():\n"
        "    return 'secret'\n",
        encoding="utf-8",
    )

    # Configuration with forbidden contract
    cfg = root / "buttress.toml"
    cfg.write_text(
        '[project]\nname = "sample_app"\nsource_roots = ["src"]\n\n'
        '[[contracts]]\n'
        'name = "NoForbiddenInCore"\n'
        'type = "forbidden"\n'
        'source_modules = ["sample.core"]\n'
        'forbidden_modules = ["sample.forbidden"]\n',
        encoding="utf-8",
    )

    return root


def test_remediation_end_to_end_repair_and_verification(test_repo: Path):
    project = Project.open(test_repo)

    # 1. Check project: should fail with 1 violation
    active, _, summary = project.check()
    assert len(active) == 1
    assert active[0].rule_name == "NoForbiddenInCore"

    # 2. Evaluate remediations
    plan = project.evaluate_remediations(scope="project")
    assert plan.total_violations == 1
    assert len(plan.eligible_proposals) == 1

    prop = plan.eligible_proposals[0]
    assert prop.fixability == FixabilityStatus.AUTOMATIC
    assert prop.rule_id == "remove_unused_forbidden_import"
    assert prop.diff is not None
    assert "-import sample.forbidden" in prop.diff.unified_diff

    # 3. Apply remediation
    record, verif = project.apply_remediations(plan=plan)
    assert record.tx_id.startswith("tx_")
    assert verif.status == VerificationStatus.SUCCESS
    assert verif.passed
    assert len(verif.target_violations_resolved) == 1
    assert len(verif.new_violations) == 0

    # 4. Verify on-disk file was modified cleanly
    core_content = (test_repo / "src" / "sample" / "core.py").read_text(encoding="utf-8")
    assert "import sample.forbidden" not in core_content
    assert "def run_core():" in core_content

    # 5. Check project again: should pass with 0 active violations
    active_after, _, summary_after = project.check()
    assert len(active_after) == 0
    assert summary_after.passed

    # 6. Test rollback
    rollback_record, rollback_verif = project.rollback_remediation(record.tx_id)
    assert rollback_record.rolled_back

    # File should be restored
    restored_content = (test_repo / "src" / "sample" / "core.py").read_text(encoding="utf-8")
    assert "import sample.forbidden" in restored_content

    # Check project again: violation should be back
    active_reverted, _, _ = project.check()
    assert len(active_reverted) == 1
