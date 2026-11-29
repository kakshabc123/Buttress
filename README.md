<p align="center">
  <img src="docs/assets/buttress-logo.png" alt="Buttress Logo" width="140" />
</p>

<h1 align="center">Buttress</h1>

<p align="center">
  <strong>Offline-first Python architecture governance, dependency graph analysis, and LibCST auto-remediation platform.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-%3E%3D3.10-18181b?style=flat-square&logo=python&logoColor=white" alt="Python >=3.10" />
  <img src="https://img.shields.io/badge/version-0.2.0a1-18181b?style=flat-square" alt="Version 0.2.0a1" />
  <img src="https://img.shields.io/badge/license-Apache--2.0-18181b?style=flat-square" alt="License Apache-2.0" />
  <img src="https://img.shields.io/badge/typing-mypy%20strict-18181b?style=flat-square" alt="mypy strict" />
  <img src="https://img.shields.io/badge/linter-ruff-18181b?style=flat-square" alt="ruff" />
  <img src="https://img.shields.io/badge/telemetry-offline%20only-18181b?style=flat-square" alt="Offline Only" />
</p>

<p align="center">
  <a href="#quick-start">Quick Start</a> &bull;
  <a href="#contracts--boundary-governance">Contracts</a> &bull;
  <a href="#automated-ast-remediation--rollback">Auto-Remediation</a> &bull;
  <a href="#local-web-ui-buttress-show">Web UI</a> &bull;
  <a href="#cli-command-overview">CLI</a> &bull;
  <a href="#documentation">Documentation</a>
</p>

---

**Buttress** brings deterministic structural governance to Python codebases and monorepos without cloud dependencies or external telemetry. It builds an exact module dependency graph backed by incremental SQLite AST caching, enforces rich architectural contracts and explicit module boundaries, repairs safe violations automatically using LibCST concrete syntax transforms with atomic undo snapshots, prevents regression drift with fingerprinted baselines, maps git changes to impacted `pytest` suites, and includes a zero-build loopback Web UI (`buttress show`).

---

## Table of Contents

1. [Why Buttress](#why-buttress)
2. [Core Capabilities](#core-capabilities)
3. [Requirements & Installation](#requirements--installation)
4. [Quick Start](#quick-start)
5. [Architecture Governance Pipeline](#architecture-governance-pipeline)
6. [Configuration & 5-Tier Precedence](#configuration--5-tier-precedence)
7. [Contracts & Boundary Governance](#contracts--boundary-governance)
8. [Automated AST Remediation & Rollback](#automated-ast-remediation--rollback)
9. [Baselines, Boundary Sync, External Deps & Test Impact](#baselines-boundary-sync-external-deps--test-impact)
10. [Local Web UI (`buttress show`)](#local-web-ui-buttress-show)
11. [CLI Command Overview](#cli-command-overview)
12. [Public Python SDK (`buttress.api`)](#public-python-sdk-buttressapi)
13. [CI/CD, Pre-Commit & Pytest Integrations](#cicd-pre-commit--pytest-integrations)
14. [Security Model](#security-model)
15. [Testing & Verification](#testing--verification)
16. [Documentation](#documentation)

---

## Why Buttress

Architectural decay happens incrementally: a domain service imports a controller schema for convenience, two sibling packages develop a subtle circular dependency, or unreferenced imports quietly couple unrelated layers. Code review alone catches these drifts too late.

Buttress solves this across every stage of daily development:

- **Enforce Architecture as Code:** Define layers, forbidden edges, protected packages, isolated slices, acyclic subpackages, public interfaces, `[[modules]]` allowlists, and declarative custom rules directly inside `buttress.toml` or `pyproject.toml`.
- **Fix Violations Safely with LibCST:** Rather than merely failing builds, Buttress generates syntax- and comment-preserving source patches with pre-edit SHA-256 verification, mirrored `.bak` snapshots, post-fix contract verification, and one-command rollback.
- **Adopt Incrementally Without Freezing Features:** Snapshot existing violations into `buttress.baseline.json` so CI blocks only net-new architectural regressions while teams pay down legacy debt at their own pace.
- **Accelerate CI & Local Iteration:** Pair incremental SQLite parse caching with transitive graph blast-radius analysis (`buttress test` and `pytest --buttress-impact`) to run only the tests impacted by a diff.

---

## Core Capabilities

| Capability | Technical Foundation | Primary Surfaces |
| --- | --- | --- |
| **7 Built-in Contract Types** | `forbidden`, `protected`, `layers`, `independence`, `acyclic_siblings`, `module_policy`, `public_interface` | `buttress check`, SDK, Web UI |
| **Declarative Custom Rules** | 6 no-code governance capabilities (`forbidden_dependencies`, `allowed_dependencies`, `max_dependency_limit`, `naming_convention`, `module_ownership`, `restricted_imports`) | `type = "custom"`, UI Contract Builder |
| **Module Boundary Sync** | Explicit `[[modules]]` `depends_on`, `cannot_depend_on`, `visibility`, `interface`, domain tags & deprecations | `buttress mod`, `buttress sync` |
| **Dependency Graph & Metrics** | Grimp + NetworkX graph with SQLite AST cache, `Ca`, `Ce`, Instability (`I`), cycle detection & shortest-path tracing | `buttress scan`, `buttress graph`, `buttress explain` |
| **LibCST Auto-Remediation** | 6 built-in fixers + entry-point plugins, line-conflict detection, post-fix verification & atomic undo | `buttress fix`, Web UI Auto-Remediation |
| **Rule Consistency Audits** | Conflict detection, zero-match rule alerts, and stale `# buttress: ignore` inline suppression detection | `buttress contracts audit`, Web UI |
| **Baselines & Git Diff Drift** | Deterministic SHA-256 finding fingerprints, net-new filtering, and cross-commit architecture diffing | `buttress baseline`, `buttress diff` |
| **External & Deadcode Audits** | Cross-checks imports against `pyproject.toml` / requirements manifests; scans unreferenced source files | `buttress check-external`, `buttress deadcode scan` |
| **Test Impact Filtering** | Transitive reverse-graph reachability from uncommitted files or commit ranges (`HEAD~1..HEAD`) | `buttress test`, `pytest --buttress-impact` |
| **Export & Local Web UI** | Single-command monochrome dashboard (`127.0.0.1`) + `JSON`, `SARIF 2.1.0`, `DOT`, `Mermaid`, `plain` reports | `buttress show`, `buttress report` |

---

## Requirements & Installation

- **Python:** `>= 3.10` (`3.10`, `3.11`, `3.12`, `3.13`, `3.14` supported on Windows, Linux, and macOS).
- **Git (Optional):** Required for `diff`, `architecture diff`, and `test` impact analysis.

### Install Using `uv` (Recommended)

```bash
git clone https://github.com/v3ravani/buttress.git
cd buttress
uv sync --extra dev
uv run buttress --version
```

### Install Using `pip`

```bash
python -m venv .venv
# Linux / macOS:
source .venv/bin/activate
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1

# Core runtime (CLI, SDK, Static Analyzer, Remediation Engine, Web UI):
pip install -e .

# Optional extras:
pip install -e ".[test]"   # Unit & coverage runner (pytest, pytest-cov)
pip install -e ".[e2e]"    # Headless browser E2E automation (playwright)
pip install -e ".[dev]"    # Full contributor stack (pytest, mypy, ruff, playwright)
```

Verify installation and diagnostics:

```bash
buttress --version
buttress doctor
```

---

## Quick Start

Go from zero configuration to enforced contracts and live visual inspection in under five minutes:

```bash
# 1. Auto-discover source roots & top-level packages, writing buttress.toml
buttress init

# 2. Scan imports cleanly and populate .buttress/cache
buttress scan

# 3. Evaluate all declared contracts and module boundaries
buttress check

# 4. Audit contract consistency (conflicts, unused patterns, stale ignores)
buttress contracts audit

# 5. Open the local monochrome Web UI dashboard (http://127.0.0.1:8765)
buttress show

# 6. Preview safe LibCST auto-remediations, then apply atomically if desired
buttress fix
buttress fix --apply
```

---

## Architecture Governance Pipeline

```
  Source Roots (.py)
         |
         v
  SourceInventoryScanner (pathspec exclude_patterns + Monorepo Workspaces)
         |
         v
  SQLiteCacheStore (.buttress/cache) ---> [Cache Hit] ---> Cached AST Imports
         |                                                       |
     [Cache Miss]                                                |
         v                                                       v
  AST / LibCST Import & __all__ Extractor ---------> DependencyGraph (Grimp + SCCs)
                                                                 |
         +---------------------------+---------------------------+
         |                           |                           |
         v                           v                           v
  Contract Evaluation        Auto-Remediation             Reports & Blast Radius
  (7 Built-ins + Custom)     (LibCST Diffs + Undo)        (SARIF, JSON, DOT, Pytest)
```

---

## Configuration & 5-Tier Precedence

Buttress resolves project settings using deterministic 5-tier precedence (highest priority first):

1. **CLI Flags** (`--config`, `--root`, `--no-cache`, `--cache-dir`, etc.)
2. **Environment Variables** (`BUTTRESS_STRICT`, `BUTTRESS_INCLUDE_TYPE_CHECKING`, `BUTTRESS_INCLUDE_EXTERNAL`, `BUTTRESS_CACHE_DIR`, `BUTTRESS_TREAT_WARNINGS_AS_ERRORS`, `BUTTRESS_PROFILE`)
3. **`buttress.toml`** in the project root
4. **`[tool.buttress]`** inside `pyproject.toml`
5. **Pydantic Model Defaults** (`ButtressConfig`)

### Production `buttress.toml` Template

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

includes = []
plugins = []

[profiles.ci]
strict = true
treat_warnings_as_errors = true

[[contracts]]
name = "Clean Layered Architecture"
type = "layers"
containers = ["ecommerce"]
layers = ["web", "services", "domain", "models"]
closed = false
exhaustive = false
severity = "error"

[[contracts]]
name = "Isolate Domain from HTTP"
type = "forbidden"
source_modules = ["ecommerce.domain"]
forbidden_modules = ["ecommerce.web", "fastapi"]
allow_indirect = false
as_packages = true

[[modules]]
path = "ecommerce.models"
depends_on = []
cannot_depend_on = ["ecommerce.web", "ecommerce.services"]
```

Configuration edits performed through the Web UI (`Settings`, `Contracts`, `Boundary Sync`) use comment-preserving TOML patching (`patch_toml_keys_preserving_comments`), keeping inline notes and custom TOML sections intact.

---

## Contracts & Boundary Governance

Buttress provides **7 built-in evaluators**, explicit per-module boundary rules (`[[modules]]`), **6 declarative custom rule capabilities**, and Python entry-point extensibility (`buttress.contracts`).

| Type | Rule Behavior | Required Fields |
| --- | --- | --- |
| `forbidden` | Blocks direct or transitive imports from `source_modules` to `forbidden_modules`. | `source_modules`, `forbidden_modules` |
| `protected` | Allows imports into `packages` strictly from authorized `allowed_importers`. | `packages`, `allowed_importers` |
| `layers` | Enforces downward-only flow across tiers (`layers`, `dimensions`, `containers`, `closed`, `exhaustive`). | `layers` (or `dimensions`) |
| `independence` | Enforces zero cross-dependencies between peer bounded contexts. | `modules` |
| `acyclic_siblings` | Prohibits circular dependency rings under `parent_package`. | `parent_package` |
| `module_policy` | Evaluates `depends_on`, `cannot_depend_on`, `visibility`, `interface`, `strict`, `domain`, and deprecations. | Declared via `[[modules]]` or `policies` |
| `public_interface` | Blocks external imports of private symbols outside `__all__` / `public_interface`. | `module_path`, `public_interface` |
| `custom` / `declarative` | Supports `forbidden_dependencies`, `allowed_dependencies`, `max_dependency_limit`, `naming_convention`, `module_ownership`, `restricted_imports`. | `capability` + capability params |

### Inline Suppressions & Consistency Audits

Suppress documented temporary exceptions on an import line or directly above it:

```python
from ecommerce.web.legacy import serialize  # buttress: ignore[Clean Layered Architecture]
```

Audit rules at any time with `buttress contracts audit` to catch contradictory contracts, patterns matching zero modules, and stale inline ignores whose violations are already resolved.

Full schemas and advanced configuration patterns are documented in [docs/contracts.md](docs/contracts.md).

---

## Automated AST Remediation & Rollback

Buttress includes six built-in `libcst` rules (`RemediationService`) that generate exact, comment-preserving source edits without hand-written regex replacements:

| Rule ID | Class | Automated Behavior |
| --- | --- | --- |
| `remove_unused_forbidden_import` | `RemoveUnusedForbiddenImportRule` | Safely removes forbidden imports confirmed unused across runtime and annotation AST references. |
| `wrap_type_checking_guard` | `WrapTypeCheckingGuardRule` | Moves type-annotation-only violating imports behind `if TYPE_CHECKING:` (injecting the `typing` import when needed). |
| `replace_with_public_facade` | `ReplaceWithPublicFacadeRule` | Rewrites deep internal imports to point to exposed public package facades. |
| `module_policy_deprecation` | `ModulePolicyDeprecationRule` | Generates guided replacements for deprecated imports flagged in module policies. |
| `lazy_import_wrapper` | `LazyImportWrapperRule` | Relocates module-level cyclic imports into function scopes when safe. |
| `remove_stale_ignore_comment` | `RemoveStaleIgnoreCommentRule` | Cleans orphaned `# buttress: ignore` comments detected during contract audits. |

### Atomic Transaction Workflow

```bash
buttress fix                         # Inspect unified CST diffs & safety levels without touching disk
buttress fix --apply --scope project # Verify SHA-256 hashes, backup to .buttress/backups/, patch & verify
buttress fix --history               # View applied transactions
buttress fix --undo <tx_id>          # Restore mirrored snapshots atomically
```

If any file on disk changes manually between preview and apply (`StaleFileError`) or after apply (`RollbackConflictError`), Buttress aborts cleanly rather than overwriting edits. Read [docs/remediation.md](docs/remediation.md) for architecture details.

---

## Baselines, Boundary Sync, External Deps & Test Impact

```bash
# Baseline Drift Governance (adopt without halting delivery)
buttress baseline create             # Snapshot existing findings to buttress.baseline.json
buttress check --baseline            # Fail only on net-new regressions
buttress baseline diff               # Inspect new, existing, and resolved findings
buttress baseline update             # Update baseline after resolving debt

# Keep [[modules]] in sync with actual codebase imports
buttress sync                        # Preview pending additions/removals
buttress sync --apply                # Persist changes to buttress.toml cleanly

# Verify imported third-party packages are declared in project manifests
buttress check-external --include-optional

# Compute minimal impacted pytest suite from git changes
buttress test --base HEAD~1
```

---

## Local Web UI (`buttress show`)

Launch the local monochrome dashboard bound strictly to loopback (`127.0.0.1`, `localhost`, or `::1`):

```bash
buttress show --port 8765
```

- **Overview:** Architecture KPIs, compliance scores, active/suppressed findings, rule audit status, baseline drift summary, and remediation transaction history.
- **Architecture Graph:** Package-clustered interactive Canvas 2D dependency topology (`Ca`, `Ce`, `Instability`, cycle highlighting, pan/zoom/search) plus accessible table mode.
- **Dependency Explorer:** Per-module incoming/outgoing inspection, shortest import chain solver, and third-party manifest audit.
- **Module Inspector:** Coupling telemetry, source paths, `__all__` public symbols, and caller/callee lists.
- **Contracts & Violations:** Full GUI Contract Builder across all 7 built-in types + declarative rules, rule consistency auditor, and violation call-chain traces.
- **Auto-Remediation Workbench:** 3-pane suggestion browser, syntax-highlighted CST diff preview, impact analysis, boundary sync, and reversible transaction rollback.
- **Test Impact, Baselines & Reports:** Git diff blast radius, baseline delta explorer, and one-click export (`JSON`, `SARIF 2.1.0`, `DOT`, `Mermaid`, `plain`).
- **Settings, Help & About:** Comment-preserving `buttress.toml` configuration editor, live CLI command explorer, error-code troubleshooting guide, GitHub documentation directory, and runtime version diagnostics.

---

## CLI Command Overview

Global options (`--config`, `--root`, `--verbose`, `--quiet`, `--no-cache`, `--cache-dir`, `--version`, `--help`) work cleanly before or after subcommands. Exit codes follow deterministic CI conventions (`0` Clean, `1` Violations, `2` Usage Error, `3` Configuration Error, `4` Analysis Failure, `5` Operational Error, `130` Interrupted).

| Command / Group | Description |
| --- | --- |
| `buttress init` / `buttress configure` | Auto-discover layout and initialize or interactively configure `buttress.toml`. |
| `buttress scan` | Run AST/LibCST scan, update `.buttress/cache`, and output inventory metrics. |
| `buttress check` | Evaluate contracts (`--json`, `--baseline`, `--diff`, `--profile`). |
| `buttress check-external` | Audit third-party imports against `pyproject.toml` / requirements files. |
| `buttress contracts list` / `audit` | Inspect active contracts and run conflict, unused-rule, and stale-ignore audits. |
| `buttress fix` | Preview proposals, apply atomic patches (`--apply`), view `--history`, or `--undo`. |
| `buttress sync` / `buttress mod` | Manage and synchronize explicit `[[modules]]` boundary rules. |
| `buttress baseline create/diff/inspect/update` | Manage fingerprinted violation baselines cleanly. |
| `buttress test` | Map working-tree or ref diffs to impacted downstream `pytest` files. |
| `buttress graph` / `map` / `explain` | Emit DOT/Mermaid/JSON graphs, inspect coupling, or trace dependency paths. |
| `buttress architecture layers` / `diff` | Render architecture layer trees or compare graph diffs across Git refs. |
| `buttress diff` / `deadcode scan` | Compare import drift across commits or find unreferenced Python modules. |
| `buttress report` | Export compliance artifacts (`json`, `sarif`, `dot`, `mermaid`, `plain`). |
| `buttress config show/validate/schema/migrate` | Inspect resolved settings, validate semantics, print JSON Schema, or migrate `tach.toml`. |
| `buttress cache status/verify/clear` | Inspect, verify, or clear `.buttress/cache` SQLite entries. |
| `buttress install pre-commit` | Install local hook entry inside `.pre-commit-config.yaml`. |
| `buttress doctor` / `buttress show` | Diagnose runtime health or start the local Web UI. |

See [docs/cli.md](docs/cli.md) for full flag tables and exit-code examples.

---

## Public Python SDK (`buttress.api`)

Integrate Buttress directly into build automation, release scripts, or custom Python checks:

```python
from pathlib import Path
from buttress.api import Project
from buttress.remediation.models import RemediationScope

project = Project.open(Path("."))
scan_result = project.scan()
active, suppressed, baseline_diff = project.check(apply_baseline=True)

print(f"Scanned {len(scan_result.graph.modules)} modules ({len(scan_result.graph.edges)} edges)")
print(f"Active violations: {len(active)} | Suppressed: {len(suppressed)}")

# Preview automated remediations programmatically
plan = project.plan_remediation(scope=RemediationScope.PROJECT)
print(f"Eligible automatic fixes: {len(plan.eligible_proposals)}")

# Export SARIF 2.1.0 report for code scanning
if active:
    Path("buttress.sarif").write_text(project.export_report(format="sarif"), encoding="utf-8")
```

Explore every SDK method and all `/api/v1/*` REST routes in [docs/api-reference.md](docs/api-reference.md).

---

## CI/CD, Pre-Commit & Pytest Integrations

### GitHub Actions Workflow (Checks + SARIF Export)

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

Install automatically using `buttress install pre-commit`, or add directly to `.pre-commit-config.yaml`:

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

### Pytest Impact Filtering

Filter test collection to only test modules transitively impacted since `HEAD~1`:

```bash
pytest --buttress-impact --buttress-base HEAD~1
```

---

## Security Model

Buttress runs offline and applies strict security controls across its HTTP server, filesystem access, and subprocess execution:

- **HTTP Server Hardening:** `buttress show` binds strictly to loopback (`127.0.0.1`, `localhost`, `::1`), enforces `Host` header validation (DNS rebinding guard) and `Origin` header validation (CSRF guard), never emits wildcard `Access-Control-Allow-Origin: *` headers on `OPTIONS`, caps payloads at 10 MB, serializes state mutations behind `api_lock`, and sends `Content-Security-Policy`, `X-Frame-Options: DENY`, and `X-Content-Type-Options: nosniff`.
- **Sandbox Path Enforcement:** Static files, external manifest lookups, and remediation backups reject directory escapes via `Path.relative_to()` (`SecurityTraversalError`).
- **Safe VCS Invocation:** Git subprocesses execute with `shell=False` and reject flag-prefixed revision strings (`-`).

Full threat model details are documented in [docs/security.md](docs/security.md).

---

## Testing & Verification

```bash
uv run ruff check src tests
uv run mypy src/buttress
uv run pytest tests/unit -q
pytest tests/e2e/test_browser_audit.py -v
```

See [docs/testing.md](docs/testing.md) for coverage reporting and large-repo benchmark instructions.

---

## Documentation

| Guide | Topics Covered |
| --- | --- |
| [docs/setup.md](docs/setup.md) | Installation (`uv`, `pip`), environment prerequisites, initialization, caching, and launching Web UI |
| [docs/requirements.md](docs/requirements.md) | Supported Python runtimes, core/optional dependencies, OS support, and runtime constraints |
| [docs/contracts.md](docs/contracts.md) | Complete specification for all 7 built-in contracts, `[[modules]]`, declarative capabilities, and audits |
| [docs/remediation.md](docs/remediation.md) | LibCST transformer pipeline, all 6 built-in fixers, conflict resolution, atomic backups, and rollback |
| [docs/cli.md](docs/cli.md) | Full CLI command reference, global flags, deterministic exit codes (`0` to `130`), and CI usage |
| [docs/api-reference.md](docs/api-reference.md) | Public Python SDK (`buttress.api`) and all HTTP REST API (`/api/v1/*`) endpoints and schemas |
| [docs/system-architecture.md](docs/system-architecture.md) | Layered package architecture, component responsibilities, locking, and atomic persistence invariants |
| [docs/data-flow.md](docs/data-flow.md) | Static scan caching, contract evaluation, remediation transaction, and test impact pipelines |
| [docs/entity-relationship.md](docs/entity-relationship.md) | Mermaid ER diagram and field specifications across config, graph, finding, baseline, and tx models |
| [docs/testing.md](docs/testing.md) | Unit tests, security hardening tests, CLI exit code matrix, benchmarks, and Playwright E2E suite |
| [docs/security.md](docs/security.md) | Threat model, loopback/Host/Origin/CSP controls, filesystem sandboxing, and subprocess safety |
| [docs/troubleshooting.md](docs/troubleshooting.md) | Error code directory (`CFG_*`, `RES_*`, `SEC_*`, `VCS_*`, `REM_*`), diagnostics, and recovery steps |

---

<p align="center">
  Licensed under the <strong>Apache License 2.0</strong><br />
  Built by <a href="https://www.virajravani.in">Viraj Ravani</a>
</p>
