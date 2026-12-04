"""Independent reproduction script for candidate bugs found during audit."""

from __future__ import annotations

import ast
import json
import sys
import tempfile
import threading
from pathlib import Path

from click.testing import CliRunner

results: dict[str, dict[str, object]] = {}


def record(name: str, reproduced: bool, detail: object) -> None:
    results[name] = {"reproduced": reproduced, "detail": detail}


def main() -> None:
    # 1. AnalysisService stale cache_dir reuse
    from buttress.application.analysis_service import AnalysisService
    from buttress.application.context import ApplicationContext
    from buttress.configuration.models import ButtressConfig

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        for d in ("p1", "p2"):
            (t / d / "src" / "pkg").mkdir(parents=True)
            (t / d / "src" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
            (t / d / "src" / "pkg" / "a.py").write_text("x = 1\n", encoding="utf-8")
        svc = AnalysisService()
        cfg = ButtressConfig(source_roots=["src"])
        svc.scan_project(ApplicationContext(project_root=t / "p1", cache_dir=t / "c1"), cfg)
        svc.scan_project(ApplicationContext(project_root=t / "p2", cache_dir=t / "c2"), cfg)
        c1_exists = (t / "c1" / "metadata.sqlite3").exists()
        c2_exists = (t / "c2" / "metadata.sqlite3").exists()
        record("analysis_service_stale_cache_dir", c1_exists and not c2_exists, {"c1_exists": c1_exists, "c2_exists": c2_exists})

    # 2. buttress show wrong exit code on PluginLoadError / SecurityTraversalError
    from buttress.cli.entrypoint import cli

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "src" / "pkg").mkdir(parents=True)
        (t / "src" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
        (t / "buttress.toml").write_text('source_roots = ["src"]\nplugins = ["../outside.py"]\n', encoding="utf-8")
        res = CliRunner().invoke(cli, ["--root", str(t), "show"])
        record("show_wrong_exit_code_on_security_error", res.exit_code == 3, {"exit_code": res.exit_code, "output": res.output.strip()})

    # 3. deadcode scan -o double stdout (Issue #119)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "src" / "pkg").mkdir(parents=True)
        (t / "src" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
        (t / "src" / "pkg" / "unused.py").write_text("def foo(): return 1\n", encoding="utf-8")
        (t / "buttress.toml").write_text('source_roots = ["src"]\n', encoding="utf-8")
        out_f = t / "dead.txt"
        res_with_out = CliRunner().invoke(cli, ["--root", str(t), "deadcode", "scan", "-o", str(out_f)])
        res_no_out = CliRunner().invoke(cli, ["--root", str(t), "deadcode", "scan"])
        file_text = out_f.read_text(encoding="utf-8")
        count_with_out = res_with_out.output.count("Buttress Dead-Code Candidate Scan")
        count_no_out = res_no_out.output.count("Buttress Dead-Code Candidate Scan")
        record(
            "deadcode_double_stdout",
            count_with_out == 2 and count_no_out == 1 and "Buttress Dead-Code Candidate Scan" in file_text,
            {
                "with_out_header_count": count_with_out,
                "without_out_header_count": count_no_out,
                "file_len": len(file_text),
                "exit_code": res_with_out.exit_code,
            },
        )

    # 4. buttress check -f json with baseline
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "src" / "pkg").mkdir(parents=True)
        (t / "src" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
        (t / "src" / "pkg" / "a.py").write_text("import pkg.b\n", encoding="utf-8")
        (t / "src" / "pkg" / "b.py").write_text("", encoding="utf-8")
        (t / "buttress.toml").write_text(
            'source_roots = ["src"]\n[[contracts]]\nname = "NoB"\ntype = "forbidden"\nsource_modules = ["pkg.a"]\nforbidden_modules = ["pkg.b"]\n',
            encoding="utf-8",
        )
        CliRunner().invoke(cli, ["--root", str(t), "baseline", "create"])
        res = CliRunner().invoke(cli, ["--root", str(t), "check", "-f", "json"])
        data = json.loads(res.output)
        record(
            "check_baseline_json_passed_mismatch",
            res.exit_code == 0 and data.get("passed") is False,
            {"exit_code": res.exit_code, "passed": data.get("passed"), "failed_contracts": data.get("failed_contracts"), "total_findings": data.get("total_findings")},
        )

    # 5. buttress init --non-interactive --yes still prompts (Issue #120)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "buttress.toml").write_text('source_roots = ["."]\n', encoding="utf-8")
        res = CliRunner().invoke(cli, ["--root", str(t), "init", "--non-interactive", "--yes"])
        record(
            "init_noninteractive_yes_prompts",
            "already exists. Overwrite? [y/N]" in res.output and res.exit_code == 1,
            {"exit_code": res.exit_code, "output": res.output.strip()},
        )

    # 6. buttress mod delete <missing> rewrites config
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        cfg = t / "buttress.toml"
        orig = '# keep comment\nsource_roots = ["."]\n'
        cfg.write_text(orig, encoding="utf-8")
        res = CliRunner().invoke(cli, ["--root", str(t), "mod", "delete", "missing.mod"])
        after = cfg.read_text(encoding="utf-8")
        record("mod_delete_missing_rewrites_toml", after != orig, {"exit_code": res.exit_code, "after": after})

    # 7. PluginLoader sys.modules leak on exec_module failure
    from buttress.plugins.loader import PluginLoader

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        plug = t / "broken_plug.py"
        plug.write_text("raise RuntimeError('boom')\n", encoding="utf-8")
        loader = PluginLoader(project_root=t)
        before_keys = set(sys.modules.keys())
        try:
            loader.load_file(plug)
        except Exception:
            pass
        leaked = [k for k in (set(sys.modules.keys()) - before_keys) if k.startswith("_buttress_plugin_")]
        record("plugin_loader_sys_modules_leak", len(leaked) > 0, {"leaked": leaked})

    # 8. install_pre_commit_hook(..., force=True) duplicates entry
    from buttress.integrations.pre_commit import install_pre_commit_hook

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        install_pre_commit_hook(t, force=False)
        install_pre_commit_hook(t, force=True)
        txt = (t / ".pre-commit-config.yaml").read_text(encoding="utf-8")
        record("pre_commit_force_duplicates", txt.count("id: buttress") > 1, {"count": txt.count("id: buttress")})

    # 9. Remediation semicolon-separated import targeting (Issue #109: all 3 rules)
    from types import SimpleNamespace
    from buttress.domain.finding import Finding, Severity
    from buttress.domain.module import SourceLocation
    from buttress.remediation.rules.builtin.lazy_import_wrapper import LazyImportWrapperRule
    from buttress.remediation.rules.builtin.remove_unused_forbidden_import import RemoveUnusedForbiddenImportRule
    from buttress.remediation.rules.builtin.type_checking_guard import WrapTypeCheckingGuardRule

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "a1.py").write_text("import os; import forbidden_mod\nx = forbidden_mod.val\n", encoding="utf-8")
        f1 = Finding(
            id="f1",
            rule_name="R1",
            contract_type="forbidden",
            severity=Severity.ERROR,
            message="Forbidden import 'forbidden_mod'",
            location=SourceLocation(Path("a1.py"), 1, 11),
            import_chain=("a1", "forbidden_mod"),
        )
        p1 = RemoveUnusedForbiddenImportRule().evaluate(f1, SimpleNamespace(project_root=t))
        edits1 = [(e.start_line, e.start_col, e.end_col, e.replacement) for e in p1.edits] if p1 else []

        (t / "a2.py").write_text(
            "import os; import target_mod\np = os.getcwd()\ndef fn(x: 'target_mod.T') -> None: pass\n",
            encoding="utf-8",
        )
        f2 = Finding(
            id="f2",
            rule_name="R2",
            contract_type="layers",
            severity=Severity.ERROR,
            message="Layer violation importing 'target_mod'",
            location=SourceLocation(Path("a2.py"), 1, 11),
            import_chain=("a2", "target_mod"),
        )
        p2 = WrapTypeCheckingGuardRule().evaluate(f2, SimpleNamespace(project_root=t))

        (t / "a3.py").write_text(
            "import os; import cycle_mod\ndef fn() -> object:\n    return cycle_mod.make()\n",
            encoding="utf-8",
        )
        f3 = Finding(
            id="f3",
            rule_name="R3",
            contract_type="acyclic_siblings",
            severity=Severity.ERROR,
            message="Circular dependency importing 'cycle_mod'",
            location=SourceLocation(Path("a3.py"), 1, 11),
            import_chain=("a3", "cycle_mod"),
        )
        p3 = LazyImportWrapperRule().evaluate(f3, SimpleNamespace(project_root=t))

        record(
            "remediation_semicolon_wrong_import",
            p1 is not None
            and p1.fixability.value == "automatic"
            and edits1 == [(1, 0, 11, "")]
            and p2 is not None
            and p2.fixability.value == "manual"
            and "Symbol 'os'" in p2.explanation
            and p3 is not None
            and p3.fixability.value == "manual"
            and "Symbol 'os'" in p3.explanation,
            {
                "remove_unused": {"fixability": p1.fixability.value, "edits": edits1, "explanation": p1.explanation},
                "type_checking_guard": {"fixability": p2.fixability.value, "explanation": p2.explanation},
                "lazy_import_wrapper": {"fixability": p3.fixability.value, "explanation": p3.explanation},
            },
        )

    # 10. SemanticImportTransformer.transform deletes co-located statement
    from buttress.remediation.transformer import SemanticImportTransformer

    res_sem = SemanticImportTransformer.transform(
        Path("a.py"),
        "x = 1; import old_mod\n",
        target_line=1,
        old_module="old_mod",
        new_module="new_mod",
    )
    record("semantic_transformer_deletes_colocated_stmt", "x = 1" not in res_sem.modified_source, {"transformed": res_sem.modified_source})

    # 11. SymbolUsageVisitor.visit_AnnAssign ignores node.target
    from buttress.remediation.rules.ast_utils import analyze_symbol_usage

    usage = analyze_symbol_usage(ast.parse("import forbidden_mod\nforbidden_mod.attr: int = 1\n"), "forbidden_mod")
    record("annassign_target_ignored", usage.total_references == 0, {"total_references": usage.total_references})

    # 12. wrap_in_type_checking fails on single-line existing if TYPE_CHECKING:
    from buttress.remediation.transformer import SourceCodeTransformer

    try:
        res_tc = SourceCodeTransformer.wrap_in_type_checking(
            Path("a.py"),
            "if TYPE_CHECKING: import typing_only\nimport target_mod\nx: 'target_mod.T'\n",
            target_line=2,
        )
        record("wrap_type_checking_single_line_if", False, {"transformed": res_tc.modified_source})
    except Exception as exc:
        record("wrap_type_checking_single_line_if", True, {"exc": f"{type(exc).__name__}: {exc}"})

    # 13. validate_host accepts userinfo and path/query + real HTTP request test (Issue #104)
    import http.client
    from buttress.api import Project
    from buttress.server.security import validate_host
    from buttress.server.server import ButtressServer

    http_statuses: dict[str, int] = {}
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "src" / "pkg").mkdir(parents=True)
        (t / "src" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
        (t / "buttress.toml").write_text('source_roots = ["src"]\n', encoding="utf-8")
        proj = Project.open(t)
        srv = ButtressServer(proj, host="127.0.0.1", port=0)
        srv.start_background()
        try:
            for label, host_hdr in [
                ("userinfo", f"evil.com@127.0.0.1:{srv.actual_port}"),
                ("path", f"127.0.0.1:{srv.actual_port}/evil"),
            ]:
                conn = http.client.HTTPConnection("127.0.0.1", srv.actual_port, timeout=5)
                conn.putrequest("GET", "/api/v1/project", skip_host=True)
                conn.putheader("Host", host_hdr)
                conn.endheaders()
                resp = conn.getresponse()
                resp.read()
                http_statuses[label] = resp.status
                conn.close()
        finally:
            srv.stop()

    record(
        "validate_host_userinfo_path_bypass",
        validate_host("evil.com@127.0.0.1:8765", 8765)
        and validate_host("127.0.0.1:8765/evil", 8765)
        and http_statuses.get("userinfo") == 200
        and http_statuses.get("path") == 200,
        {
            "userinfo_unit": validate_host("evil.com@127.0.0.1:8765", 8765),
            "path_unit": validate_host("127.0.0.1:8765/evil", 8765),
            "http_statuses": http_statuses,
        },
    )

    # 13b. path_utils.is_safe_subpath fallback on resolve() OSError (Issue #105)
    from unittest.mock import patch
    from buttress.utils.path_utils import is_safe_subpath

    base = Path("C:/safe_base")
    with patch.object(Path, "resolve", side_effect=OSError("ELOOP")):
        bypassed = is_safe_subpath(base / ".." / "outside.py", base)
    record("path_utils_resolve_oserror_bypass", bypassed is True, {"is_safe_subpath": bypassed})

    # 13c. Project.scan(force=True) stale cache_dir after buttress.toml edit (Issue #107)
    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "src" / "pkg").mkdir(parents=True)
        (t / "src" / "pkg" / "__init__.py").write_text("", encoding="utf-8")
        (t / "buttress.toml").write_text('source_roots = ["src"]\ncache_dir = ".cache_a"\n', encoding="utf-8")
        proj = Project.open(t)
        proj.scan()
        (t / "buttress.toml").write_text('source_roots = ["src"]\ncache_dir = ".cache_b"\n', encoding="utf-8")
        proj.scan(force=True)
        cm = proj._analysis_service.scanner.cache_manager
        record(
            "project_scan_force_stale_cache_dir",
            cm is not None and cm.cache_dir != (t / ".cache_b"),
            {"expected": str(t / ".cache_b"), "actual": str(cm.cache_dir) if cm else None},
        )

    # 14. update_toml_transaction nested inside locked_file_transaction deadlocks
    from buttress.utils.atomic_write import locked_file_transaction, update_toml_transaction

    with tempfile.TemporaryDirectory() as tmp:
        cfg = Path(tmp) / "buttress.toml"
        cfg.write_text('source_roots = ["."]\n', encoding="utf-8")
        try:
            with locked_file_transaction(cfg):
                update_toml_transaction(cfg, lambda d: d.setdefault("x", 1), timeout=0.3)
            record("update_toml_tx_nested_deadlock", False, {"ok": True})
        except Exception as exc:
            record("update_toml_tx_nested_deadlock", True, {"exc": f"{type(exc).__name__}: {exc}"})

    # 15. ModulePolicy ancestor false positive & wildcard _find_matching_policy
    from buttress.analysis.scanner import ProjectScanner
    from buttress.contracts.module_policy import ModulePolicyContract
    from buttress.domain.policy import ModulePolicy

    with tempfile.TemporaryDirectory() as tmp:
        t = Path(tmp)
        (t / "src" / "pkg" / "api").mkdir(parents=True)
        (t / "src" / "pkg" / "services").mkdir(parents=True)
        (t / "src" / "pkg" / "core").mkdir(parents=True)
        for init in (t / "src" / "pkg" / "__init__.py", t / "src" / "pkg" / "api" / "__init__.py", t / "src" / "pkg" / "services" / "__init__.py", t / "src" / "pkg" / "core" / "__init__.py"):
            init.write_text("", encoding="utf-8")
        (t / "src" / "pkg" / "services" / "user.py").write_text("x = 1\n", encoding="utf-8")
        (t / "src" / "pkg" / "api" / "routes.py").write_text("import pkg.services.user\n", encoding="utf-8")
        g = ProjectScanner().scan(t, ButtressConfig(source_roots=["src"])).graph
        mp = ModulePolicyContract(
            "MP",
            policies=[
                ModulePolicy(path="pkg", depends_on=("pkg.core",)),
                ModulePolicy(path="pkg.api", depends_on=("pkg.core", "pkg.services")),
            ],
        )
        mp_res = mp.evaluate(g)
        record("module_policy_ancestor_false_positive", len(mp_res.findings) > 0, {"findings": [f.message for f in mp_res.findings]})

    mp_wc = ModulePolicyContract("MPW", policies=[ModulePolicy(path="*", visibility=("pkg.entry",))])
    record("module_policy_wildcard_find_matching", mp_wc._find_matching_policy("pkg.services.user") is None, {"found": mp_wc._find_matching_policy("pkg.services.user")})

    # 16. ignore_imports dropped on public_interface and module_policy
    from buttress.contracts.registry import ContractRegistry

    reg = ContractRegistry()
    pi_c = reg.create_contract({"name": "PI", "type": "public_interface", "module_path": "pkg.infra", "public_interface": ["pub"], "ignore_imports": ["pkg.a -> pkg.infra.priv"]})
    mp_c = reg.create_contract({"name": "MP", "type": "module_policy", "policies": [], "ignore_imports": ["pkg.a -> pkg.b"]})
    record(
        "ignore_imports_dropped_pi_mp",
        not hasattr(pi_c, "ignore_imports") and not hasattr(mp_c, "ignore_imports"),
        {"pi_has": hasattr(pi_c, "ignore_imports"), "mp_has": hasattr(mp_c, "ignore_imports")},
    )

    # 17. extract_buttress_section non-dict [tool.buttress] raises AttributeError
    from buttress.configuration.loader import load_config

    with tempfile.TemporaryDirectory() as tmp:
        pyp = Path(tmp) / "pyproject.toml"
        pyp.write_text('[tool]\nbuttress = ["invalid"]\n', encoding="utf-8")
        try:
            load_config(pyp)
            record("pyproject_non_dict_buttress_attribute_error", False, {"ok": True})
        except Exception as exc:
            record("pyproject_non_dict_buttress_attribute_error", isinstance(exc, AttributeError), {"exc": f"{type(exc).__name__}: {exc}"})

    # 18. normalize_contracts_list silently drops malformed dict entries
    mc = ButtressConfig(contracts={"layers": ["invalid_entry"], "forbidden": 123})  # type: ignore[arg-type]
    record("malformed_dict_contracts_silently_dropped", mc.contracts == [], {"contracts": mc.contracts})

    # 19. writer.py triple-quote substring bug
    from buttress.configuration.writer import patch_toml_keys_preserving_comments

    patched = patch_toml_keys_preserving_comments(
        '[tool.buttress]\nguidance = \'"""\'\nstrict = true\n',
        {"guidance": "ok", "strict": False},
        is_pyproject=True,
    )
    record("writer_triple_quote_swallows_next_key", patched.count("strict") != 1 or 'guidance = "ok"' not in patched, {"patched": patched})

    # 20. extract_public_interface ignores AnnAssign __all__
    from buttress.analysis.interfaces import extract_public_interface

    iface = extract_public_interface('__all__: list[str] = ["PublicApi"]\ndef helper(): pass\nclass PublicApi: pass\n', Path("mod.py"))
    record("extract_public_interface_ignores_annassign", iface != ["PublicApi"], {"iface": iface})

    out = Path(__file__).resolve().parent / "verified_candidates.json"
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Verified {len(results)} candidates -> {out}")


if __name__ == "__main__":
    main()
