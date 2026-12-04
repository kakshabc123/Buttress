# Performance & Reliability Review

| Finding | Severity | Status | Issue |
| --- | --- | --- | --- |
| `update_toml_transaction()` bypasses `locked_file_transaction()` re-entrancy tracking (`_HELD_LOCK_DEPTHS`), self-deadlocking with `TimeoutError` when nested on the same thread (`src/buttress/utils/atomic_write.py:216-252`) | **P2** | Confirmed & Reproduced | **#106** |
| `Project` CRUD (`add_or_update_contract`, `delete_contract`, `save_contracts`) and `sync()` mutate `self.config` without `self._lock`; `scan(force=True)` leaves plugins and `cache_manager` stale (`src/buttress/api/project.py`) | **P2** | Confirmed by Inspection | **#107** |
| `AnalysisService.scan_project()` mutates `cache_manager.cache_dir` without resetting `self._store`, causing cross-`cache_dir` cache pollution (`src/buttress/application/analysis_service.py:66-77`) | **P2** | Confirmed & Reproduced | **#108** |
| `PluginLoader.load_file()` leaks `_buttress_plugin_*` entries in `sys.modules` on `exec_module()` failure (`src/buttress/plugins/loader.py:145-155`) | **P3** | Confirmed & Reproduced | **#122** |

## Positive Reliability Observations
- Tarjan SCC decomposition (`src/buttress/domain/graph.py`) is iterative and scale-tested (`test_large_repo_benchmark.py`).
- SQLite `CacheManager` / `SqliteCacheStore` deferred recovery (#74) passed all Windows handle/concurrency tests cleanly.
