# BUTTRESS — COMPETITOR PARITY AUDIT & CAPABILITY BENCHMARK

**Document Purpose:** Exhaustive source-code-level parity audit of Buttress against Import Linter 2.16 and Tach 0.35.3.  
**Canonical Source Reference:** [`docs/audit/feature_audit.md`](file:///c:/Users/ravan/buttress/docs/audit/feature_audit.md)  
**Audited Commit SHA:** `30edb0c6aab8daa2bd83e1afc99e092f053b44cb`  

---

## 1. Executive Parity Summary

| Competitor Benchmark | Target Version | Total Audited Features | Fully Matched | Partial | Deferred | Parity Score |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| **Import Linter** | 2.16 | 28 | 28 | 0 | 0 | **100.0%** |
| **Tach** | 0.35.3 | 31 | 29 | 1 | 1 | **93.5%** |
| **Combined Competitor Parity** | — | **59** | **57** | **1** | **1** | **96.6%** |

---

## 2. Import Linter 2.16 Parity Matrix (28/28 Verified)

Buttress completely supersedes Import Linter 2.16 across all contract types and semantics:

| ID | Import Linter Feature | Buttress Implementation | Parity Status | Evidence & Test |
|:---:|---|---|:---:|---|
| **IL-01** | Forbidden Contracts | `buttress.contracts.forbidden.ForbiddenContract` | Complete | `test_competitor_parity.py::test_forbidden_contract_parity` |
| **IL-02** | `as_packages` Semantics | Matches submodules recursively (`as_packages=True`) | Complete | `test_forbidden_as_packages_and_plugins.py` |
| **IL-03** | `allow_indirect` Flag | Permits indirect paths through allowed intermediates | Complete | `test_competitor_parity.py::test_forbidden_contract_parity` |
| **IL-04** | Layers Contract | `buttress.contracts.layers.LayersContract` | Complete | `test_competitor_parity.py::test_layers_contract_parity` |
| **IL-05** | Layer Containers | Scopes layers to declared parent containers | Complete | `test_contracts.py::test_layer_containers` |
| **IL-06** | Exhaustive Layers | Requires all submodules to belong to a layer | Complete | `test_layers_multidimensional_and_closed.py` |
| **IL-07** | `exhaustive_ignores` | Exempts specific submodules from exhaustive layers | Complete | `test_layers_multidimensional_and_closed.py` |
| **IL-08** | Sibling Independent Layers | Nested lists (`[[a, b], c]`) prevent peer imports | Complete | `test_layers_multidimensional_and_closed.py` |
| **IL-09** | Independence Contract | `buttress.contracts.independence.IndependenceContract` | Complete | `test_competitor_parity.py::test_independence_contract_parity` |
| **IL-10** | Protected Contract | `buttress.contracts.protected.ProtectedContract` | Complete | `test_competitor_parity.py::test_protected_contract_parity` |
| **IL-11** | Acyclic Siblings Contract | `buttress.contracts.acyclic_siblings.AcyclicSiblingsContract` | Complete | `test_competitor_parity.py::test_acyclic_siblings_contract_parity` |
| **IL-12** | Recursive Sibling Cycles | Traverses quotient graphs for nested sibling cycles | Complete | `test_acyclic_siblings_recursive.py` |
| **IL-13** | Edge Ignore Rules | Suppresses declared source-to-target directed edges | Complete | `test_contracts.py::test_ignore_rules` |
| **IL-14** | Wildcard Ignore Patterns | Supports fnmatch glob patterns in ignore rules | Complete | `test_contracts.py::test_ignore_rules_wildcard` |
| **IL-15** | Unmatched Ignore Warnings | Reports stale or unused ignore rules as warnings | Complete | `test_contracts.py::test_unmatched_ignore_warnings` |
| **IL-16** | Custom Contract Extension | Subclass `BaseContract` registered via entry points | Complete | `test_forbidden_as_packages_and_plugins.py` |
| **IL-17** | Configuration File Parsing | Parses `buttress.toml` and `pyproject.toml` | Complete | `test_configuration.py` |
| **IL-18** | Multiple Root Packages | Analyzes multiple packages in a single project | Complete | `test_config_discovery.py` |
| **IL-19** | Python Import Discovery | AST-based import extractor using LibCST | Complete | `test_analysis_engine.py` |
| **IL-20** | `lint-imports` CLI | `buttress check` command with rich formatting | Complete | `test_cli_commands.py` |
| **IL-21** | Execution Timing | Reports duration for import discovery and evaluation | Complete | `test_cli_commands.py` |
| **IL-22** | Cache Re-use | SQLite cache prevents re-parsing unchanged files | Complete | `test_caching.py` |
| **IL-23** | Verbose Output | `--verbose` flag for detailed diagnostic logs | Complete | `test_cli_commands.py` |
| **IL-24** | Baseline / Ignored Rules | Baseline snapshot tolerance mechanism | Complete | `test_baseline_drift.py` |
| **IL-25** | Exit Code Semantics | Standard exit codes (0 clean, 1 violations, 2-5 errors) | Complete | `test_cli_commands.py` |
| **IL-26** | Non-Error Suppression | `--show-suppressed` and `--fail-on` controls | Complete | `test_cli_commands.py` |
| **IL-27** | GitHub Actions Integration | Emits workflow annotations and summary formats | Complete | `.github/workflows/ci.yml` |
| **IL-28** | Pre-Commit Hook | `buttress install` configures git pre-commit hook | Complete | `test_plugins_and_integrations.py` |

---

## 3. Tach 0.35.3 Parity Matrix (29/31 Matched)

| ID | Tach Feature | Buttress Implementation | Parity Status | Evidence & Test |
|:---:|---|---|:---:|---|
| **TACH-01** | Module Boundary Declarations | Dotted module boundaries with explicit paths | Complete | `test_analysis_engine.py` |
| **TACH-02** | Explicit `depends_on` | Module policy allowlist for permitted imports | Complete | `test_tach_parity_features.py` |
| **TACH-03** | Explicit `cannot_depend_on` | Module policy denylist for forbidden imports | Complete | `test_tach_parity_features.py` |
| **TACH-04** | Visibility Constraints | Scopes allowed consumers of a given module | Complete | `test_tach_parity_features.py` |
| **TACH-05** | Utility Module Exemption | Globally permits imports of utility modules | Complete | `test_tach_parity_features.py` |
| **TACH-06** | Unchecked Module Exemption | Exempts specified modules from policy checks | Complete | `test_tach_parity_features.py` |
| **TACH-07** | Strict Module Mode | Rejects unlisted or undeclared module dependencies | Complete | `test_tach_parity_features.py` |
| **TACH-08** | Public Interface Symbols | Enforces public facade exports on module boundaries | Complete | `test_tach_parity_features.py` |
| **TACH-09** | `__all__` Automatic Exports | Parses `__all__` list via AST for public symbols | Complete | `test_analysis_engine.py` |
| **TACH-10** | Private Symbol Checks | Flags imports of private identifiers (`_helper`) | Complete | `test_tach_parity_features.py` |
| **TACH-11** | Layer Architecture Rules | Strictly ordered downward layers | Complete | `test_competitor_parity.py` |
| **TACH-12** | Baseline Exemptions | Baseline snapshot matches existing violations | Complete | `test_baseline_drift.py` |
| **TACH-13** | CLI `tach mod` (declare) | `buttress mod declare` command | Complete | `test_tach_parity_features.py` |
| **TACH-14** | CLI `tach mod` (delete) | `buttress mod delete` command | Complete | `test_tach_parity_features.py` |
| **TACH-15** | CLI `tach sync` | `buttress sync` command aligns config to imports | Complete | `test_cli_commands.py` |
| **TACH-16** | CLI `tach sync --interactive` | Prompt developer `[y/n/a/q]` per discovered edge | Complete | `test_tach_parity_features.py` |
| **TACH-17** | CLI `tach check` | `buttress check` command | Complete | `test_cli_commands.py` |
| **TACH-18** | CLI `tach check-external` | `buttress check-external` command | Complete | `test_external_manifest_validation.py` |
| **TACH-19** | Manifest Parser (PEP 621) | Parses `[project.dependencies]` in pyproject.toml | Complete | `test_external_manifest_validation.py` |
| **TACH-20** | Manifest Parser (Poetry) | Parses `[tool.poetry.dependencies]` | Complete | `test_external_manifest_validation.py` |
| **TACH-21** | Manifest Parser (Requirements) | Parses recursive requirements.txt with `-r` | Complete | `test_external_manifest_validation.py` |
| **TACH-22** | Package Normalization | PEP 503 canonical normalization (`-` vs `_`) | Complete | `test_external_manifest_validation.py` |
| **TACH-23** | CLI `tach map` | `buttress map` outputs ASCII dependency matrix | Complete | `test_cli_commands.py` |
| **TACH-24** | CLI `tach report` | `buttress report` exports structured summaries | Complete | `test_cli_commands.py` |
| **TACH-25** | CLI `tach show` (Web) | `buttress show / serve` boots SPA platform | Complete | `test_server.py` |
| **TACH-26** | CLI `tach test` | `buttress test` predicts impacted tests via git diff | Complete | `test_cli_commands.py` |
| **TACH-27** | Pytest Plugin Integration | Dynamic test deselection via `--buttress-impact` | Complete | `test_vcs_and_test_impact.py` |
| **TACH-28** | CLI `tach install` | `buttress install` installs git pre-commit hook | Complete | `test_plugins_and_integrations.py` |
| **TACH-29** | Inline `# tach-ignore` | `# buttress: ignore[rule]` inline comment suppressions | Complete | `test_analysis_engine.py` |
| **TACH-30** | Monorepo Workspace Scope | Scopes checks to declared monorepo members | Complete | `test_workspace_aware_analysis.py` |
| **TACH-31** | VS Code Language Server | Dedicated in-editor LSP diagnostics daemon | **Partial** | SARIF output and REST API exist; `.vsix` extension package deferred to Stage 3. |

---

## 4. Documented Parity Gaps & Architectural Advantages

### Parity Gaps
1. **Dedicated VS Code Extension (`TACH-31` / `P73`):** Tach bundles an LSP daemon. Buttress exports standard SARIF 2.1.0 diagnostics and provides a local REST API daemon; publishing the dedicated `.vsix` TypeScript extension is planned for Stage 3.
2. **Automated AST Source Rewriting Codemods (`REC-02`):** Tach mod modifies config. Automated rewriting of `.py` source statements using LibCST visitors is deferred to Stage 3.

### Buttress Architectural Advantages
- **Full Visual Desktop Web Platform:** 11 rich SPA views (Architecture, Dependencies, Violations, Contracts, Baselines, Remediation, Reports, Test Impact, Settings, Health, Configure) compared to Tach's basic graph viewer and Import Linter's zero UI.
- **REST API Daemon:** 18 HTTP endpoints supporting external tooling and CI integrations.
- **Robert C. Martin Instability & Coupling Metrics:** Calculates $C_a, C_e, I$ and cycle density automatically.
- **Baseline Expiration & Team Ownership:** Baselines support explicit expiration timestamps and team ownership tags.
- **Multi-Dimensional Orthogonal Layers:** Evaluates 2D cross-cutting layers (technical tiers x business domains).
