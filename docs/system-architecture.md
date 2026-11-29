# System Architecture

Buttress is built as a strictly layered modular Python system under `src/buttress/`. Outer delivery interfaces (CLI commands, HTTP server handlers, Python SDK, and CI/pytest integrations) compose cleanly on top of application services, contract/remediation engines, analysis adapters, and a framework-free domain core.

## 1. Layered Architecture Diagram

```
+-------------------------------------------------------------------------+
| Delivery & Integration Surfaces                                         |
|  src/buttress/cli/           Click command tree & Rich console output    |
|  src/buttress/server/        Loopback HTTP API server & UI 2.0 assets   |
|  src/buttress/api/           Public SDK (`Project` & functional helpers)|
|  src/buttress/integrations/  Pytest plugin, GitHub Actions, Pre-commit  |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
| Application Services & Remediation                                      |
|  src/buttress/application/   Analysis, Contract, Baseline, Report,      |
|                              Sync, TestImpact services + Context        |
|  src/buttress/remediation/   LibCST transformer, 6 built-in rules,      |
|                              ConflictDetector, TransactionManager,      |
|                              PostFixVerifier                            |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
| Rule Governance, Configuration & Plugin Extensibility                   |
|  src/buttress/contracts/     7 built-in contracts, DeclarativeContract, |
|                              ContractRegistry, ContractAnalyzer         |
|  src/buttress/configuration/ Pydantic v2 schemas, 5-tier precedence,    |
|                              discovery, migration, TOML patch writer    |
|  src/buttress/plugins/       Entry-point & file plugin loader           |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
| Static Analysis, Graph & Persistence Infrastructure                     |
|  src/buttress/analysis/      Source discovery, AST/LibCST extractors,   |
|                              __all__ interfaces, deadcode, manifests    |
|  src/buttress/infrastructure/ GrimpAdapter, SQLiteCacheStore,           |
|                              GitAdapter, Exporters (JSON/SARIF/DOT/MMD) |
|  src/buttress/utils/         Path sandboxing, atomic_write, file locks  |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
| Domain Core (Zero External Framework Dependencies)                      |
|  src/buttress/domain/        ModuleId, DependencyGraph, Finding,        |
|                              BaseContract, ModulePolicy, Baseline,      |
|                              Suppression, ButtressError hierarchy       |
+-------------------------------------------------------------------------+
```

## 2. Subsystem Design Decisions

### Single Orchestration Path (`Project` Facade)
`src/buttress/api/project.py` acts as the unified stateful coordinator for the CLI, SDK, and HTTP API. It caches the latest `DependencyGraph` in memory alongside `ButtressConfig`, coordinates `cache_dir` overrides, and prevents drift between terminal reports and browser views.

### Concurrency & File Integrity
- **Request Serialization:** `ButtressThreadingServer` wraps a multi-threaded HTTP server (`ThreadingHTTPServer`) with `self.api_lock` (`threading.RLock`), ensuring concurrent browser tabs or rapid UI actions never race on `buttress.toml` or `.buttress/` metadata.
- **Cross-Platform File Locking:** `.buttress/remediation_history.json` updates acquire `locked_file_transaction` (`src/buttress/utils/file_lock.py`) before reading, mutating, and atomically writing JSON.
- **Atomic File Writes:** All writes to `buttress.toml`, `pyproject.toml`, `buttress.baseline.json`, and remediated source files stage contents in temporary files in the target directory and replace atomically (`atomic_write`).

### Zero-Build Embedded Frontend (`src/buttress/server/static/`)
The UI 2.0 dashboard ships directly inside package data (`pyproject.toml` `[tool.setuptools.package-data]`) with no bundler, npm runtime, or third-party script CDNs:
- **View Lifecycle Hygiene:** `app.js` maintains an `onCleanup` callback queue per active route. Switching views automatically tears down window key/resize handlers and destroys interactive `GraphCanvasController` observers (`canvas.js`) to prevent listener leaks.
- **Monochrome Canvas Graph Engine:** Package-clustered node layout groups modules cleanly with pan/zoom/search and falls back seamlessly to an accessible HTML table toggle.

### Self-Enforced Internal Architecture
Buttress validates its own package boundaries (`tests/unit/test_internal_architecture.py`), verifying that low-level domain modules remain decoupled from outer CLI/server layers.
