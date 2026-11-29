# Testing, Linting, and Verification Guide

Buttress enforces automated verification across unit tests, security hardening tests, CLI command tests, static type checking (`mypy --strict`), linting (`ruff`), and headless browser E2E tests (`playwright`).

## 1. Running the Full Verification Suite

With `uv` (recommended):

```bash
uv run pytest
uv run ruff check src tests
uv run mypy src/buttress
```

Or inside an activated `.venv`:

```bash
pytest
ruff check src tests
mypy src/buttress
```

## 2. Test Suite Organization

| Directory / File | Scope |
| --- | --- |
| `tests/unit/` | Fast isolated unit and integration suites for analysis, contracts, remediation, configuration, CLI, caching, exporters, plugins, server endpoints, and security hardening. |
| `tests/unit/test_security_hardening.py` | DNS rebinding (`Host`), CSRF (`Origin`), strict `OPTIONS` CORS headers, CSP verification, manifest path traversal, VCS flag injection rejection, sandboxed rollback, and error states. |
| `tests/unit/test_cli_exit_codes.py` | Exhaustive verification of CLI exit codes `0`, `1`, `2`, `3`, `4`, `5`, and `130`. |
| `tests/unit/test_large_repo_benchmark.py` | Scale benchmark against 1,000+ synthetic modules and 3,000+ edges. |
| `tests/e2e/test_browser_audit.py` | Headless Chromium verification via Playwright across all 11 UI views, 7 responsive viewports, graph clustering, contract CRUD, settings editing, Help/About views, and remediation preview/apply/undo. |

## 3. Running Specific Test Subsets

Run security and server tests only:

```bash
uv run pytest tests/unit/test_security_hardening.py tests/unit/test_server.py -v
```

Run live Chromium E2E tests (requires `playwright` browser binaries installed):

```bash
pytest tests/e2e/test_browser_audit.py -v
```

Run with coverage reporting:

```bash
uv run pytest --cov=buttress --cov-report=term-missing
```

## 4. Continuous Integration Workflow

CI checks are configured in `.github/workflows/ci.yml` and validate every push and pull request against `pytest` and `mypy --strict src/buttress` (plus `ruff check` during contributor verification).
