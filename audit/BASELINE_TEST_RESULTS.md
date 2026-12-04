# Baseline Test Suite Results

- **Commit:** `249bd4538b0467257289509573c1d55e943cdfbb` (`Merge pull request #103 from v3ravani/fix/74-windows-sqlite-cache-recovery`)
- **Platform:** Windows (`win32`)
- **Environment:** Python `3.14.6`, `pytest 9.1.1`, `ruff 0.17.1`, `mypy 2.4.1`, `buttress 0.2.2`, `import-linter 2.17`, `tach 0.35.3`, `playwright 1.65.2`

| Suite | Command | Passed | Failed | Skipped | Notes |
| --- | --- | --- | --- | --- | --- |
| Ruff Lint | `ruff check src tests` | All | 0 | 0 | `All checks passed!` |
| Mypy Strict | `mypy src/buttress` | 136 files | 0 | 0 | `Success: no issues found in 136 source files` |
| Unit & Integration | `pytest tests/unit --cov=buttress --cov-report=term-missing --cov-fail-under=68 -q` | 876 | 0 | 3 | 3 POSIX `fork` tests in `test_remediation_transaction_safety.py` skipped on Windows; **73.31% coverage** (`12,653` stmts, `3,377` missed) in `188.06s` |
| Playwright E2E | `pytest tests/e2e/test_browser_audit.py -v` | 20 | 0 | 0 | `20 passed in 70.72s` |
| Differential Parity | `pytest tests/parity -v` | 4 | 0 | 0 | `4 passed in 65.58s` (`import-linter 2.17`, `tach 0.35.3`) |
