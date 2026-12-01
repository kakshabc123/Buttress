# Data Flow and Execution Pipelines

This document traces data transformation through Buttress from raw Python source files on disk to dependency graphs, compliance findings, baseline deltas, LibCST patches, and Web UI state.

## 1. Static Analysis & Incremental Cache Pipeline

```mermaid
flowchart LR
    CLI_UI["CLI / SDK / Web API Request"] --> Config["5-Tier Precedence Config"]
    Config --> Discovery["SourceInventoryScanner (.py discovery + exclude_patterns)"]
    Discovery --> CacheLookup["SQLiteCacheStore (SHA-256 hash lookup)"]
    CacheLookup -- "Hit (Unchanged Hash)" --> Cached["Cached ImportStatement + Interface Records"]
    CacheLookup -- "Miss (New / Modified)" --> Extract["AST / LibCST Extractor + __all__ Parser"]
    Extract --> Store["Atomic SQLite Cache Update"]
    Cached --> Graph["GrimpAdapter + DependencyGraph"]
    Store --> Graph
    Graph --> Outputs["Check / Diff / Sync / Remediation / Export"]
```

### Execution Steps
1. **Configuration Resolution:** `resolve_project_configuration()` merges defaults, `pyproject.toml`, `buttress.toml`, `BUTTRESS_*` environment variables, and explicit CLI/runtime overrides into `ButtressConfig`.
2. **Inventory Discovery:** `SourceInventoryScanner` (`src/buttress/analysis/discovery.py`) walks configured `source_roots`, filters excluded paths with `pathspec` (`exclude_patterns`), and maps filesystem paths cleanly to dotted `ModuleId` identifiers.
3. **Cache Validation:** `CacheManager` checks file modification times and SHA-256 hashes against `SQLiteCacheStore`. Only modified or new files trigger AST/LibCST parsing unless `--no-cache` or `force=True` is supplied.
4. **AST & Public Interface Extraction:** `extractor.py` distinguishes runtime module-level imports, `TYPE_CHECKING` imports inside `if TYPE_CHECKING:` blocks, conditional imports guarded by `sys.version_info`/`sys.platform`, `try/except`, or Python 3.11+ `try/except*` (`ast.TryStar`) import fallbacks, dynamic imports, and `# buttress: ignore` inline comments; `interfaces.py` extracts exported `__all__` symbols.
5. **Graph Construction:** `GrimpAdapter` builds the full directed graph, calculates per-module coupling metrics (`Ca`, `Ce`, `Instability = Ce / (Ca + Ce)`), detects Strongly Connected Components via iterative Tarjan SCC decomposition, and indexes reverse dependents.

## 2. Contract Evaluation & Suppression Flow

1. `ContractRegistry` instantiates built-in evaluators, `DeclarativeContract` custom rules, explicit `ModulePolicyContract` policies from `[[modules]]`, and any plugin contracts registered via `buttress.contracts`.
2. Each contract queries `DependencyGraph` (edges, shortest paths, transitive reachability, or exported symbols) and emits immutable `Finding` records with deterministic SHA-256 fingerprints (`compute_finding_fingerprint`).
3. Inline `# buttress: ignore[rule]` comments extracted during scanning match against findings matching file and line scope, partitioning results into `active_violations` and `suppressed_violations`.
4. If `apply_baseline=True`, `BaselineService` compares active fingerprints against `buttress.baseline.json` so existing acknowledged debt does not fail CI while net-new regressions trigger Exit Code `1`.

## 3. Auto-Remediation Transaction Data Flow

1. **Proposal Generation:** Active findings pass through `RemediationRuleRegistry.find_candidates()`, filtering by `supported_contract_types`, `supported_capabilities`, and `rule.can_remediate(finding)`.
2. **In-Memory Diffing & Conflict Guard:** Rules invoke `SourceCodeTransformer` (LibCST) to generate `FileEdit` spans and unified diff lines in memory; `ConflictDetector` marks overlapping edits in the same file as `blocked`.
3. **Transactional Commit (`TransactionManager.apply_plan`):**
   - Validates `source_hash_before` matches current disk content (`StaleFileError` on mismatch).
   - Writes backups to `.buttress/backups/<tx_id>/<relative_path>.bak`.
   - Applies changes via `atomic_write`.
   - Runs `PostFixVerifier` to verify reduced violation counts without syntax regressions.
   - Appends `TransactionRecord` under `locked_file_transaction` into `.buttress/remediation_history.json`.

## 4. Test Impact & Git Differential Pipeline

When `buttress test` or `pytest --buttress-impact` runs:
1. `GitAdapter` validates refs via `_validate_git_ref` and reports changed paths with rename and deletion status.
2. Current `.py` paths map to current `ModuleId` nodes; deleted and renamed source paths are also matched against a scan of the previous committed project snapshot.
3. Reverse graph traversal (`get_transitive_dependents`) selects tests that depend on changed modules in either snapshot. If the previous snapshot cannot be analyzed reliably, all discovered tests are selected.
4. Changes to non-Python root files (such as `buttress.toml` or `pyproject.toml`) trigger conservative full-run fallback (`is_full_run_required = True`) so indirect dependency edits never skip required tests.
