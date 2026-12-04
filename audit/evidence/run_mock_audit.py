"""Audit harness exercising Buttress Python SDK, REST API, and Remediation on mock_codebase."""

from __future__ import annotations

import json
import shutil
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from buttress.api import Project
from buttress.server.server import ButtressServer


def main() -> None:
    mock_root = Path(__file__).resolve().parents[1] / "mock_codebase"
    if not mock_root.is_dir():
        raise SystemExit(
            f"Local-only mock fixture not found at '{mock_root}'. "
            "audit/mock_codebase/ is intentionally excluded from Git and PyPI distributions; "
            "see audit/MOCK_CODEBASE_SPEC.md to recreate or supply it locally before running this harness."
        )
    out_dir = Path(__file__).resolve().parent / "api"
    out_dir.mkdir(parents=True, exist_ok=True)

    proj = Project.open(mock_root)
    scan_res = proj.scan(force=True)
    active, suppressed, summary = proj.check()
    audit_res = proj.audit_contracts()
    ext_res = proj.check_external_dependencies()
    plan = proj.evaluate_remediations(scope="project", include_stale_suppressions=True)

    sdk_report = {
        "node_count": scan_res.graph.node_count,
        "edge_count": scan_res.graph.edge_count,
        "cycles": scan_res.graph.find_cycles(),
        "unresolved_count": len(scan_res.unresolved_imports),
        "unresolved": [
            {
                "source": u.source_module,
                "target": u.target_module,
                "file": str(u.location.file_path),
                "line": u.location.line,
            }
            for u in scan_res.unresolved_imports
        ],
        "active_findings": len(active),
        "suppressed_findings": len(suppressed),
        "summary_passed": summary.passed,
        "audit_healthy": audit_res["healthy"],
        "audit_conflicts": audit_res["conflicts"],
        "audit_ineffective": audit_res["ineffective"],
        "audit_stale": audit_res["stale_suppressions"],
        "audit_eval_errors": audit_res.get("evaluation_errors", []),
        "ext_status": ext_res.to_dict().get("status"),
        "ext_uninstalled": sorted(ext_res.uninstalled_modules),
        "ext_undeclared": sorted(ext_res.undeclared_modules),
        "remediation_proposals": len(plan.proposals),
        "remediation_conflicts": len(plan.conflicts),
        "export_dot_len": len(proj.export_report("dot")),
        "export_mermaid_len": len(proj.export_report("mermaid")),
        "export_sarif_len": len(proj.export_report("sarif")),
        "export_plain_len": len(proj.export_report("plain")),
    }
    (out_dir / "sdk_summary.json").write_text(json.dumps(sdk_report, indent=2), encoding="utf-8")

    # Test REST API against mock_codebase
    srv = ButtressServer(proj, host="127.0.0.1", port=0)
    url = srv.start_background()
    api_results: dict[str, object] = {}
    try:
        endpoints = [
            "/api/v1/project",
            "/api/v1/graph",
            "/api/v1/modules/shop.services.order_service",
            "/api/v1/modules/nonexistent.mod",
            "/api/v1/cycles",
            "/api/v1/health",
            "/api/v1/contracts",
            "/api/v1/contracts/types",
            "/api/v1/contracts/audit",
            "/api/v1/dependencies/external",
            "/api/v1/dependencies/path?source=shop.web.routes&target=shop.infra.db",
            "/api/v1/remediations/rules",
            "/api/v1/remediations/plan?scope=project&include_stale=true",
            "/api/v1/settings",
            "/api/v1/help/cli",
            "/api/v1/about",
            "/api/v1/docs/setup",
            "/api/v1/docs/nonexistent_doc",
        ]
        for ep in endpoints:
            print(f"GET {ep}", flush=True)
            req = urllib.request.Request(f"{url.rstrip('/')}{ep}")
            try:
                with urllib.request.urlopen(req, timeout=30) as resp:
                    body = json.loads(resp.read().decode("utf-8"))
                    api_results[ep] = {"status": resp.status, "keys": sorted(body.keys()) if isinstance(body, dict) else type(body).__name__}
            except urllib.error.HTTPError as exc:
                api_results[ep] = {"status": exc.code, "body": exc.read().decode("utf-8", errors="replace")}
    finally:
        srv.stop()
    (out_dir / "rest_endpoints.json").write_text(json.dumps(api_results, indent=2), encoding="utf-8")

    # Test Remediation apply & undo on a disposable copy
    with tempfile.TemporaryDirectory() as tmp:
        copy_root = Path(tmp) / "mock_copy"
        shutil.copytree(mock_root, copy_root, ignore=shutil.ignore_patterns(".buttress"))
        p_copy = Project.open(copy_root)
        tx, ver = p_copy.apply_remediations(include_stale_suppressions=True)
        rb, rb_ver = p_copy.rollback_remediation(tx.tx_id)
        rem_report = {
            "tx_id": tx.tx_id,
            "modified_files": tx.modified_files,
            "verification_status": ver.status.value,
            "rolled_back": rb.rolled_back,
            "rollback_verification": rb_ver.status.value,
        }
        (out_dir / "remediation_disposable.json").write_text(json.dumps(rem_report, indent=2), encoding="utf-8")

    print("Audit harness completed successfully.")


if __name__ == "__main__":
    main()
