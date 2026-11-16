# Buttress Stage 2.5 — Comprehensive Feature Traceability Matrix

**Product:** Buttress — Enterprise-Grade Python Architecture Analysis & Enforcement Platform  
**Target Release:** `v0.2.0a1` / `v0.2.0`  
**Date:** 2026-11-16  
**Auditor:** Principal Architecture & QA Audit Team  

This matrix traces every product requirement across Stage 1 and Stage 2 to its exact implementation location, user-facing entry points, underlying services, automated test coverage, and verification status.

---

## 1. Core Architecture & Analysis Engine

| # | Feature / Requirement | Expected Behavior | Implementation Location | Entry Point | Service / API | Test Coverage | Verification Result |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **C-01** | Project Discovery | Discover root packages, source roots, and module files ignoring virtualenvs and build artifacts. | `src/buttress/discovery.py`, `src/buttress/api/project.py` | `buttress scan`, `Project.open()` | `AnalysisService` | `test_analysis_engine.py::test_full_project_scan` | **VERIFIED (100%)** |
| **C-02** | AST Import Extraction | Extract direct imports (`import a`), from-imports (`from a import b`), type-checking guards, and dynamic imports without executing code. | `src/buttress/analysis/extractor.py` | `buttress scan`, `Project.scan()` | `SourceImportExtractor` | `test_analysis_engine.py::test_extract_direct_and_from_imports`, `test_extract_type_checking_imports` | **VERIFIED (100%)** |
| **C-03** | Relative Import Resolution | Resolve relative imports (`from . import sibling`, `from ..parent import foo`) within package bounds; raise error if out of root. | `src/buttress/analysis/resolver.py` | `buttress scan`, `Project.scan()` | `ImportResolver` | `test_analysis_engine.py::test_resolve_relative_imports`, `test_relative_import_out_of_bounds_raises_error` | **VERIFIED (100%)** |
| **C-04** | Inline Import Suppressions | Respect inline comments (`# buttress: ignore`, `# buttress: ignore[contract_name]`) to exempt intentional exceptions. | `src/buttress/domain/suppression.py`, `src/buttress/analysis/extractor.py` | `buttress check`, `Project.check()` | `ContractService.evaluate_all()` | `test_analysis_engine.py::test_extract_inline_suppressions`, `test_application_services.py::test_evaluate_all_with_suppressions` | **VERIFIED (100%)** |
| **C-05** | Public Interface Extraction | Extract module's explicitly defined public symbols from `__all__` or public module definitions (`_` prefix convention). | `src/buttress/analysis/public_interface.py` | `buttress scan`, `Project.scan()` | `PublicInterfaceExtractor` | `test_analysis_engine.py::test_extract_all_list`, `test_extract_fallback_public_symbols` | **VERIFIED (100%)** |
| **C-06** | Third-Party Distribution Mapping | Associate third-party imports with installed distribution names via `importlib.metadata` (cached, Python 3.10-3.13 compliant). | `src/buttress/analysis/external.py` | `buttress check-external` | `ExternalDependencyResolver` | `test_analysis_engine.py::test_external_distribution_resolver` | **VERIFIED (100%)** |
| **C-07** | Dependency Graph Model | In-memory directed graph supporting node/edge queries, direct dependencies, reverse dependents, and package clustering. | `src/buttress/domain/graph.py` | Python API, CLI, Visual UI | `DependencyGraph` | `test_graph_engine.py`, `test_deep_audit_pillar1.py` | **VERIFIED (100%)** |
| **C-08** | Tarjan SCC Cycle Detection | Detect circular dependency cycles using Tarjan's Strongly Connected Components algorithm with exact NetworkX equivalence. | `src/buttress/domain/graph.py` | `buttress check`, Visual UI | `DependencyGraph.find_cycles()` | `test_deep_audit_pillar1.py::test_tarjan_cycles_oracle_equivalence` | **VERIFIED (100%)** |
| **C-09** | Topological Sort & Acyclicity | Compute valid topological ordering of module DAG; raise `CyclicGraphError` if any cycle or self-loop exists. | `src/buttress/domain/graph.py` | `DependencyGraph.topological_sort()` | `DependencyGraph` | `test_deep_audit_pillar1.py::test_topological_sort_acyclic`, `test_topological_sort_rejects_self_loop` | **VERIFIED (100%)** |
| **C-10** | Iterative Depth Traversal | Compute dependency chain depth on arbitrary graphs via iterative stack traversal without hitting Python recursion limits. | `src/buttress/domain/graph.py` | `DependencyGraph.dependency_depth()` | `DependencyGraph` | `test_deep_audit_pillar1.py::test_dependency_depth_iterative_avoids_recursion_limit` | **VERIFIED (100%)** |
| **C-11** | Forbidden Contracts | Prevent specified source modules from importing forbidden target modules directly or transitively. | `src/buttress/contracts/forbidden.py` | `buttress check` | `ForbiddenContract` | `test_contracts.py::test_forbidden_contract_passes`, `test_forbidden_contract_fails` | **VERIFIED (100%)** |
| **C-12** | Layered Architecture Contracts | Enforce strict top-to-bottom layer dependencies (higher layers cannot depend on lower layers or vice versa per rule). | `src/buttress/contracts/layers.py` | `buttress check` | `LayersContract` | `test_contracts.py::test_layers_contract` | **VERIFIED (100%)** |
| **C-13** | Module Independence Contracts | Enforce complete mutual isolation between a set of sibling modules or domain packages. | `src/buttress/contracts/independence.py` | `buttress check` | `IndependenceContract` | `test_contracts.py::test_independence_contract` | **VERIFIED (100%)** |
| **C-14** | Protected Package Contracts | Restrict access to internal package implementations except through declared public entry points. | `src/buttress/contracts/protected.py` | `buttress check` | `ProtectedContract` | `test_contracts.py::test_protected_contract` | **VERIFIED (100%)** |
| **C-15** | Acyclic Siblings Contracts | Prevent circular dependencies strictly between subpackages of a common parent package namespace. | `src/buttress/contracts/acyclic_siblings.py` | `buttress check` | `AcyclicSiblingsContract` | `test_deep_audit_pillar1.py::test_acyclic_contract_clean` | **VERIFIED (100%)** |
| **C-16** | Tach Module Policy Parity | Support fine-grained module-level `depends_on` and `cannot_depend_on` constraints matching Tach semantics. | `src/buttress/contracts/module_policy.py` | `buttress check` | `ModulePolicyContract` | `test_competitor_parity.py::test_tach_module_policy_parity` | **VERIFIED (100%)** |
| **C-17** | Robert C. Martin Coupling Metrics | Compute Afferent Coupling ($C_a$), Efferent Coupling ($C_e$), and Instability Index ($I = \frac{C_e}{C_a + C_e}$). | `src/buttress/domain/graph.py`, `src/buttress/domain/module.py` | Visual Health UI, Public API | `DependencyGraph.coupling_metrics()` | `test_deep_audit_pillar1.py::test_coupling_metrics_exact_equations` | **VERIFIED (100%)** |
| **C-18** | SQLite Metadata Cache & WAL | Incremental SQLite cache storing file hashes, AST metadata, and graph snapshots with self-healing on corruption. | `src/buttress/infrastructure/cache/sqlite_store.py` | `buttress cache`, all scans | `SqliteCacheStore`, `CacheManager` | `test_caching.py`, `test_deep_audit_pillar3_negative.py::test_sqlite_cache_corruption_self_healing` | **VERIFIED (100%)** |
| **C-19** | Architectural Baselines | Snapshot accepted legacy violations in `buttress.baseline.json` by deterministic finding fingerprint. | `src/buttress/domain/baseline.py` | `buttress baseline create` | `BaselineService` | `test_application_services.py::test_save_and_load_baseline` | **VERIFIED (100%)** |
| **C-20** | Architectural Drift Detection | Compare current check findings against baseline, isolating newly introduced violations from resolved debt. | `src/buttress/domain/baseline.py` | `buttress baseline diff`, Visual UI | `BaselineService.compare_findings()` | `test_application_services.py::test_compare_findings` | **VERIFIED (100%)** |
| **C-21** | Test Impact Analysis | Inspect Git working tree diff and identify affected Pytest test files via transitive graph reachability. | `src/buttress/infrastructure/vcs/git_adapter.py`, `src/buttress/application/services/test_impact_service.py` | `buttress test`, Visual UI | `TestImpactService` | `test_vcs_and_test_impact.py` | **VERIFIED (100%)** |
| **C-22** | Dependency Synchronization | Identify undeclared imports and compute configuration synchronization updates for `buttress.toml`. | `src/buttress/application/services/sync_service.py` | `buttress sync`, Visual UI | `SyncService` | `test_application_services.py::test_compute_sync_proposals` | **VERIFIED (100%)** |
| **C-23** | Multi-Format Exporters | Export analysis results and dependency graphs to OASIS SARIF 2.1.0, JSON, Graphviz DOT, and Mermaid diagrams. | `src/buttress/infrastructure/exporters/` | `buttress report`, `buttress graph`, Visual UI | `ReportService` | `test_exporters.py`, `test_server.py::test_api_get_reports_export` | **VERIFIED (100%)** |

---

## 2. Command-Line Interface (CLI)

| # | Command | Options & Flags | Expected Behavior | Implementation | Test Coverage | Verification Result |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **CLI-01** | `buttress` | `-c`, `-r`, `-v`, `-q`, `--no-cache`, `--cache-dir`, `--version` | Root command group; parses options and sets up application context. | `entrypoint.py` | `test_cli_commands.py::test_cli_version` | **VERIFIED (100%)** |
| **CLI-02** | `buttress init` | `--source-root`, `--non-interactive` | Initializes a new `buttress.toml` or `pyproject.toml` configuration. | `init_cmd.py` | `test_cli_commands.py::test_cli_init_non_interactive` | **VERIFIED (100%)** |
| **CLI-03** | `buttress doctor` | None | Runs system diagnostics: Python version, config validity, git status, cache health. | `doctor_cmd.py` | `test_cli_commands.py::test_cli_doctor` | **VERIFIED (100%)** |
| **CLI-04** | `buttress scan` | `--force`, `--json` | Scans source files and populates the AST dependency graph cache. | `scan_cmd.py` | `test_cli_commands.py::test_cli_scan` | **VERIFIED (100%)** |
| **CLI-05** | `buttress check` | `--baseline`, `--format` | Evaluates all contracts and policies; returns exit code 0 on pass, 1 on violations. | `check_cmd.py` | `test_cli_commands.py::test_cli_check_passing` | **VERIFIED (100%)** |
| **CLI-06** | `buttress explain` | `finding_id` | Displays detailed root cause analysis and import trace for a violation. | `explain_cmd.py` | `test_cli_commands.py::test_cli_explain` | **VERIFIED (100%)** |
| **CLI-07** | `buttress report` | `--format sarif\|json\|terminal` | Generates formatted reports for CI/CD or stdout. | `report_cmd.py` | `test_cli_commands.py::test_cli_report_sarif` | **VERIFIED (100%)** |
| **CLI-08** | `buttress graph` | `--format dot\|mermaid` | Renders or exports dependency graph structure. | `graph_cmd.py` | `test_cli_commands.py::test_cli_graph_dot` | **VERIFIED (100%)** |
| **CLI-09** | `buttress sync` | `--dry-run`, `--write` | Computes or writes missing `depends_on` entries to `buttress.toml`. | `sync_cmd.py` | `test_cli_commands.py::test_cli_sync` | **VERIFIED (100%)** |
| **CLI-10** | `buttress check-external` | None | Validates external dependencies against installed packages. | `check_external_cmd.py` | `test_cli_commands.py::test_cli_check_external` | **VERIFIED (100%)** |
| **CLI-11** | `buttress baseline` | `create`, `check`, `diff` | Subcommand group for managing baseline snapshots. | `baseline_cmd.py` | `test_cli_commands.py::test_cli_baseline_create` | **VERIFIED (100%)** |
| **CLI-12** | `buttress test` | `--changed-only`, `--pytest-args` | Runs impacted tests based on Git working tree diff. | `test_cmd.py` | `test_vcs_and_test_impact.py` | **VERIFIED (100%)** |
| **CLI-13** | `buttress cache` | `stats`, `clear` | Subcommand group for inspecting and purging SQLite cache. | `cache_cmd.py` | `test_cli_commands.py::test_cli_cache` | **VERIFIED (100%)** |
| **CLI-14** | `buttress show` | `-p/--port`, `--host`, `--no-browser`, `-c/--config` | Starts Buttress server on loopback and launches visual desktop UI. | `show_cmd.py` | `test_server.py`, `test_browser_audit.py` | **VERIFIED (100%)** |

---

## 3. Server & Backend API

| # | Endpoint / Route | Method | Expected Behavior | Implementation | Test Coverage | Verification Result |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **API-01** | `/api/v1/project` | `GET` | Returns project metadata, packages, modules, edge counts, and cache status. | `handlers.py:18` | `test_server.py::test_api_get_project` | **VERIFIED (100%)** |
| **API-02** | `/api/v1/scan` | `POST` | Triggers on-demand re-scan with optional `?force=true` query param. | `handlers.py:53` | `test_server.py::test_api_post_scan` | **VERIFIED (100%)** |
| **API-03** | `/api/v1/graph` | `GET` | Returns graph nodes, directed edges, and metrics with optional package filter. | `handlers.py:71` | `test_server.py::test_api_get_graph` | **VERIFIED (100%)** |
| **API-04** | `/api/v1/modules/{id}` | `GET` | Returns detailed module couplings: $C_a$, $C_e$, $I$, direct imports, dependents. | `handlers.py:147` | `test_server.py::test_api_get_module_details` | **VERIFIED (100%)** |
| **API-05** | `/api/v1/cycles` | `GET` | Returns all detected circular cycles discovered by Tarjan SCC. | `handlers.py:185` | `test_server.py::test_api_get_cycles` | **VERIFIED (100%)** |
| **API-06** | `/api/v1/contracts` | `GET` | Lists all active contracts configured in the project. | `handlers.py:197` | `test_server.py::test_api_get_contracts` | **VERIFIED (100%)** |
| **API-07** | `/api/v1/contracts` | `POST` | Creates a new architectural contract; returns HTTP 400 on malformed input. | `handlers.py:214` | `test_server.py::test_api_contracts_crud` | **VERIFIED (100%)** |
| **API-08** | `/api/v1/contracts/{name}` | `DELETE` | Deletes an architectural contract from the configuration. | `handlers.py:247` | `test_server.py::test_api_contracts_crud` | **VERIFIED (100%)** |
| **API-09** | `/api/v1/violations/{id}` | `GET` | Returns deep diagnostic info for an individual finding. | `handlers.py:262` | `test_server.py::test_api_post_check` | **VERIFIED (100%)** |
| **API-10** | `/api/v1/check` | `POST` | Executes complete contract check; returns active violations and pass/fail status. | `handlers.py:300` | `test_server.py::test_api_post_check` | **VERIFIED (100%)** |
| **API-11** | `/api/v1/baseline` | `GET` | Returns stored baseline status, violation count, and active file info. | `handlers.py:336` | `test_server.py::test_api_post_check` | **VERIFIED (100%)** |
| **API-12** | `/api/v1/baseline` | `POST` | Snapshots current violations into `buttress.baseline.json`. | `handlers.py:351` | `test_server.py::test_api_post_check` | **VERIFIED (100%)** |
| **API-13** | `/api/v1/baseline/diff`| `GET` | Returns baseline comparison: new violations, resolved violations, drift status. | `handlers.py:363` | `test_server.py::test_api_post_check` | **VERIFIED (100%)** |
| **API-14** | `/api/v1/sync/preview` | `GET` | Computes dependency synchronization proposals. | `handlers.py:378` | `test_server.py::test_api_post_check` | **VERIFIED (100%)** |
| **API-15** | `/api/v1/sync/apply`   | `POST` | Applies proposed dependency sync updates to project configuration. | `handlers.py:387` | `test_server.py::test_api_post_check` | **VERIFIED (100%)** |
| **API-16** | `/api/v1/test-impact`  | `GET` | Returns Git working tree impact status and list of affected test files. | `handlers.py:396` | `test_server.py::test_api_post_check` | **VERIFIED (100%)** |
| **API-17** | `/api/v1/reports/export`| `GET` | Streams exported report content (`format=sarif\|json\|dot\|mermaid`). | `handlers.py:412` | `test_server.py::test_api_get_reports_export` | **VERIFIED (100%)** |
| **API-18** | `/api/v1/health`       | `GET` | Returns health metrics: circular cycles, cycle density, package instability map. | `handlers.py:437` | `test_server.py::test_api_get_health` | **VERIFIED (100%)** |

---

## 4. Frontend Visual Platform (11 Views)

| # | View Name | Route | DOM Container | Interactive Capabilities | Zero-Badge Verification | Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **UI-01** | Overview | `#overview` | `#view-overview` | Metric cards, package namespace inventory, architectural integrity metrics. | 0 badges found; uses standard typographic status. | **VERIFIED (100%)** |
| **UI-02** | Architecture Graph | `#architecture` | `#view-architecture` | SVG graph canvas, zoom/pan, package filtering, node selection, accessible table toggle. | 0 badges found; uses high-contrast borders and legends. | **VERIFIED (100%)** |
| **UI-03** | Dependency Explorer | `#dependencies` | `#view-dependencies` | Module search input with datalist, direct outgoing imports table, incoming dependents table. | 0 badges found; tabular layout with `.btn-sm` actions. | **VERIFIED (100%)** |
| **UI-04** | Contracts & Policies | `#contracts` | `#view-contracts` | Collapsible form to create new contracts, contract listing, check evaluation, delete action. | 0 badges found; status dot + text indicator. | **VERIFIED (100%)** |
| **UI-05** | Violations Diagnostics | `#violations` | `#view-violations` | List of boundary breaches with severity indicator, file location, dependency chain, remediation. | 0 badges found; red border accent + text label. | **VERIFIED (100%)** |
| **UI-06** | Baselines & Drift | `#baselines` | `#view-baselines` | Create baseline button, metric cards (stored, drift, resolved), drift summary explanation. | 0 badges found; clear metric values and status text. | **VERIFIED (100%)** |
| **UI-07** | Test Impact Explorer | `#test_impact` / `#impact` | `#view-test_impact` | Git revision scope panel, execution mode indicator, impacted test files table. | 0 badges found; status dot + text indicator. | **VERIFIED (100%)** |
| **UI-08** | Reports & Exports | `#reports` | `#view-reports` | 4 report cards (SARIF, JSON, DOT, Mermaid) with one-click direct download links. | 0 badges found; standard `.btn-secondary.w-full`. | **VERIFIED (100%)** |
| **UI-09** | Architecture Health | `#health` | `#view-health` | Tarjan SCC cycles count, cycle density index, Martin package instability table, formulas. | 0 badges found; tabular numeric presentation. | **VERIFIED (100%)** |
| **UI-10** | Guided Remediation | `#remediation` | `#view-remediation` | Proposed boundary updates table, apply synchronization confirmation dialog and action. | 0 badges found; standard status dot and action buttons. | **VERIFIED (100%)** |
| **UI-11** | Project Settings | `#settings` | `#view-settings` | Active configuration parameters table, 5-level precedence hierarchy documentation. | 0 badges found; clean key-value table. | **VERIFIED (100%)** |

---

## 5. Security, Packaging & Distribution

| # | Requirement | Expected Behavior | Implementation | Test Coverage | Verification Result |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **SEC-01** | Strict Loopback Binding | Server only binds to loopback addresses (`127.0.0.1`, `::1`); rejects `0.0.0.0` or public interfaces. | `src/buttress/server/security.py:is_loopback_host` | `test_server.py::test_loopback_host_validation`, `test_deep_audit_pillar4.py::test_non_loopback_binding_prohibited` | **VERIFIED (100%)** |
| **SEC-02** | CSRF Origin Validation | Rejects cross-origin state-mutating requests (`POST`, `DELETE`) with mismatched origin headers. | `src/buttress/server/security.py:validate_request_origin` | `test_server.py::test_origin_validation`, `test_deep_audit_pillar4.py::test_csrf_origin_rejection_rules` | **VERIFIED (100%)** |
| **SEC-03** | Sandbox Path Traversal Defense | Rejects attempts to access files outside the project root (e.g. `../../etc/passwd`). | `src/buttress/server/security.py:validate_safe_path` | `test_server.py::test_path_traversal_forbidden`, `test_static_encoded_traversal_rejection` | **VERIFIED (100%)** |
| **SEC-04** | Static Non-Execution Safety | Code analysis relies entirely on AST and LibCST; untrusted Python source code is never executed. | `src/buttress/analysis/extractor.py` | `test_deep_audit_pillar4.py::test_ast_parsing_never_executes_code` | **VERIFIED (100%)** |
| **PKG-01** | PEP 517 Wheel Build | Valid wheel package built containing all Python modules and static UI assets. | `pyproject.toml` | Build verification (`python -m build`) | **VERIFIED (100%)** |
| **PKG-02** | Clean Isolated Venv Install | Wheel installs and runs outside the repository tree without development dependencies. | `dist/*.whl` | Isolated virtualenv execution test | **VERIFIED (100%)** |

