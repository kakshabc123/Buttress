# Contributing Guide

Thank you for contributing to Buttress. Buttress is licensed under Apache License 2.0 and maintained by viraj ravani (`ravaniviraj@gmail.com`).

## 1. Development Workflow

1. Fork or branch from the development branch. Do not develop directly on release branches without review.
2. Install development dependencies:

   ```bash
   uv sync --extra dev
   ```

3. Keep changes focused, modular, and compliant with existing architectural boundaries (for example, presentation layers under `cli/` and `server/` must route core analysis through `api/` and `application/`).

## 2. Code Quality Gates

All pull requests must pass:

1. **Linting (`ruff`):** Zero lint warnings across both `src/` and `tests/`:

   ```bash
   uv run ruff check src tests
   ```

2. **Strict Type Checking (`mypy`):** Must pass with `strict = true` targeting Python `>=3.10`:

   ```bash
   uv run mypy src/buttress
   ```

3. **Unit, Integration, and Security Tests (`pytest`):**

   ```bash
   uv run pytest
   ```

4. **Browser E2E Tests (When Touching `server/` or Static UI Assets):**

   ```bash
   pytest tests/e2e/test_browser_audit.py -v
   ```

## 3. UI and Design Constraints

- The Web UI (`src/buttress/server/static/`) uses vanilla ES modules with zero build step and a strict monochrome light theme.
- Do not introduce external CDN dependencies, badge/pill components, or inline framework scripts blocked by the `Content-Security-Policy` header (`script-src 'self'`).
- Whenever adding a new view or DOM event listener in `static/js/views/`, register teardown hooks cleanly through `onCleanup` so listeners never leak across navigation switches.

## 4. Extending Contracts or Remediation Rules

- **Custom Contract Plugins:** Subclass `BaseContract` (`src/buttress/domain/contract.py`) and register under `[project.entry-points."buttress.contracts"]` or configure `plugins` in `buttress.toml`.
- **Custom Remediation Rules:** Subclass `CustomRemediationRule` (`src/buttress/remediation/rules/custom.py`) and register under `[project.entry-points."buttress.remediations"]`.
- Include unit tests covering both pass and violation cases as well as negative/edge inputs.
