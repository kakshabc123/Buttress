# Contributing Guide

We welcome contributions to Buttress, including core analysis improvements, new built-in contract capabilities, remediation rules, CLI refinements, Web UI enhancements, and documentation updates.

## 1. Repository & Development Setup

Clone the repository and install all contributor dependencies (`pytest`, `mypy`, `ruff`, `playwright`):

```bash
git clone https://github.com/v3ravani/buttress.git
cd buttress
uv sync --extra dev
playwright install chromium
```

Or using `pip`:

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
playwright install chromium
```

Verify everything passes before making edits:

```bash
uv run ruff check src tests
uv run mypy src/buttress
uv run pytest tests/unit -q
```

## 2. Architectural & Coding Standards

### Layer Boundaries
Buttress enforces clean architecture internally (tested by `tests/unit/test_internal_architecture.py`):
- Keep `src/buttress/domain/` strictly free of CLI (`click`, `rich`), HTTP (`http.server`), or UI concerns.
- Route CLI commands, REST handlers, and Python SDK helpers cleanly through `Project` and `src/buttress/application/` services rather than duplicating analysis logic.
- Preserve comment formatting in `buttress.toml` and `pyproject.toml` edits by routing configuration writes through `src/buttress/configuration/writer.py`.

### Python & Typing Standards
- Target Python `>= 3.10` (`from __future__ import annotations`).
- Strict `mypy` (`strict = true` in `pyproject.toml`) must pass with zero errors across `src/buttress`.
- `ruff check src tests` must pass cleanly (rules `E`, `F`, `W`, `B`, `I`).
- Write concise, descriptive docstrings for public classes and functions, and keep comments focused on why invariants exist.

### Embedded Frontend (`src/buttress/server/static/`) Standards
- Zero build step: write standard modular ES6 JavaScript (`static/js/`), HTML, and CSS custom properties (`static/css/`).
- Preserve strict monochrome visual styling, zero-badge policies, and strict CSP compatibility (no external CDN scripts, no inline `<script>` blocks).
- Always register event listener teardown callbacks through `onCleanup(...)` inside view renderers so navigation never leaks window/document listeners.

## 3. Writing Extensions & Tests

- **Custom Contract Evaluator:** Subclass `BaseContract` (`src/buttress/domain/contract.py`) cleanly and include unit tests validating pass cases, violation edge cases, indirect paths, and `ContractAnalyzer` compatibility.
- **Custom Remediation Rule:** Subclass `CustomRemediationRule` (`src/buttress/remediation/rules/custom.py`), use LibCST transforms via `SourceCodeTransformer`, and verify idempotency and rollback safety.
- **Security Changes:** Any modification to `src/buttress/server/`, subprocess wrappers (`git_adapter.py`), or filesystem path handling requires corresponding negative/adversarial unit tests in `tests/unit/test_security_hardening.py`.

## 4. Pull Request Checklist

Before opening a pull request against `main`:

1. Ensure `uv run ruff check src tests` exits `0`.
2. Ensure `uv run mypy src/buttress` exits `0` (`Success: no issues found`).
3. Ensure `uv run pytest tests/unit -q` passes 100%.
4. If touching UI assets, server routes, or metadata, run `pytest tests/e2e/test_browser_audit.py -v` and confirm all live Chromium checks pass with zero console or HTTP errors.
5. Keep generated cache/artifacts (`.buttress/`, `.pytest_cache/`, `.mypy_cache/`, `.ruff_cache/`, local `buttress.toml` test outputs) out of commits.

## 5. Contact & License

- Maintainer: **viraj ravani** (`ravaniviraj@gmail.com`, `https://github.com/v3ravani`)
- Repository: `https://github.com/v3ravani/buttress`
- License: **Apache License 2.0**
