# Public Python SDK and HTTP API Reference

Buttress exposes both a programmatic Python SDK (`buttress.api`) and a local loopback JSON REST API (`/api/v1/*`) used by the Web UI (`buttress show`).

## 1. Public Python SDK (`buttress.api`)

Import entrypoints directly from `buttress.api`:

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

### Key `Project` Methods

| Method | Signature Highlights | Description |
| --- | --- | --- |
| `Project.open(root, config_path=None, profile=None)` | Classmethod returning `Project` | Load resolved configuration from `root` (defaults to `.`) using 5-tier precedence. |
| `scan(force=False)` | Returns `ScanResult` | Scan source roots, update incremental cache if enabled, and populate `DependencyGraph`. |
| `check(contracts=None, apply_baseline=False)` | Returns `(active, suppressed, baseline_diff)` | Evaluate contracts and module policies against the dependency graph. |
| `audit_contracts()` | Returns `dict[str, Any]` | Detect conflicting, ineffective, or stale-suppression contracts via `ContractAnalyzer`. |
| `sync(prune=False, add=True, apply=False)` | Returns `SyncPlan` | Compute or apply `[[modules]]` `depends_on` synchronization to `buttress.toml`. |
| `baseline(create=False, update=False)` | Returns `Baseline` / `BaselineComparisonResult` | Manage or diff against `buttress.baseline.json`. |
| `analyze_test_impact(base_ref=..., head_ref=..., include_uncommitted=True)` | Returns `TestImpactResult` | Map changed files transitively to impacted `pytest` modules. |
| `check_external_dependencies(manifest_path=None, include_optional=True, include_dev=True, strict_conditional=False)` | Returns `ExternalCheckResult` | Verify imports against declared package manifests (`manifest_path` sandboxed inside `project.root`). |
| `export_report(format="json", output_path=None)` | Returns formatted string | Render graph and findings as `json`, `sarif`, `dot`, `mermaid`, or `plain`. |
| `get_settings_payload()` / `update_settings(updates)` | Returns structured settings JSON | Inspect or atomically patch editable configuration keys in `buttress.toml`. |

## 2. Local HTTP REST API (`/api/v1/*`)

All routes require a validated loopback `Host` header and loopback `Origin` (when sent by browsers). Write endpoints serialize via `ButtressThreadingServer.api_lock`.

### Workspace, Graph, and Health

| Method & Path | Query / Body Parameters | Description |
| --- | --- | --- |
| `GET /api/v1/project` | None | Project metadata, source roots, package list, and module counts. |
| `POST /api/v1/scan` | `?force=true|false` | Trigger source scan and refresh graph cache. |
| `GET /api/v1/graph` | `?package=...&module=...` | Module nodes (with Ca, Ce, Instability, cycle flags), edges, and packages. |
| `GET /api/v1/modules/{module_id}` | Path parameter `module_id` | Detailed module imports, dependents, public symbols, and AST metrics. |
| `GET /api/v1/cycles` | None | Detected circular dependency Strongly Connected Components. |
| `GET /api/v1/health` | None | Aggregate package instability, cycle density, contract health, and scan timing metrics. |

### Contracts and Governance

| Method & Path | Query / Body Parameters | Description |
| --- | --- | --- |
| `GET /api/v1/contracts` | None | List all configured contracts and declarative rules. |
| `GET /api/v1/contracts/types` | None | List built-in and custom contract schemas (`required_fields`, `optional_fields`). |
| `GET /api/v1/contracts/audit` | None | Run contract conflict, effectiveness, and stale suppression audit. |
| `GET /api/v1/contracts/{contract_name}` | Path parameter `contract_name` | Retrieve a single contract definition by name. |
| `POST /api/v1/contracts` | JSON object (`name`, `type`, `severity`, fields) | Create a new contract and persist atomically to `buttress.toml`. |
| `PUT /api/v1/contracts/{contract_name}` | JSON object | Update an existing contract by name. |
| `DELETE /api/v1/contracts/{contract_name}` | Path parameter `contract_name` | Delete a contract definition (`404` if missing). |
| `POST /api/v1/check` | Optional JSON `{ "apply_baseline": bool }` | Execute contract evaluation returning active and suppressed violations. |
| `GET /api/v1/violations/{finding_id}` | Path parameter `finding_id` | Detailed diagnostic view and dependency trace for a specific finding. |

### Dependencies, Remediation, Verification, Settings, Help, and Docs

| Method & Path | Parameters | Description |
| --- | --- | --- |
| `GET /api/v1/dependencies/external` | `?include_optional=&include_dev=&strict_conditional=&manifest=` | External dependency declaration audit (sandboxed `manifest` path; `403` on escape). |
| `GET /api/v1/dependencies/path` | `?source=...&target=...` | Shortest import chain between two modules. |
| `GET /api/v1/remediations/rules` | None | Registered built-in and plugin remediation rules. |
| `GET /api/v1/remediations/plan` | `?scope=project|file|contract|violation&file=&contract=&rule=` | Compute proposals, AST diffs, and conflict reports (`400` on invalid scope). |
| `GET /api/v1/remediations/preview/{finding_id}` | Path parameter `finding_id` | Preview unified diff and impact for one finding. |
| `POST /api/v1/remediations/apply` | JSON `{ "scope": ..., "proposal_ids": [...] }` | Apply eligible proposals atomically with backup and post-fix verification. |
| `GET /api/v1/remediations/history` | None | List persisted `TransactionRecord` entries newest first. |
| `POST /api/v1/remediations/undo` | JSON `{ "tx_id": "..." }` | Roll back a remediation transaction atomically. |
| `GET /api/v1/baseline` | None | Inspect saved baseline counts and metadata. |
| `POST /api/v1/baseline` | JSON `{ "update": bool }` | Create or update `buttress.baseline.json`. |
| `GET /api/v1/baseline/diff` | None | Compare current findings against saved baseline (`new`, `existing`, `resolved`). |
| `GET /api/v1/sync/preview` | None | Preview `[[modules]]` `depends_on` additions and removals. |
| `POST /api/v1/sync/apply` | JSON `{ "prune": bool, "add": bool }` | Persist module boundary sync to `buttress.toml`. |
| `GET /api/v1/test-impact` | None | Changed files, downstream impacted modules, and targeted pytest node list. |
| `GET /api/v1/reports/export` | `?format=json|sarif|dot|mermaid|plain` | Export architecture graph and findings in the requested format. |
| `GET /api/v1/settings` | None | Return `editable`, `readonly`, `schema`, and `config_file` settings payload. |
| `PUT /api/v1/settings` | JSON `{ "settings": { ... } }` | Validate and persist editable settings cleanly to `buttress.toml`. |
| `GET /api/v1/help/cli` | None | Dynamic Click command catalog and troubleshooting guide. |
| `GET /api/v1/about` | None | Package version, license, repository URL, and developer metadata. |
| `GET /api/v1/docs/{doc_id}` | Path parameter matching `DOC_CATALOG` | Serve markdown content of verified repository documentation files. |
