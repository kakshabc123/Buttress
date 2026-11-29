<p align="center">
  <img src="docs/assets/buttress-logo.png" alt="Buttress Architecture Governance" width="128" />
</p>

<h1 align="center">Buttress</h1>

<p align="center">
  <strong>Offline-first Python architecture governance, dependency graph analysis, and LibCST auto-remediation platform.</strong><br />
  Version <code>0.2.0a1</code> | Python <code>&gt;=3.10</code> | License <code>Apache-2.0</code>
</p>

Buttress analyzes Python repositories locally without network telemetry, constructs an exact module dependency graph, enforces declarative architectural contracts and module boundaries, proposes conflict-checked LibCST remediations with reversible backup snapshots, tracks architectural drift with fingerprinted baselines, maps git changes to impacted `pytest` targets, and ships an integrated loopback Web UI (`buttress show`).

---

## Table of Contents

1. [Why Buttress](#why-buttress)
2. [Core Capabilities](#core-capabilities)
3. [Requirements & Installation](#requirements--installation)
4. [Quick Start Walkthrough](#quick-start-walkthrough)
5. [Configuration & 5-Tier Precedence](#configuration--5-tier-precedence)
6. [Contracts & Boundary Governance](#contracts--boundary-governance)
7. [Automated AST Remediation & Rollback](#automated-ast-remediation--rollback)
8. [Baselines, Sync, External Deps & Test Impact](#baselines-sync-external-deps--test-impact)
9. [Local Web UI (`buttress show`)](#local-web-ui-buttress-show)
10. [CLI Command Overview](#cli-command-overview)
11. [Public Python SDK (`buttress.api`)](#public-python-sdk-buttressapi)
12. [CI/CD, Pre-Commit & Pytest Integrations](#cicd-pre-commit--pytest-integrations)
13. [Security Architecture](#security-architecture)
14. [Testing & Verification](#testing--verification)
15. [Documentation Index](#documentation-index)
16. [Contributing & License](#contributing--license)

---

## Why Buttress

As Python codebases and monorepos scale, implicit cross-module coupling erodes modularity, slows down test feedback loops, and creates brittle circular imports. Buttress solves architectural erosion at three stages of the engineering lifecycle:

- **Prevention:** Codify boundaries (clean layers, isolated vertical slices, protected internal helpers, explicit `[[modules]]` policies, and custom declarative rules) in versioned `buttress.toml` or `pyproject.toml`.
- **Remediation:** Move beyond lint warnings. Buttress uses concrete syntax trees (`libcst`) to inspect and patch safe structural violations (unused forbidden imports, `TYPE_CHECKING` guards, public facade rewrites, stale ignore cleanups) with pre-edit SHA-256 verification and atomic undo snapshots.
- **Verification & Visibility:** Adopt gradually via fingerprinted `buttress.baseline.json` regression gates, run only transitively affected `pytest` files during PR iteration, export SARIF 2.1.0 annotations for GitHub Code Scanning, and explore system topology visually in the local Web UI.

---

## Core Capabilities

| Capability | Summary | Entry Points |
| --- | --- | --- |
| Structural Contracts | Enforce `forbidden`, `protected`, `layers`, `independence`, `acyclic_siblings`, `module_policy`, `public_interface`, and `custom` rules. | `buttress check`, `buttress contracts audit`, SDK, Web UI |
| Module Boundaries (`[[modules]]`) | Explicit allowlists (`depends_on`), denylists (`cannot_depend_on`), `visibility`, domain tags, and deprecated dependency warnings. | `buttress mod`, `buttress sync`, `buttress.toml` |
| Dependency Graph & Metrics | Fast Grimp-backed directed graph with SQLite AST caching, `Ca`/`Ce`/`Instability`, shortest-path tracing, and cycle detection. | `buttress scan`, `buttress graph`, `buttress explain` |
| LibCST Auto-Remediation | 6 built-in rules plus `buttress.remediations` plugins, conflict detection, post-fix verification, and transactional undo. | `buttress fix`, Web UI Auto-Remediation |
| Baselines & Drift Detection | Fingerprint existing debt cleanly (`buttress.baseline.json`) and fail CI strictly on net-new violations. | `buttress baseline create/diff/update/inspect` |
| Git Diff & Test Impact | Compute downstream transitive blast radius from uncommitted changes or commit ranges and filter `pytest` runs. | `buttress test`, `pytest --buttress-impact` |
| External Dependency Audit | Cross-check third-party imports against `pyproject.toml` and requirements manifests. | `buttress check-external`, Web UI Dependency Explorer |
| Reporting & Visualization | Export `json`, `sarif`, `dot`, `mermaid`, and `plain` outputs, or inspect live via localhost Web UI. | `buttress report`, `buttress show` |

---

## Requirements & Installation

Buttress requires **Python `>= 3.10`** on Windows, Linux, or macOS. Git is optional and required only for diff-based analysis and test impact filtering.

### Install with `uv` (Recommended for Development)

```bash
git clone https://github.com/v3ravani/buttress.git
cd buttress
uv sync --extra dev
uv run buttress --version
```

### Install with `pip`

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

# Core CLI, SDK, Analysis Engine & Web UI:
pip install -e .

# Optional extras:
pip install -e ".[test]"   # pytest + pytest-cov
pip install -e ".[e2e]"    # playwright headless Chromium test suite
pip install -e ".[dev]"    # full contributor suite (pytest, mypy, ruff, playwright)
```

Verify installation and environment health:

```bash
buttress --version
buttress doctor
```

---

## Quick Start Walkthrough

Run the full governance workflow from the root of any Python repository in five commands:

### 1. Discover Source Roots & Generate Configuration

```bash
buttress init
```

Buttress inspects common layouts (`src/`, flat packages, multi-package monorepos), infers `source_roots` and `project_packages`, and writes an initial `buttress.toml`. Use `buttress configure` for interactive setup.

### 2. Build the Dependency Graph & Run Contract Checks

```bash
buttress scan
buttress check
buttress contracts audit
```

- `buttress scan` parses Python imports using AST/LibCST and populates `.buttress/cache/buttress_cache.db`.
- `buttress check` evaluates all declared contracts and `[[modules]]` policies, respecting `# buttress: ignore` suppressions.
- `buttress contracts audit` checks for contradictory rules, unused contracts matching zero modules, or stale inline suppressions.

### 3. Inspect Visually in the Local Web UI

```bash
buttress show
```

Starts a loopback-only HTTP server (`http://127.0.0.1:8765`) displaying Overview KPIs, the package-clustered Architecture Graph, Module Inspector, Contracts Builder, Violations Explorer, Remediation Diff Workbench, Test Impact, Baselines, Reports, and Settings.

### 4. Preview & Apply Safe Fixes

```bash
buttress fix
buttress fix --apply
```

Inspect proposed AST diffs first, then apply verified fixes atomically with automatic snapshot backups in `.buttress/backups/`.

---

## Configuration & 5-Tier Precedence

Buttress loads settings using deterministic 5-tier precedence (highest priority first):

1. **CLI Flags** (`--config`, `--root`, `--no-cache`, `--cache-dir`, `--strict`, etc.)
2. **Environment Variables** (`BUTTRESS_STRICT`, `BUTTRESS_INCLUDE_TYPE_CHECKING`, `BUTTRESS_INCLUDE_EXTERNAL`, `BUTTRESS_CACHE_DIR`, `BUTTRESS_TREAT_WARNINGS_AS_ERRORS`, `BUTTRESS_PROFILE`)
3. **Standalone `buttress.toml`** (recommended for teams)
4. **PEP 621 `[tool.buttress]` in `pyproject.toml`**
5. **Pydantic Model Defaults**

### Complete Annotated `buttress.toml` Example

```toml
source_roots = ["src"]
project_packages = ["ecommerce"]
exclude_patterns = ["tests/**", ".*/**", "build/**", "dist/**", "__pycache__/**", "*.egg-info/**"]

strict = true
include_type_checking = true
include_external = false
treat_warnings_as_errors = false
cache_dir = ".buttress/cache"
baseline_file = "buttress.baseline.json"

# Optional extra TOML files or custom plugin modules
includes = []
plugins = []

# Environment profile overrides (activate via: buttress check --profile ci)
[profiles.ci]
strict = true
treat_warnings_as_errors = true

[[contracts]]
name = "Clean Architecture Layers"
type = "layers"
containers = ["ecommerce"]
layers = ["web", "services", "domain", "models"]
closed = false
exhaustive = false
severity = "error"

[[contracts]]
name = "No Direct Domain -> Web"
type = "forbidden"
source_modules = ["ecommerce.domain"]
forbidden_modules = ["ecommerce.web"]
allow_indirect = false
as_packages = true

[[modules]]
path = "ecommerce.models"
depends_on = []
cannot_depend_on = ["ecommerce.web", "ecommerce.services"]
```

Configuration edits made in the Web UI (`Settings`, `Contracts`, `Boundary Sync`) use comment-preserving TOML patching (`patch_toml_keys_preserving_comments`) so existing comments and manual formatting in `buttress.toml` or `pyproject.toml` are preserved.

---

## Contracts & Boundary Governance

Buttress includes **7 built-in contract types**, explicit module policies (`[[modules]]`), **6 declarative custom capabilities** (`type = "custom"` / `"declarative"`), and extensible Python entry-point plugins (`buttress.contracts`).

| Type | Enforcement Semantics | Required Configuration |
| --- | --- | --- |
| `forbidden` | Blocks direct or transitive imports from `source_modules` to `forbidden_modules`. | `source_modules`, `forbidden_modules` |
| `protected` | Restricts sensitive internal `packages` so only approved `allowed_importers` can import them. | `packages`, `allowed_importers` |
| `layers` | Enforces strictly downward dependencies from high layers to low layers (supports `containers`, `closed`, `exhaustive`, `dimensions`). | `layers` (or `dimensions`) |
| `independence` | Enforces zero cross-imports among sibling feature packages or bounded contexts. | `modules` |
| `acyclic_siblings` | Forbids dependency cycles among peer subpackages under `parent_package`. | `parent_package` |
| `module_policy` | Evaluates fine-grained `depends_on`, `cannot_depend_on`, `visibility`, `interface`, `strict`, and `deprecated_dependencies`. | Declared via `[[modules]]` or `policies` |
| `public_interface` | Restricts external callers to symbols declared in `__all__` or `public_interface`. | `module_path`, `public_interface` |
| `custom` / `declarative` | Supports `forbidden_dependencies`, `allowed_dependencies`, `max_dependency_limit`, `naming_convention`, `module_ownership`, `restricted_imports`. | `capability` + capability fields |

### Example Contract Definitions

```toml
[[contracts]]
name = "Protected Security Vault"
type = "protected"
packages = ["ecommerce.internal.vault"]
allowed_importers = ["ecommerce.auth"]

[[contracts]]
name = "Vertical Slice Isolation"
type = "independence"
modules = ["ecommerce.billing", "ecommerce.inventory", "ecommerce.shipping"]

[[contracts]]
name = "Acyclic Services"
type = "acyclic_siblings"
parent_package = "ecommerce.services"
recursive = true

[[contracts]]
name = "Cap Module Outgoing Imports"
type = "custom"
capability = "max_dependency_limit"
module_pattern = "ecommerce.services.*"
metric = "efferent"
max_count = 6
```

### Inline Suppressions

Suppress a documented exception on an import line or directly above it:

```python
from ecommerce.web.legacy import serialize  # buttress: ignore[Clean Architecture Layers]
```

Stale suppression comments whose violations no longer trigger are flagged during `buttress contracts audit` and can be cleaned automatically by the remediation engine.

For complete contract field schemas and declarative capability tables, see [docs/contracts.md](docs/contracts.md).

---

## Automated AST Remediation & Rollback

Buttress uses `libcst` to plan formatting-safe source edits and execute atomic multi-file patches with full backup tracking.

### Built-in Remediation Rules

| Rule ID | Class | Behavior |
| --- | --- | --- |
| `remove_unused_forbidden_import` | `RemoveUnusedForbiddenImportRule` | Safely removes forbidden imports confirmed unused across the module AST. |
| `wrap_type_checking_guard` | `WrapTypeCheckingGuardRule` | Moves annotation-only violating imports under `if TYPE_CHECKING:`. |
| `replace_with_public_facade` | `ReplaceWithPublicFacadeRule` | Rewrites deep private imports cleanly to exposed package facade imports. |
| `module_policy_deprecation` | `ModulePolicyDeprecationRule` | Generates migration guidance or automated replacements for deprecated imports. |
| `lazy_import_wrapper` | `LazyImportWrapperRule` | Relocates module-level imports involved in forbidden cycles into local function scope where safe. |
| `remove_stale_ignore_comment` | `RemoveStaleIgnoreCommentRule` | Cleans up orphaned `# buttress: ignore` comments flagged by rule audits. |

### Safety Guarantees & Rollback Commands

```bash
buttress fix                         # Plan & inspect eligible proposals without disk writes
buttress fix --apply --scope project # Verify pre-edit SHA-256 hashes, backup & patch atomically
buttress fix --history               # Inspect applied remediation ledger
buttress fix --undo <tx_id>          # Restore backup snapshots atomically
```

If any file on disk changes manually after planning (`StaleFileError`) or after applying a transaction (`RollbackConflictError`), Buttress aborts safely instead of overwriting unrecorded work. See [docs/remediation.md](docs/remediation.md) for architecture details.

---

## Baselines, Sync, External Deps & Test Impact

### Baseline Drift Governance

Introduce strict architectural governance into mature repositories incrementally:

```bash
buttress baseline create             # Save current findings to buttress.baseline.json
buttress check --baseline            # Pass if zero net-new violations exist
buttress baseline diff               # Inspect new, existing, and resolved findings
buttress baseline update             # Refresh baseline after paying down debt
```

### Module Boundary Sync

Automatically align explicit `[[modules]]` `depends_on` declarations in `buttress.toml` with observed imports:

```bash
buttress sync                        # Preview additions / removals
buttress sync --apply                # Patch buttress.toml preserving comments
```

### Third-Party Dependency Verification

Verify that all imported third-party packages are declared in `pyproject.toml` or `requirements.txt`:

```bash
buttress check-external --include-optional
```

### Transitive Test Impact Analysis

Compute the minimal set of `pytest` files downstream of modified code:

```bash
buttress test --base HEAD~1
```

---

## Local Web UI (`buttress show`)

Launch the local monochrome dashboard:

```bash
buttress show --port 8765
```

- **Overview:** Project KPIs, active vs. suppressed violations, contract consistency health, baseline drift summary, and recent remediation history.
- **Architecture Graph:** Package-clustered interactive dependency canvas (`Ca`, `Ce`, `Instability`, cycle highlights, pan/zoom/search) plus accessible table mode.
- **Dependency Explorer:** Incoming/outgoing module explorer, shortest-path trace (`GET /api/v1/dependencies/path`), and third-party manifest audit.
- **Module Inspector:** Deep per-module metrics, file paths, `__all__` public symbols, and caller/callee drilldowns.
- **Contracts & Violations:** Interactive contract rule builder (all 7 built-in types + declarative rules), one-click rule audit, and violation call-chain diagnostics.
- **Auto-Remediation Workbench:** Three-pane suggestion queue, unified CST diff viewer, impact/safety breakdown, boundary sync tab, and reversible transaction undo history.
- **Test Impact, Baselines & Reports:** Git diff blast radius, baseline drift delta table, and downloadable `JSON`, `SARIF 2.1.0`, `DOT`, `Mermaid`, and plain reports.
- **Settings, Help & About:** Live comment-preserving configuration editor, dynamic CLI reference explorer, environment troubleshooting guide, GitHub documentation catalog, and verified runtime metadata.

---

## CLI Command Overview

Global options (`--config`, `--root`, `--verbose`, `--quiet`, `--no-cache`, `--cache-dir`, `--version`, `--help`) can appear before or after any subcommand. Exit codes map deterministically (`0` Clean, `1` Violations, `2` Usage, `3` Config, `4` Analysis Error, `5` Operational Error, `130` Interrupted).

| Command / Group | Description |
| --- | --- |
| `buttress init` / `buttress configure` | Auto-discover roots and create or interactively edit `buttress.toml`. |
| `buttress scan` | Run AST/LibCST scan, populate SQLite cache, and report module/edge totals. |
| `buttress check` | Evaluate contracts (`--json`, `--baseline`, `--diff`, `--profile`). |
| `buttress check-external` | Audit third-party imports against package manifests. |
| `buttress contracts list` / `audit` | Inspect active contracts and check for conflicts, dead patterns, or stale ignores. |
| `buttress fix` | Plan, apply (`--apply`), inspect (`--history`), or roll back (`--undo`) AST fixes. |
| `buttress sync` / `buttress mod` | Manage and synchronize explicit `[[modules]]` boundary policies. |
| `buttress baseline create/diff/inspect/update` | Manage fingerprinted violation baselines. |
| `buttress test` | Compute affected downstream modules and `pytest` file targets. |
| `buttress graph` / `map` / `explain` | Export DOT/Mermaid/JSON graphs, inspect coupling, or trace dependency paths. |
| `buttress architecture layers` / `diff` | Render architectural layer trees or compare graph diffs across Git refs. |
| `buttress diff` / `deadcode scan` | Compare import drift across commits or find unreferenced source modules. |
| `buttress report` | Export structured compliance reports (`json`, `sarif`, `dot`, `mermaid`, `plain`). |
| `buttress config show/validate/schema/migrate` | Inspect resolved config, validate rules, emit JSON Schema, or migrate `tach.toml`. |
| `buttress cache status/verify/clear` | Manage `.buttress/cache` SQLite AST cache. |
| `buttress install pre-commit` | Install local pre-commit hook configuration. |
| `buttress doctor` / `buttress show` | Run environment diagnostics or launch the local Web UI. |

See [docs/cli.md](docs/cli.md) for every command flag and exit code example.

---

## Public Python SDK (`buttress.api`)

Integrate Buttress directly in Python build scripts, custom checks, or CI runners:

```python
from pathlib import Path
from buttress.api import Project

project = Project.open(Path("."))
scan_result = project.scan()
active_findings, suppressed_findings, baseline_diff = project.check(apply_baseline=True)

print(f"Scanned {len(scan_result.graph.modules)} modules")
print(f"Active violations: {len(active_findings)} | Suppressed: {len(suppressed_findings)}")

if active_findings:
    sarif_report = project.export_report(format="sarif")
    Path("buttress-results.sarif").write_text(sarif_report, encoding="utf-8")
```

See [docs/api-reference.md](docs/api-reference.md) for the complete SDK and REST API reference.

---

## CI/CD, Pre-Commit & Pytest Integrations

### GitHub Actions (SARIF & Architectural Gate)

```yaml
name: Architecture Check
on: [push, pull_request]

jobs:
  buttress:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install buttress
      - run: buttress check --profile ci
      - if: always()
        run: buttress report --format sarif --output buttress.sarif
```

### Pre-Commit Hook

Install automatically with `buttress install pre-commit`, or add to `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: local
    hooks:
      - id: buttress
        name: Buttress Architecture Check
        entry: buttress check
        language: system
        types_or: [python, pyi, toml]
        always_run: true
        pass_filenames: false
```

### Pytest Impact Plugin

Buttress registers itself via `[project.entry-points.pytest11]`. Filter test collection dynamically to modules affected since `HEAD~1`:

```bash
pytest --buttress-impact --buttress-base HEAD~1
```

---

## Security Architecture

Buttress enforces defensive security boundaries across local server, filesystem, and VCS operations:

- **Loopback Server Isolation:** `buttress show` binds strictly to `127.0.0.1`, `localhost`, or `::1`. Every incoming HTTP request enforces `Host` validation (DNS rebinding guard) and `Origin` validation (CSRF guard), never issues wildcard `Access-Control-Allow-Origin: *` preflight headers, limits request bodies to 10 MB, serializes state mutations behind `api_lock`, and emits strict `Content-Security-Policy`, `X-Frame-Options: DENY`, and `X-Content-Type-Options: nosniff` headers.
- **Filesystem Sandboxing:** Static asset resolution, custom external manifest inspection (`check-external`), and remediation backup rollbacks validate paths with `Path.relative_to()` inside `project_root` (`SecurityTraversalError`).
- **Command & AST Safety:** Subprocess `git` calls run with `shell=False` and reject flag-prefixed refs (`-`); LibCST transformations parse and mutate files strictly in memory before hash-checked atomic writes.

Read [docs/security.md](docs/security.md) for complete security details.

---

## Testing & Verification

Run the verification suite across code quality, static typing, unit tests, security tests, and browser E2E checks:

```bash
uv run ruff check src tests
uv run mypy src/buttress
uv run pytest tests/unit -q
pytest tests/e2e/test_browser_audit.py -v
```

See [docs/testing.md](docs/testing.md) for test organization, coverage options, and scale benchmarks.

---

## Documentation Index

| Document | Coverage |
| --- | --- |
| [docs/setup.md](docs/setup.md) | Installation (`uv`, `pip`), environment prerequisites, initialization, caching, and Web UI startup |
| [docs/requirements.md](docs/requirements.md) | Supported Python versions, runtime/optional dependencies, OS support, and security constraints |
| [docs/contracts.md](docs/contracts.md) | Complete specification for all 7 built-in contracts, `[[modules]]`, declarative capabilities, and audits |
| [docs/remediation.md](docs/remediation.md) | LibCST transformer pipeline, all 6 built-in rules, conflict resolution, atomic backups, and rollback |
| [docs/cli.md](docs/cli.md) | All CLI commands, subcommands, global flags, exit codes (`0` to `130`), and CI usage |
| [docs/api-reference.md](docs/api-reference.md) | Programmatic Python SDK (`buttress.api`) and all HTTP REST API (`/api/v1/*`) endpoints |
| [docs/system-architecture.md](docs/system-architecture.md) | Layered package architecture, component responsibilities, locking, and atomic persistence invariants |
| [docs/data-flow.md](docs/data-flow.md) | Scan caching, contract evaluation, remediation transactions, and browser state pipelines |
| [docs/entity-relationship.md](docs/entity-relationship.md) | Mermaid ER diagram and field-level descriptions of config, graph, finding, baseline, and tx entities |
| [docs/testing.md](docs/testing.md) | Unit tests, security hardening tests, CLI exit code matrix, benchmarks, and Playwright E2E suite |
| [docs/security.md](docs/security.md) | Threat model, loopback/Host/Origin/CSP protections, sandboxing, and vulnerability reporting |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Error code directory (`CFG_*`, `RES_*`, `SEC_*`, `VCS_*`, `REM_*`), diagnostics, and recovery steps |
| [docs/contributing.md](docs/contributing.md) | Contributor workflow, `ruff`/`mypy --strict`/`pytest` gates, UI asset guidelines, and plugin authoring |

---

## Contributing & License

- Contributions are welcome; review [docs/contributing.md](docs/contributing.md) before opening a pull request.
- Maintainer: **viraj ravani** (`ravaniviraj@gmail.com` | `https://github.com/v3ravani`)
- Licensed under the **Apache License 2.0**.
