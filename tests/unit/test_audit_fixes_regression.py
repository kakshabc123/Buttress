"""Regression tests covering bugs and half-implemented behaviors fixed during the deep audit."""

from __future__ import annotations

import json
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from unittest.mock import patch

import pytest
from click.testing import CliRunner

from buttress.api.project import Project
from buttress.cli.entrypoint import cli
from buttress.server.server import ButtressServer


@pytest.fixture
def cli_runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def sample_repo(tmp_path: Path) -> Path:
    src = tmp_path / "src" / "app"
    src.mkdir(parents=True)
    (src / "__init__.py").write_text("", encoding="utf-8")
    (src / "web.py").write_text("import app.domain\n", encoding="utf-8")
    (src / "domain.py").write_text("import app.models\n", encoding="utf-8")
    (src / "models.py").write_text("VALUE = 1\n", encoding="utf-8")
    (src / "orphan.py").write_text("UNUSED = 1\n", encoding="utf-8")

    (tmp_path / "buttress.toml").write_text(
        """source_roots = ["src"]
project_packages = ["app"]

[[contracts]]
name = "LayerRule"
type = "layers"
containers = ["app"]
layers = ["web", "domain", "models"]

[[modules]]
path = "app.web"
depends_on = ["app.stale_dep"]
""",
        encoding="utf-8",
    )
    return tmp_path


class TestCliAuditFixes:
    """Verify CLI argument handling, exit codes, output paths, and flag parity."""

    def test_scan_invalid_workspace_exits_with_code_2(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        res = cli_runner.invoke(cli, ["-r", str(sample_repo), "scan", "--workspace", "nonexistent"])
        assert res.exit_code == 2
        assert "Workspace Error" in res.output

    def test_nested_output_directories_created_cleanly(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        res_dc = cli_runner.invoke(
            cli, ["-r", str(sample_repo), "deadcode", "scan", "-f", "json", "-o", str(sample_repo / "out" / "dc.json")]
        )
        assert res_dc.exit_code == 0
        assert (sample_repo / "out" / "dc.json").is_file()

        res_map = cli_runner.invoke(
            cli, ["-r", str(sample_repo), "map", "-o", str(sample_repo / "nested" / "map.json")]
        )
        assert res_map.exit_code == 0
        assert (sample_repo / "nested" / "map.json").is_file()

        res_rep = cli_runner.invoke(
            cli, ["-r", str(sample_repo), "report", "app.web", "--external", "-o", str(sample_repo / "nested" / "rep.txt")]
        )
        assert res_rep.exit_code == 0
        assert (sample_repo / "nested" / "rep.txt").is_file()
        rep_txt = (sample_repo / "nested" / "rep.txt").read_text(encoding="utf-8")
        assert "External Dependencies" in rep_txt

    def test_sync_add_missing_and_remove_unused_flags_respected_non_interactively(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        # 1. --add-missing keeps existing app.stale_dep while adding app.domain
        res_add = cli_runner.invoke(cli, ["-r", str(sample_repo), "sync", "--add-missing", "--apply"])
        assert res_add.exit_code == 0
        proj = Project.open(sample_repo)
        web_mod = next(m for m in proj.config.modules if m.path == "app.web")
        assert "app.domain" in web_mod.depends_on
        assert "app.stale_dep" in web_mod.depends_on

        # 2. --remove-unused removes app.stale_dep cleanly
        res_rem = cli_runner.invoke(cli, ["-r", str(sample_repo), "sync", "--remove-unused", "--apply"])
        assert res_rem.exit_code == 0
        proj2 = Project.open(sample_repo)
        web_mod2 = next(m for m in proj2.config.modules if m.path == "app.web")
        assert web_mod2.depends_on == ["app.domain"]

    def test_baseline_includes_global_deprecated_dependencies(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        (sample_repo / "buttress.toml").write_text(
            """source_roots = ["src"]
project_packages = ["app"]

[[deprecated_dependencies]]
source = "app.web"
target = "app.domain"
reason = "Use service facade"
""",
            encoding="utf-8",
        )
        res = cli_runner.invoke(cli, ["-r", str(sample_repo), "baseline", "create"])
        assert res.exit_code == 0
        baseline_data = json.loads((sample_repo / "buttress.baseline.json").read_text(encoding="utf-8"))
        assert len(baseline_data["entries"]) >= 1

    def test_contracts_audit_reports_stale_suppressions_in_terminal(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        (sample_repo / "src" / "app" / "web.py").write_text(
            "import app.domain  # buttress: ignore[LayerRule]\n",
            encoding="utf-8",
        )
        res = cli_runner.invoke(cli, ["-r", str(sample_repo), "contracts", "audit"])
        assert res.exit_code == 0
        assert "Stale Inline Suppressions" in res.output
        assert "All contracts are healthy" not in res.output

    def test_show_inherits_root_config_option(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        custom_cfg = sample_repo / "custom_buttress.toml"
        custom_cfg.write_text('source_roots = ["src"]\nproject_packages = ["app"]\n', encoding="utf-8")

        with patch("buttress.cli.commands.show_cmd.start_server") as mock_start:
            res = cli_runner.invoke(
                cli,
                ["-r", str(sample_repo), "-c", str(custom_cfg), "show", "--no-browser"],
            )
            assert res.exit_code == 0
            mock_start.assert_called_once()
            passed_project = mock_start.call_args.kwargs["project"]
            assert passed_project.config_path == custom_cfg.resolve()

    def test_architecture_diff_scans_explicit_head_revision(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        subprocess.run(["git", "init"], cwd=sample_repo, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=sample_repo, check=True)
        subprocess.run(["git", "config", "user.name", "Test"], cwd=sample_repo, check=True)
        subprocess.run(["git", "add", "."], cwd=sample_repo, check=True)
        subprocess.run(["git", "commit", "-m", "v1"], cwd=sample_repo, check=True, capture_output=True)
        rev1 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=sample_repo, text=True).strip()

        (sample_repo / "src" / "app" / "extra.py").write_text("EXTRA = 1\n", encoding="utf-8")
        subprocess.run(["git", "add", "."], cwd=sample_repo, check=True)
        subprocess.run(["git", "commit", "-m", "v2"], cwd=sample_repo, check=True, capture_output=True)
        rev2 = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=sample_repo, text=True).strip()

        # Add uncommitted module in working tree; comparing --base rev1 --head rev2 must exclude uncommitted file
        (sample_repo / "src" / "app" / "uncommitted.py").write_text("TEMP = 1\n", encoding="utf-8")
        res = cli_runner.invoke(
            cli,
            ["-r", str(sample_repo), "diff", "--base", rev1, "--head", rev2, "-f", "json"],
        )
        assert res.exit_code == 0
        payload = json.loads(res.output)
        assert payload["added_modules"] == ["app.extra"]


class TestProjectAndApiAuditFixes:
    """Verify state synchronization, contract validation, rename replacement, and baseline check API."""

    def test_project_sync_updates_in_memory_modules(self, sample_repo: Path) -> None:
        proj = Project.open(sample_repo)
        assert proj.config.modules[0].depends_on == ["app.stale_dep"]
        _, changed = proj.sync(dry_run=False)
        assert changed is True
        web_mod = next(m for m in proj.config.modules if m.path == "app.web")
        assert web_mod.depends_on == ["app.domain"]

    def test_contract_api_validates_type_and_handles_rename_and_baseline_check(
        self, sample_repo: Path
    ) -> None:
        # Introduce a violation so baseline filtering can be tested
        (sample_repo / "src" / "app" / "models.py").write_text("import app.web\n", encoding="utf-8")
        proj = Project.open(sample_repo)
        server = ButtressServer(proj, host="127.0.0.1", port=0)
        url = server.start_background()
        try:
            # 1. Empty contract type or invalid severity returns 400 rather than mutating buttress.toml
            req_bad = urllib.request.Request(
                f"{url}api/v1/contracts",
                data=json.dumps({"name": "BadRule", "type": "   ", "severity": "invalid"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with pytest.raises(urllib.error.HTTPError) as exc_bad:
                urllib.request.urlopen(req_bad)
            assert exc_bad.value.code == 400

            # 2. Renaming a contract via PUT replaces old name instead of leaving duplicate
            req_rename = urllib.request.Request(
                f"{url}api/v1/contracts/LayerRule",
                data=json.dumps({
                    "name": "RenamedLayerRule",
                    "type": "layers",
                    "containers": ["app"],
                    "layers": ["web", "domain", "models"],
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="PUT",
            )
            with urllib.request.urlopen(req_rename) as resp_ren:
                assert resp_ren.status == 200

            with urllib.request.urlopen(f"{url}api/v1/contracts") as resp_list:
                names = [c["name"] for c in json.loads(resp_list.read().decode("utf-8"))["contracts"]]
                assert "RenamedLayerRule" in names
                assert "LayerRule" not in names

            # 3. Create baseline and verify POST /api/v1/check supports apply_baseline
            with urllib.request.urlopen(
                urllib.request.Request(f"{url}api/v1/baseline", data=b"{}", method="POST")
            ) as resp_base:
                assert resp_base.status == 200

            with urllib.request.urlopen(
                urllib.request.Request(
                    f"{url}api/v1/check",
                    data=json.dumps({"apply_baseline": True}).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
            ) as resp_chk:
                chk_data = json.loads(resp_chk.read().decode("utf-8"))
                assert chk_data["baseline_applied"] is True
                assert chk_data["active_count"] == 0
                assert chk_data["baselined_count"] >= 1

            # 4. Whitespace contract name or invalid severity returns 400
            req_blank = urllib.request.Request(
                f"{url}api/v1/contracts",
                data=json.dumps({"name": "   ", "type": "forbidden"}).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with pytest.raises(urllib.error.HTTPError) as exc_blank:
                urllib.request.urlopen(req_blank)
            assert exc_blank.value.code == 400
        finally:
            server.stop()

    def test_remediation_rule_blocks_path_traversal_reads(self, tmp_path: Path) -> None:
        from types import SimpleNamespace

        from buttress.domain.finding import Finding, Severity
        from buttress.domain.module import SourceLocation
        from buttress.remediation.rules.builtin.remove_unused_forbidden_import import (
            RemoveUnusedForbiddenImportRule,
        )

        workspace = tmp_path / "workspace"
        workspace.mkdir()
        outside = tmp_path / "outside_secret.py"
        outside.write_text("import os\n", encoding="utf-8")

        finding = Finding(
            id="f1",
            rule_name="TestRule",
            contract_type="forbidden",
            severity=Severity.ERROR,
            message="Forbidden import 'os'",
            location=SourceLocation(file_path=Path("../outside_secret.py"), line=1, column=0),
        )
        rule = RemoveUnusedForbiddenImportRule()
        ctx = SimpleNamespace(project_root=workspace)
        assert rule.can_remediate(finding, ctx) is False
        proposal = rule.evaluate(finding, ctx)
        assert proposal.fixability.value == "blocked"

    def test_discovery_handles_external_source_root(self, tmp_path: Path) -> None:
        from buttress.analysis.discovery import SourceInventoryScanner

        workspace = tmp_path / "workspace"
        workspace.mkdir()
        external_src = tmp_path / "shared_src" / "shared_pkg"
        external_src.mkdir(parents=True)
        (external_src / "__init__.py").write_text("", encoding="utf-8")
        (external_src / "util.py").write_text("X = 1\n", encoding="utf-8")

        scanner = SourceInventoryScanner(
            project_root=workspace,
            source_roots=[tmp_path / "shared_src"],
        )
        proj = scanner.scan_project()
        assert "shared_pkg.util" in proj.modules

    def test_relative_root_without_config_does_not_crash_precedence(
        self, cli_runner: CliRunner, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        empty_sub = tmp_path / "plain_dir"
        empty_sub.mkdir()
        monkeypatch.chdir(tmp_path)
        res = cli_runner.invoke(cli, ["-r", "plain_dir", "check"])
        assert res.exit_code == 0
        assert "No architectural contracts or module policies configured" in res.output

    def test_acyclic_siblings_cycle_fingerprints_deterministic_across_runs(
        self, tmp_path: Path
    ) -> None:
        from buttress.contracts.acyclic_siblings import AcyclicSiblingsContract
        from buttress.domain.graph import DependencyGraph
        from buttress.domain.import_statement import ImportKind, ImportStatement
        from buttress.domain.module import SourceLocation

        stmts = [
            ImportStatement("acme.auth.service", "acme.orders.models", SourceLocation(Path("a.py"), 2, 0), ImportKind.DIRECT),
            ImportStatement("acme.auth.tokens", "acme.shared.types", SourceLocation(Path("t.py"), 2, 0), ImportKind.DIRECT),
            ImportStatement("acme.shared.utils", "acme.users.models", SourceLocation(Path("u.py"), 2, 0), ImportKind.DIRECT),
            ImportStatement("acme.users.service", "acme.auth.permissions", SourceLocation(Path("us.py"), 2, 0), ImportKind.DIRECT),
            ImportStatement("acme.orders.service", "acme.users.service", SourceLocation(Path("o.py"), 2, 0), ImportKind.DIRECT),
        ]
        contract = AcyclicSiblingsContract(name="NoSiblingCycles", parent_package="acme")
        # Construct identical graph in shuffled insertion orders
        fp_fwd = [f.fingerprint for f in contract.evaluate(DependencyGraph.from_import_statements(stmts)).findings]
        fp_rev = [f.fingerprint for f in contract.evaluate(DependencyGraph.from_import_statements(list(reversed(stmts)))).findings]
        assert fp_fwd == fp_rev

    def test_terminal_report_escapes_rich_square_brackets(self) -> None:
        import io

        from rich.console import Console

        from buttress.application.report_service import ReportService
        from buttress.domain.contract import EvaluationSummary
        from buttress.domain.finding import Finding, Severity

        buf = io.StringIO()
        svc = ReportService(console=Console(file=buf, force_terminal=False, width=200))
        finding = Finding(
            id="f_brackets",
            rule_name="Naming[Rule]",
            contract_type="custom",
            severity=Severity.WARNING,
            message="does not match pattern '^[a-z0-9_]+$'",
        )
        svc.print_terminal_report([finding], EvaluationSummary())
        rendered = buf.getvalue()
        assert "[a-z0-9_]" in rendered

    def test_impact_service_indexes_sibling_tests_dir_in_src_layout(
        self, tmp_path: Path
    ) -> None:
        (tmp_path / "src" / "pkg").mkdir(parents=True)
        (tmp_path / "src" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
        (tmp_path / "src" / "pkg" / "core.py").write_text("VAL = 1\n", encoding="utf-8")
        (tmp_path / "tests").mkdir()
        (tmp_path / "tests" / "test_core.py").write_text("from pkg.core import VAL\n", encoding="utf-8")
        (tmp_path / "buttress.toml").write_text(
            'source_roots = ["src"]\nproject_packages = ["pkg"]\nexclude_patterns = ["tests/**"]\n',
            encoding="utf-8",
        )

        subprocess.run(["git", "init"], cwd=tmp_path, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.email", "t@e.com"], cwd=tmp_path, check=True)
        subprocess.run(["git", "config", "user.name", "T"], cwd=tmp_path, check=True)
        subprocess.run(["git", "add", "."], cwd=tmp_path, check=True)
        subprocess.run(["git", "commit", "-m", "init"], cwd=tmp_path, check=True, capture_output=True)

        (tmp_path / "src" / "pkg" / "core.py").write_text("VAL = 2\n", encoding="utf-8")
        imp = Project.open(tmp_path).analyze_test_impact(base_ref="HEAD")
        assert any(p.name == "test_core.py" for p in imp.affected_test_files)

    def test_remediation_convergent_edits_not_self_blocked_and_lazy_skips_nested_imports(
        self, tmp_path: Path
    ) -> None:
        from buttress.domain.finding import Finding, Severity
        from buttress.domain.module import SourceLocation
        from buttress.remediation.models import FixabilityStatus
        from buttress.remediation.rules.builtin.lazy_import_wrapper import LazyImportWrapperRule

        pkg = tmp_path / "src" / "app"
        pkg.mkdir(parents=True)
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "a.py").write_text("import app.b\n\ndef ok() -> int:\n    return 1\n", encoding="utf-8")
        (pkg / "b.py").write_text("VAL = 1\n", encoding="utf-8")
        (tmp_path / "buttress.toml").write_text(
            """source_roots = ["src"]
project_packages = ["app"]

[[contracts]]
name = "ForbidAtoB_One"
type = "forbidden"
source_modules = ["app.a"]
forbidden_modules = ["app.b"]

[[contracts]]
name = "ForbidAtoB_Two"
type = "forbidden"
source_modules = ["app.a"]
forbidden_modules = ["app.b"]
""",
            encoding="utf-8",
        )

        proj = Project.open(tmp_path)
        plan_unused = proj.evaluate_remediations()
        # Both contracts target unused top-level `import app.b` -> must NOT self-block
        assert len(plan_unused.eligible_proposals) == 1
        assert plan_unused.eligible_proposals[0].fixability == FixabilityStatus.AUTOMATIC

        # Already function-local import must not be offered for lazy_import_wrapper
        (pkg / "a.py").write_text("def ok() -> int:\n    from app.b import VAL\n    return VAL\n", encoding="utf-8")
        proj.scan(force=True)
        rule = LazyImportWrapperRule()
        finding_nested = Finding(
            id="f_nested",
            rule_name="ForbidAtoB_One",
            contract_type="forbidden",
            severity=Severity.ERROR,
            message="Nested import",
            location=SourceLocation(file_path=Path("src/app/a.py"), line=2, column=4),
        )
        assert rule.can_remediate(finding_nested, proj) is False

    def test_project_force_scan_recovers_after_external_cache_deletion(self, tmp_path: Path) -> None:
        import shutil

        pkg = tmp_path / "src" / "app"
        pkg.mkdir(parents=True)
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "a.py").write_text("import app.b\n", encoding="utf-8")
        (pkg / "b.py").write_text("VAL = 1\n", encoding="utf-8")
        (tmp_path / "buttress.toml").write_text(
            '[project]\nname = "app"\nsource_roots = ["src"]\n\n[[contracts]]\n'
            'name = "ForbidB"\ntype = "forbidden"\nsource_modules = ["app.a"]\nforbidden_modules = ["app.b"]\n',
            encoding="utf-8",
        )

        proj = Project.open(tmp_path)
        active1, _, _ = proj.check()
        assert len(active1) == 1

        # Simulate external cache clear / branch switch while Project/server stays open
        cache_dir = tmp_path / ".buttress"
        if cache_dir.exists():
            shutil.rmtree(cache_dir)
        (pkg / "a.py").write_text("VAL = 0\n", encoding="utf-8")

        res = proj.scan(force=True)
        assert res.files_scanned >= 1
        active2, _, _ = proj.check()
        assert len(active2) == 0

    def test_acyclic_siblings_detects_all_distinct_cycles_in_merged_scc(self) -> None:
        from buttress.contracts.acyclic_siblings import AcyclicSiblingsContract
        from buttress.domain.graph import DependencyGraph
        from buttress.domain.import_statement import ImportKind, ImportStatement
        from buttress.domain.module import SourceLocation

        stmts = [
            ImportStatement("acme.auth.svc", "acme.orders.mod", SourceLocation(Path("a.py"), 1, 0), ImportKind.DIRECT),
            ImportStatement("acme.orders.svc", "acme.users.mod", SourceLocation(Path("o.py"), 1, 0), ImportKind.DIRECT),
            ImportStatement("acme.users.svc", "acme.auth.mod", SourceLocation(Path("u.py"), 1, 0), ImportKind.DIRECT),
            # Bridge into second sub-cycle (notifications <-> inventory) forming one merged SCC
            ImportStatement("acme.orders.svc", "acme.notifications.svc", SourceLocation(Path("o.py"), 2, 0), ImportKind.DIRECT),
            ImportStatement("acme.notifications.svc", "acme.inventory.mod", SourceLocation(Path("n.py"), 1, 0), ImportKind.DIRECT),
            ImportStatement("acme.inventory.svc", "acme.notifications.svc", SourceLocation(Path("i.py"), 1, 0), ImportKind.DIRECT),
            ImportStatement("acme.inventory.svc", "acme.users.mod", SourceLocation(Path("i.py"), 2, 0), ImportKind.DIRECT),
        ]
        contract = AcyclicSiblingsContract(name="NoSiblingCycles", parent_package="acme")
        result = contract.evaluate(DependencyGraph.from_import_statements(stmts))
        chains = [tuple(f.import_chain) for f in result.findings]
        assert any("acme.auth" in c and "acme.orders" in c and "acme.users" in c for c in chains)
        assert any("acme.inventory" in c and "acme.notifications" in c for c in chains)

    def test_module_level_findings_include_file_location_for_zero_import_modules(self, tmp_path: Path) -> None:
        pkg = tmp_path / "src" / "acme"
        (pkg / "core").mkdir(parents=True)
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "core" / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "core" / "mod.py").write_text("import acme.BadLegacy\n", encoding="utf-8")
        (pkg / "BadLegacy.py").write_text("VALUE = 1\n", encoding="utf-8")
        (tmp_path / "buttress.toml").write_text(
            """source_roots = ["src"]
project_packages = ["acme"]

[[contracts]]
name = "LayerPolicy"
type = "layers"
containers = ["acme"]
layers = ["core", "low"]
optional_layers = ["low"]
exhaustive = true

[[contracts]]
name = "SnakeCase"
type = "declarative"
capability = "naming_convention"
severity = "warning"
module_pattern = "acme.*"
regex_pattern = "^[a-z0-9_]+$"

[[contracts]]
name = "ZeroDeps"
type = "declarative"
capability = "max_dependency_limit"
module_pattern = "acme.core.*"
metric = "efferent"
max_count = 0
""",
            encoding="utf-8",
        )

        active, _, _ = Project.open(tmp_path).check()
        by_rule = {f.rule_name: f for f in active}
        assert by_rule["LayerPolicy"].location is not None
        assert by_rule["LayerPolicy"].location.file_path.as_posix().endswith("src/acme/BadLegacy.py")
        assert by_rule["LayerPolicy"].import_chain == ("acme.BadLegacy",)
        assert by_rule["LayerPolicy"].to_dict()["import_chain"] == ["acme.BadLegacy"]
        assert by_rule["SnakeCase"].location is not None
        assert by_rule["SnakeCase"].location.file_path.as_posix().endswith("src/acme/BadLegacy.py")
        assert "acme.BadLegacy" in by_rule["ZeroDeps"].details.get("targets", [])

    def test_contracts_audit_supports_format_json_and_strict_exit(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        (sample_repo / "src" / "app" / "web.py").write_text(
            "import app.domain  # buttress: ignore[NoSuchRule]\n",
            encoding="utf-8",
        )
        res_fmt = cli_runner.invoke(cli, ["-r", str(sample_repo), "contracts", "audit", "-f", "json"])
        assert res_fmt.exit_code == 0
        payload = json.loads(res_fmt.output)
        assert len(payload["stale_suppressions"]) == 1

        res_strict = cli_runner.invoke(cli, ["-r", str(sample_repo), "contracts", "audit", "--strict"])
        assert res_strict.exit_code == 1

    def test_declarative_naming_convention_supports_full_dotted_path(self) -> None:
        from buttress.contracts.declarative import DeclarativeCapability, DeclarativeContract
        from buttress.domain.graph import DependencyGraph

        graph = DependencyGraph(
            nodes={"acme.services.order_svc", "acme.legacy.helper_mod", "acme.services.__init__"},
            edges={},
        )
        contract = DeclarativeContract(
            name="FullPathRule",
            capability=DeclarativeCapability.NAMING_CONVENTION.value,
            module_pattern="acme.*",
            regex_pattern=r"^acme\.services\.[a-z0-9_]+$",
            match_target="full_path",
        )
        res = contract.evaluate(graph)
        assert not res.passed
        assert len(res.findings) == 1
        assert res.findings[0].source_module == "acme.legacy.helper_mod"
        assert res.findings[0].details.get("match_target") == "full_path"

    def test_stale_inline_suppression_end_to_end_remediation_and_rollback(
        self, cli_runner: CliRunner, sample_repo: Path
    ) -> None:
        import urllib.request

        from buttress.remediation.models import FixabilityStatus, VerificationStatus
        from buttress.server.server import ButtressServer

        target = sample_repo / "src" / "app" / "web.py"
        original_text = "import os  # buttress: ignore[NoSuchRule]\n"
        target.write_text(original_text, encoding="utf-8")

        proj = Project.open(sample_repo)
        # Default plan excludes audit warnings so check()-only remediation semantics remain intact
        default_plan = proj.evaluate_remediations()
        assert all(p.rule_id != "remove_stale_ignore_comment" for p in default_plan.proposals)

        # CLI --include-stale surfaces the proposal
        cli_res = cli_runner.invoke(cli, ["-r", str(sample_repo), "fix", "--list", "--include-stale"])
        assert cli_res.exit_code == 0
        assert "1 violation(s) automatically fixable" in cli_res.output
        assert all(w in cli_res.output for w in ("Remove", "Obsolete", "Ignore"))

        # HTTP endpoint /api/v1/remediations/plan?include_stale=true exposes it
        srv = ButtressServer(Project.open(sample_repo), host="127.0.0.1", port=0)
        url = srv.start_background()
        try:
            with urllib.request.urlopen(f"{url}api/v1/remediations/plan?include_stale=true") as resp:
                api_plan = json.loads(resp.read().decode("utf-8"))
                assert any(p["rule_id"] == "remove_stale_ignore_comment" for p in api_plan["proposals"])
        finally:
            srv.stop()

        # Apply -> Verify -> Rollback via Project API
        stale_plan = proj.evaluate_remediations(include_stale_suppressions=True)
        stale_props = [p for p in stale_plan.proposals if p.rule_id == "remove_stale_ignore_comment"]
        assert len(stale_props) == 1
        assert stale_props[0].fixability == FixabilityStatus.AUTOMATIC

        tx, ver = proj.apply_remediations(plan=stale_plan, proposal_ids=[stale_props[0].proposal_id])
        assert ver.status == VerificationStatus.SUCCESS
        assert "NoSuchRule" not in target.read_text(encoding="utf-8")
        assert len(Project.open(sample_repo).audit_contracts()["stale_suppressions"]) == 0

        rb_rec, rb_ver = proj.rollback_remediation(tx.tx_id)
        assert rb_rec.rolled_back
        assert rb_ver.status == VerificationStatus.SUCCESS
        assert target.read_text(encoding="utf-8") == original_text

    def test_replace_with_public_facade_skips_private_and_forbidden_symbols(
        self, tmp_path: Path
    ) -> None:
        from buttress.domain.finding import Finding, Severity
        from buttress.domain.module import SourceLocation
        from buttress.remediation.rules.builtin.replace_with_public_facade import (
            ReplaceWithPublicFacadeRule,
        )

        pkg = tmp_path / "src" / "acme"
        (pkg / "billing").mkdir(parents=True)
        (pkg / "shipping").mkdir(parents=True)
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "billing" / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "shipping" / "__init__.py").write_text("__all__ = ['ShippingService']\n", encoding="utf-8")
        (pkg / "shipping" / "_carrier.py").write_text("class _CarrierClient:\n    pass\n", encoding="utf-8")
        (pkg / "billing" / "service.py").write_text(
            "from __future__ import annotations\nfrom acme.shipping._carrier import _CarrierClient\n\n"
            "def quote(c: _CarrierClient | None = None) -> int:\n    return 1\n",
            encoding="utf-8",
        )
        (tmp_path / "buttress.toml").write_text(
            """source_roots = ["src"]
project_packages = ["acme"]

[[contracts]]
name = "NoShip"
type = "forbidden"
source_modules = ["acme.billing.*"]
forbidden_modules = ["acme.shipping.*"]

[[modules]]
path = "acme.shipping"
public_interface = ["ShippingService"]
exclusive_interface = true
""",
            encoding="utf-8",
        )

        proj = Project.open(tmp_path)
        rule = ReplaceWithPublicFacadeRule()
        finding = Finding(
            id="f_priv",
            rule_name="NoShip",
            contract_type="forbidden",
            severity=Severity.ERROR,
            message="Forbidden import",
            location=SourceLocation(file_path=Path("src/acme/billing/service.py"), line=2, column=0),
            import_chain=("acme.billing.service", "acme.shipping._carrier"),
        )
        assert rule.can_remediate(finding, proj) is False


class TestPrePyPIReleaseAuditFixes:
    """Regression suite covering bugs fixed during pre-PyPI audit."""

    def test_domain_discovery_under_dot_prefixed_parent_and_recursive_includes(self, tmp_path: Path) -> None:
        from buttress.configuration.domain import DomainConfigDiscovery
        from buttress.configuration.loader import load_config

        repo = tmp_path / ".dot_workspace" / "repo"
        dom = repo / "src" / "pkg" / "billing"
        dom.mkdir(parents=True)
        (dom / "domain.toml").write_text(
            'name = "billing"\n[[modules]]\npath = "pkg.billing"\ndepends_on = ["pkg.shared"]\n',
            encoding="utf-8",
        )
        assert len(DomainConfigDiscovery.discover_domains(repo)) == 1

        inc2 = repo / "base.toml"
        inc2.write_text(
            'source_roots = ["alt"]\n[[contracts]]\nname = "RuleA"\ntype = "forbidden"\nsource_modules = ["a"]\nforbidden_modules = ["b"]\n',
            encoding="utf-8",
        )
        inc1 = repo / "mid.toml"
        inc1.write_text('includes = ["base.toml"]\n', encoding="utf-8")
        main_cfg = repo / "buttress.toml"
        main_cfg.write_text(
            'includes = ["mid.toml"]\nsource_roots = ["src"]\n[[contracts]]\nname = "RuleA"\ntype = "forbidden"\nsource_modules = ["c"]\nforbidden_modules = ["d"]\n',
            encoding="utf-8",
        )
        cfg = load_config(main_cfg)
        assert cfg.source_roots == ["src"]
        assert len(cfg.contracts) == 1
        assert cfg.contracts[0]["source_modules"] == ["c"]

    def test_protected_glob_module_policy_empty_interface_and_global_deprecation(self, tmp_path: Path) -> None:
        from buttress.application.contract_service import ContractService
        from buttress.configuration.models import ModuleConfig
        from buttress.contracts.module_policy import ModulePolicyContract
        from buttress.contracts.protected import ProtectedContract
        from buttress.contracts.registry import ContractRegistry
        from buttress.domain.finding import Severity
        from buttress.domain.graph import DependencyGraph
        from buttress.domain.import_statement import ImportKind, ImportStatement
        from buttress.domain.module import SourceLocation

        stmts = [
            ImportStatement("acme.shipping.svc", "acme.shipping._car", SourceLocation(Path("s.py"), 1, 0), ImportKind.DIRECT),
            ImportStatement("acme.billing.svc", "acme.shipping._car", SourceLocation(Path("b.py"), 1, 0), ImportKind.DIRECT),
            ImportStatement("acme.unconfigured", "acme.legacy", SourceLocation(Path("u.py"), 1, 0), ImportKind.DIRECT),
        ]
        graph = DependencyGraph.from_import_statements(stmts)

        prot = ProtectedContract("ProtGlob", packages=["acme.shipping.*"], allowed_importers=[])
        assert [f.import_chain[0] for f in prot.evaluate(graph).findings] == ["acme.billing.svc"]

        mp_empty = ModulePolicyContract(
            policies=[
                {"path": "acme.billing", "depends_on": ["*"]},
                {"path": "acme.shipping", "depends_on": ["*"], "public_interface": [], "exclusive_interface": True},
            ]
        )
        assert len(mp_empty.evaluate(graph).findings) >= 1

        svc = ContractService()
        contracts = svc.build_contracts(
            contract_dicts=[],
            module_policies=[ModuleConfig(path="acme.billing", depends_on=["*"])],
            deprecated_dependencies=[{"source": "*", "target": "acme.legacy", "reason": "Use v2"}],
        )
        active, _, _ = svc.evaluate_all(graph, contracts)
        assert any("acme.unconfigured" in f.message for f in active)

        reg = ContractRegistry(discover_entrypoints=False)
        fc = reg.create_contract({
            "name": "UIS",
            "type": "forbidden",
            "source_modules": ["a"],
            "forbidden_modules": ["b"],
            "unmatched_ignore_severity": "error",
        })
        assert fc.unmatched_ignore_severity == Severity.ERROR

    def test_sarif_gha_pytest_plugin_and_remediation_edge_fixes(self, tmp_path: Path) -> None:
        from unittest.mock import MagicMock, patch

        from buttress.application.test_impact_service import TestImpactResult
        from buttress.domain.finding import Finding, Severity
        from buttress.domain.module import SourceLocation
        from buttress.infrastructure.exporters.sarif import export_sarif
        from buttress.integrations.github_actions import format_github_annotation
        from buttress.integrations.pytest_plugin import pytest_collection_modifyitems
        from buttress.remediation.conflicts import ConflictDetector
        from buttress.remediation.models import (
            FileEdit,
            FixabilityStatus,
            RemediationPlan,
            RemediationProposal,
            RemediationScope,
            SafetyClassification,
        )
        from buttress.remediation.rules.builtin.lazy_import_wrapper import LazyImportWrapperRule
        from buttress.remediation.rules.builtin.type_checking_guard import WrapTypeCheckingGuardRule
        from buttress.remediation.transaction import TransactionManager
        from buttress.remediation.transformer import SourceCodeTransformer

        finding = Finding(
            id="f1",
            rule_name="R",
            contract_type="forbidden",
            severity=Severity.ERROR,
            message="m",
            location=SourceLocation(file_path=tmp_path / "src" / "a.py", line=3, column=0),
            import_chain=("a", "b"),
            fingerprint="fp",
        )
        sarif_data = json.loads(export_sarif([finding]))
        assert sarif_data["runs"][0]["results"][0]["locations"][0]["physicalLocation"]["region"]["startColumn"] >= 1
        assert "col=1" in format_github_annotation(finding, tmp_path)

        # Pytest plugin zero affected deselection
        cfg = MagicMock()
        cfg.getoption.side_effect = lambda opt, default=None: True if opt == "--buttress-impact" else default
        cfg.rootpath = tmp_path
        items = [MagicMock(path=tmp_path / "tests" / "test_a.py")]
        mock_svc = MagicMock()
        mock_svc.compute_affected_tests.return_value = TestImpactResult([], set(), set(), [], is_full_run_required=False)
        with patch("buttress.integrations.pytest_plugin.TestImpactService", return_value=mock_svc):
            pytest_collection_modifyitems(session=MagicMock(), config=cfg, items=items)
        assert items == []

        # Zero-width conflict detection
        e1 = FileEdit(Path("a.py"), 1, 0, 1, 0, "import x\n", "")
        e2 = FileEdit(Path("a.py"), 1, 0, 1, 0, "import y\n", "")
        p1 = RemediationProposal(
            proposal_id="p1",
            finding_id="f1",
            rule_id="r",
            rule_name="R",
            fixability=FixabilityStatus.AUTOMATIC,
            explanation="e1",
            safety=SafetyClassification.SAFE,
            file_path="a.py",
            source_hash_before="h",
            edits=(e1,),
        )
        p2 = RemediationProposal(
            proposal_id="p2",
            finding_id="f2",
            rule_id="r",
            rule_name="R",
            fixability=FixabilityStatus.AUTOMATIC,
            explanation="e2",
            safety=SafetyClassification.SAFE,
            file_path="a.py",
            source_hash_before="h",
            edits=(e2,),
        )
        assert len(ConflictDetector.detect_conflicts([p1, p2])) > 0

        # Submodule prefix preservation & not TYPE_CHECKING guard avoidance
        mod, _ = SourceCodeTransformer.replace_module_target(Path("a.py"), "from app.legacy.crypto import hash_pw\n", 1, "app.legacy", "app.v2")
        assert "from app.v2.crypto import hash_pw" in mod

        src_not_tc = "from typing import TYPE_CHECKING\nif not TYPE_CHECKING:\n    x = 1\nfrom b import B\ny: B\n"
        mod_tc, _ = SourceCodeTransformer.wrap_in_type_checking(Path("a.py"), src_not_tc, 4)
        assert "if not TYPE_CHECKING:\n    from b import B" not in mod_tc

        # WrapTypeCheckingGuard skips already-guarded import & LazyImportWrapper returns MANUAL on single-line def
        guarded = tmp_path / "guarded.py"
        guarded.write_text("from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from b import B\ny: 'B'\n", encoding="utf-8")
        ctx = type("Ctx", (), {"project_root": tmp_path})()
        f_g = Finding("fg", "R", "forbidden", Severity.ERROR, "m", SourceLocation(Path("guarded.py"), 3, 4), ("a", "b"), "fp")
        assert WrapTypeCheckingGuardRule().can_remediate(f_g, ctx) is False

        oneline = tmp_path / "oneline.py"
        oneline.write_text("from b import foo\ndef run(): return foo()\n", encoding="utf-8")
        f_ol = Finding("fol", "R", "forbidden", Severity.ERROR, "m", SourceLocation(Path("oneline.py"), 1, 0), ("a", "b"), "fp")
        assert LazyImportWrapperRule().evaluate(f_ol, ctx).fixability == FixabilityStatus.MANUAL

        # CRLF preservation + external backup_dir rollback
        crlf_file = tmp_path / "crlf.py"
        crlf_file.write_bytes(b"import bad\r\nx = 1\r\n")
        ext_backup = tmp_path.parent / f"ext_bkp_{tmp_path.name}"
        tm = TransactionManager(project_root=tmp_path, backup_dir=ext_backup)
        h_before = tm.compute_file_hash(crlf_file.read_text(encoding="utf-8"))
        plan = RemediationPlan(
            "pl",
            1.0,
            RemediationScope.PROJECT,
            proposals=(
                RemediationProposal(
                    proposal_id="p",
                    finding_id="f",
                    rule_id="r",
                    rule_name="R",
                    fixability=FixabilityStatus.AUTOMATIC,
                    explanation="rm",
                    safety=SafetyClassification.SAFE,
                    file_path="crlf.py",
                    source_hash_before=h_before,
                    edits=(FileEdit(Path("crlf.py"), 1, 0, 2, 0, ""),),
                ),
            ),
        )
        assert "safe_eligible_proposals_count" in plan.to_dict()
        rec = tm.apply_plan(plan)
        assert b"\r\n" in crlf_file.read_bytes()
        rb = tm.rollback_transaction(rec.tx_id)
        assert rb.rolled_back and crlf_file.read_bytes() == b"import bad\r\nx = 1\r\n"

    def test_cli_zero_contracts_external_json_exit_deadcode_doctor_init_sync(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        from buttress.application.sync_service import SyncService

        # 1. check -f json with 0 contracts
        empty_dir = tmp_path / "empty_p"
        empty_dir.mkdir()
        r0 = cli_runner.invoke(cli, ["-r", str(empty_dir), "check", "-f", "json"])
        assert r0.exit_code == 0
        assert json.loads(r0.output)["total_contracts"] == 0

        # 2. check-external -f json exits 1 on undeclared import
        app = tmp_path / "ext_app"
        (app / "src" / "pkg").mkdir(parents=True)
        (app / "pyproject.toml").write_text('[project]\nname="pkg"\nversion="0.1"\ndependencies=[]\n', encoding="utf-8")
        (app / "buttress.toml").write_text('source_roots = ["src"]\nproject_packages = ["pkg"]\n', encoding="utf-8")
        (app / "src" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
        (app / "src" / "pkg" / "mod.py").write_text("import click\n", encoding="utf-8")
        r_ext = cli_runner.invoke(cli, ["-r", str(app), "check-external", "-f", "json"])
        assert r_ext.exit_code == 1

        # 3. deadcode scan -o in terminal mode
        dc_file = tmp_path / "dc.txt"
        r_dc = cli_runner.invoke(cli, ["-r", str(app), "deadcode", "scan", "-o", str(dc_file)])
        assert r_dc.exit_code == 0 and dc_file.is_file()

        # 4. doctor broken config exits 1
        (app / "buttress.toml").write_text("bad = [", encoding="utf-8")
        r_doc = cli_runner.invoke(cli, ["-r", str(app), "doctor"])
        assert r_doc.exit_code == 1

        # 5. buttress init writes relative source_roots
        fresh = tmp_path / "fresh"
        (fresh / "src" / "myapp").mkdir(parents=True)
        (fresh / "src" / "myapp" / "__init__.py").write_text("", encoding="utf-8")
        r_init = cli_runner.invoke(cli, ["-r", str(fresh), "init"])
        assert r_init.exit_code == 0
        assert 'source_roots = [\n    "src",\n]' in (fresh / "buttress.toml").read_text(encoding="utf-8")

        # 6. SyncService preserves unproposed [[modules]] entries
        cfg_sync = tmp_path / "sync.toml"
        cfg_sync.write_text('[[modules]]\npath = "pkg.existing"\ndepends_on = []\n', encoding="utf-8")
        SyncService().apply_sync(cfg_sync, {"pkg.added": ["pkg.shared"]})
        txt = cfg_sync.read_text(encoding="utf-8")
        assert "pkg.existing" in txt and "pkg.added" in txt

    def test_utility_module_policy_missing_config_exit_3_and_configured_cache_dir(self, cli_runner: CliRunner, tmp_path: Path) -> None:
        from buttress.contracts.module_policy import ModulePolicyContract
        from buttress.domain.graph import DependencyGraph
        from buttress.domain.import_statement import ImportKind, ImportStatement
        from buttress.domain.module import SourceLocation

        # 1. is_utility allows implicit imports unless cannot_depend_on explicitly forbids
        stmts = [
            ImportStatement("app.orders", "app.utils", SourceLocation(Path("o.py"), 1, 0), ImportKind.DIRECT),
            ImportStatement("app.blocked", "app.utils", SourceLocation(Path("b.py"), 1, 0), ImportKind.DIRECT),
        ]
        graph = DependencyGraph.from_import_statements(stmts)
        mp = ModulePolicyContract(
            policies=[
                {"path": "app.utils", "depends_on": [], "is_utility": True},
                {"path": "app.orders", "depends_on": []},
                {"path": "app.blocked", "depends_on": [], "cannot_depend_on": ["app.utils"]},
            ]
        )
        res = mp.evaluate(graph)
        assert [f.import_chain[0] for f in res.findings] == ["app.blocked"]

        # 2. Missing explicit -c config exits with code 3 (ConfigurationError), and -c works after subcommand
        app = tmp_path / "app"
        (app / "src" / "pkg").mkdir(parents=True)
        (app / "src" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
        r_missing = cli_runner.invoke(cli, ["-r", str(app), "-c", "nonexistent.toml", "check"])
        assert r_missing.exit_code == 3

        custom_cfg = app / "custom.toml"
        custom_cfg.write_text('source_roots = ["src"]\nproject_packages = ["pkg"]\ncache_dir = ".custom_cache"\n', encoding="utf-8")
        r_scan = cli_runner.invoke(cli, ["scan", "-r", str(app), "-c", str(custom_cfg)])
        assert r_scan.exit_code == 0
        assert (app / ".custom_cache" / "metadata.sqlite3").is_file()
        r_cache = cli_runner.invoke(cli, ["-r", str(app), "-c", str(custom_cfg), "cache", "status"])
        collapsed_output = "".join(r_cache.output.split()).replace("│", "")
        assert r_cache.exit_code == 0 and ".custom_cache" in collapsed_output
