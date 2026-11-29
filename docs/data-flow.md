# Data Flow and Execution Pipelines

This document traces end-to-end data flows across static analysis, contract verification, auto-remediation, and web API synchronization.

## 1. Static Scan and Dependency Graph Pipeline

```mermaid
flowchart LR
    Config["Configuration Loader (5-Tier Precedence)"] --> Discovery["SourceInventoryScanner (respects exclude_patterns)"]
    Discovery --> CacheCheck["SQLiteCacheStore Hash Lookup"]
    CacheCheck -- "Cache Hit" --> CachedAST["Cached ImportStatement Records"]
    CacheCheck -- "Cache Miss" --> Parser["AST / LibCST Import Extractor + __all__ Analyzer"]
    Parser --> CacheWrite["Persist File Hash & Imports"]
    CachedAST --> GraphBuilder["GrimpAdapter + DependencyGraph Builder"]
    CacheWrite --> GraphBuilder
    GraphBuilder --> Metrics["Ca / Ce / Instability / Cycles / Test Impact"]
```

### Pipeline Stages

1. **Configuration Resolution (`configuration/precedence.py`):** Merges CLI arguments, `BUTTRESS_*` environment variables, `buttress.toml`, `pyproject.toml`, and model defaults into a validated `ButtressConfig` instance.
2. **Inventory Discovery (`analysis/discovery.py`):** Resolves `source_roots`, filters ignored directories and `exclude_patterns` using `pathspec`, and maps `.py` files to dotted `ModuleId` values.
3. **Incremental Cache Check (`infrastructure/cache/sqlite_store.py`):** Computes SHA-256 content hashes for discovered files and retrieves unchanged parse entries from `.buttress/cache/buttress_cache.db` (or configured `cache_dir`).
4. **AST & CST Extraction (`analysis/extractor.py`, `analysis/interfaces.py`):** Parses runtime imports, `TYPE_CHECKING`-guarded imports (controlled by `include_type_checking`), dynamic imports, `# buttress: ignore` inline suppressions, and `__all__` public interfaces.
5. **Graph Construction (`infrastructure/grimp_adapter.py`, `domain/graph.py`):** Builds directed edges, resolves transitive reachability, computes strongly connected components (cycles), and calculates afferent (`Ca`), efferent (`Ce`), and instability (`I`) metrics.

## 2. Contract Evaluation and Baseline Flow

1. `ContractRegistry` instantiates configured built-in contracts, declarative custom contracts, explicit `[[modules]]` policies, and entry-point plugins (`buttress.contracts`).
2. Each contract evaluates the `DependencyGraph` (and optionally external dependencies or filesystem paths) to emit deterministic `Finding` records.
3. `InlineSuppression` markers (`# buttress: ignore[rule]`) are matched against findings, separating `active_violations` from `suppressed_violations`. Unused suppression comments can be flagged during `contracts audit`.
4. If a baseline (`buttress.baseline.json`) exists, `BaselineService` compares fingerprints (`compute_finding_fingerprint`) to classify regressions into `new_violations`, `existing_violations`, and `resolved_violations`.

## 3. Auto-Remediation Transaction Pipeline

1. **Planning (`RemediationService.plan`):** Maps active findings through `RemediationRuleRegistry` (built-in rules + `buttress.remediations` entry points), runs LibCST dry-run edits in memory, detects edit overlaps (`ConflictDetector`), and classifies each proposal's fixability and safety.
2. **Transaction Execution (`TransactionManager.apply_plan`):**
   - Verifies each target path resides inside `project_root`.
   - Checks `source_hash_before` to reject stale previews (`StaleFileError`).
   - Snapshots original source contents to `.buttress/backups/<tx_id>/`.
   - Applies edits via `atomic_write` (write temp file then atomic replace).
3. **Verification & Ledger Recording (`PostFixVerifier`):** Re-scans modified files, verifies violation count decreased without introducing unintended errors, and records the `TransactionRecord` atomically under `locked_file_transaction` into `.buttress/remediation_history.json`.
4. **Rollback (`TransactionManager.rollback_transaction`):** Verifies backup directory sandboxing and ensures target files were not modified externally after remediation (`RollbackConflictError`) before restoring mirrored `.bak` files atomically.

## 4. Local Web UI Synchronization Flow

1. Browser requests hit `ButtressRequestHandler` on loopback (`127.0.0.1` / `localhost` / `::1`).
2. `ButtressRequestHandler` validates loopback `Host` and `Origin` headers, rejects payloads above 10 MB, and acquires `ButtressThreadingServer.api_lock`.
3. JSON responses flow back to `src/buttress/server/static/js/core/state.js`; mutation endpoints (`POST /api/v1/contracts`, `PUT /api/v1/settings`, `POST /api/v1/remediations/apply`, `POST /api/v1/remediations/undo`) invalidate cached UI state and optionally re-trigger project scan or checks.
