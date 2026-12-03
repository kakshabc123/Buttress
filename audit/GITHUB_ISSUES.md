# Created GitHub Issues (`#104`–`#124`)

All 21 issues were created in `v3ravani/buttress` with label `bug` after independent verification against `main` (`249bd4538b0467257289509573c1d55e943cdfbb`):

| # | Priority | Title | URL |
| --- | --- | --- | --- |
| #104 | P1 | `validate_host()` accepts userinfo (`@`) and path/query/fragment suffixes in HTTP `Host` header | https://github.com/v3ravani/buttress/issues/104 |
| #105 | P2 | `path_utils.normalize_path()` returns un-normalized `..` paths on `resolve()` failure, bypassing `is_safe_subpath()` | https://github.com/v3ravani/buttress/issues/105 |
| #106 | P2 | `update_toml_transaction()` self-deadlocks when nested inside `locked_file_transaction()` on the same thread | https://github.com/v3ravani/buttress/issues/106 |
| #107 | P2 | `Project`: unsynchronized `self.config` mutations and stale plugin/cache state after `scan(force=True)` | https://github.com/v3ravani/buttress/issues/107 |
| #108 | P2 | `AnalysisService.scan_project()` reuses stale `SqliteCacheStore` when `cache_dir` changes | https://github.com/v3ravani/buttress/issues/108 |
| #109 | P2 | Built-in remediation rules target the wrong import on semicolon-separated lines | https://github.com/v3ravani/buttress/issues/109 |
| #110 | P2 | `SymbolUsageVisitor.visit_AnnAssign()` ignores `node.target`, causing false-positive import removal | https://github.com/v3ravani/buttress/issues/110 |
| #111 | P2 | `SourceCodeTransformer.wrap_in_type_checking()` produces invalid indentation on single-line or indented `if TYPE_CHECKING` blocks | https://github.com/v3ravani/buttress/issues/111 |
| #112 | P2 | `buttress check -f json` reports `passed: false` and `failed_contracts > 0` when all findings are baselined | https://github.com/v3ravani/buttress/issues/112 |
| #113 | P2 | `extract_buttress_section()` raises unhandled `AttributeError` when `[tool.buttress]` in `pyproject.toml` is not a table | https://github.com/v3ravani/buttress/issues/113 |
| #114 | P2 | `ButtressConfig.normalize_contracts_list()` silently drops malformed dict-style `contracts` entries | https://github.com/v3ravani/buttress/issues/114 |
| #115 | P2 | `ignore_imports` advertised for `public_interface` and `module_policy` is silently dropped by `ContractRegistry.create_contract()` | https://github.com/v3ravani/buttress/issues/115 |
| #116 | P2 | `ModulePolicyContract._find_matching_policy()` skips `*` and `**` wildcards in target-side `visibility` and `is_unchecked` lookups | https://github.com/v3ravani/buttress/issues/116 |
| #117 | P2 | `extract_public_interface()` ignores PEP 526 annotated `__all__` declarations (`ast.AnnAssign`) | https://github.com/v3ravani/buttress/issues/117 |
| #118 | P3 | `buttress show` hardcodes exit code 3 (`Configuration Error`) for `SecurityTraversalError` and `PluginLoadError` | https://github.com/v3ravani/buttress/issues/118 |
| #119 | P3 | `buttress deadcode scan -o <file>` prints the report twice to stdout | https://github.com/v3ravani/buttress/issues/119 |
| #120 | P3 | `buttress init --non-interactive --yes` still prompts via `click.confirm()` and aborts | https://github.com/v3ravani/buttress/issues/120 |
| #121 | P3 | `buttress mod delete <missing>` unconditionally rewrites TOML config and strips comments | https://github.com/v3ravani/buttress/issues/121 |
| #122 | P3 | `PluginLoader.load_file()` leaks `_buttress_plugin_*` entries in `sys.modules` when `exec_module()` fails | https://github.com/v3ravani/buttress/issues/122 |
| #123 | P3 | `install_pre_commit_hook(..., force=True)` appends duplicate `id: buttress` hook entries | https://github.com/v3ravani/buttress/issues/123 |
| #124 | P3 | `inspector.js`: `selectModule()` `catch` block overwrites newer module details after a slow failing request | https://github.com/v3ravani/buttress/issues/124 |
