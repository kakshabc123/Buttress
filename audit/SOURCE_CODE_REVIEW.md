# Source Code Review Summary

All 136 Python modules and 22 JS modules in `src/buttress/` were reviewed read-only across three parallel subsystem audits and independently verified via `audit/evidence/verify_candidates.py` and targeted CLI/SDK probes.

## Key Verified Defects by Subsystem
- **Analysis (`interfaces.py`):** `extract_public_interface()` ignores PEP 526 `ast.AnnAssign` (`__all__: list[str] = [...]`) -> **#117**.
- **Configuration (`loader.py`, `models.py`):** `extract_buttress_section()` raises `AttributeError` when `[tool.buttress]` is non-dict -> **#113**; `ButtressConfig.normalize_contracts_list()` silently drops malformed dict-style `contracts` -> **#114**.
- **Contracts (`registry.py`, `module_policy.py`, `public_interface.py`):** `ignore_imports` advertised for `public_interface` and `module_policy` is silently dropped -> **#115**; `ModulePolicyContract._find_matching_policy()` skips `"*"` / `"**"` wildcards -> **#116**.
- **Application & Public API (`analysis_service.py`, `project.py`):** `AnalysisService.scan_project()` reuses stale `SqliteCacheStore` on `cache_dir` change -> **#108**; `Project` CRUD/`sync()` mutate `self.config` without `self._lock`, and `scan(force=True)` leaves plugins/cache_manager stale -> **#107**.
- **CLI (`check_cmd.py`, `show_cmd.py`, `deadcode_cmd.py`, `init_cmd.py`, `mod_cmd.py`):** `check -f json` reports `passed: false` when all violations are baselined -> **#112**; `show` hardcodes exit code 3 on `SecurityTraversalError`/`PluginLoadError` -> **#118**; `deadcode scan -o` prints twice -> **#119**; `init --non-interactive --yes` prompts -> **#120**; `mod delete <missing>` rewrites TOML -> **#121**.
- **Plugins & Integrations (`plugins/loader.py`, `integrations/pre_commit.py`):** `PluginLoader.load_file()` leaks `sys.modules` on `exec_module()` error -> **#122**; `install_pre_commit_hook(..., force=True)` duplicates `id: buttress` -> **#123**.
- **Remediation (`transformer.py`, `ast_utils.py`, builtin rules):** Built-in rules target first import on semicolon-separated lines -> **#109**; `SymbolUsageVisitor.visit_AnnAssign()` ignores `node.target` -> **#110**; `wrap_in_type_checking()` fails on single-line/indented `if TYPE_CHECKING:` -> **#111**.
- **Web UI (`inspector.js`):** `selectModule()` `catch` block lacks `isStale()` / `seq` guard -> **#124**.
