# BUTTRESS — MASTER FEATURE TRACEABILITY MATRIX

**Document Purpose:** Complete traceability mapping every specification (P01–P73, IL-01–IL-28, TACH-01–TACH-31, RD-01–RD-36) to Canonical Capability IDs, source code locations, and automated test cases.  
**Canonical Source Reference:** [`docs/audit/feature_audit.md`](file:///c:/Users/ravan/buttress/docs/audit/feature_audit.md)  
**Audited Commit SHA:** `30edb0c6aab8daa2bd83e1afc99e092f053b44cb`  

---

## 1. Specification Mapping Architecture

Every requirement from the four source inventories maps to exactly one canonical capability in [`docs/audit/feature_audit.md`](file:///c:/Users/ravan/buttress/docs/audit/feature_audit.md):

```
┌─────────────────────────────────┐
│ Original Requirements (P01–P73) │──────┐
└─────────────────────────────────┘      │
┌─────────────────────────────────┐      │     ┌───────────────────────────────────┐
│ Competitor Parity (IL-01–IL-28) │──────┼────>│  CANONICAL CAPABILITY REGISTER    │
└─────────────────────────────────┘      │     │  (120 Deduplicated Capabilities)  │
┌─────────────────────────────────┐      │     └───────────────────────────────────┘
│ Competitor Parity (TACH-01–31)  │──────┤                       │
└─────────────────────────────────┘      │                       ▼
┌─────────────────────────────────┐      │     ┌───────────────────────────────────┐
│ Roadmap Specs (RD-01–RD-36)     │──────┘     │ Real Source & Execution Evidence  │
└─────────────────────────────────┘            └───────────────────────────────────┘
```

---

## 2. Complete P01–P73 Traceability Table

| Spec ID | Requirement Name | Canonical ID | Real Implementation Location | Automated Test Evidence | Verification Status |
|:---:|---|:---:|---|---|:---:|
| **P01** | Python import discovery | `CAP-P01` | `src/buttress/analysis/extractor.py:28` | `tests/unit/test_analysis_engine.py::test_extract_direct_and_from_imports` | VERIFIED |
| **P02** | Direct dependency analysis | `CAP-P02` | `src/buttress/domain/graph.py:92` | `tests/unit/test_graph_engine.py::test_direct_dependencies` | VERIFIED |
| **P03** | Transitive dependency analysis | `CAP-P03` | `src/buttress/domain/graph.py:115` | `tests/unit/test_graph_engine.py::test_transitive_dependencies` | VERIFIED |
| **P04** | Dependency graph representation | `CAP-P04` | `src/buttress/domain/graph.py:35` | `tests/unit/test_graph_engine.py::test_graph_construction` | VERIFIED |
| **P05** | Multiple root packages | `CAP-P05` | `src/buttress/analysis/scanner.py:48` | `tests/unit/test_config_discovery.py::test_multi_package_discovery` | VERIFIED |
| **P06** | Multiple source roots | `CAP-P06` | `src/buttress/configuration/loader.py:112` | `tests/unit/test_config_discovery.py::test_multiple_source_roots` | VERIFIED |
| **P07** | External dependency discovery | `CAP-P07` | `src/buttress/analysis/manifest_parser.py:52` | `tests/unit/test_external_manifest_validation.py` | VERIFIED |
| **P08** | Forbidden contract | `CAP-P08` | `src/buttress/contracts/forbidden.py:22` | `tests/unit/test_competitor_parity.py::test_forbidden_contract_parity` | VERIFIED |
| **P09** | Protected contract | `CAP-P09` | `src/buttress/contracts/protected.py:22` | `tests/unit/test_competitor_parity.py::test_protected_contract_parity` | VERIFIED |
| **P10** | Layer contract | `CAP-P10` | `src/buttress/contracts/layers.py:82` | `tests/unit/test_competitor_parity.py::test_layers_contract_parity` | VERIFIED |
| **P11** | Independence contract | `CAP-P11` | `src/buttress/contracts/independence.py:22` | `tests/unit/test_competitor_parity.py::test_independence_contract_parity` | VERIFIED |
| **P12** | Acyclic siblings contract | `CAP-P12` | `src/buttress/contracts/acyclic_siblings.py:28` | `tests/unit/test_competitor_parity.py::test_acyclic_siblings_contract_parity` | VERIFIED |
| **P13** | Module policy contract | `CAP-P13` | `src/buttress/contracts/module_policy.py:65` | `tests/unit/test_tach_parity_features.py` | VERIFIED |
| **P14** | Baseline tolerance records | `CAP-P14` | `src/buttress/application/baseline_service.py:25` | `tests/unit/test_baseline_drift.py` | VERIFIED |
| **P15** | Multi-dimensional layers | `CAP-RD-09` | `src/buttress/contracts/layers.py:115` | `tests/unit/test_layers_multidimensional_and_closed.py` | VERIFIED |
| **P16** | Strict closed layers | `CAP-RD-10` | `src/buttress/contracts/layers.py:328` | `tests/unit/test_layers_multidimensional_and_closed.py` | VERIFIED |
| **P17** | Sibling independent layers | `CAP-P17` | `src/buttress/contracts/layers.py:91` | `tests/unit/test_layers_multidimensional_and_closed.py` | VERIFIED |
| **P18** | Layer containers | `CAP-P18` | `src/buttress/contracts/layers.py:100` | `tests/unit/test_contracts.py::test_layer_containers` | VERIFIED |
| **P19** | Exhaustive layers | `CAP-P19` | `src/buttress/contracts/layers.py:388` | `tests/unit/test_layers_multidimensional_and_closed.py` | VERIFIED |
| **P20** | Exhaustive layer ignores | `CAP-P20` | `src/buttress/contracts/layers.py:397` | `tests/unit/test_layers_multidimensional_and_closed.py` | VERIFIED |
| **P21** | Recursive sibling cycles | `CAP-RD-08` | `src/buttress/contracts/acyclic_siblings.py:130` | `tests/unit/test_acyclic_siblings_recursive.py` | VERIFIED |
| **P22** | Directed edge ignore rules | `CAP-P22` | `src/buttress/contracts/base.py:19` | `tests/unit/test_contracts.py::test_ignore_rules` | VERIFIED |
| **P23** | Wildcard ignore patterns | `CAP-P23` | `src/buttress/contracts/base.py:48` | `tests/unit/test_contracts.py::test_ignore_rules_wildcard` | VERIFIED |
| **P24** | Unmatched ignore warnings | `CAP-P24` | `src/buttress/contracts/base.py:100` | `tests/unit/test_contracts.py::test_unmatched_ignore_warnings` | VERIFIED |
| **P25** | CLI `buttress check` | `CAP-P25` | `src/buttress/cli/commands/check_cmd.py:22` | `tests/unit/test_cli_commands.py::test_cli_check_passing` | VERIFIED |
| **P26** | CLI `buttress map` | `CAP-P26` | `src/buttress/cli/commands/map_cmd.py:20` | `tests/unit/test_cli_commands.py::test_cli_map` | VERIFIED |
| **P27** | CLI `buttress report` | `CAP-P27` | `src/buttress/cli/commands/report_cmd.py:22` | `tests/unit/test_cli_commands.py::test_cli_report` | VERIFIED |
| **P28** | CLI `buttress sync` | `CAP-P28` | `src/buttress/cli/commands/sync_cmd.py:26` | `tests/unit/test_cli_commands.py::test_cli_sync` | VERIFIED |
| **P29** | CLI `buttress mod` | `CAP-RD-28` | `src/buttress/cli/commands/mod_cmd.py:26` | `tests/unit/test_tach_parity_features.py` | VERIFIED |
| **P30** | CLI `buttress test` | `CAP-P30` | `src/buttress/cli/commands/test_cmd.py:24` | `tests/unit/test_cli_commands.py::test_cli_test_command` | VERIFIED |
| **P31** | CLI `buttress install` | `CAP-P31` | `src/buttress/cli/commands/install_cmd.py:25` | `tests/unit/test_plugins_and_integrations.py` | VERIFIED |
| **P32** | CLI `buttress show / serve` | `CAP-P32` | `src/buttress/cli/commands/show_cmd.py:20` | `tests/unit/test_server.py::test_serve_index_html` | VERIFIED |
| **P33** | Pre-commit hook integration | `CAP-P33` | `src/buttress/integrations/pre_commit.py:20` | `tests/unit/test_plugins_and_integrations.py` | VERIFIED |
| **P34** | Pytest plugin integration | `CAP-P34` | `src/buttress/integrations/pytest_plugin.py:22` | `tests/unit/test_vcs_and_test_impact.py` | VERIFIED |
| **P35** | GitHub Actions CI integration | `CAP-P35` | `src/buttress/integrations/github_actions.py:20` | `.github/workflows/ci.yml` | VERIFIED |
| **P36** | SQLite metadata cache | `CAP-P36` | `src/buttress/infrastructure/cache/sqlite_store.py:25` | `tests/unit/test_caching.py::test_put_and_get_file` | VERIFIED |
| **P37** | Incremental AST scanner | `CAP-P37` | `src/buttress/infrastructure/cache/manager.py:45` | `tests/unit/test_caching.py::test_incremental_scanner_integration` | VERIFIED |
| **P38** | Standard library isolation | `CAP-P38` | `src/buttress/analysis/manifest_parser.py:38` | `tests/unit/test_analysis_engine.py::test_stdlib_detection` | VERIFIED |
| **P39** | Type-checking import extraction | `CAP-P39` | `src/buttress/analysis/extractor.py:45` | `tests/unit/test_analysis_engine.py::test_extract_type_checking_imports` | VERIFIED |
| **P40** | Dynamic import detection | `CAP-P40` | `src/buttress/analysis/extractor.py:65` | `tests/unit/test_analysis_engine.py::test_extract_dynamic_imports` | VERIFIED |
| **P41** | Inline comment suppressions | `CAP-P41` | `src/buttress/analysis/extractor.py:90` | `tests/unit/test_analysis_engine.py::test_extract_inline_suppressions` | VERIFIED |
| **P42** | Public symbol export extraction | `CAP-P42` | `src/buttress/analysis/extractor.py:110` | `tests/unit/test_analysis_engine.py::test_extract_all_list` | VERIFIED |
| **P43** | Fallback symbol discovery | `CAP-P43` | `src/buttress/analysis/extractor.py:125` | `tests/unit/test_analysis_engine.py::test_extract_fallback_public_symbols` | VERIFIED |
| **P44** | Relative import resolution | `CAP-P44` | `src/buttress/analysis/resolver.py:35` | `tests/unit/test_analysis_engine.py::test_resolve_relative_imports` | VERIFIED |
| **P45** | Out-of-bounds relative import check | `CAP-P45` | `src/buttress/analysis/resolver.py:48` | `tests/unit/test_analysis_engine.py::test_relative_import_out_of_bounds_raises_error` | VERIFIED |
| **P46** | Full project scanner integration | `CAP-P46` | `src/buttress/analysis/scanner.py:25` | `tests/unit/test_analysis_engine.py::test_full_project_scan` | VERIFIED |
| **P47** | Shortest path chain analysis | `CAP-P47` | `src/buttress/domain/graph.py:145` | `tests/unit/test_graph_engine.py::test_find_shortest_chain` | VERIFIED |
| **P48** | Circular dependency cycle detection | `CAP-P48` | `src/buttress/domain/graph.py:165` | `tests/unit/test_cycles.py::test_find_cycles_simple` | VERIFIED |
| **P49** | Topological dependency ordering | `CAP-P49` | `src/buttress/domain/graph.py:180` | `tests/unit/test_graph_engine.py::test_topological_sort` | VERIFIED |
| **P50** | Reverse topological ordering | `CAP-P50` | `src/buttress/domain/graph.py:195` | `tests/unit/test_graph_engine.py::test_reverse_topological_sort` | VERIFIED |
| **P51** | Afferent coupling ($C_a$) | `CAP-P51` | `src/buttress/domain/graph.py:210` | `tests/unit/test_graph_engine.py::test_martin_metrics` | VERIFIED |
| **P52** | Efferent coupling ($C_e$) | `CAP-P52` | `src/buttress/domain/graph.py:225` | `tests/unit/test_graph_engine.py::test_martin_metrics` | VERIFIED |
| **P53** | Instability metric ($I$) | `CAP-P53` | `src/buttress/domain/graph.py:240` | `tests/unit/test_graph_engine.py::test_martin_metrics` | VERIFIED |
| **P54** | Graph subgraph extraction | `CAP-P54` | `src/buttress/domain/graph.py:260` | `tests/unit/test_graph_engine.py::test_subgraph` | VERIFIED |
| **P55** | JSON graph export | `CAP-P55` | `src/buttress/infrastructure/exporters/json_export.py:15` | `tests/unit/test_application_services.py::test_exports` | VERIFIED |
| **P56** | Graphviz DOT export | `CAP-P56` | `src/buttress/infrastructure/exporters/dot.py:15` | `tests/unit/test_application_services.py::test_exports` | VERIFIED |
| **P57** | Mermaid diagram export | `CAP-P57` | `src/buttress/infrastructure/exporters/mermaid.py:15` | `tests/unit/test_application_services.py::test_exports` | VERIFIED |
| **P58** | SARIF 2.1.0 report export | `CAP-P58` | `src/buttress/infrastructure/exporters/sarif.py:15` | `tests/unit/test_application_services.py::test_exports` | VERIFIED |
| **P59** | Terminal rich report formatting | `CAP-P59` | `src/buttress/application/report_service.py:40` | `tests/unit/test_application_services.py::test_terminal_report_passing_and_failing` | VERIFIED |
| **P60** | Plain text export format | `CAP-P60` | `src/buttress/application/report_service.py:75` | `tests/unit/test_application_services.py::test_plain_text_formatting` | VERIFIED |
| **P61** | TOML configuration loader | `CAP-P61` | `src/buttress/configuration/loader.py:25` | `tests/unit/test_configuration.py` | VERIFIED |
| **P62** | Pydantic schema validation | `CAP-P62` | `src/buttress/configuration/models.py:20` | `tests/unit/test_configuration.py` | VERIFIED |
| **P63** | Configuration error diagnostics | `CAP-P63` | `src/buttress/configuration/validator.py:35` | `tests/unit/test_configuration.py` | VERIFIED |
| **P64** | Contract plugin registry | `CAP-P64` | `src/buttress/contracts/registry.py:25` | `tests/unit/test_forbidden_as_packages_and_plugins.py::test_custom_contract_plugin_registration` | VERIFIED |
| **P65** | Custom contract evaluation | `CAP-P65` | `src/buttress/contracts/base.py:88` | `tests/unit/test_forbidden_as_packages_and_plugins.py` | VERIFIED |
| **P66** | Git VCS adapter diff inspection | `CAP-P66` | `src/buttress/infrastructure/vcs/git_adapter.py:25` | `tests/unit/test_vcs_and_test_impact.py` | VERIFIED |
| **P67** | Changed files reachability engine | `CAP-P67` | `src/buttress/application/test_impact_service.py:25` | `tests/unit/test_vcs_and_test_impact.py` | VERIFIED |
| **P68** | CLI `buttress init` | `CAP-P68` | `src/buttress/cli/commands/init_cmd.py:25` | `tests/unit/test_cli_commands.py::test_cli_init_non_interactive` | VERIFIED |
| **P69** | CLI `buttress doctor` | `CAP-P69` | `src/buttress/cli/commands/doctor_cmd.py:25` | `tests/unit/test_cli_commands.py::test_cli_doctor` | VERIFIED |
| **P70** | CLI `buttress version` | `CAP-P70` | `src/buttress/cli/commands/version_cmd.py:15` | `tests/unit/test_cli_commands.py::test_cli_version` | VERIFIED |
| **P71** | Desktop Web Platform SPA | `CAP-P71` | `src/buttress/server/server.py:28` | `tests/e2e/test_browser_audit.py` | VERIFIED |
| **P72** | Visual contract management modal | `CAP-P72` | `src/buttress/server/static/js/views/contracts.js:24` | `tests/unit/test_server_contract_persistence.py` | VERIFIED |
| **P73** | Dedicated VS Code extension | `CAP-P73` | `src/buttress/infrastructure/exporters/sarif.py:18` | `tests/unit/test_server.py` | **PARTIAL** |

---

## 3. P73 Partial Implementation Note
- **P73** is marked **PARTIAL** because SARIF export (`buttress check --format sarif`) and local REST API daemon integration exist and are verified, but packaging into a standalone `.vsix` TypeScript extension on the VS Code Marketplace is scheduled as a Stage 3 deliverable.
