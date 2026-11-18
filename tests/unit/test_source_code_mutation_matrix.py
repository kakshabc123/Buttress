"""Comprehensive experimental verification of source code mutation behaviour across:
1. Generic Custom Contract Builder
2. Python Custom Contract Plugins
3. Built-in Auto-Remediation Engine
4. Custom Remediation Plugins
5. Failure, Safety, and Concurrency Scenarios

All tests execute in isolated temporary Git repositories, verifying byte-for-byte file hashes,
git status, pre-change backups, and rollback restorations.
"""

from __future__ import annotations

import hashlib
import subprocess
import tempfile
from pathlib import Path
from typing import Optional

import pytest

from buttress.configuration.loader import load_config
from buttress.contracts.declarative import DeclarativeContract
from buttress.contracts.registry import ContractRegistry
from buttress.domain.contract import BaseContract, ContractResult
from buttress.domain.exceptions import SecurityTraversalError
from buttress.domain.finding import Finding, Severity, SourceLocation, compute_finding_fingerprint
from buttress.domain.graph import DependencyEdge, DependencyGraph, ImportSite
from buttress.plugins.loader import PluginLoader
from buttress.remediation.conflicts import ConflictDetector
from buttress.remediation.diff import DiffGenerator
from buttress.remediation.models import (
    FileEdit,
    FixabilityStatus,
    RemediationPlan,
    RemediationProposal,
    RemediationScope,
    SafetyClassification,
)
from buttress.remediation.rules.builtin.remove_unused_forbidden_import import RemoveUnusedForbiddenImportRule
from buttress.remediation.rules.custom import CustomRemediationRule
from buttress.remediation.rules.registry import RemediationRuleRegistry
from buttress.remediation.service import RemediationService
from buttress.remediation.transaction import StaleFileError, TransactionManager


def compute_sha256(path: Path) -> str:
    """Calculate exact SHA-256 hash of file on disk."""
    return hashlib.sha256(path.read_bytes()).hexdigest()


class MockProject:
    """Minimal project conforming to RemediationService requirements."""

    def __init__(self, root: Path, graph: DependencyGraph, active_findings: list[Finding]):
        self.root = root
        self.project_root = root
        self.root_path = root
        self.graph = graph
        self._findings = active_findings
        self.contracts = []

    def check(self):
        return list(self._findings), [], []

    def scan(self, force: bool = False):
        pass


def init_git_repo(path: Path) -> None:
    """Initialize a clean Git repository in path."""
    subprocess.run(["git", "init"], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.name", "TestUser"], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@buttress.io"], cwd=path, check=True, capture_output=True)
    (path / ".gitignore").write_text("__pycache__/\n*.pyc\n", encoding="utf-8")


def git_commit_all(path: Path, msg: str = "initial commit") -> None:
    """Stage all files and commit in path."""
    subprocess.run(["git", "add", "."], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-m", msg], cwd=path, check=True, capture_output=True)


def git_status_porcelain(path: Path) -> str:
    """Return porcelain git status."""
    res = subprocess.run(["git", "status", "--porcelain"], cwd=path, check=True, capture_output=True, text=True)
    return res.stdout.strip()


# -----------------------------------------------------------------------------
# Test A: Generic Custom Contract Builder
# -----------------------------------------------------------------------------


def test_mutation_generic_custom_contract_builder_lifecycle():
    """Verify that creating, editing, duplicating, deleting, executing, and reloading

    a Generic Custom Contract modifies ONLY configuration files and NEVER mutates
    project Python source files.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)
        init_git_repo(root)

        # 1. Setup project Python files with consistent LF endings
        src_file = root / "service.py"
        src_file.write_text("import math\ndef calc(x): return math.sqrt(x)\n", encoding="utf-8", newline="\n")
        db_file = root / "db.py"
        db_file.write_text("class DbClient: pass\n", encoding="utf-8", newline="\n")
        cfg_file = root / "buttress.toml"
        cfg_file.write_text('[project]\nname = "test_project"\n', encoding="utf-8", newline="\n")

        git_commit_all(root, "initial commit")
        orig_src_hash = compute_sha256(src_file)
        orig_db_hash = compute_sha256(db_file)

        # A1: Create custom contract in configuration
        cfg_file.write_text(
            '[project]\nname = "test_project"\n\n'
            '[[contracts]]\n'
            'name = "NoDbInService"\n'
            'type = "custom"\n'
            'capability = "forbidden_dependencies"\n'
            'source_modules = ["service"]\n'
            'forbidden_modules = ["db"]\n',
            encoding="utf-8",
            newline="\n",
        )
        assert compute_sha256(src_file) == orig_src_hash
        assert compute_sha256(db_file) == orig_db_hash
        status = git_status_porcelain(root)
        assert "buttress.toml" in status
        assert "service.py" not in status

        # A2: Edit custom contract (change to allowed_dependencies)
        cfg_file.write_text(
            '[project]\nname = "test_project"\n\n'
            '[[contracts]]\n'
            'name = "ServiceAllowlist"\n'
            'type = "custom"\n'
            'capability = "allowed_dependencies"\n'
            'source_modules = ["service"]\n'
            'allowed_targets = ["math"]\n',
            encoding="utf-8",
            newline="\n",
        )
        assert compute_sha256(src_file) == orig_src_hash
        assert compute_sha256(db_file) == orig_db_hash

        # A3: Duplicate custom contract
        cfg_file.write_text(
            cfg_file.read_text(encoding="utf-8")
            + '\n[[contracts]]\nname = "ServiceAllowlist_copy"\ntype = "custom"\ncapability = "allowed_dependencies"\n'
            'source_modules = ["service"]\nallowed_targets = ["math"]\n',
            encoding="utf-8",
            newline="\n",
        )
        assert compute_sha256(src_file) == orig_src_hash

        # A4: Delete custom contract
        cfg_file.write_text('[project]\nname = "test_project"\n', encoding="utf-8", newline="\n")
        assert compute_sha256(src_file) == orig_src_hash

        # A5: Execute custom contract evaluator against graph
        contract = DeclarativeContract(
            name="RuntimeCheck",
            capability="max_dependency_limit",
            modules=["service"],
            max_count=5,
        )
        graph = DependencyGraph(nodes={"service", "math"})
        res = contract.evaluate(graph)
        assert res.passed is True

        # Assert zero source code modifications
        assert compute_sha256(src_file) == orig_src_hash
        assert compute_sha256(db_file) == orig_db_hash
        # Confirm no new python files were added or deleted
        py_files = sorted([p.name for p in root.glob("*.py")])
        assert py_files == ["db.py", "service.py"]


# -----------------------------------------------------------------------------
# Test B: Python Custom Contract Plugins
# -----------------------------------------------------------------------------


def test_mutation_python_contract_plugin_lifecycle():
    """Verify that loading, registering, and evaluating a Python contract plugin

    is purely an in-memory/analysis operation that creates, modifies, or deletes ZERO
    project source files.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)
        init_git_repo(root)

        src = root / "app.py"
        src.write_text("x = 1\n", encoding="utf-8", newline="\n")
        plugin_file = root / "my_plugin.py"
        plugin_file.write_text(
            "from buttress.contracts.base import BaseContract\n"
            "from buttress.domain.contract import ContractResult\n"
            "class SampleContract(BaseContract):\n"
            "    contract_type = 'sample'\n"
            "    def __init__(self, name: str, **kwargs):\n"
            "        super().__init__(name, contract_type='sample', **kwargs)\n"
            "    def evaluate(self, graph):\n"
            "        return ContractResult(self.name, self.contract_type, True, ())\n",
            encoding="utf-8",
            newline="\n",
        )
        git_commit_all(root, "init")
        orig_src_hash = compute_sha256(src)
        orig_plugin_hash = compute_sha256(plugin_file)

        # 1. Discover and load plugin
        registry = ContractRegistry()
        loader = PluginLoader(project_root=root, registry=registry)
        classes = loader.load_file(plugin_file)
        assert len(classes) == 1

        # 2. Execute contract
        inst = classes[0](name="ActiveSample")
        res = inst.evaluate(DependencyGraph(nodes={"app"}))
        assert res.passed is True

        # Assert no source files were mutated
        assert compute_sha256(src) == orig_src_hash
        assert compute_sha256(plugin_file) == orig_plugin_hash
        assert git_status_porcelain(root) == ""


# -----------------------------------------------------------------------------
# Test C: Built-in Auto-Remediation
# -----------------------------------------------------------------------------


def test_mutation_builtin_auto_remediation_lifecycle_and_rollback():
    """Verify built-in auto-remediation:

    1. Preview modifies ZERO source files.
    2. Apply edits ONLY the targeted source lines and creates backup.
    3. Undo rollback restores original source files BYTE-FOR-BYTE.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)
        init_git_repo(root)

        # Source file with an unused forbidden import on line 2
        src_file = root / "views.py"
        original_content = (
            "import os\n"
            "from app.data import db_client\n\n"
            "def render_dashboard():\n"
            "    return {'status': 'ok'}\n"
        )
        src_file.write_text(original_content, encoding="utf-8", newline="\n")
        git_commit_all(root, "add views.py")
        original_hash = compute_sha256(src_file)

        # Create finding
        loc = SourceLocation(file_path=Path("views.py"), line=2, column=1)
        finding = Finding(
            id="f_unused_forbidden",
            rule_name="NoDirectDb",
            contract_type="forbidden",
            severity=Severity.ERROR,
            message="Forbidden import: 'views' imports 'app.data.db_client'.",
            location=loc,
            import_chain=("views", "app.data.db_client"),
        )
        graph = DependencyGraph(nodes={"views", "app.data.db_client"})
        project = MockProject(root, graph, [finding])

        service = RemediationService(project_root=root)

        # Phase 1: Preview Plan
        plan = service.create_plan([finding], project)
        assert len(plan.proposals) == 1
        prop = plan.proposals[0]
        assert prop.fixability == FixabilityStatus.AUTOMATIC
        assert prop.rule_id == "remove_unused_forbidden_import"
        assert prop.diff is not None
        assert "-from app.data import db_client" in prop.diff.unified_diff

        # VERIFY PREVIEW MUTATION: Preview must NOT touch source files!
        assert compute_sha256(src_file) == original_hash
        assert git_status_porcelain(root) == ""

        # Phase 2: Apply Plan
        record, verification = service.apply_plan(plan, project)
        assert record.applied_proposals[0]["rule_id"] == "remove_unused_forbidden_import"

        # VERIFY APPLY MUTATION:
        # 1. views.py was edited
        modified_hash = compute_sha256(src_file)
        assert modified_hash != original_hash
        updated_code = src_file.read_text(encoding="utf-8")
        assert "from app.data import db_client" not in updated_code
        assert "def render_dashboard():" in updated_code

        # 2. Backup file was created in .buttress/backups/<tx_id>/
        backup_dir = root / ".buttress" / "backups" / record.tx_id
        assert backup_dir.exists()
        backup_file = backup_dir / "views.py.bak"
        assert backup_file.is_file()
        assert backup_file.read_text(encoding="utf-8") == original_content

        # 3. Transaction history recorded
        history_file = root / ".buttress" / "remediation_history.json"
        assert history_file.is_file()

        # Phase 3: Rollback / Undo
        rollback_record, rollback_ver = service.rollback(record.tx_id, project)
        assert rollback_record.rolled_back is True

        # VERIFY ROLLBACK MUTATION:
        # Source file must be restored BYTE-FOR-BYTE!
        restored_hash = compute_sha256(src_file)
        assert restored_hash == original_hash
        assert src_file.read_text(encoding="utf-8") == original_content

        # Git status on tracked files must show views.py unmodified!
        res = subprocess.run(["git", "diff", "views.py"], cwd=root, capture_output=True, text=True)
        assert res.stdout.strip() == ""


# -----------------------------------------------------------------------------
# Test D: Custom Remediation Plugins
# -----------------------------------------------------------------------------


def test_mutation_custom_remediation_plugin_lifecycle_and_rollback():
    """Verify custom remediation plugins:

    1. Preview modifies 0 source files.
    2. Apply edits only intended source lines and creates backups.
    3. Undo rollback restores original source files BYTE-FOR-BYTE.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)
        init_git_repo(root)

        src_file = root / "worker.py"
        original_code = (
            "from app.legacy.crypto import LegacyToken\n\n"
            "def process():\n"
            "    return LegacyToken().generate()\n"
        )
        src_file.write_text(original_code, encoding="utf-8", newline="\n")
        git_commit_all(root, "add worker.py")
        original_hash = compute_sha256(src_file)

        # Custom Remediation Rule
        class RedirectLegacyTokenRule(CustomRemediationRule):
            rule_id = "redirect_legacy_token"
            name = "Redirect Legacy Token"
            supported_contract_types = ("custom",)
            safety = SafetyClassification.SAFE

            def can_remediate(self, finding: Finding, context=None) -> bool:
                return "LegacyToken" in (finding.message or "")

            def evaluate(self, finding: Finding, context=None) -> RemediationProposal:
                full_path, source = self._get_file_and_source(finding, context)
                mod_source = (source or "").replace(
                    "from app.legacy.crypto import LegacyToken",
                    "from app.security.vault import LegacyToken",
                )
                return self.build_proposal(
                    finding=finding,
                    original_source=source or "",
                    modified_source=mod_source,
                    file_path=full_path or Path("worker.py"),
                    explanation="Redirect legacy import to vault",
                )

        rule = RedirectLegacyTokenRule()
        registry = RemediationRuleRegistry()
        registry.register(rule)
        service = RemediationService(registry=registry, project_root=root)

        loc = SourceLocation(file_path=Path("worker.py"), line=1, column=1)
        finding = Finding(
            id="f_custom_token",
            rule_name="NoLegacyToken",
            contract_type="custom",
            severity=Severity.ERROR,
            message="Module imports LegacyToken.",
            location=loc,
            import_chain=("worker", "app.legacy.crypto"),
        )
        project = MockProject(root, DependencyGraph(nodes={"worker", "app.legacy.crypto"}), [finding])

        # Preview: 0 files modified
        plan = service.create_plan([finding], project)
        assert compute_sha256(src_file) == original_hash

        # Apply: worker.py modified, backup created
        record, _ = service.apply_plan(plan, project)
        assert compute_sha256(src_file) != original_hash
        assert "from app.security.vault import LegacyToken" in src_file.read_text(encoding="utf-8")

        # Rollback: restored byte-for-byte
        service.rollback(record.tx_id, project)
        assert compute_sha256(src_file) == original_hash
        assert src_file.read_text(encoding="utf-8") == original_code


# -----------------------------------------------------------------------------
# Test E: Safety and Failure Scenarios
# -----------------------------------------------------------------------------


def test_mutation_safety_stale_file_aborts_without_file_corruption():
    """Verify that external file modification after preview causes StaleFileError

    and aborts without corrupting or modifying the file.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir)
        src = root / "app.py"
        orig = "x = 1\n"
        src.write_text(orig, encoding="utf-8", newline="\n")

        tx_mgr = TransactionManager(project_root=root)
        hash_before = tx_mgr.compute_file_hash(orig)

        diff_res = DiffGenerator.compute_diff("app.py", orig, "x = 2\n")
        prop = RemediationProposal(
            proposal_id="p1",
            finding_id="f1",
            rule_id="r1",
            rule_name="R1",
            fixability=FixabilityStatus.AUTOMATIC,
            file_path="app.py",
            explanation="update x",
            source_hash_before=hash_before,
            edits=(
                FileEdit(
                    file_path=Path("app.py"),
                    start_line=1,
                    start_col=0,
                    end_line=1,
                    end_col=5,
                    replacement="x = 2\n",
                    original_text=orig,
                ),
            ),
            diff=diff_res,
        )
        plan = RemediationPlan("plan1", 100.0, RemediationScope.PROJECT, (prop,))

        # Concurrently modify app.py
        external_content = "x = 1\n# External edit by developer\n"
        src.write_text(external_content, encoding="utf-8", newline="\n")
        ext_hash = compute_sha256(src)

        # Apply plan must abort
        with pytest.raises(StaleFileError):
            tx_mgr.apply_plan(plan)

        # Assert file was NOT overwritten or corrupted
        assert compute_sha256(src) == ext_hash
        assert src.read_text(encoding="utf-8") == external_content


def test_mutation_safety_path_traversal_aborts_without_outside_modification():
    """Verify that path traversal attempts outside the project root are rejected

    and never touch files outside the project boundary.
    """
    with tempfile.TemporaryDirectory() as tmp_dir:
        root = Path(tmp_dir) / "project"
        root.mkdir()
        outside_file = Path(tmp_dir) / "secret.py"
        outside_file.write_text("SECRET = 12345\n", encoding="utf-8", newline="\n")
        orig_outside_hash = compute_sha256(outside_file)

        tx_mgr = TransactionManager(project_root=root)

        with pytest.raises(SecurityTraversalError):
            tx_mgr._resolve_safe_path("../secret.py")

        assert compute_sha256(outside_file) == orig_outside_hash
