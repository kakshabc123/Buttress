# System Architecture

Buttress is structured as a modular, layered Python application under `src/buttress/`. Boundaries between packages follow strict dependency flow from presentation layers down to pure domain models.

## 1. Component Overview

```
+-------------------------------------------------------------------+
| Presentation & Delivery Layers                                    |
|  - cli/        (Click command groups & Rich formatters)           |
|  - server/     (Loopback HTTP API, static UI 2.0 assets, security) |
|  - api/        (Public Python SDK: Project, scan_project, check)  |
|  - integrations/ (pytest plugin, GitHub Actions SARIF, pre-commit)|
+-------------------------------------------------------------------+
                                 |
                                 v
+-------------------------------------------------------------------+
| Application Orchestration Layer                                   |
|  - application/ (AnalysisService, ContractService, BaselineService,|
|                  ReportService, SyncService, TestImpactService)   |
|  - remediation/ (RemediationService, LibCST transformer,          |
|                  TransactionManager, PostFixVerifier, Conflicts)  |
+-------------------------------------------------------------------+
                                 |
                                 v
+-------------------------------------------------------------------+
| Contracts & Configuration Layer                                   |
|  - contracts/     (7 built-in evaluators, DeclarativeContract,    |
|                    ContractRegistry, ContractAnalyzer)            |
|  - configuration/ (Pydantic models, 5-tier precedence, TOML writer)|
|  - plugins/       (Python entry-point & module plugin loader)     |
+-------------------------------------------------------------------+
                                 |
                                 v
+-------------------------------------------------------------------+
| Analysis & Infrastructure Layer                                   |
|  - analysis/       (AST/LibCST import extraction, deadcode,       |
|                     manifest parser, external resolver)           |
|  - infrastructure/ (GrimpAdapter, SQLiteCacheStore, GitAdapter,   |
|                     exporters: json, sarif, dot, mermaid)         |
|  - utils/          (path normalization, atomic writes, file locks)|
+-------------------------------------------------------------------+
                                 |
                                 v
+-------------------------------------------------------------------+
| Domain Core (Framework-Free)                                      |
|  - domain/ (ModuleId, DependencyGraph, ImportStatement, Finding,  |
|             BaseContract, ModulePolicy, Baseline, Suppression,    |
|             ButtressError exception hierarchy)                    |
+-------------------------------------------------------------------+
```

## 2. Package Responsibilities

| Package | Path | Responsibility |
| --- | --- | --- |
| `buttress.domain` | `src/buttress/domain/` | Immutable value objects (`ModuleId`, `DependencyEdge`, `Finding`, `Baseline`, `Suppression`, `ModulePolicy`), typed exception hierarchy (`ButtressError`), and `BaseContract` interface. |
| `buttress.analysis` | `src/buttress/analysis/` | Source discovery, AST/LibCST import extraction, public symbol (`__all__`) analysis, dead-code detection, and `pyproject.toml`/`requirements.txt` manifest parsing. |
| `buttress.infrastructure` | `src/buttress/infrastructure/` | `GrimpAdapter` graph builder, `SQLiteCacheStore` incremental AST cache, `GitAdapter` subprocess wrapper, and report exporters (JSON, SARIF 2.1.0, Graphviz DOT, Mermaid). |
| `buttress.configuration` | `src/buttress/configuration/` | `ButtressConfig` Pydantic schema, 5-tier configuration precedence resolution (`CLI -> Env -> buttress.toml -> pyproject.toml -> Defaults`), migration from `tach.toml`, and comment-preserving TOML patching. |
| `buttress.contracts` | `src/buttress/contracts/` | Evaluators for `forbidden`, `protected`, `layers`, `independence`, `acyclic_siblings`, `module_policy`, `public_interface`, and `custom`/`declarative` rules plus `ContractAnalyzer` conflict auditing. |
| `buttress.remediation` | `src/buttress/remediation/` | LibCST-based semantic AST transformations, 6 built-in remediation rules, conflict detection, atomic `TransactionManager` backups/rollbacks, and `PostFixVerifier` validation. |
| `buttress.application` | `src/buttress/application/` | Use-case coordinators unifying caching, analysis, baseline filtering, report formatting, TOML boundary sync, and downstream pytest impact mapping. |
| `buttress.api` | `src/buttress/api/` | High-level `Project` facade and functional helpers exported as the supported Python SDK. |
| `buttress.cli` | `src/buttress/cli/` | Click CLI entrypoint with argument reordering, exception-to-exit-code translation, and 23 top-level commands/groups. |
| `buttress.server` | `src/buttress/server/` | Threaded Python `http.server` serving REST routes under `/api/v1/*` and zero-build ES-module UI 2.0 assets with loopback Host/Origin/CSP security guards. |
| `buttress.plugins` | `src/buttress/plugins/` | Discovery and instantiation of third-party contracts (`buttress.contracts`) and remediation rules (`buttress.remediations`). |
| `buttress.integrations` | `src/buttress/integrations/` | Native integrations for `pytest` plugin execution, GitHub Actions workflow output, and `pre-commit` hooks. |

## 3. Architectural Invariants

1. **Single Analysis Pipeline:** CLI commands, public SDK functions, and the HTTP API server all delegate to `Project` and the `application/` services rather than reimplementing graph or contract logic.
2. **Thread-Safe Serialization for Mutations:** `ButtressThreadingServer` exposes an `api_lock` protecting concurrent browser API reads/writes against `buttress.toml` and `.buttress/` state.
3. **Atomic Persistence:** File mutations to `buttress.toml`, `buttress.baseline.json`, and remediation history go through `atomic_write` (temp-file swap) and `locked_file_transaction`.
4. **Comment-Preserving TOML Edits:** Configuration edits use `patch_toml_keys_preserving_comments` and `atomic_update_toml_preserving_comments` so user comments and formatting in `buttress.toml` survive UI and sync updates.
