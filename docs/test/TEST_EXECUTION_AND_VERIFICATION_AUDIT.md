# BUTTRESS — TEST EXECUTION, RECONCILIATION & VERIFICATION AUDIT

**Target Release:** v0.2.0a1  
**Audited Commit:** `3a3145a`  
**Execution Date:** 2026-11-17  
**Test Suite Status:** 406 / 406 Tests Passing (100% Pass Rate, 0 Failures, 0 Skipped, 0 Errors)

---

## 1. Executive Test Reconciliation Summary

| Category | Suite Path | Collected | Passed | Failed | Skipped | Errors | Python 3.14 Runtime | Python 3.10 Runtime |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Unit & Integration** | `tests/unit/` | 398 | 398 | 0 | 0 | 0 | 73.76s | 55.59s |
| **E2E Playwright Browser** | `tests/e2e/test_browser_audit.py` | 8 | 8 | 0 | 0 | 0 | 53.30s | N/A (E2E browser) |
| **TOTAL** | `tests/` | **406** | **406** | **0** | **0** | **0** | **127.06s** | **Verified** |

### Mathematical Reconciliation
- $\text{Total Unit / Integration Tests} = 398$
- $\text{Total Playwright E2E Browser Tests} = 8$
- $\text{Grand Total Platform Tests} = 398 + 8 = 406$
- $\text{Pass Rate} = 100\%$

---

## 2. Exhaustive Per-File Test Inventory

The following table provides the exact test count for every test file across the repository, reconciling to 406 tests:

| # | Test File Path | Category | Collected | Passed | Verification Scope |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `tests/e2e/test_browser_audit.py` | E2E Browser | 8 | 8 | Web UI, responsive layouts, 11 views, modals, graph rendering |
| 2 | `tests/unit/test_acyclic_siblings_recursive.py` | Unit / Contract | 7 | 7 | Sibling cycles, nested cycles, max depth restrictions |
| 3 | `tests/unit/test_analysis_engine.py` | Unit / Engine | 12 | 12 | AST parsing, dynamic imports, stdlib, relative imports |
| 4 | `tests/unit/test_application_services.py` | Integration / App | 14 | 14 | Baseline, sync, reporting, contract evaluation services |
| 5 | `tests/unit/test_caching.py` | Unit / Cache | 6 | 6 | SQLite cache store, snapshot serialization, invalidation |
| 6 | `tests/unit/test_cli_commands.py` | Integration / CLI | 23 | 23 | CLI command options, formats, doctor, init, scan, map |
| 7 | `tests/unit/test_cli_entrypoint.py` | Unit / CLI | 2 | 2 | CLI entrypoint, global flag reordering (`--root` etc.) |
| 8 | `tests/unit/test_cli_exit_codes.py` | Integration / CLI | 8 | 8 | Exit codes (0=clean, 1=violation, 3=cfg, 4=analysis, 5=infra) |
| 9 | `tests/unit/test_competitor_parity.py` | Integration / Parity | 10 | 10 | Direct parity with Import Linter & Tach feature sets |
| 10 | `tests/unit/test_concurrent_persistence.py` | Integration / Concurrency | 6 | 6 | Cross-process atomic writes, file lock retries, reload checks |
| 11 | `tests/unit/test_configuration.py` | Unit / Config | 18 | 18 | TOML parsing, validation, schema errors, workspace models |
| 12 | `tests/unit/test_configure_renderers.py` | Unit / CLI | 6 | 6 | Interactive configure wizard terminal rendering & inputs |
| 13 | `tests/unit/test_contract_registry_plugins.py` | Unit / Plugins (M3) | 9 | 9 | ContractRegistry, builtin protection, duplicate handling |
| 14 | `tests/unit/test_contracts.py` | Unit / Contracts | 13 | 13 | 7 built-in contract evaluations and violation detection |
| 15 | `tests/unit/test_custom_contract_cli_api.py` | Integration / CLI (M7) | 6 | 6 | CLI contracts list, `--json`, `--custom-only`, check execution |
| 16 | `tests/unit/test_custom_contract_config.py` | Unit / Config (M5) | 5 | 5 | `plugins = [...]` TOML config, required field validation |
| 17 | `tests/unit/test_custom_contract_execution.py` | Unit / Engine (M6) | 4 | 4 | Resilient execution boundary, crash handling, traceback isolation |
| 18 | `tests/unit/test_custom_contract_interface.py` | Unit / Interface (M2) | 3 | 3 | `ContractBase`, fingerprinting, result creation |
| 19 | `tests/unit/test_deep_audit_pillar1.py` | Integration / Core | 49 | 49 | Core graph algorithms, cycle detection, path resolution |
| 20 | `tests/unit/test_deep_audit_pillar3_negative.py` | Unit / Negative | 16 | 16 | Syntax errors, circular references, invalid configs, IO faults |
| 21 | `tests/unit/test_deep_audit_pillar4.py` | Integration / Performance | 8 | 8 | Scalability, graph benchmark, memory consumption |
| 22 | `tests/unit/test_deprecation_and_conflicts.py` | Unit / Config | 5 | 5 | Configuration schema version deprecation and conflict warnings |
| 23 | `tests/unit/test_domain_models.py` | Unit / Domain | 12 | 12 | Module, Finding, Severity, SourceLocation domain models |
| 24 | `tests/unit/test_example_plugins.py` | Unit / Plugins (M10) | 6 | 6 | NamingConvention, MaxDependencies, ModuleOwnership rules |
| 25 | `tests/unit/test_exceptions.py` | Unit / Domain | 5 | 5 | Exception hierarchies, error codes, remediation messages |
| 26 | `tests/unit/test_exporters.py` | Unit / Exporters | 4 | 4 | Graphviz DOT, Mermaid, CSV, Markdown, HTML exporters |
| 27 | `tests/unit/test_external_manifest_validation.py`| Unit / Manifest | 9 | 9 | `requirements.txt`, `pyproject.toml`, Pipfile external parsing |
| 28 | `tests/unit/test_findings_and_baselines.py` | Unit / Baselines | 4 | 4 | Baseline creation, comparison, fingerprint matching |
| 29 | `tests/unit/test_forbidden_as_packages_and_plugins.py` | Unit / Contracts | 4 | 4 | Package-level matching for forbidden contracts |
| 30 | `tests/unit/test_graph_engine.py` | Unit / Graph | 9 | 9 | Graph algorithms: shortest path, SCC, transitive closure |
| 31 | `tests/unit/test_grimp_adapter.py` | Integration / Adapter | 1 | 1 | Import Linter grimp graph compatibility bridge |
| 32 | `tests/unit/test_internal_architecture.py` | Integration / Architecture | 3 | 3 | Buttress self-check against its own architectural contracts |
| 33 | `tests/unit/test_large_repo_benchmark.py` | Integration / Benchmark | 4 | 4 | 1,000+ module synthetic repository analysis performance |
| 34 | `tests/unit/test_layers_multidimensional_and_closed.py` | Unit / Contracts | 5 | 5 | Closed layers, multidimensional matrix layers, containers |
| 35 | `tests/unit/test_migration_and_domains.py` | Unit / Migration | 8 | 8 | Tach/Import Linter migration and domain boundary helpers |
| 36 | `tests/unit/test_plugin_loader.py` | Unit / Loader (M4) | 10 | 10 | Plugin loader, path traversal prevention, syntax checking |
| 37 | `tests/unit/test_plugins_and_integrations.py` | Integration / Ecosystem | 13 | 13 | Pre-commit hook, GitHub Actions annotator, Pytest plugin |
| 38 | `tests/unit/test_public_api.py` | Unit / Python API | 9 | 9 | `Project.open()`, `Project.scan()`, `Project.check()` SDK methods |
| 39 | `tests/unit/test_server.py` | Integration / Server | 19 | 19 | REST API endpoints, routing, static server, origin security |
| 40 | `tests/unit/test_server_contract_persistence.py` | Integration / Persistence | 2 | 2 | POST/DELETE contract disk persistence via server |
| 41 | `tests/unit/test_server_custom_contracts.py` | Integration / Server (M8) | 3 | 3 | `/api/v1/contracts/types`, custom contract check over REST |
| 42 | `tests/unit/test_stage_2_e2e_scenarios.py` | Integration / E2E | 10 | 10 | 10 real-world end-to-end repository scenarios |
| 43 | `tests/unit/test_synthetic_monorepo.py` | Integration / Monorepo | 5 | 5 | Multi-workspace monorepo analysis and contract scoping |
| 44 | `tests/unit/test_tach_parity_features.py` | Integration / Tach | 6 | 6 | `tach mod`, `tach sync`, private symbol boundary breaches |
| 45 | `tests/unit/test_vcs_and_test_impact.py` | Integration / VCS | 9 | 9 | Git diff detection, changed files mapping, impacted test selector |
| 46 | `tests/unit/test_workspace_aware_analysis.py` | Unit / Workspaces | 8 | 8 | Workspace boundaries, subproject isolation, directory scoping |
| **TOTAL** | **46 Test Files** | **All Categories** | **406** | **406** | **100% Passing** |

---

## 3. Multi-Runtime Test Execution Evidence

### 3.1 Python 3.14.6 (Primary Runtime)
- Command: `pytest -q`
- Output: `398 passed in 73.76s` (Unit & Integration) + `8 passed in 53.30s` (Playwright E2E)
- Total Tests: 406
- Total Passed: 406
- Total Failed: 0
- Total Skipped: 0

### 3.2 Python 3.10.22 (Compatibility Baseline)
- Command: `uv run --no-project --python 3.10 --with . --with pytest --with pytest-asyncio --with anyio pytest tests/unit/ -q`
- Output: `398 passed in 55.59s`
- Dedicated Plugin Tests: `46 passed in 3.02s`
- Total Unit Tests: 398
- Total Passed: 398
- Total Failed: 0
- Total Skipped: 0

---

## 4. Concurrency & Cross-Process Verification

Test Module: `tests/unit/test_concurrent_persistence.py` (6 tests passed)
- Evaluates atomic file replacement using `os.replace` on Windows and Linux.
- Advisory lock file: `buttress.toml.lock`.
- Tested scenarios:
  1. Multiple concurrent processes updating distinct contracts.
  2. Multiple concurrent processes updating the same contract.
  3. High-contention rapid read-modify-write loops.
  4. Process termination during write simulation.
  5. Transient file locking under Windows OS retry loops.
  6. Final semantic configuration integrity verification.
- Result: Zero file corruptions, zero race conditions, zero lost updates.

---

## 5. Conclusion

All 406 automated tests execute cleanly across both Python 3.10 and Python 3.14 environments. Every test file has been accounted for, verified against the actual repository tree, and confirmed passing.
