# Feature Coverage Checklist

| Area | Tested Via | Status | Notes |
| --- | --- | --- | --- |
| Dependency Graph & Scanner | Mock codebase (`scan`, `Project.scan`), Unit suite | Pass | Nodes, edges, relative/wildcard/alias/dynamic/`TYPE_CHECKING` imports, cycles, unresolved imports |
| Contracts (`layers`, `forbidden`, `protected`, `acyclic_siblings`, `public_interface`, `module_policy`) | Mock codebase (`check`), Unit + Parity suites | Pass | All expected violations detected; `includes` (`base_rules.toml`) and `[profiles.ci]` resolved |
| External Manifests | Mock codebase (`check-external`, `--strict`), Unit suite | Pass | `pyproject.toml` + PEP 735 `[dependency-groups]` parsed; `tomli` flagged |
| Contract Audit & Stale Ignores | Mock codebase (`contracts audit`), E2E | Pass | Detected `# buttress: ignore[NonExistentRule]` |
| Remediation & Rollback | Mock codebase disposable copy (`fix --preview`, `apply`, `rollback`), Unit + E2E | Pass | Conflicts detected; apply + rollback verified |
| Cache & SQLite Recovery | Unit suite (`test_caching.py`) + mock codebase (`cache status`) | Pass | Deferred Windows handle recovery verified in baseline |
| CLI Commands & Exit Codes | Mock codebase CLI probes + Unit suite | Pass | Exit codes 0, 1, 2, 3, 4 observed |
| REST API & Web UI | Mock codebase REST probes + Playwright E2E (20 tests) | Pass | 18 endpoints + 11 UI views verified |
| Source Code / Security / Perf Deep Audit | 3 parallel read-only subagent audits + manual verification | In Progress | Awaiting subagent findings & independent reproduction |
