# Buttress Deep Codebase Audit & Top-3 Remediation (`audit30nov.md`)

**Repository:** `https://github.com/v3ravani/buttress` (`v3ravani/buttress`)  
**Audit Date:** November 30, 2026  
**Baseline Commit Inspected:** `700630ce5ba1aa65bea9fc08587e61ec065b1349` (`700630c`) on branch `main`  
**Package Version:** `0.2.0`

---

## 1. Audit Overview

- **Branch & Working Tree at Start:** On branch `main` aligned with `origin/main` at commit `700630c`. Only local untracked workspace items present were `demo/` and untracked root `buttress.toml` (intentionally never staged or pushed). Zero uncommitted modifications existed on tracked files.
- **Prior GitHub Issues Checked First:** Open issues `#2` (CLI `--profile`), `#3` (Strict configuration alignment), `#4` (Web UI Contract Builder completeness), and `#5` (Watch mode + LSP feature request), plus closed `#1`.
- **Scope:** Independent source, test, documentation, packaging, and GitHub workflow inspection across AST extraction/resolution, dependency graph, contracts/registry/plugins, configuration/CLI, remediation transactions/backups/rollback, HTTP server/VCS/filesystem security boundaries, Python SDK, SQLite cache, frontend views, and CI workflows.
- **Methodology:** Read actual source paths and callers directly, inspect existing tests to separate verified defects from already-hardened controls or missing features, reproduce candidate issues before creating/updating GitHub issues, prioritize confirmed bugs strictly by integrity/security/correctness impact, fix only the Top-3 confirmed bugs one at a time, perform a deep multi-pass diff review, push verified commits to `main`, and close only the three resolved GitHub issues.
- **Limitations:** Real competitor CLI execution (`import-linter` and `tach` side-by-side differential comparison) was not installed in this environment and is recorded cleanly under Issue `#10` rather than claimed verified.

---

## 2. Codebase Architecture Review

Buttress is structured cleanly under `src/buttress/` in layered packages:
- **`domain/` (`module.py`, `import_statement.py`, `graph.py`, `contract.py`, `finding.py`, `policy.py`, `baseline.py`, `suppression.py`, `exceptions.py`):** Core immutable value objects, directed `DependencyGraph` with Tarjan SCC cycle detection, finding fingerprinting, baseline records, and typed `ButtressError` hierarchy mapping cleanly to CLI exit codes (`1`–`5`, `130`).
- **`configuration/` (`models.py`, `discovery.py`, `loader.py`, `precedence.py`, `validator.py`, `domain.py`, `migration.py`, `writer.py`):** Pydantic schemas (`ButtressConfig`), 5-tier precedence resolution (`CLI > env > domain > buttress.toml/pyproject.toml > defaults`), recursive `includes`, profile overlays (`profiles`), and comment-preserving TOML patching.
- **`analysis/` (`discovery.py`, `extractor.py`, `resolver.py`, `scanner.py`, `external.py`, `manifest_parser.py`, `interfaces.py`, `stdlib.py`):** Inventory discovery (`pathspec`), AST import/call extraction + LibCST/tokenize inline `# buttress: ignore` suppression extraction, relative/internal/external import resolution, and third-party manifest auditing.
- **`contracts/` (`base.py`, `forbidden.py`, `protected.py`, `layers.py`, `independence.py`, `acyclic_siblings.py`, `module_policy.py`, `public_interface.py`, `declarative.py`, `analyzer.py`, `registry.py`):** Built-in contract evaluators, `DeclarativeContract` rule builder, `ContractAnalyzer`, and `ContractRegistry`.
- **`plugins/` (`loader.py`, `manager.py`):** File/module dynamic plugin loading with sandbox checks (`PluginLoader`) and entry-point discovery (`PluginManager`).
- **`remediation/` (`models.py`, `service.py`, `transformer.py`, `conflicts.py`, `transaction.py`, `verifier.py`, `diff.py`, `rules/`):** Rule matching, AST/CST code transforms, overlap conflict matrix, atomic backup/write/rollback ledger (`TransactionManager`), and post-fix verification (`PostFixVerifier`).
- **`infrastructure/` (`cache/`, `vcs/git_adapter.py`, `exporters/`):** SQLite incremental file cache + graph snapshot serialization, `GitAdapter` with ref validation, and JSON/SARIF 2.1.0/DOT/Mermaid exporters.
- **`integrations/` (`github_actions.py`, `pre_commit.py`, `pytest_plugin.py`):** CI annotation formatting, pre-commit installation, and `--buttress-impact` pytest collection hook.
- **`application/` (`context.py`, `analysis_service.py`, `contract_service.py`, `baseline_service.py`, `sync_service.py`, `test_impact_service.py`, `report_service.py`):** Service orchestration between domain/infrastructure and CLI/API layers.
- **`api/` (`project.py`, `analysis.py`, `contracts.py`, `baselines.py`, `synchronization.py`) & `cli/` (`entrypoint.py`, `commands/*.py`, `formatters/`):** Public Python SDK and Click+Rich CLI. Note `cli/entrypoint.py` registers `cli` with `server/api/metadata.py` downward (`cli -> server`) so `server` maintains zero cyclic imports back into `cli`.
- **`server/` (`server.py`, `security.py`, `router.py`, `api/handlers.py`, `api/metadata.py`, `static/`):** Loopback `ThreadingHTTPServer`, `Host`/`Origin`/CSP/size-limit/path-sandbox enforcement, REST API `/api/v1/*`, and monochrome vanilla ES-module UI.

---

## 3. Findings (12 Candidates Audited)

| # | Finding Title | Classification | Status | Primary Locations | Evidence & Impact | Severity | Issue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | `TransactionManager` backup path normalization & containment | Bug (Data Integrity / Containment) | **Confirmed** | `remediation/transaction.py` (`_get_backup_file_path`, `apply_plan`, `rollback_transaction`) | `_resolve_safe_path()` allows absolute paths inside `project_root`, while `_get_backup_file_path()` computes `tx_backup_dir / norm_path.parent / ...`, causing `pathlib` `/` to discard `tx_backup_dir` and write `.bak` directly inside `src/`. `apply_plan()` also groups `edits_by_file` before canonical resolution, duplicating edits/backups when mixed path forms refer to the same file, and `_get_backup_file_path()` does not check containment inside `tx_backup_dir`. | **Critical / P0** | **#6** |
| 2 | Strict configuration inconsistency between CLI and API | Bug (CLI/Config/API Contract) | **Confirmed** | `configuration/models.py:283`, `loader.py:115`, `application/context.py:26`, `cli/commands/check_cmd.py:112`, `api/project.py` | `ButtressConfig.strict` (`default=True`), `BUTTRESS_STRICT`, `ApplicationContext.strict`, and Web UI `strict` are parsed/saved/displayed everywhere yet completely ignored during analysis, `Project.check()`, and `buttress check`; only CLI `--strict-analysis` inspects `unresolved_imports` (`exit 4`). | **High / P1** | **#3** (Updated) |
| 3 | Silent and fragile plugin discovery failures | Bug (Observability / Plugin Isolation) | **Confirmed** | `contracts/registry.py:176-202`, `plugins/manager.py:28-57` | `ContractRegistry._discover_entry_points()` uses silent `except Exception: pass` on both entry-point loading and metadata lookup, zero logging/diagnostics, and calls `issubclass()` before `isinstance(..., type)`. `PluginManager.discover_entry_points()` aborts all subsequent valid plugins on the first broken entry point while silently passing metadata exceptions. | **High / P1** | **#7** |
| 4 | Python `except*` (`ast.TryStar`) conditional import handling | Bug (AST Analysis) | **Confirmed** | `analysis/extractor.py:55-74` | `ImportExtractorVisitor` implements `visit_Try` for `ImportError`/`ModuleNotFoundError` fallbacks but omits `visit_TryStar` (Python 3.11+). Imports inside `try: ... except* ImportError:` are marked `is_conditional=False`. | **Medium / P1** | **#8** |
| 5 | CLI profile selection missing despite backend support | Bug / Incomplete Feature | **Confirmed** | `cli/entrypoint.py`, `configuration/loader.py`, `api/project.py` | `profiles` merges cleanly in `load_config` / `Project.open`, but CLI exposes no `-p` / `--profile` flag. | **Medium / P1** | **#2** (Existing) |
| 6 | Conflicting license declarations (`MIT` vs `Apache-2.0`) | Packaging / Legal Inconsistency | **Confirmed** | `LICENSE` (`d193eba`), `pyproject.toml`, `README.md`, `server/api/metadata.py` | `LICENSE` contains MIT License while `pyproject.toml`, `README.md`, and `metadata.py` declare `Apache-2.0`. Requires maintainer legal choice. | **Medium / P2** | **#9** |
| 7 | Import Linter & Tach differential parity unverified by real tools | Testing Gap | **Confirmed** | `tests/unit/test_competitor_parity.py`, `tests/unit/test_tach_parity_features.py` | Parity tests construct synthetic `DependencyGraph` objects rather than executing real `import-linter` / `tach` CLI tools against identical fixture repos. | **Medium / P2** | **#10** |
| 8 | CI workflow missing `ruff`, `mypy`, coverage, and E2E gates | CI / Tooling Gap | **Confirmed** | `.github/workflows/ci.yml` | CI runs `pytest` and CLI smoke checks but does not run `ruff check`, `mypy`, coverage reporting, or Playwright Chromium E2E tests. | **Medium / P2** | **#11** |
| 9 | Declarative Contract Builder UI incomplete for advanced fields | Feature Gap | **Confirmed** | `server/static/js/views/contracts.js` | Engine supports `layers.dimensions`, `optional_layers`, `exhaustive_ignores`, `ignore_imports`, and `unmatched_ignore_severity`; UI preserves existing keys on edit but lacks creation/editing fields. | **Low-Med / P2** | **#4** (Existing) |
| 10 | Oversized module maintainability | Maintainability Improvement | **Confirmed** | `handlers.py` (879), `project.py` (881), `transformer.py` (983), `declarative.py` (701), `contracts.js` (643) | Cohesive subsystems would benefit from modular splitting (especially 879-line `register_api_routes` closure and 881-line `Project` facade). Not a functional defect. | **Low / P3** | **#12** |
| 11 | HTTP server & boundary security review | Security Review | **Not Reproduced / Hardened** | `server/server.py`, `server/security.py`, `server/api/handlers.py`, `metadata.py`, `plugins/loader.py`, `git_adapter.py` | Inspected Host validation, Origin/Referer validation, 10MB body limit, `static_dir` sandbox, `manifest` sandbox, `doc_id` allowlist, git flag-prefix validation, and `PluginLoader` traversal checks — all verified enforced and covered by `test_security_hardening.py`. No exploitable weakness substantiated. | **N/A** | None |
| 12 | Watch mode (`--watch`) and IDE LSP (`buttress lsp`) | Feature Request | **Confirmed (Roadmap)** | Feature enhancement backlog | Future developer-experience enhancements cleanly scoped away from bugs. | **Low / P3** | **#5** (Existing) |

---

## 4. Prioritization & Top-3 Selection

Confirmed actionable issues ranked strictly by data-integrity/security risk, silent failure impact, product-wide contract correctness, and backward compatibility:

1. **Issue #6 (Selected — Fix 1):** `TransactionManager` backup path normalization & containment (**Critical / Data-Integrity & Sandbox Containment**)
2. **Issue #3 (Selected — Fix 2):** Strict configuration alignment across config, Python API, Web UI Settings, and CLI (**High / Core CLI-Config-API Correctness**)
3. **Issue #7 (Selected — Fix 3):** Plugin entry-point discovery diagnostics & broken-plugin isolation (**High / Silent Failure & Ecosystem Reliability**)
4. Issue `#8`: Python `except*` (`ast.TryStar`) conditional import extraction (Deferred)
5. Issue `#2`: CLI `--profile` option (Deferred)
6. Issue `#9`: Conflicting `MIT` vs `Apache-2.0` license alignment (Deferred — requires owner confirmation)
7. Issue `#10`: Differential parity harness against real `import-linter` & `tach` (Deferred)
8. Issue `#11`: CI quality gates (`ruff`, `mypy`, coverage, Playwright E2E) (Deferred)
9. Issue `#4`: Web UI Contract Builder advanced fields (Deferred)
10. Issue `#12`: Modularize oversized files (`handlers.py`, `project.py`, `transformer.py`, etc.) (Deferred)
11. Issue `#5`: Watch mode & LSP feature request (Deferred)

---

## 5. GitHub Issue Tracking

| Issue # | Title | Category / Priority | State at Creation | URL |
| ---: | --- | --- | --- | --- |
| **#6** | TransactionManager: Enforce backup path containment and canonical path keys | Bug — P0 (Top-3 #1) | Created Open | https://github.com/v3ravani/buttress/issues/6 |
| **#3** | CLI / Config: Align ButtressConfig.strict with check --strict-analysis behavior | Bug — P1 (Top-3 #2) | Updated Open | https://github.com/v3ravani/buttress/issues/3 |
| **#7** | Plugins: Report entry-point loading failures and isolate broken plugins during discovery | Bug — P1 (Top-3 #3) | Created Open | https://github.com/v3ravani/buttress/issues/7 |
| **#8** | Analysis: Support Python 3.11+ except* (ast.TryStar) conditional import classification | Bug — P1 (Deferred) | Created Open | https://github.com/v3ravani/buttress/issues/8 |
| **#2** | CLI: Expose --profile option to activate configured [profiles.*] overrides | Bug — P1 (Deferred) | Pre-existing Open | https://github.com/v3ravani/buttress/issues/2 |
| **#9** | Licensing: Align MIT LICENSE file with Apache-2.0 metadata in pyproject.toml and README | Docs/Packaging — P2 (Deferred) | Created Open | https://github.com/v3ravani/buttress/issues/9 |
| **#10** | Tests: Add differential parity suite against real Import Linter and Tach executions | Testing Gap — P2 (Deferred) | Created Open | https://github.com/v3ravani/buttress/issues/10 |
| **#11** | CI: Enforce ruff, mypy, coverage, and Playwright E2E checks in GitHub Actions workflow | CI Gap — P2 (Deferred) | Created Open | https://github.com/v3ravani/buttress/issues/11 |
| **#4** | Web UI: Add Contract Builder controls for layers.dimensions, optional_layers, exhaustive_ignores, and ignore_imports | Feature Gap — P2 (Deferred) | Pre-existing Open | https://github.com/v3ravani/buttress/issues/4 |
| **#12** | Maintainability: Modularize monolithic REST handlers, Project facade, and AST transformer | Maintainability — P3 (Deferred) | Created Open | https://github.com/v3ravani/buttress/issues/12 |
| **#5** | Feature Request: Add watch mode (buttress check --watch) and IDE LSP diagnostics (buttress lsp) | Feature Request — P3 (Deferred) | Pre-existing Open | https://github.com/v3ravani/buttress/issues/5 |

---

## 6. Remediation Details (Top-3 Fixes)

### Fix 1 — Issue `#6`: `TransactionManager` Backup Path Normalization & Containment
- **Root Cause:** `_resolve_safe_path()` validated that absolute paths resolved under `project_root`, whereas `_get_backup_file_path()` concatenated `tx_backup_dir / norm_path.parent / ...` without stripping `project_root` or asserting containment inside `tx_backup_dir`. In `pathlib`, joining an absolute right operand replaces `tx_backup_dir` and writes `.bak` next to live source files. `apply_plan()` also keyed `edits_by_file` on unnormalized `p.file_path` strings before canonicalization, and `rollback_transaction()` lacked backup-dir containment and symlink checks.
- **Changes Applied:**
  - [src/buttress/remediation/transaction.py](src/buttress/remediation/transaction.py): Added `_canonical_relative_path(file_path)` to resolve and confine paths within `project_root` while computing canonical POSIX relative paths; updated `_get_backup_file_path()` to normalize paths via `_canonical_relative_path()`, reject empty paths, reject `tx_backup_dir` escape via `.relative_to()`, and reject symlinks; updated `apply_plan()` to deduplicate `edits_by_file`, `expected_hashes`, and backups canonically while preserving caller-supplied validated absolute POSIX keys when all proposals for a file come from plugin absolute paths (e.g. `CustomRemediationRule`); hardened `rollback_transaction()` with canonical backup lookup, `tx_backup_dir` / `backup_dir` containment, and symlink rejection.
  - [tests/unit/test_remediation_transaction_safety.py](tests/unit/test_remediation_transaction_safety.py): Added `test_backup_path_containment_and_canonical_paths` verifying absolute in-project paths stay under `tx_dir`, `..` and out-of-root paths raise `SecurityTraversalError`, mixed path forms deduplicate cleanly, sequential transactions stay isolated without overwriting prior snapshots, rollback restores exact versions across stacked transactions, and symlink escapes are blocked cleanly.

### Fix 2 — Issue `#3`: Unified `strict` Configuration Alignment Across Config, SDK, CLI, and REST
- **Root Cause:** `ButtressConfig.strict` (`default=True`), `BUTTRESS_STRICT`, and `ApplicationContext.strict` were parsed and editable via Settings Web UI, yet `AnalysisService`, `Project.check()`, `check_project()`, and `buttress check` never consulted `config.strict` — only CLI `--strict-analysis` checked raw `scan_result.unresolved_imports`.
- **Changes Applied:**
  - [src/buttress/configuration/precedence.py](src/buttress/configuration/precedence.py): Synchronized `context.strict = bool(effective_config.strict)` during precedence resolution.
  - [src/buttress/application/analysis_service.py](src/buttress/application/analysis_service.py): Added `find_blocking_unresolved_imports()` and `enforce_strict_analysis()` as a single shared policy check, exempting conditional `try/except ImportError` imports and sibling monorepo workspace packages during `--workspace` runs and raising `UnresolvedModuleError` when active.
  - [src/buttress/cli/commands/check_cmd.py](src/buttress/cli/commands/check_cmd.py): Changed `--strict-analysis` to `--strict-analysis/--no-strict-analysis` (`default=None`), defaulting to `config.strict` unless explicitly overridden and exiting `4` on blocking unresolved imports.
  - [src/buttress/api/project.py](src/buttress/api/project.py) & [src/buttress/api/contracts.py](src/buttress/api/contracts.py): Added `strict: Optional[bool] = None` to `Project.check()` and `check_project()` enforcing `AnalysisService.enforce_strict_analysis()`.
  - [src/buttress/server/api/handlers.py](src/buttress/server/api/handlers.py): Handled `UnresolvedModuleError` in `POST /api/v1/check` with HTTP `422` (`ANALYSIS_INCOMPLETE`) instead of an unhandled `500`.
  - [docs/cli.md](docs/cli.md), [docs/api-reference.md](docs/api-reference.md), & [tests/unit/test_audit_fixes_regression.py](tests/unit/test_audit_fixes_regression.py): Documented the unified strict default/override policy and added 3 comprehensive regression tests covering defaults, `strict = false`, `BUTTRESS_STRICT`, CLI/SDK overrides, REST `422`, conditional exemptions, and workspace sibling exemptions.

### Fix 3 — Issue `#7`: Plugin Entry-Point Diagnostics & Fault Isolation
- **Root Cause:** `ContractRegistry._discover_entry_points()` used bare `except Exception: pass` on both entry-point loading and enumeration and called `issubclass()` without checking `inspect.isclass()`, while `PluginManager.discover_entry_points()` raised on the first failing plugin (aborting healthy plugins later in iteration), silently ignored metadata enumeration failures, and risked duplicate-registration errors when re-running against non-builtin entrypoints.
- **Changes Applied:**
  - [src/buttress/contracts/registry.py](src/buttress/contracts/registry.py): Extracted shared `iter_contract_entry_points()` helper using `importlib.metadata`, added `ContractRegistry.entry_point_errors` + `record_entry_point_error()`, added warning logging and `inspect.isclass()` / `inspect.isabstract()` validation, and isolated per-plugin errors so valid subsequent plugins continue registering.
  - [src/buttress/plugins/manager.py](src/buttress/plugins/manager.py): Exposed `PluginManager.discovery_errors`, reused `iter_contract_entry_points()`, logged and isolated invalid/broken entry points by default (`discover_entry_points(strict=False)`) with idempotent `allow_override` for non-builtin re-discovery, and added opt-in `strict=True` to raise `PluginLoadError` after isolating all entries.
  - [docs/contracts.md](docs/contracts.md) & [tests/unit/test_audit_fixes_regression.py](tests/unit/test_audit_fixes_regression.py): Documented entry-point isolation/diagnostics and added regression tests for broken imports, non-class objects, abstract subclasses, metadata enumeration failures, warning logs, healthy plugin survival, and `strict=True`.

---

## 7. Test and Quality Results

All verification commands below were executed cleanly against the final working tree edits:

| Check | Command | Result | Scope / Notes |
| --- | --- | --- | --- |
| Full Unit Suite | `uv run pytest tests/unit -q` | **553 passed, 0 failed, 0 skipped** (`87.81s`) | Complete unit & integration suite including 6 new/updated regression tests |
| Playwright E2E | `C:\Python314\python.exe -m pytest tests/e2e/test_browser_audit.py -v` | **11 passed, 0 failed** (`63.20s`) | All 11 UI views, 7 viewports, Settings persistence, Contract Builder, and Remediation undo flows |
| Static Lint | `uv run ruff check src tests` | **Passed (`0` issues)** | Full `src/` and `tests/` lint verification |
| Strict Type Check | `uv run mypy src/buttress` | **Passed (`0` issues across `134` source files)** | Full package static typing check |
| Diff Hygiene | `git diff --check` | **Passed (`0` issues)** | Clean whitespace and EOF checks across all tracked changes |
| CLI Smoke | `uv run buttress --version`, `uv run buttress doctor`, `uv run buttress contracts list` | **Passed** | `buttress version 0.2.0`, 9 contract evaluators registered (`custom`, `declarative`, and 7 built-ins) |

---

## 8. Deep Diff Review

Phase 6 review inspected the complete `git diff` across source, tests, changelog, and documentation plus `git diff --check`:
- **No Unrelated Edits / No Test Weakening:** Zero unrelated source edits; zero weakened assertions across existing tests (`test_custom_remediation_plugin.py`, `test_cli_exit_codes.py`, `test_plugins_and_integrations.py`, `test_contract_registry_plugins.py`, `test_security_hardening.py`).
- **Whitespace & Formatting Cleanliness:** Resolved a trailing EOF blank line caught by `git diff --check` in `tests/unit/test_remediation_transaction_safety.py`; final `git diff --check` exited `0`.
- **Modularization & Clarity:** Shared helpers `_canonical_relative_path()`, `AnalysisService.find_blocking_unresolved_imports()` / `enforce_strict_analysis()`, and `iter_contract_entry_points()` eliminate duplication across backup/rollback, CLI/SDK strictness, and registry/manager plugin loading.
- **Static & Type Safety:** Corrected `importlib.metadata.entry_points` variable typing (`Any`) and removed non-existent `.reason` attribute access on `PluginLoadError` caught by strict `mypy src/buttress`.
- **Untracked Protection:** Local `demo/` and untracked root `buttress.toml` remain completely untouched and excluded from staging.

---

## 9. Git History and Delivery

- **Target Branch:** `main` (pushed to `origin/main`).
- **Scope Exclusions Verified:** Untracked local `demo/` and untracked root `buttress.toml` remained unstaged and excluded from version control.
- **Resolved & Closed Issues (Top-3 Only):**
  - `#6` — Transaction backup path normalization, canonical deduplication, and containment (`src/buttress/remediation/transaction.py`)
  - `#3` — Unified `ButtressConfig.strict` / `BUTTRESS_STRICT` / CLI `--strict-analysis/--no-strict-analysis` / SDK / REST alignment (`src/buttress/application/analysis_service.py`, `check_cmd.py`, `project.py`, `contracts.py`, `handlers.py`, `precedence.py`)
  - `#7` — Entry-point plugin diagnostics logging, class validation, and broken-plugin isolation (`src/buttress/contracts/registry.py`, `src/buttress/plugins/manager.py`)

---

## 10. Remaining Work

Issues `#8`, `#2`, `#9`, `#10`, `#11`, `#4`, `#12`, and `#5` remain intentionally open in priority order pending user approval.
