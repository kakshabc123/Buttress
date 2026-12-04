# Source Code Review Summary

Read-only subsystem reviews were conducted across the 136 Python files and 23 JS files in `src/buttress/` via three parallel audit passes (`analysis/configuration/contracts/domain`, `cli/application/api/plugins/integrations/vcs/exporters`, and `server/ui/remediation/utils`). Candidate defects were then checked independently in `audit/evidence/verify_candidates.py` and targeted probes.

> **Scope Note:** No per-file line-by-line sign-off matrix was generated for non-finding files; findings below reflect confirmed defects backed by either executable reproduction or direct source inspection.

## Confirmed Defects by Subsystem
- **Analysis (`interfaces.py`):** `extract_public_interface()` ignores PEP 526 `ast.AnnAssign` (`__all__: list[str] = [...]`) -> **#117** (reproduced).
- **Configuration (`loader.py`, `models.py`):** `extract_buttress_section()` raises `AttributeError` when `[tool.buttress]` is non-dict -> **#113** (reproduced); `ButtressConfig.normalize_contracts_list()` silently drops malformed dict-style `contracts` -> **#114** (reproduced).
- **Contracts (`registry.py`, `module_policy.py`, `public_interface.py`):** `ignore_imports` advertised for `public_interface` and `module_policy` is silently dropped -> **#115** (reproduced); `ModulePolicyContract._find_matching_policy()` skips `"*"` / `"**"` wildcards -> **#116** (reproduced).
- **Application & Public API (`analysis_service.py`, `project.py`):** `AnalysisService.scan_project()` reuses stale `SqliteCacheStore` on `cache_dir` change -> **#108** (reproduced); `Project` CRUD/`sync()` mutate `self.config` without `self._lock` and `scan(force=True)` does not refresh plugins when `plugins` changes on disk -> **#107** (source inspection).
- **CLI (`check_cmd.py`, `show_cmd.py`, `deadcode_cmd.py`, `init_cmd.py`, `mod_cmd.py`):** `check -f json` reports `passed: false` when all violations are baselined -> **#112** (reproduced); `show` hardcodes exit code 3 on `SecurityTraversalError`/`PluginLoadError` -> **#118** (reproduced); `deadcode scan -o` prints twice -> **#119** (reproduced); `init --non-interactive --yes` prompts -> **#120** (reproduced); `mod delete <missing>` rewrites TOML -> **#121** (reproduced).
- **Plugins & Integrations (`plugins/loader.py`, `integrations/pre_commit.py`):** `PluginLoader.load_file()` leaks `sys.modules` on `exec_module()` error -> **#122** (reproduced); `install_pre_commit_hook(..., force=True)` duplicates `id: buttress` -> **#123** (reproduced).
- **Remediation (`transformer.py`, `ast_utils.py`, builtin rules):** Built-in rules target first import on semicolon-separated lines -> **#109** (reproduced); `SymbolUsageVisitor.visit_AnnAssign()` ignores `node.target` -> **#110** (reproduced); `wrap_in_type_checking()` fails on single-line/indented `if TYPE_CHECKING:` -> **#111** (reproduced).
- **Web UI (`inspector.js`):** `selectModule()` `catch` block lacks `isStale()` / `seq` guard -> **#124** (source inspection).
