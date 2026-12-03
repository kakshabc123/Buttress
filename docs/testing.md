# Testing, Linting, and Verification Guide

Buttress enforces comprehensive automated quality gates combining unit tests, contract/remediation mutation suites, security hardening checks, CLI exit code verification, strict static typing (`mypy --strict`), formatting/linting (`ruff`), scale benchmarks, and live headless Chromium E2E testing (`playwright`).

## 1. Quick Verification Commands

Using `uv` (recommended):

```bash
# 1. Lint & import order checks (src and tests)
uv run ruff check src tests

# 2. Strict type checking targeting Python >= 3.10
uv run mypy src/buttress

# 3. Full unit & security test suite
uv run pytest tests/unit -q

# 4. Dependency compatibility check
uv pip check
```

Inside an activated virtualenv:

```bash
ruff check src tests
mypy src/buttress
pytest tests/unit -q
```

To reproduce the pinned differential parity environment locally (recommended on Python 3.12):

```bash
python -m pip install -e ".[dev,parity]"
pytest tests/parity -v
```

## 2. Test Suite Organization & Coverage Map

| Test Suite / Module | What It Verifies |
| --- | --- |
| `tests/unit/test_security_hardening.py` | Loopback `Host` validation (DNS rebinding guard), CSRF `Origin` checks, strict non-wildcard `OPTIONS` CORS, CSP headers, manifest path traversal (`403`), invalid remediation scope (`400`), VCS `-` flag injection rejection, sandboxed backup rollback, configured `cache_dir` scanning, and malformed TOML errors. |
| `tests/unit/test_server.py` | Complete HTTP endpoint contract testing (`/api/v1/*`), traversal guards, oversized payloads (`413`), contract CRUD, baselines, sync, and test impact APIs. |
| `tests/unit/test_settings_help_about_api.py` | Comment-preserving TOML patching (`buttress.toml` & `[tool.buttress]`), environment override blocking, validation error isolation, 1:1 Click CLI introspection parity, verified product/developer metadata, and package-root isolation preventing target repository `pyproject.toml`, `.git`, and `docs/` leakage in wheel/venv layouts. |
| `tests/unit/test_contracts.py` & domain tests | Evaluators for `forbidden`, `protected`, `layers`, `independence`, `acyclic_siblings`, `module_policy`, `public_interface`, and `DeclarativeContract`. |
| `tests/unit/test_remediation_*.py` | LibCST AST transforms, UTF-8 byte-to-character offset conversion in `SemanticImportTransformer`, all 6 built-in rules, symmetric `ConflictDetector` zero-width/span overlap and lexical path-normalization grouping across both conflict APIs, SHA-256 stale file checks, atomic multi-file backup snapshots, post-fix verification, transaction fault-injection recovery, and rollback conflict rejection. |
| `tests/unit/test_backward_compatibility_and_critical_paths.py` | Public Python API (`Project`, `scan_project`, `check_project`) across `buttress.toml` and `pyproject.toml`, corrupt SQLite cache recovery, and REST API corrupt history surfacing (`500`). |
| `tests/unit/test_public_api.py` | `Project` facade, contract CRUD, transactional active-profile collision rejection and lock serialization in `add_or_update_contract()`, byte-for-byte no-op `delete_contract()` preservation, `update_settings()` with `includes` and active `profile` semantic validation, and plugin/warning strictness checks. |
| `tests/unit/test_caching.py` | `SqliteCacheStore` & `CacheManager` schema v2 isolation, warm session preloading, atomic session-reservation vs recovery serialization, deferred mid-session corruption recovery across active/nested/concurrent sessions, safe `clear()`/`get_stats()` during pending recovery, Windows real-handle cleanup of `metadata.sqlite3` and sidecars, and `CacheError` propagation on unlink failures. |
| `tests/unit/test_cli_commands.py` & `test_cli_exit_codes.py` | Click CLI command execution and exact mapping to exit codes `0`, `1`, `2`, `3`, `4`, `5`, and `130`. |
| `tests/unit/test_large_repo_benchmark.py` | Scale benchmarks simulating 1,000+ modules and 3,000+ edges to verify graph traversal latency and recursion safety. |
| `tests/parity/test_competitor_differential.py` | Differential parity suite executing real `lint-imports` (`import-linter`) and `tach` (`tach check`) side-by-side against `buttress check` on shared fixture projects, verifying parity and intentional semantic differences (`# tach-ignore` vs `# buttress: ignore`, Tach config-time vs Buttress graph-time `visibility`). |
| `tests/e2e/test_browser_audit.py` | Headless Chromium Playwright verification across all 11 Web UI views, zero console/HTTP errors, 7 responsive desktop/tablet/mobile viewports, monochrome visual rules, zero-badge checks, graph clustering, contract CRUD, contract audit evaluation-error visibility and diagnostic details, live settings editing, Help GitHub docs links, About metadata, and full Remediation preview/apply/history/undo. |

## 3. Running Live Browser E2E Tests

Ensure Playwright extra and Chromium binary are installed:

```bash
pip install -e ".[e2e]"
playwright install chromium
pytest tests/e2e/test_browser_audit.py -v
```

Run a targeted browser test case cleanly:

```bash
pytest tests/e2e/test_browser_audit.py -k "test_09_settings" -v
```

## 4. Measuring Coverage

```bash
uv run pytest tests/unit --cov=buttress --cov-report=term-missing
```

## 5. Continuous Integration Gates

`.github/workflows/ci.yml` executes the following mandatory checks on pushes, pull requests, and manual `workflow_dispatch` runs (while `publish-pypi` and `coverage-badge` remain restricted to `push` events on `main`):

- **`lint-and-type` (`ubuntu-latest`, Python 3.12):** `ruff check src tests` and `mypy src/buttress`.
- **`mypy-windows` (`windows-latest`, Python 3.12):** `python -m mypy src/buttress` enforcing strict typing on Windows.
- **`test` (`ubuntu-latest` and `windows-latest`, Python 3.10–3.14):** `pytest tests/unit --cov=buttress --cov-report=term-missing --cov-fail-under=68` plus CLI executable smoke checks.
- **`e2e` (`ubuntu-latest`, Python 3.12):** `pytest tests/e2e/test_browser_audit.py -v` in headless Playwright Chromium.
- **`parity` (`ubuntu-latest`, Python 3.12):** Installs `.[dev,parity]` (`import-linter==2.17`, `tach==0.35.3`), verifies both executables and exact versions in a preflight check so tests cannot silently skip, and runs `pytest tests/parity -v`.

Both `publish-pypi` and `coverage-badge` depend on all five gates (`[lint-and-type, mypy-windows, test, e2e, parity]`).
