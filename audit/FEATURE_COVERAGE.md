# Feature Coverage Checklist

| Area | Verification Scope | Status | Notes |
| --- | --- | --- | --- |
| Dependency Graph & Scanner | Mock codebase (`scan`, `Project.scan`) + Unit suite | Passed | Nodes, edges, relative/wildcard/alias/dynamic/`TYPE_CHECKING` imports, cycles, unresolved imports |
| Contracts (`layers`, `forbidden`, `protected`, `acyclic_siblings`, `public_interface`, `module_policy`) | Mock codebase (`check`) + Unit + Parity suites | Passed | Expected violations detected; `includes` and `[profiles.ci]` resolved (note #115/#116 edge-case gaps) |
| External Manifests | Mock codebase (`check-external`, `--strict`) + Unit suite | Passed | `pyproject.toml` + PEP 735 `[dependency-groups]` parsed; `tomli` flagged |
| Contract Audit & Stale Ignores | Mock codebase (`contracts audit`) + E2E | Passed | Detected `# buttress: ignore[NonExistentRule]` |
| Remediation & Rollback (Mock Codebase) | Disposable copy of `mock_codebase/` (`fix --preview`, `apply`, `rollback`) | Partial | Safe fixes applied (`verification_status: "partial"` due to remaining intentional violations); rollback succeeded (`rollback_verification: "success"`) |
| Cache & SQLite Recovery | Unit suite (`test_caching.py`) + mock `cache status` | Passed | Deferred Windows recovery verified in baseline; stale `AnalysisService` `cache_dir` reuse filed as #108 |
| CLI Commands & Exit Codes | Mock CLI probes + `verify_candidates.py` + Unit suite | Partial | Core commands tested; 4 CLI defects filed (#112, #118, #119, #120, #121) |
| REST API (Mock Codebase) | 18 `GET` endpoint probes (`run_mock_audit.py`) | Partial | Read-only `GET` smoke tests passed (16x `200`, 2x `404`); mutating `POST`/`PUT`/`DELETE` workflows on `mock_codebase/` were **Not Tested** |
| Web UI (Baseline Playwright E2E) | `tests/e2e/test_browser_audit.py` | Passed | All 20 baseline Playwright tests passed across 11 UI views on E2E fixtures |
| Web UI (Mock Codebase) | Live browser against `mock_codebase/` | Not Tested | `mock_codebase/` was exercised via REST `GET` probes, not Playwright |
| POSIX `os.fork()` Lock Tests | `test_remediation_transaction_safety.py` | Not Tested | 3 POSIX `fork` tests skipped on Windows |
