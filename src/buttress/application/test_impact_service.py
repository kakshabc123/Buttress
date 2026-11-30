"""Test impact analysis application service.

Identifies affected tests from git differences using dependency graph reachability.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from buttress.analysis.scanner import ProjectScanner
from buttress.configuration.discovery import discover_source_roots, find_config_file
from buttress.configuration.loader import load_config
from buttress.configuration.models import ButtressConfig
from buttress.domain.exceptions import VcsError
from buttress.infrastructure.vcs.git_adapter import GitAdapter


@dataclass
class TestImpactResult:
    """Result container for test impact analysis evaluation."""

    __test__ = False

    changed_files: list[Path]
    changed_modules: set[str]
    affected_modules: set[str]
    affected_test_files: list[Path]
    is_full_run_required: bool = False
    reason: str = ""

    @property
    def is_git_repository(self) -> bool:
        """True if analyzed workspace is inside a valid Git repository."""
        return "not a Git working tree" not in self.reason

    @property
    def run_all_tests(self) -> bool:
        """Alias for is_full_run_required."""
        return self.is_full_run_required

    @property
    def impacted_modules(self) -> set[str]:
        """Alias for affected_modules."""
        return self.affected_modules

    @property
    def impacted_test_files(self) -> list[Path]:
        """Alias for affected_test_files."""
        return self.affected_test_files


class TestImpactService:
    """Computes impacted tests based on Git diff and dependency graph transitive reachability."""

    __test__ = False

    def __init__(
        self,
        git_adapter: Optional[GitAdapter] = None,
        scanner: Optional[ProjectScanner] = None,
    ) -> None:
        self.git = git_adapter or GitAdapter()
        self.scanner = scanner or ProjectScanner()

    def run_test_impact_analysis(
        self,
        context: Any,
        config: Any,
        base_ref: str = "HEAD~1",
    ) -> TestImpactResult:
        """Execute test impact analysis using application context."""
        root = getattr(context, "project_root", Path.cwd())
        return self.compute_affected_tests(
            repo_dir=root,
            base_ref=base_ref,
            config=config,
        )

    @staticmethod
    def discover_test_files(tests_dir: Path) -> list[Path]:
        """Discover pytest test files matching `test_*.py` or `*_test.py` recursively."""
        if not tests_dir.is_dir():
            return []
        return sorted(set(tests_dir.rglob("test_*.py")) | set(tests_dir.rglob("*_test.py")))

    def compute_affected_tests(
        self,
        repo_dir: Path,
        base_ref: str = "HEAD~1",
        head_ref: str = "HEAD",
        config: Optional[ButtressConfig] = None,
        include_uncommitted: bool = True,
    ) -> TestImpactResult:
        """Analyze changes between revisions and determine affected pytest test files."""
        root = repo_dir.resolve()
        tests_dir = root / "tests"

        # Find all test files in project (support both test_*.py and *_test.py)
        all_test_files = self.discover_test_files(tests_dir)

        # 1. Check if git repo exists; if not, conservative fallback: select all tests
        if not self.git.is_git_repository(root):
            return TestImpactResult(
                changed_files=[],
                changed_modules=set(),
                affected_modules=set(),
                affected_test_files=all_test_files,
                is_full_run_required=True,
                reason="Repository is not a Git working tree; running all tests conservatively.",
            )

        # 2. Get changed files from Git
        try:
            changed_files = self.git.get_changed_files(root, base_ref, head_ref)
        except VcsError as exc:
            return TestImpactResult(
                changed_files=[],
                changed_modules=set(),
                affected_modules=set(),
                affected_test_files=all_test_files,
                is_full_run_required=True,
                reason=(
                    f"Git comparison failed ({exc.message}); "
                    "running all tests conservatively."
                ),
            )
        if include_uncommitted:
            uncommitted = self.git.get_uncommitted_changes(root)
            for u in uncommitted:
                if u not in changed_files:
                    changed_files.append(u)

        if not changed_files:
            return TestImpactResult(
                changed_files=[],
                changed_modules=set(),
                affected_modules=set(),
                affected_test_files=[],
                is_full_run_required=False,
                reason="Zero modified files detected across revisions.",
            )

        # 3. Check for core configuration changes (pyproject.toml, buttress.toml, conftest.py)
        # Core configuration changes require conservative full test run
        for f in changed_files:
            fname = f.name.lower()
            if fname in {"pyproject.toml", "buttress.toml", "setup.py", "setup.cfg", "conftest.py"}:
                return TestImpactResult(
                    changed_files=changed_files,
                    changed_modules=set(),
                    affected_modules=set(),
                    affected_test_files=all_test_files,
                    is_full_run_required=True,
                    reason=f"Core configuration or fixture changed ({fname}); running all tests.",
                )

        # 4. Resolve project configuration and scan project
        if config is None:
            cfg_path = find_config_file(root)
            config = load_config(cfg_path) if cfg_path else ButtressConfig()

        # Temporarily enable tests scanning and include tests/ so test->source edges resolve
        scan_cfg = config.model_copy(deep=True)
        scan_cfg.exclude_patterns = [p for p in scan_cfg.exclude_patterns if "test" not in p]
        if not scan_cfg.source_roots:
            discovered_roots = discover_source_roots(root)
            scan_cfg.source_roots = [
                "." if p.resolve() == root else p.resolve().relative_to(root).as_posix()
                for p in discovered_roots
            ]
        if tests_dir.is_dir():
            resolved_roots = [
                (root / r).resolve() if r != "." else root for r in scan_cfg.source_roots
            ] or [root]
            if not any(tests_dir == r or r in tests_dir.parents for r in resolved_roots):
                scan_cfg.source_roots = [*scan_cfg.source_roots, "tests"]

        scan_result = self.scanner.scan(root, scan_cfg)
        graph = scan_result.graph
        project = scan_result.project

        # 5. Map changed files to module names
        changed_modules = self.git.map_files_to_modules(changed_files, project)

        all_test_resolved = {p.resolve() for p in all_test_files}
        if not changed_modules:
            # If changed files are Python test files themselves
            test_files_changed = [f.resolve() for f in changed_files if f.resolve() in all_test_resolved]
            if test_files_changed:
                return TestImpactResult(
                    changed_files=changed_files,
                    changed_modules=set(),
                    affected_modules=set(),
                    affected_test_files=test_files_changed,
                    is_full_run_required=False,
                    reason=f"{len(test_files_changed)} test file(s) modified directly.",
                )

            # If changed files are documentation or non-Python assets
            return TestImpactResult(
                changed_files=changed_files,
                changed_modules=set(),
                affected_modules=set(),
                affected_test_files=[],
                is_full_run_required=False,
                reason="No Python source or test modules affected by changes.",
            )

        # 6. Compute transitive dependents closure for all changed modules
        affected_modules: set[str] = set(changed_modules)
        for mod in changed_modules:
            affected_modules.update(graph.transitive_dependents(mod))

        # 7. Identify test files that import any affected module
        selected_tests: set[Path] = set()

        # Also select test files that were directly modified
        for f in changed_files:
            resolved_f = f.resolve()
            if resolved_f in all_test_resolved:
                selected_tests.add(resolved_f)

        for test_file in all_test_files:
            # Find module corresponding to this test file
            for mod_name, module_obj in project.modules.items():
                if any(s.path.resolve() == test_file.resolve() for s in module_obj.source_files):
                    # Check if this test module depends on any affected module
                    deps = graph.transitive_dependencies(mod_name)
                    if any(dep in affected_modules for dep in deps):
                        selected_tests.add(test_file)
                    break

        return TestImpactResult(
            changed_files=changed_files,
            changed_modules=changed_modules,
            affected_modules=affected_modules,
            affected_test_files=sorted(selected_tests),
            is_full_run_required=bool(all_test_files) and len(selected_tests) == len(all_test_files),
            reason=f"Found {len(selected_tests)} test(s) impacted by {len(changed_modules)} changed module(s).",
        )
