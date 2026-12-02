# Contributing to Buttress

Thank you for helping improve **Buttress**. Whether you are fixing an architectural analysis edge case, improving LibCST auto-remediation rules, refining the monochrome Web UI, or improving documentation, please follow the standards below.

---

## Development Setup

Requires **Python `>= 3.10`** and [`uv`](https://docs.astral.sh/uv/) (or `pip` inside a virtual environment):

```bash
git clone https://github.com/v3ravani/buttress.git
cd buttress
uv sync --extra dev
uv run buttress doctor
```

If developing against Browser E2E tests, install Chromium via Playwright:

```bash
uv run playwright install chromium
```

---

## Verification & Quality Standards

Before opening a pull request, run the full verification suite locally:

```bash
# 1. Lint & style checks
uv run ruff check src tests

# 2. Strict static type checking across source modules
uv run mypy src/buttress

# 3. Full unit & integration test suite
uv run pytest tests/unit -q

# 4. Playwright E2E UI verification (required for server / static JS / UI changes)
uv run pytest tests/e2e/test_browser_audit.py -v
```

To run the differential parity suite locally against the pinned competitor tools (preferably on Python 3.12):

```bash
python -m pip install -e ".[dev,parity]"
pytest tests/parity -v
```

### Coding Principles
- Keep architectural boundaries clean (for example, `server` must never introduce a cyclic dependency importing `cli`).
- Preserve existing comments, public SDK contracts (`src/buttress/api/`), and deterministic CLI exit codes (`0` success, `1` violations, `2` usage, `3` configuration, `4` analysis incomplete, `5` operational, `130` interrupt).
- Avoid duplicate logic across contract evaluators, CLI commands, and Web UI views; reuse shared helpers.
- Document user-facing CLI, API, or configuration changes in `docs/` and add a concise entry under `[Unreleased]` in `CHANGELOG.md`.
- Never commit local demo artifacts, `.buttress/` caches, `.lock` files, or environment-specific paths.

---

## AI-Assisted Contribution Rules

AI coding assistants and LLMs may be used when contributing to Buttress, provided all of the following rules are strictly honored:

1. **Human Ownership & Comprehension:** Every contributor is fully responsible for every line in their pull request. You must read, understand, and verify all AI-generated code, tests, and documentation before submitting. Do not submit unreviewed bulk diffs.
2. **Evidence-Only Verification:** Only report tests, linters, type checks, or benchmarks as passing if you executed them yourself after your final edit and observed zero failures. Never fabricate or extrapolate tool results.
3. **Minimal, Targeted Scope:** Keep changes tightly scoped to the issue or PR goal. Do not introduce speculative abstractions, unrelated formatting churn, mock/placeholder implementations, or disabled assertions to make failing tests appear green.
4. **Security & Governance Boundaries:** Never bypass security guards (loopback `Host`/`Origin`/CSP checks, path-traversal validations, SHA-256 remediation drift checks) or inject network telemetry into this offline-first codebase.
5. **Prompt / Tool Leakage Hygiene:** Keep source comments, docstrings, commits, and docs clean of internal prompt transcripts or scratch artifacts.
6. **Transparent Disclosure:** Complete the AI-Assisted Contribution Disclosure section in [`.github/pull_request_template.md`](.github/pull_request_template.md) on every pull request.

---

## Pull Request Process

1. Fork or branch from `main` using a descriptive branch name (`fix/...`, `feat/...`, `docs/...`).
2. Add focused unit/integration tests for bug fixes and new capabilities.
3. Ensure `ruff`, `mypy`, and `pytest` pass cleanly and update `CHANGELOG.md` where applicable.
4. Fill out the PR body template in full and link any related GitHub issue (`Fixes #<id>`).
