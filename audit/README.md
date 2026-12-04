# Buttress Comprehensive Pre-Feature Audit (`audit/`)

- **Branch:** `audit/pre-feature-comprehensive-audit`
- **Base `main` commit:** `249bd4538b0467257289509573c1d55e943cdfbb` (`Merge pull request #103 from v3ravani/fix/74-windows-sqlite-cache-recovery`)
- **Audit Environment:** Windows (`win32`), Python `3.14.6`, `pytest 9.1.1`, `ruff 0.17.1`, `mypy 2.4.1`, `buttress 0.2.2`

## Reproducibility & Local-Only Mock Fixture

- **`audit/mock_codebase/` is intentionally NOT tracked in Git** (excluded via local `.git/info/exclude`) and **NOT included in PyPI distributions** (`pyproject.toml` packages only `src/buttress`).
- **Independently reproducible from a fresh clone:**
  - `ruff check src tests`
  - `mypy src/buttress`
  - `pytest tests/unit --cov=buttress --cov-report=term-missing --cov-fail-under=68 -q`
  - `pytest tests/e2e/test_browser_audit.py -v`
  - `pytest tests/parity -v`
  - `python audit/evidence/verify_candidates.py` (uses temporary directories only)
- **Requires local `audit/mock_codebase/`:**
  - `python audit/evidence/run_mock_audit.py` (fails fast with an explicit prerequisite message if `audit/mock_codebase/` is missing; see `audit/MOCK_CODEBASE_SPEC.md` and `audit/MOCK_EXPECTED_RESULTS.md` for its specification).
- **Platform limitation:** All audit captures were executed on Windows (`win32`), so POSIX `os.fork()` lock tests (`3` tests in `tests/unit/test_remediation_transaction_safety.py`) were skipped locally.

## Directory Layout

- `AUDIT_PLAN.md` — Audit scope and methodology
- `BASELINE_TEST_RESULTS.md` — Unmodified baseline suite results
- `CODEBASE_INVENTORY.md` — Verified counts of `src/buttress/` Python (`136`) and JS (`23`) files
- `MOCK_CODEBASE_SPEC.md` — Specification of local-only `audit/mock_codebase/`
- `MOCK_EXPECTED_RESULTS.md` — Expected graph, contracts, violations, and remediation outputs
- `MOCK_TEST_RESULTS.md` — Observed CLI, SDK, REST GET smoke checks, and disposable remediation results
- `FEATURE_COVERAGE.md` — Feature-by-feature coverage matrix (`Passed` / `Partial` / `Not Tested`)
- `SOURCE_CODE_REVIEW.md` — Subsystem source review summary and scope qualification
- `SECURITY_REVIEW.md` — Security findings separated by dynamic reproduction vs. source inspection
- `PERFORMANCE_REVIEW.md` — Concurrency, caching, and resource-management findings
- `FINDINGS.md` — Summary of confirmed bugs, investigation items, and refuted candidates
- `GITHUB_ISSUES.md` — Final review and classification of all 21 issues (`#104`–`#124`)
- `evidence/` — Captured CLI/API outputs and verification scripts (`verify_candidates.py`, `run_mock_audit.py`, `create_issues.py`)
