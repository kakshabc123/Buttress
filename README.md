# Buttress

Buttress (`0.2.0a1`) is an offline-first Python architecture governance, dependency graph analysis, and AST auto-remediation toolkit. It combines static contract enforcement, LibCST source remediation with atomic rollback, baseline drift tracking, git-aware test impact analysis, external manifest verification, a Python SDK, a Click CLI, and a local loopback Web UI (`buttress show`).

## Core Capabilities

- **Architectural Contracts & Module Policies:** Enforce 7 built-in structural contracts (`forbidden`, `protected`, `layers`, `independence`, `acyclic_siblings`, `module_policy`, `public_interface`), declarative `custom` rules, explicit `[[modules]]` dependency boundaries, and custom Python entry-point plugins (`buttress.contracts`).
- **Dependency Graph & Cycle Analysis:** Build exact module graphs with afferent (`Ca`), efferent (`Ce`), instability (`I`), shortest-path queries, strongly connected cycle detection, and incremental SQLite AST caching (`SQLiteCacheStore`).
- **Automated AST Remediation & Rollback:** Preview unified LibCST diffs, validate conflict-free patches, verify fixes automatically after edits (`PostFixVerifier`), and roll back transactions atomically via mirrored file snapshots in `.buttress/backups/`.
- **Baselines, Drift & Test Impact:** Snapshot existing debt in `buttress.baseline.json`, fail CI strictly on net-new regressions, synchronize `[[modules]]` declarations (`buttress sync`), and map working-tree git diffs to impacted `pytest` targets (`buttress test`).
- **External Dependency Verification:** Cross-check imported third-party modules against declared requirements (`pyproject.toml` / requirements files) via `buttress check-external`.
- **CLI, SDK & Monochrome Web UI:** Inspect module graphs, contracts, violations, diffs, settings, reports (`JSON`, `SARIF 2.1.0`, `DOT`, `Mermaid`, plain text), and built-in help in a single-binary local Web UI bound strictly to loopback.

## Quick Start

Requires Python `>= 3.10`.

### Using `uv`

```bash
git clone https://github.com/v3ravani/buttress.git
cd buttress
uv sync --extra dev
uv run buttress --version
```

### Using `pip`

```bash
python -m venv .venv
# Linux / macOS: source .venv/bin/activate
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -e .
```

### First Scan and Check

```bash
buttress init
buttress scan
buttress check
buttress show
```

## Essential Configuration (`buttress.toml`)

```toml
source_roots = ["src"]
project_packages = ["my_app"]
strict = true
include_type_checking = true
include_external = false

[[contracts]]
name = "Clean Layers"
type = "layers"
containers = ["my_app"]
layers = ["api", "services", "domain", "infrastructure"]

[[contracts]]
name = "No Domain Web Imports"
type = "forbidden"
source_modules = ["my_app.domain"]
forbidden_modules = ["my_app.api"]
```

Configuration merges across 5 tiers: CLI arguments, `BUTTRESS_*` environment variables, `buttress.toml`, `[tool.buttress]` in `pyproject.toml`, and schema defaults.

## CLI Reference Overview

| Command | Purpose |
| --- | --- |
| `buttress init` | Auto-discover source roots and initialize `buttress.toml`. |
| `buttress scan` | Scan Python modules, update incremental cache, and summarize graph metrics. |
| `buttress check` | Evaluate configured contracts and module policies (`--json`, `--baseline`, `--diff`). |
| `buttress check-external` | Audit third-party imports against package manifests. |
| `buttress contracts audit` | Audit contract rules for conflicts, ineffective patterns, and stale suppressions. |
| `buttress fix` | Preview remediation proposals, apply atomic patches (`--apply`), view `--history`, or `--undo TX_ID`. |
| `buttress sync` | Synchronize actual imports with `[[modules]]` declarations in `buttress.toml`. |
| `buttress baseline` | Manage `buttress.baseline.json` (`create`, `update`, `diff`, `inspect`). |
| `buttress test` | Identify affected downstream modules and minimal `pytest` targets from git changes. |
| `buttress report` | Export architecture findings and graphs in `json`, `sarif`, `dot`, `mermaid`, or `plain`. |
| `buttress show` | Launch the local loopback Web UI and REST API server (`--port`, `--no-browser`). |
| `buttress doctor` | Verify Python runtime, git availability, configuration validity, cache health, and plugins. |

## Local Web UI (`buttress show`)

Running `buttress show` starts a local HTTP server bound strictly to loopback (`127.0.0.1`, `localhost`, or `::1`), providing interactive views for:
- Overview KPIs & architectural health telemetry
- Package-clustered interactive Architecture Graph & tabular inspection
- Dependency Explorer (shortest path & third-party manifest audit)
- Module Inspector (`Ca`, `Ce`, `I`, `__all__` public surface, callers & imports)
- Contracts & Policies builder + consistency audit
- Violations explorer
- Auto-Remediation diff workbench, Boundary Sync, & Undo History
- Test Impact, Baselines & Drift, Reports exporter, and live Settings / Help / About panels

## Remediation and Atomic Rollback

Buttress applies edits strictly inside the sandboxed project root:

```bash
buttress fix                  # Preview eligible proposals
buttress fix --apply          # Apply safe fixes with backup snapshot
buttress fix --history        # Inspect transaction ledger
buttress fix --undo <tx_id>   # Restore pre-fix file states atomically
```

Before applying or reverting, Buttress verifies SHA-256 content hashes to prevent clobbering concurrent manual edits (`StaleFileError` / `RollbackConflictError`).

## Testing and Quality Checks

```bash
uv run pytest
uv run ruff check src tests
uv run mypy src/buttress
```

To run headless Chromium E2E checks against the Web UI:

```bash
pytest tests/e2e/test_browser_audit.py -v
```

## Security Model

- The local HTTP server accepts only loopback bind hosts (`127.0.0.1`, `localhost`, `::1`), enforces `Host` header checks (DNS rebinding guard) and `Origin` header checks (CSRF guard), disallows wildcard CORS headers, and sets strict `Content-Security-Policy`, `X-Frame-Options: DENY`, and `X-Content-Type-Options: nosniff` headers.
- File serving, custom external manifest paths, and remediation backups reject path traversal outside project or static sandboxes (`SecurityTraversalError`).
- Git subprocess invocations execute without shell interpolation (`shell=False`) and reject flag-prefixed revision arguments (`VcsError`).

See [docs/security.md](docs/security.md) for details.

## Documentation Index

| Document | Focus |
| --- | --- |
| [docs/setup.md](docs/setup.md) | Installation (`uv`, `pip`), initialization, and environment verification |
| [docs/requirements.md](docs/requirements.md) | Python runtime versions, dependencies, platform support, and security constraints |
| [docs/system-architecture.md](docs/system-architecture.md) | Layer boundaries, internal packages, and concurrency model |
| [docs/data-flow.md](docs/data-flow.md) | Scanning, contract evaluation, remediation transactions, and UI sync flows |
| [docs/entity-relationship.md](docs/entity-relationship.md) | Domain models, graph entities, baseline records, and remediation history schema |
| [docs/contracts.md](docs/contracts.md) | All 7 built-in contract types, `[[modules]]`, and declarative custom rules |
| [docs/remediation.md](docs/remediation.md) | Built-in LibCST remediation rules, safety classification, and atomic rollback |
| [docs/cli.md](docs/cli.md) | Complete CLI commands, global flags, and exit codes (`0` through `130`) |
| [docs/api-reference.md](docs/api-reference.md) | Public Python SDK (`buttress.api`) and all HTTP REST API (`/api/v1/*`) routes |
| [docs/testing.md](docs/testing.md) | Unit, security, benchmark, lint, type-check, and Playwright E2E guides |
| [docs/security.md](docs/security.md) | Loopback binding, CORS/Origin/Host validation, sandboxing, and subprocess safety |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Error codes (`CFG_*`, `RES_*`, `SEC_*`, `REM_*`), diagnostics, and resolution steps |
| [docs/contributing.md](docs/contributing.md) | Contributor workflow, code standards, UI rules, and plugin extension guide |

## Contributing and License

- Contributor guidelines: [docs/contributing.md](docs/contributing.md)
- Maintainer: viraj ravani (`ravaniviraj@gmail.com`, `https://github.com/v3ravani`)
- License: Apache License 2.0
