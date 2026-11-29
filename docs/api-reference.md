# Public Python SDK and REST API Reference

Buttress exposes a high-level Python SDK under `buttress.api` and an embedded loopback REST API under `/api/v1/*` powering the `buttress show` Web UI. Both interfaces delegate directly to shared `ApplicationService` and `Project` orchestration primitives.

## 1. Public Python SDK (`buttress.api`)

All supported programmatic symbols are re-exported from `buttress.api`:

```python
from buttress.api import (
    Project,
    scan_project,
    build_dependency_graph,
    check_contracts,
    check_external_dependencies,
    sync_project,
    create_baseline,
    compare_with_baseline,
)
```

### Using the `Project` Facade

```python
from pathlib import Path
from buttress.api import Project
from buttress.remediation.models import RemediationScope

project = Project.open(root=Path("."), config_path=None, profile=None)

# 1. Incremental scan & coupling inspection
scan_res = project.scan(force=False)
graph = scan_res.graph
print("Modules:", len(graph.modules), "Edges:", len(graph.edges))

# 2. Evaluate contracts + module policies against optional baseline
active, suppressed, baseline_diff = project.check(apply_baseline=True)

# 3. Audit contract consistency (conflicts, ineffective rules, stale ignores)
audit = project.audit_contracts()

# 4. Plan LibCST remediations without modifying files
plan = project.plan_remediation(scope=RemediationScope.PROJECT)

# 5. Export reports (json, sarif, dot, mermaid, plain)
sarif_json = project.export_report(format="sarif")
```

### Functional Helpers Summary

| Function | Primary Arguments | Returns |
| --- | --- | --- |
| `scan_project(root, force=False, ...)` | `root: Path` | `ScanResult` containing graph, modules, imports, timing, and warnings |
| `build_dependency_graph(root, ...)` | `root: Path` | `DependencyGraph` |
| `check_contracts(root, apply_baseline=False)` | `root: Path` | `(active_violations, suppressed_violations, baseline_diff)` |
| `check_external_dependencies(root, manifest_path=None, include_optional=True, include_dev=True)` | `root: Path`, sandboxed `manifest_path` | `ExternalCheckResult` (`undeclared_imports`, `unused_declarations`) |
| `sync_project(root, prune=False, add=True, apply=False)` | `root: Path` | `SyncPlan` previewing or persisting `[[modules]]` changes |
| `create_baseline(root, ...)` | `root: Path` | `Baseline` written atomically to disk |
| `compare_with_baseline(root, ...)` | `root: Path` | `BaselineComparisonResult` (`new_violations`, `existing_violations`, `resolved_violations`) |

---

## 2. Local HTTP REST API (`/api/v1/*`)

The local server enforces loopback `Host` validation, loopback `Origin` CSRF validation, 10 MB body caps, and serialized access around `ButtressThreadingServer.api_lock`. All JSON error responses use consistent error envelopes (`{"error": {"code": "...", "message": "..."}}`).

### Workspace, Graph & Health Endpoints

| Method & Endpoint | Query / Body | Response Payload Highlights |
| --- | --- | --- |
| `GET /api/v1/project` | None | `name`, `root`, `source_roots`, `project_packages`, `module_count`, `edge_count`, `config_path` |
| `POST /api/v1/scan` | `?force=true|false` | Fresh scan summary (`files_scanned`, `cache_hits`, `cache_misses`, `modules_count`, `edges_count`, `duration_ms`) |
| `GET /api/v1/graph` | `?package=&module=` | `nodes` (with `id`, `package`, `afferent`, `efferent`, `instability`, `in_cycle`), `edges`, `packages` |
| `GET /api/v1/modules/{module_id}` | Path: dotted `module_id` | Coupling metrics, `file_path`, `direct_imports`, `direct_dependents`, `public_symbols` (`404` if unknown) |
| `GET /api/v1/cycles` | None | Strongly connected components (`cycles`, `count`) |
| `GET /api/v1/health` | None | `package_instability`, `cycle_density`, `contract_health_score`, `cache_stats` |

### Contracts & Violations Endpoints

| Method & Endpoint | Query / Body | Description |
| --- | --- | --- |
| `GET /api/v1/contracts` | None | List all declared contracts (`name`, `type`, `description`, `severity`, type fields) |
| `GET /api/v1/contracts/types` | None | Schema catalog (`contract_type`, `required_fields`, `optional_fields`, `is_builtin`) |
| `GET /api/v1/contracts/audit` | None | Contract consistency audit (`conflicts`, `ineffective`, `stale_suppressions`, `healthy`) |
| `GET /api/v1/contracts/{contract_name}` | Path: `contract_name` | Fetch one contract by exact name (`404` if absent) |
| `POST /api/v1/contracts` | JSON contract body | Create/update contract and persist cleanly to `buttress.toml` (`201`) |
| `PUT /api/v1/contracts/{contract_name}` | JSON contract body | Update contract fields and validate schema/severity (`200` / `400`) |
| `DELETE /api/v1/contracts/{contract_name}` | Path: `contract_name` | Remove contract (`200` or `404`) |
| `POST /api/v1/check` | Optional `{ "apply_baseline": bool }` | Evaluate contracts and return `passed`, `active_count`, `suppressed_count`, `violations` |
| `GET /api/v1/violations/{finding_id}` | Path: `finding_id` | Diagnostic view (`rule_name`, `severity`, `importer`, `imported`, `import_chain`, `message`, `location`) |

### Dependencies, Remediation, Verification & Settings Endpoints

| Method & Endpoint | Parameters | Description |
| --- | --- | --- |
| `GET /api/v1/dependencies/external` | `?include_optional=&include_dev=&strict_conditional=&manifest=` | Third-party dependency audit (`manifest` restricted to `project_root`; returns `403` on traversal) |
| `GET /api/v1/dependencies/path` | `?source=&target=` | Shortest dependency chain between two modules |
| `GET /api/v1/remediations/rules` | None | List registered built-in and entry-point remediation rules |
| `GET /api/v1/remediations/plan` | `?scope=project|file|contract|violation&file=&contract=&rule=` | Compute proposals, AST diffs, and conflict reports (`400` on invalid scope) |
| `GET /api/v1/remediations/preview/{finding_id}` | Path: `finding_id` | Preview unified diff and line-change counts for one finding |
| `POST /api/v1/remediations/apply` | JSON `{ "scope": ..., "proposal_ids": [...] }` | Execute transactional patch batch + verification (`200` / `400` / `409`) |
| `GET /api/v1/remediations/history` | None | Return `TransactionRecord` list sorted newest first |
| `POST /api/v1/remediations/undo` | JSON `{ "tx_id": "..." }` | Restore pre-fix backups atomically and mark transaction rolled back |
| `GET /api/v1/baseline` | None | Read current `buttress.baseline.json` metadata and entry counts |
| `POST /api/v1/baseline` | JSON `{ "update": bool }` | Create or refresh baseline file atomically |
| `GET /api/v1/baseline/diff` | None | Compare current check results against saved baseline |
| `GET /api/v1/sync/preview` | None | Preview pending `[[modules]]` `depends_on` additions/removals |
| `POST /api/v1/sync/apply` | JSON `{ "prune": bool, "add": bool }` | Write synchronized module policies to `buttress.toml` |
| `GET /api/v1/test-impact` | None | List modified files, impacted modules, and targeted pytest file paths |
| `GET /api/v1/reports/export` | `?format=json|sarif|dot|mermaid|plain` | Return rendered compliance artifact with download-ready MIME type |
| `GET /api/v1/settings` | None | Editable schema, current values, active `env_overrides`, and readonly runtime info |
| `PUT /api/v1/settings` | JSON `{ ...settings... }` | Validate editable keys and persist comment-preserving TOML updates |
| `GET /api/v1/help/cli` | None | Live introspected Click CLI commands, flags, examples, and troubleshooting catalog |
| `GET /api/v1/about` | None | Verified package metadata (`version`, `license`, `git_commit`, developer links, GitHub docs URLs) |
| `GET /api/v1/docs/{doc_id}` | Path: `doc_id` | Read cataloged repository documentation markdown content (`DOC_CATALOG` allowlist) |

### Response & Error Envelopes

Successful API calls return HTTP `200` (or `201` on creation / `204` on preflight) with UTF-8 JSON payloads. Rejections use a structured error envelope:

```json
{
  "error": {
    "code": "FORBIDDEN",
    "message": "Cross-origin request rejected for security."
  }
}
```

Example `POST /api/v1/check` response:

```json
{
  "passed": false,
  "active_count": 1,
  "suppressed_count": 0,
  "violations": [
    {
      "id": "f4a9c2b1...",
      "rule_name": "Clean Layered Architecture",
      "contract_type": "layers",
      "severity": "error",
      "importer": "ecommerce.domain",
      "imported": "ecommerce.web",
      "message": "Module 'ecommerce.domain' cannot import upward layer 'ecommerce.web'.",
      "is_suppressed": false
    }
  ]
}
```
