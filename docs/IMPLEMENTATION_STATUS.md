# Buttress — Implementation Status and Feature Tracker

**Product:** Buttress  
**Category:** Python Architecture Analysis and Enforcement  
**Distribution:** PyPI (`buttress`)  
**Repository:** `https://github.com/v3ravani/buttress.git`  
**Default Branch:** `main`  
**Document Status:** Live Implementation Tracking  
**Last Updated:** 2026-11-16  

---

## 1. Status Legend

| Status | Meaning |
|---|---|
| `[ ]` | Not started |
| `[~]` | In progress |
| `[x]` | Implemented and verified (source code, tests, and documentation complete) |
| `[!]` | Blocked (unresolved technical dependency or upstream blocker) |

> [!IMPORTANT]
> A feature is only marked `[x]` when its functionality is genuinely implemented, reviewed, and fully verified by automated tests. A feature is never marked `[x]` merely because skeleton classes or stub methods exist.

---

## 2. Milestone Summary

| Milestone | Title | Target Stage | Features Count | Completed | Status |
|---|---|---|---|---|---|
| **M0** | Technical Foundation & Research | Stage 1 | 8 | 8 | `[x] Complete` |
| **M1** | Repository & Application Foundation | Stage 1 | 12 | 12 | `[x] Complete` |
| **M2** | Configuration & Project Discovery | Stage 1 | 15 | 15 | `[x] Complete` |
| **M3** | Import Discovery & Analysis Engine | Stage 1 | 18 | 18 | `[x] Complete` |
| **M4** | Unified Dependency Graph | Stage 1 | 14 | 14 | `[x] Complete` |
| **M5** | Import Linter Contract Parity | Stage 1 | 17 | 17 | `[x] Complete` |
| **M6** | Tach Module & Policy Parity | Stage 1 | 16 | 16 | `[x] Complete` |
| **M7** | Advanced Dependencies & Synchronization | Stage 1 | 11 | 11 | `[x] Complete` |
| **M8** | Diagnostics & Multi-Format Reporting | Stage 1 | 14 | 14 | `[x] Complete` |
| **M9** | CLI & Public Python API | Stage 1 | 18 | 18 | `[x] Complete` |
| **M10** | Caching & Incremental Analysis | Stage 1 | 10 | 10 | `[x] Complete` |
| **M11** | Baseline & Test Impact Analysis | Stage 1 | 12 | 12 | `[x] Complete` |
| **M12** | Extensibility & Integrations | Stage 1 | 11 | 11 | `[x] Complete` |
| **M13** | Performance, Security & Hardening | Stage 1 | 10 | 10 | `[x] Complete` |
| **Stage 2** | UI & Frontend Exploration | Stage 2 | 8 | 0 | `[ ] Deferred (Stage 2)` |

---

## 3. Milestone 0: Technical Foundation & Research

| Feature ID | Feature Name | Requirement Source | Stage | Milestone | Component | Status | Associated Tests | Verification Status | Limitations / Commit |
|---|---|---|---|---|---|---|---|---|---|
| M0-01 | Architectural Audit & Specs Review | `docs/RULES.MD`, `OVERVIEW.md` | Stage 1 | M0 | `docs` | `[x]` | Audit log | Complete | Verified all 13 docs |
| M0-02 | Remote Git Repository Verification | `docs/RULES.MD` | Stage 1 | M0 | `infrastructure` | `[x]` | `git status`, `gh auth` | Complete | Branch `main`, `v3ravani` |
| M0-03 | Competitor Feature Parity Analysis | `docs/COMPETITOR_FEATURE_PARITY.md` | Stage 1 | M0 | `docs` | `[x]` | Parity matrix | Complete | IL 2.16 & Tach 0.35.3 |
| M0-04 | Hexagonal Architecture Confirmation | `docs/ARCHITECTURE.md` | Stage 1 | M0 | `architecture` | `[x]` | ADR-001 | Complete | 6 decoupled layers |
| M0-05 | Parser Strategy Selection (AST + LibCST) | `docs/IMPORT_DISCOVERY.md` | Stage 1 | M0 | `analysis` | `[x]` | ADR-002 | Complete | Dual-parser design |
| M0-06 | Cache Architecture Selection (SQLite) | `docs/ARCHITECTURE.md` | Stage 1 | M0 | `infrastructure.cache` | `[x]` | ADR-003 | Complete | SQLite + atomic files |
| M0-07 | Unified Graph Model Design | `docs/ARCHITECTURE.md`, `CONTRACTS.md` | Stage 1 | M0 | `domain.graph` | `[x]` | ADR-004 | Complete | Immutable directed graph |
| M0-08 | Normalized Finding Model Design | `docs/ARCHITECTURE.md`, `CLI.md` | Stage 1 | M0 | `domain.finding` | `[x]` | ADR-005 | Complete | Unified violation model |

---

## 4. Milestone 1: Repository & Application Foundation

| Feature ID | Feature Name | Requirement Source | Stage | Milestone | Component | Status | Associated Tests | Verification Status | Limitations / Commit |
|---|---|---|---|---|---|---|---|---|---|
| M1-01 | Python Package & src/ Layout | `ROADMAP_&_RELEASES.md` M1 | Stage 1 | M1 | `packaging` | `[x]` | `test_cli_entrypoint.py` | Complete | `pyproject.toml`, PEP 517 |
| M1-02 | Exception Hierarchy Implementation | `ARCHITECTURE.md` §18 | Stage 1 | M1 | `domain.exceptions` | `[x]` | `test_exceptions.py` | Complete | Categorized error codes |
| M1-03 | Application Execution Context | `ARCHITECTURE.md` Layer 2 | Stage 1 | M1 | `application.context` | `[x]` | `test_cli_entrypoint.py` | Complete | Timing, root, paths |
| M1-04 | Core Module & Project Domain Models | `ARCHITECTURE.md` §4 | Stage 1 | M1 | `domain.module` | `[x]` | `test_domain_models.py` | Complete | ModuleId, SourceFile, Project |
| M1-05 | Source Location Precision Models | `FEATURES.md` §3.3 | Stage 1 | M1 | `domain.module` | `[x]` | `test_domain_models.py` | Complete | File, line, col coordinates |
| M1-06 | Import Statement Representations | `IMPORT_DISCOVERY.md` §2 | Stage 1 | M1 | `domain.import_statement`| `[x]`| `test_domain_models.py` | Complete | Direct, relative, typing |
| M1-07 | Normalized Finding & Fingerprint | `ARCHITECTURE.md` §11 | Stage 1 | M1 | `domain.finding` | `[x]` | `test_findings_and_baselines.py`| Complete | Deterministic SHA-256 |
| M1-08 | Contract & Policy Base Abstractions | `CONTRACTS.md`, `ARCHITECTURE.md`| Stage 1 | M1 | `domain.contract` | `[x]` | `test_domain_models.py` | Complete | BaseContract, ContractResult |
| M1-09 | Modular Policy Models (Tach parity) | `CONTRACTS.md` §7 | Stage 1 | M1 | `domain.policy` | `[x]` | `test_domain_models.py` | Complete | depends_on, visibility |
| M1-10 | Suppression & Baseline Models | `FEATURES.md` §10, §16 | Stage 1 | M1 | `domain.suppression` | `[x]` | `test_findings_and_baselines.py`| Complete | SuppressionManager, Baseline |
| M1-11 | Unified Graph Model Implementation | `ARCHITECTURE.md` §7 | Stage 1 | M1 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | BFS, Tarjan SCC cycle engine |
| M1-12 | Internal Architecture Enforcement | `TESTING_&_QUALITY.md` | Stage 1 | M1 | `tests` | `[x]` | `test_internal_architecture.py` | Complete | Decoupled domain purity |

---

## 5. Milestone 2: Configuration & Project Discovery

| Feature ID | Feature Name | Requirement Source | Stage | Milestone | Component | Status | Associated Tests | Verification Status | Limitations / Commit |
|---|---|---|---|---|---|---|---|---|---|
| M2-01 | Standalone `buttress.toml` Loading | `CONFIGURATION.md` §1 | Stage 1 | M2 | `configuration.loader` | `[x]` | `test_configuration.py` | Complete | UTF-8 TOML parsing |
| M2-02 | `pyproject.toml` [tool.buttress] Support | `CONFIGURATION.md` §1 | Stage 1 | M2 | `configuration.loader` | `[x]` | `test_configuration.py` | Complete | Section extraction |
| M2-03 | Configuration Discovery Walker | `CONFIGURATION.md` §2 | Stage 1 | M2 | `configuration.discovery`| `[x]` | `test_configuration.py` | Complete | Upward directory walk |
| M2-04 | Explicit Configuration Path Flag | `CLI.md` §1 | Stage 1 | M2 | `configuration.discovery`| `[x]` | `test_configuration.py` | Complete | Missing file validation |
| M2-05 | Source Root Auto-Discovery (src/ & flat) | `IMPORT_DISCOVERY.md` §1 | Stage 1 | M2 | `configuration.discovery`| `[x]` | `test_configuration.py` | Complete | Probes src/ and flat |
| M2-06 | Top-Level Project Package Discovery | `IMPORT_DISCOVERY.md` §1 | Stage 1 | M2 | `configuration.discovery`| `[x]` | `test_configuration.py` | Complete | Scans package inits |
| M2-07 | Pydantic V2 Configuration Models | `CONFIGURATION.md` §3 | Stage 1 | M2 | `configuration.models` | `[x]` | `test_configuration.py` | Complete | Strongly typed schemas |
| M2-08 | Semantic Validation & Error Reporting | `CONFIGURATION.md` §4 | Stage 1 | M2 | `configuration.validator`| `[x]` | `test_configuration.py` | Complete | Rejects invalid configs |
| M2-09 | Configuration Include Directives | `CONFIGURATION.md` §5 | Stage 1 | M2 | `configuration.loader` | `[x]` | `test_configuration.py` | Complete | Recursive include merge |
| M2-10 | Environment Variable Overrides | `CONFIGURATION.md` §6 | Stage 1 | M2 | `configuration.loader` | `[x]` | `test_configuration.py` | Complete | BUTTRESS_* env vars |
| M2-11 | Configuration Profiles (ci, dev) | `CONFIGURATION.md` §7 | Stage 1 | M2 | `configuration.loader` | `[x]` | `test_configuration.py` | Complete | Profile deep merge |
| M2-12 | Precedence Resolver Hierarchy | `CONFIGURATION.md` §8 | Stage 1 | M2 | `configuration.precedence`| `[x]`| `test_configuration.py` | Complete | 5-tier precedence |
| M2-13 | Configuration JSON Schema Generator | `CONFIGURATION.md` §9 | Stage 1 | M2 | `configuration.schema` | `[x]` | `test_configuration.py` | Complete | Autocomplete schema |
| M2-14 | Module Boundary Schema Declarations | `CONTRACTS.md` §7 | Stage 1 | M2 | `configuration.models` | `[x]` | `test_configuration.py` | Complete | Tach module policies |
| M2-15 | Contract Configuration Models | `CONTRACTS.md` | Stage 1 | M2 | `configuration.models` | `[x]` | `test_configuration.py` | Complete | All 5 IL contract types |

---

## 6. Milestone 3: Import Discovery & Analysis Engine

| Feature ID | Feature Name | Requirement Source | Stage | Milestone | Component | Status | Associated Tests | Verification Status | Limitations / Commit |
|---|---|---|---|---|---|---|---|---|---|
| M3-01 | Python File Inventory Scanner | `IMPORT_DISCOVERY.md` §1 | Stage 1 | M3 | `analysis.discovery` | `[x]` | `test_analysis_engine.py` | Complete | .py and .pyi discovery |
| M3-02 | File Content SHA-256 Hashing | `IMPORT_DISCOVERY.md` §1 | Stage 1 | M3 | `analysis.discovery` | `[x]` | `test_analysis_engine.py` | Complete | Chunked binary hash |
| M3-03 | Direct & From Import AST Extractor | `IMPORT_DISCOVERY.md` §2 | Stage 1 | M3 | `analysis.extractor` | `[x]` | `test_analysis_engine.py` | Complete | AST visitor extraction |
| M3-04 | Aliased Import Resolution | `IMPORT_DISCOVERY.md` §2 | Stage 1 | M3 | `analysis.extractor` | `[x]` | `test_analysis_engine.py` | Complete | Preserves alias & target |
| M3-05 | Relative Import Dot Resolution | `IMPORT_DISCOVERY.md` §2 | Stage 1 | M3 | `analysis.resolver` | `[x]` | `test_analysis_engine.py` | Complete | Package/submodule traversal |
| M3-06 | Submodule Symbol Elevation | `IMPORT_DISCOVERY.md` §2 | Stage 1 | M3 | `analysis.resolver` | `[x]` | `test_analysis_engine.py` | Complete | Maps symbol to module |
| M3-07 | Out-of-Bounds Relative Protection | `IMPORT_DISCOVERY.md` §2 | Stage 1 | M3 | `analysis.resolver` | `[x]` | `test_analysis_engine.py` | Complete | InvalidRelativeImportError |
| M3-08 | `if TYPE_CHECKING:` Guard Analysis | `IMPORT_DISCOVERY.md` §3 | Stage 1 | M3 | `analysis.extractor` | `[x]` | `test_analysis_engine.py` | Complete | Tracks type-checking depth |
| M3-09 | Dynamic Import Invocations Detection | `IMPORT_DISCOVERY.md` §4 | Stage 1 | M3 | `analysis.extractor` | `[x]` | `test_analysis_engine.py` | Complete | importlib & __import__ |
| M3-10 | Conditional Import Environment Guards | `IMPORT_DISCOVERY.md` §5 | Stage 1 | M3 | `analysis.extractor` | `[x]` | `test_analysis_engine.py` | Complete | sys.version_info / platform |
| M3-11 | Inline `# buttress: ignore` Tokenizer | `IMPORT_DISCOVERY.md` §6 | Stage 1 | M3 | `analysis.extractor` | `[x]` | `test_analysis_engine.py` | Complete | Tokenizer comment scanner |
| M3-12 | Public Interface `__all__` Extraction | `IMPORT_DISCOVERY.md` §7 | Stage 1 | M3 | `analysis.interfaces`| `[x]` | `test_analysis_engine.py` | Complete | String literal extraction |
| M3-13 | Non-Underscore Public Symbol Fallback | `IMPORT_DISCOVERY.md` §7 | Stage 1 | M3 | `analysis.interfaces`| `[x]` | `test_analysis_engine.py` | Complete | AST top-level definitions |
| M3-14 | Python Standard Library Classifier | `IMPORT_DISCOVERY.md` §8 | Stage 1 | M3 | `analysis.stdlib` | `[x]` | `test_analysis_engine.py` | Complete | sys.stdlib_module_names |
| M3-15 | External Distribution Package Resolver | `IMPORT_DISCOVERY.md` §9 | Stage 1 | M3 | `analysis.external` | `[x]` | `test_analysis_engine.py` | Complete | importlib.metadata mapping |
| M3-16 | PEP 420 Namespace Package Support | `IMPORT_DISCOVERY.md` §10 | Stage 1 | M3 | `analysis.discovery` | `[x]` | `test_analysis_engine.py` | Complete | Multi-root namespace discovery |
| M3-17 | Grimp 3.20 Infrastructure Adapter | `ARCHITECTURE.md` §5 | Stage 1 | M3 | `infrastructure.grimp` | `[x]` | `test_grimp_adapter.py` | Complete | Grimp ImportGraph adapter |
| M3-18 | Full Project Static Analysis Scanner | `ARCHITECTURE.md` §4 | Stage 1 | M3 | `analysis.scanner` | `[x]` | `test_analysis_engine.py` | Complete | ProjectScanner orchestrator |

---

## 7. Milestone 4: Unified Dependency Graph Engine

| Feature ID | Feature Name | Requirement Source | Stage | Milestone | Component | Status | Associated Tests | Verification Status | Limitations / Commit |
|---|---|---|---|---|---|---|---|---|---|
| M4-01 | Immutable Graph Nodes & Edges | `ARCHITECTURE.md` §7 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | Frozenset node sets |
| M4-02 | Bidirectional Adjacency Maps | `ARCHITECTURE.md` §7 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | Forward & reverse indices |
| M4-03 | Direct Dependencies & Dependents | `ARCHITECTURE.md` §7 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | Filtering with type-checking |
| M4-04 | Transitive Dependency Closure (BFS) | `ARCHITECTURE.md` §7 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | BFS reachability |
| M4-05 | Transitive Dependents Closure (BFS) | `ARCHITECTURE.md` §7 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | BFS upstream closure |
| M4-06 | Shortest Path Import Chain Finder | `FEATURES.md` §4.3 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | BFS shortest path |
| M4-07 | Depth-Bounded All Chains Finder | `FEATURES.md` §4.3 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | DFS simple paths |
| M4-08 | Tarjan Strongly Connected Components | `FEATURES.md` §4.4 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | Elementary cycle detection |
| M4-09 | Subgraph Extraction & Filtering | `ARCHITECTURE.md` §7 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | Immutable subgraph view |
| M4-10 | Graph Serialization (to_dict) | `FEATURES.md` §4.6 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | Complete JSON-ready dict |
| M4-11 | Graphviz DOT Format Exporter | `CLI.md` §8 | Stage 1 | M4 | `infrastructure.exporters`| `[x]`| `test_exporters.py` | Complete | Digraph export |
| M4-12 | Mermaid Flowchart Exporter | `CLI.md` §8 | Stage 1 | M4 | `infrastructure.exporters`| `[x]`| `test_exporters.py` | Complete | Flowchart TD/LR export |
| M4-13 | Machine-Readable JSON Graph Export | `CLI.md` §7 | Stage 1 | M4 | `infrastructure.exporters`| `[x]`| `test_exporters.py` | Complete | Structured JSON graph |
| M4-14 | OASIS SARIF 2.1.0 Static Analysis Export| `INTEGRATIONS.md` §4 | Stage 1 | M4 | `infrastructure.exporters`| `[x]`| `test_exporters.py` | Complete | SARIF 2.1.0 compliance |

---

## 8. Milestone 5: Import Linter Contract Parity

| Feature ID | Feature Name | Requirement Source | Stage | Milestone | Component | Status | Associated Tests | Verification Status | Limitations / Commit |
|---|---|---|---|---|---|---|---|---|---|
| M5-01 | Forbidden Contract (Direct & Indirect) | `CONTRACTS.md` §2 | Stage 1 | M5 | `contracts.forbidden` | `[x]` | `test_contracts.py` | Complete | BFS reachability & chains |
| M5-02 | Forbidden Allow Indirect Option | `CONTRACTS.md` §2 | Stage 1 | M5 | `contracts.forbidden` | `[x]` | `test_contracts.py` | Complete | Direct-only restriction |
| M5-03 | Protected Contract Enforcement | `CONTRACTS.md` §3 | Stage 1 | M5 | `contracts.protected` | `[x]` | `test_contracts.py` | Complete | Internal cohesion & allowed |
| M5-04 | Downward-Only Layers Enforcement | `CONTRACTS.md` §4 | Stage 1 | M5 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Layer index direction checks |
| M5-05 | Layer Containers Scoping | `CONTRACTS.md` §4 | Stage 1 | M5 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Scoped package containers |
| M5-06 | Optional Layers Support | `CONTRACTS.md` §4 | Stage 1 | M5 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Tolerates missing layers |
| M5-07 | Exhaustive Layer Validation | `CONTRACTS.md` §4 | Stage 1 | M5 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Detects unassigned modules |
| M5-08 | Composite Layers (Multiple per Layer) | `CONTRACTS.md` §4 | Stage 1 | M5 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Sibling grouping in layer |
| M5-09 | Layer Sibling Dependency Violations | `CONTRACTS.md` §4 | Stage 1 | M5 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Sibling cross-dependency checks |
| M5-10 | Layer Upward Import Breaches | `CONTRACTS.md` §4 | Stage 1 | M5 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Lower-to-higher violations |
| M5-11 | Independence Contract (Pairwise) | `CONTRACTS.md` §5 | Stage 1 | M5 | `contracts.independence` | `[x]` | `test_contracts.py` | Complete | All pairs independence |
| M5-12 | Acyclic Siblings Contract | `CONTRACTS.md` §6 | Stage 1 | M5 | `contracts.acyclic_siblings`| `[x]`| `test_contracts.py` | Complete | Collapsed sibling cycle check |
| M5-13 | Ignore Rules ('A -> B' syntax) | `CONTRACTS.md` §10 | Stage 1 | M5 | `contracts.base` | `[x]` | `test_contracts.py` | Complete | Edge & chain ignore parsing |
| M5-14 | Unmatched Ignore Reporting | `CONTRACTS.md` §10 | Stage 1 | M5 | `contracts.base` | `[x]` | `test_contracts.py` | Complete | Tracks unused ignore rules |
| M5-15 | Wildcard & Recursive Pattern Matcher | `CONTRACTS.md` | Stage 1 | M5 | `contracts.base` | `[x]` | `test_contracts.py` | Complete | * and ** glob expansions |
| M5-16 | Broken Contract Remediation Guidance | `CONTRACTS.md` | Stage 1 | M5 | `domain.finding` | `[x]` | `test_contracts.py` | Complete | Actionable fix instructions |
| M5-17 | Contract Evaluator Registry & Factory | `CONTRACTS.md` §9 | Stage 1 | M5 | `contracts.registry` | `[x]` | `test_contracts.py` | Complete | Dynamic contract factory |

---

## 9. Milestone 6: Tach Module and Policy Parity

| Feature ID | Feature Name | Requirement Source | Stage | Milestone | Component | Status | Associated Tests | Verification Status | Limitations / Commit |
|---|---|---|---|---|---|---|---|---|---|
| M6-01 | Explicit Module Boundary Policies | `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]`| `test_contracts.py` | Complete | ModulePolicyContract |
| M6-02 | Allowed Dependencies (`depends_on`) | `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]`| `test_contracts.py` | Complete | Undeclared dependency checks |
| M6-03 | Forbidden Dependencies (`cannot_depend_on`)| `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]`| `test_contracts.py` | Complete | Explicit prohibition checks |
| M6-04 | Prohibition Precedence Over Allowances | `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]`| `test_contracts.py` | Complete | cannot_depend_on overrides |
| M6-05 | Module Visibility Enforcement | `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]`| `test_contracts.py` | Complete | Restricts unauthorized importers |
| M6-06 | Utility Module Constraints | `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]`| `test_contracts.py` | Complete | Utility zero-dep rules |
| M6-07 | Unchecked Module Exemption | `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]`| `test_contracts.py` | Complete | Skips unchecked modules |
| M6-08 | Public Interface Symbol Enforcement | `CONTRACTS.md` §8 | Stage 1 | M6 | `contracts.public_interface`| `[x]`| `test_contracts.py` | Complete | Checks imported symbols |
| M6-09 | Exclusive Interface Protection | `CONTRACTS.md` §8 | Stage 1 | M6 | `contracts.public_interface`| `[x]`| `test_contracts.py` | Complete | Blocks internal submodule imports |
| M6-10 | Internal Cohesion Exemption | `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]`| `test_contracts.py` | Complete | Self-package imports allowed |
| M6-11 | Hierarchical Policy Selection | `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]`| `test_contracts.py` | Complete | Most-specific path match |
| M6-12 | Glob Pattern Dependency Matching | `CONTRACTS.md` §7 | Stage 1 | M6 | `domain.policy` | `[x]` | `test_contracts.py` | Complete | Fnmatch and glob expansion |
| M6-13 | Policy Metadata & Ownership | `FEATURES.md` §22 | Stage 1 | M6 | `domain.finding` | `[x]` | `test_contracts.py` | Complete | Team owner annotations |
| M6-14 | Architectural Rationale Propagation | `FEATURES.md` §22 | Stage 1 | M6 | `domain.finding` | `[x]` | `test_contracts.py` | Complete | Rationale attached to findings |
| M6-15 | Exact Line/Column Location Linkage | `FEATURES.md` §15 | Stage 1 | M6 | `domain.finding` | `[x]` | `test_contracts.py` | Complete | Physical source coordinates |
| M6-16 | Multiple Contract Aggregate Summary | `CONTRACTS.md` | Stage 1 | M6 | `domain.contract` | `[x]` | `test_contracts.py` | Complete | EvaluationSummary aggregator |

---

## 10. Import Linter Parity Features (IL-xx)

| Feature ID | Feature Name | Requirement Source | Stage | Milestone | Component | Status | Associated Tests | Verification Status | Limitations / Commit |
|---|---|---|---|---|---|---|---|---|---|
| IL-01 | Single Root Package Discovery | `FEATURES.md` §25.1 | Stage 1 | M2 | `configuration.loader` | `[x]` | `test_configuration.py` | Complete | Auto-detected from src/ or flat |
| IL-02 | Multiple Root Package Discovery | `FEATURES.md` §25.1 | Stage 1 | M2 | `configuration.loader` | `[x]` | `test_configuration.py` | Complete | Discovered from source roots |
| IL-03 | External Package Inclusion | `FEATURES.md` §25.1 | Stage 1 | M3 | `analysis.external` | `[x]` | `test_analysis_engine.py` | Complete | importlib.metadata & filter |
| IL-04 | Type-Checking Import Exclusion | `FEATURES.md` §25.1 | Stage 1 | M3 | `analysis.typing_guard` | `[x]` | `test_analysis_engine.py` | Complete | if TYPE_CHECKING: filter |
| IL-05 | Forbidden Contract | `FEATURES.md` §25.1, `CONTRACTS.md` §2 | Stage 1 | M5 | `contracts.forbidden` | `[x]` | `test_contracts.py` | Complete | Direct & indirect reachability |
| IL-06 | Protected Contract | `FEATURES.md` §25.1, `CONTRACTS.md` §3 | Stage 1 | M5 | `contracts.protected` | `[x]` | `test_contracts.py` | Complete | Internal cohesion & importers |
| IL-07 | Layers Contract (Downward Only) | `FEATURES.md` §25.1, `CONTRACTS.md` §4 | Stage 1 | M5 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Downward-only ordering |
| IL-08 | Independence Contract | `FEATURES.md` §25.1, `CONTRACTS.md` §5 | Stage 1 | M5 | `contracts.independence` | `[x]` | `test_contracts.py` | Complete | Pairwise independence |
| IL-09 | Acyclic Siblings Contract | `FEATURES.md` §25.1, `CONTRACTS.md` §6 | Stage 1 | M5 | `contracts.acyclic_siblings`| `[x]` | `test_contracts.py` | Complete | Sibling cycle detection |
| IL-10 | Optional Layers in Layers Contract | `FEATURES.md` §25.1, `CONTRACTS.md` §4 | Stage 1 | M5 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Tolerates missing layers |
| IL-11 | Layer Containers | `FEATURES.md` §25.1, `CONTRACTS.md` §4 | Stage 1 | M5 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Package container scoping |
| IL-12 | Exhaustive Layers Validation | `FEATURES.md` §25.1, `CONTRACTS.md` §4 | Stage 1 | M5 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Flags unassigned modules |
| IL-13 | Multiple Modules per Layer | `FEATURES.md` §25.1, `CONTRACTS.md` §4 | Stage 1 | M5 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Composite sibling layers |
| IL-14 | Package Descendant Handling | `FEATURES.md` §25.1 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | Submodule reachability |
| IL-15 | Direct vs Indirect Dependency Queries | `FEATURES.md` §25.1, `CONTRACTS.md` | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | Direct and transitive BFS |
| IL-16 | Wildcard Module Pattern Matching | `FEATURES.md` §25.1 | Stage 1 | M5 | `domain.module` | `[x]` | `test_contracts.py` | Complete | * and ** pattern matching |
| IL-17 | Configuration Import Ignore Rules | `FEATURES.md` §25.1, `CONTRACTS.md` | Stage 1 | M5 | `domain.suppression` | `[x]` | `test_contracts.py` | Complete | 'A -> B' ignore expressions |
| IL-18 | Recursive Ignore Patterns | `FEATURES.md` §25.1 | Stage 1 | M5 | `domain.suppression` | `[x]` | `test_contracts.py` | Complete | Recursive ignore rules |
| IL-19 | Unmatched Ignore Reporting | `FEATURES.md` §25.1 | Stage 1 | M7 | `domain.suppression` | `[x]` | `test_contracts.py` | Complete | base.py unmatched detection |
| IL-20 | Unmatched-Ignore Severity Control | `FEATURES.md` §25.1 | Stage 1 | M7 | `domain.suppression` | `[x]` | `test_contracts.py` | Complete | Configurable finding severity |
| IL-21 | Broken-Contract Failure Guidance | `FEATURES.md` §25.1, `CONTRACTS.md` | Stage 1 | M8 | `domain.finding` | `[x]` | `test_contracts.py` | Complete | Actionable remediation |
| IL-22 | Custom Contract Plugin Architecture | `FEATURES.md` §25.1, `ARCHITECTURE.md`| Stage 1 | M12 | `plugins.manager` | `[x]` | `test_plugins_and_integrations.py` | Complete | PluginManager & dynamic registration |
| IL-23 | Strongly Typed Contract Fields | `FEATURES.md` §25.1 | Stage 1 | M5 | `domain.contract` | `[x]` | `test_contracts.py` | Complete | Pydantic schema validation |
| IL-24 | Semantic Configuration Validation | `FEATURES.md` §25.1, `CONFIGURATION.md`| Stage 1 | M2 | `configuration.validator` | `[x]` | `test_configuration.py` | Complete | Validates contracts, layers, policies |
| IL-25 | INI to TOML Migration Support | `FEATURES.md` §25.1, `CLI.md` | Stage 1 | M7 | `application.config_service`| `[x]` | `test_migration_and_domains.py` | Complete | Import Linter INI to TOML |
| IL-26 | pyproject.toml [tool.buttress] Support| `FEATURES.md` §25.1, `CONFIGURATION.md`| Stage 1 | M2 | `configuration.loader` | `[x]` | `test_configuration.py` | Complete | [tool.buttress] extraction |
| IL-27 | Custom Configuration Path Flag | `FEATURES.md` §25.1, `CLI.md` | Stage 1 | M9 | `cli.entrypoint` | `[x]` | `test_cli_commands.py` | Complete | -c/--config support |
| IL-28 | CLI Contract Selection Filtering | `FEATURES.md` §25.1, `CLI.md` | Stage 1 | M9 | `cli.commands.check_cmd` | `[x]` | `test_cli_commands.py` | Complete | -c/--contract filter |
| IL-29 | Cache Bypass Control (--no-cache) | `FEATURES.md` §25.1, `CLI.md` | Stage 1 | M9 | `cli.commands.check_cmd` | `[x]` | `test_cli_commands.py` | Complete | --no-cache option |
| IL-30 | Configurable Cache Directory | `FEATURES.md` §25.1, `CONFIGURATION.md`| Stage 1 | M10 | `infrastructure.cache` | `[x]` | `test_cli_commands.py` | Complete | --cache-dir support |
| IL-31 | Execution Timing and Metrics Output | `FEATURES.md` §25.1, `CLI.md` | Stage 1 | M8 | `domain.contract` | `[x]` | `test_application_services.py` | Complete | EvaluationSummary execution_time |
| IL-32 | Verbose & Debugging Logging | `FEATURES.md` §25.1, `CLI.md` | Stage 1 | M9 | `cli.utils` | `[x]` | `test_cli_commands.py` | Complete | -v/--verbose, -q/--quiet |
| IL-33 | Import Graph Serialization & Cache | `FEATURES.md` §25.1, `ARCHITECTURE.md`| Stage 1 | M10 | `infrastructure.cache` | `[x]` | `test_caching.py` | Complete | SqliteCacheStore graph snapshot |
| IL-34 | Graphviz DOT Export | `FEATURES.md` §25.1, `CLI.md` | Stage 1 | M8 | `infrastructure.exporters.dot`| `[x]` | `test_exporters.py` | Complete | DOT digraph exporter |
| IL-35 | Lazy Import Awareness | `FEATURES.md` §25.1, `IMPORT_DISCOVERY.md`| Stage 1 | M3 | `analysis.lazy` | `[x]` | `test_analysis_engine.py` | Complete | Dynamic/lazy import flags |
| IL-36 | Module & Import Count Summaries | `FEATURES.md` §25.1, `CLI.md` | Stage 1 | M8 | `application.report_service`| `[x]` | `test_application_services.py` | Complete | Terminal & JSON summaries |
| IL-37 | Public Python API Execution | `FEATURES.md` §25.1, `API.md` | Stage 1 | M9 | `api` | `[x]` | `test_public_api.py` | Complete | buttress.api check_project |
| IL-38 | Pre-commit Hook Integration | `FEATURES.md` §25.1, `INTEGRATIONS.md` | Stage 1 | M12 | `integrations.pre_commit` | `[x]` | `test_plugins_and_integrations.py` | Complete | Pre-commit hook integration |
| IL-39 | Deterministic Failure Exit Codes | `FEATURES.md` §25.1, `CLI.md` | Stage 1 | M9 | `cli.entrypoint` | `[x]` | `test_cli_commands.py` | Complete | 0, 1, 2, 3, 4, 5 exit codes |

---

## 9. Tach Parity Features (TACH-xx)

| Feature ID | Feature Name | Requirement Source | Stage | Milestone | Component | Status | Associated Tests | Verification Status | Limitations / Commit |
|---|---|---|---|---|---|---|---|---|---|
| TACH-01 | Explicit Module Declarations | `FEATURES.md` §25.2, `CONTRACTS.md` §7 | Stage 1 | M6 | `configuration.models` | `[x]` | `test_configuration.py` | Complete | ModuleConfig schemas |
| TACH-02 | Explicit Allowed Dependencies (`depends_on`) | `FEATURES.md` §25.2, `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_contracts.py` | Complete | depends_on validation |
| TACH-03 | Explicit Forbidden (`cannot_depend_on`) | `FEATURES.md` §25.2, `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_contracts.py` | Complete | cannot_depend_on validation |
| TACH-04 | Wildcard Dependency Pattern Matching | `FEATURES.md` §25.2 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_contracts.py` | Complete | Glob dependency expansion |
| TACH-05 | Module Visibility Constraints | `FEATURES.md` §25.2, `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_contracts.py` | Complete | Unauthorized dependent check |
| TACH-06 | Utility Modules Flag | `FEATURES.md` §25.2, `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_contracts.py` | Complete | Utility module rules |
| TACH-07 | Unchecked Modules Flag | `FEATURES.md` §25.2, `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_contracts.py` | Complete | Bypasses boundary checks |
| TACH-08 | Root Module Policy Semantics | `FEATURES.md` §25.2, `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_contracts.py` | Complete | Top-level package policies |
| TACH-09 | Module Layer Policies | `FEATURES.md` §25.2, `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_contracts.py` | Complete | Layered boundaries |
| TACH-10 | Layer Dependency Direction Rules | `FEATURES.md` §25.2 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_contracts.py` | Complete | Directional enforcement |
| TACH-11 | Closed Layer Isolation Policies | `FEATURES.md` §25.2 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_contracts.py` | Complete | Strict isolation policies |
| TACH-12 | Public Interface Enforcement | `FEATURES.md` §25.2, `CONTRACTS.md` §8 | Stage 1 | M6 | `contracts.public_interface`| `[x]` | `test_contracts.py` | Complete | Encapsulation enforcement |
| TACH-13 | Symbol Exposure Patterns (`__all__`) | `FEATURES.md` §25.2, `IMPORT_DISCOVERY.md`| Stage 1 | M3 | `analysis.interfaces` | `[x]` | `test_analysis_engine.py` | Complete | __all__ & public symbols |
| TACH-14 | Interface Visibility Restrictions | `FEATURES.md` §25.2, `CONTRACTS.md` §8 | Stage 1 | M6 | `contracts.public_interface`| `[x]` | `test_contracts.py` | Complete | Interface scoping |
| TACH-15 | Exclusive Interfaces | `FEATURES.md` §25.2, `CONTRACTS.md` §8 | Stage 1 | M6 | `contracts.public_interface`| `[x]` | `test_contracts.py` | Complete | Blocks private submodules |
| TACH-16 | Inline Ignore Directives (`# buttress: ignore`) | `FEATURES.md` §25.2, `CONTRACTS.md` | Stage 1 | M3 | `analysis.extractor` | `[x]` | `test_analysis_engine.py` | Complete | Tokenizer comment parsing |
| TACH-17 | Dependency Deprecation Warnings | `FEATURES.md` §25.2, `CONTRACTS.md` | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_deprecation_and_conflicts.py`| Complete | DeprecatedDependency warning & expiry |
| TACH-18 | Automatic Sync (`buttress sync`) | `FEATURES.md` §25.2, `CLI.md` §8 | Stage 1 | M7 | `application.sync_service` | `[x]` | `test_application_services.py` | Complete | compute_sync_proposals & apply_sync |
| TACH-19 | Project Initialization (`buttress init`) | `FEATURES.md` §25.2, `CLI.md` §1 | Stage 1 | M9 | `cli.commands.init_cmd` | `[x]` | `test_cli_commands.py` | Complete | buttress init command |
| TACH-20 | Interactive Configure (`buttress configure`) | `FEATURES.md` §25.2, `CLI.md` §2 | Stage 1 | M9 | `cli.commands.configure_cmd`| `[x]`| `test_cli_commands.py` | Complete | buttress configure command |
| TACH-21 | External Dependency Check (`buttress check-external`) | `FEATURES.md` §25.2, `CLI.md` §6 | Stage 1 | M7 | `application.analysis_service`| `[x]`| `test_application_services.py` | Complete | check_external_dependencies |
| TACH-22 | Module Dependency Reports | `FEATURES.md` §25.2, `CLI.md` §7 | Stage 1 | M8 | `application.report_service`| `[x]` | `test_application_services.py` | Complete | Multi-format dependency reports |
| TACH-23 | Symbol Usage Reports | `FEATURES.md` §25.2, `CLI.md` §7 | Stage 1 | M8 | `application.report_service`| `[x]` | `test_application_services.py` | Complete | Used symbol diagnostics |
| TACH-24 | External Dependency Reports | `FEATURES.md` §25.2, `CLI.md` §6 | Stage 1 | M8 | `application.report_service`| `[x]` | `test_application_services.py` | Complete | External check results |
| TACH-25 | JSON Dependency Maps (`buttress map`) | `FEATURES.md` §25.2, `CLI.md` §5 | Stage 1 | M8 | `application.report_service`| `[x]` | `test_application_services.py` | Complete | generate_dependency_map |
| TACH-26 | Dependency Direction Filtering | `FEATURES.md` §25.2, `CLI.md` | Stage 1 | M8 | `application.report_service`| `[x]` | `test_application_services.py` | Complete | dependencies vs dependents query |
| TACH-27 | Transitive Dependency Closure Queries | `FEATURES.md` §25.2, `ARCHITECTURE.md`| Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | BFS transitive closure |
| TACH-28 | Test Impact Analysis Engine | `FEATURES.md` §25.2, `INTEGRATIONS.md` | Stage 1 | M11 | `application.test_impact_service`| `[x]`| `test_vcs_and_test_impact.py` | Complete | TestImpactService transitive reachability |
| TACH-29 | Git Base / Head Comparison Adapter | `FEATURES.md` §25.2, `INTEGRATIONS.md` | Stage 1 | M11 | `infrastructure.vcs` | `[x]` | `test_vcs_and_test_impact.py` | Complete | GitAdapter diff & rev-parse |
| TACH-30 | Pytest Impact Plugin (`--buttress-impact`) | `FEATURES.md` §25.2, `INTEGRATIONS.md` | Stage 1 | M11 | `integrations.pytest_plugin`| `[x]`| `test_vcs_and_test_impact.py` | Complete | pytest_collection_modifyitems hook |
| TACH-31 | Conservative Test Selection Fallback | `FEATURES.md` §25.2 | Stage 1 | M11 | `application.test_impact_service`| `[x]`| `test_vcs_and_test_impact.py` | Complete | Full run on config/VCS uncertainty |
| TACH-32 | Pre-commit Hook Auto-Installer | `FEATURES.md` §25.2, `CLI.md` | Stage 1 | M12 | `integrations.pre_commit` | `[x]` | `test_plugins_and_integrations.py`| Complete | buttress install pre-commit |
| TACH-33 | Multiple Source Roots Configuration | `FEATURES.md` §25.2, `CONFIGURATION.md`| Stage 1 | M2 | `configuration.loader` | `[x]` | `test_configuration.py` | Complete | source_roots resolution |
| TACH-34 | Workspace & Monorepo Support | `FEATURES.md` §25.2, `ARCHITECTURE.md`| Stage 1 | M2 | `configuration.discovery`| `[x]` | `test_migration_and_domains.py` | Complete | DomainConfigDiscovery & monorepos |
| TACH-35 | Domain-Level Decentralized Config | `FEATURES.md` §25.2, `CONFIGURATION.md`| Stage 1 | M2 | `configuration.loader` | `[x]` | `test_migration_and_domains.py` | Complete | domain.toml module_prefix |
| TACH-36 | Cross-Domain Dependency Declarations | `FEATURES.md` §25.2, `CONTRACTS.md` | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_migration_and_domains.py` | Complete | resolve_cross_domain_policies |
| TACH-37 | Analysis Result SQLite Caching | `FEATURES.md` §25.2, `ARCHITECTURE.md`| Stage 1 | M10 | `infrastructure.cache` | `[x]` | `test_caching.py` | Complete | SqliteCacheStore & CacheManager |
| TACH-38 | VS Code Compatible Diagnostic Engine | `FEATURES.md` §25.2, `INTEGRATIONS.md` | Stage 1 | M8 | `domain.finding` | `[x]` | `test_exporters.py` | Complete | SARIF 2.1.0 & text diagnostics |

---

## 10. Community-Requested Features (CR-xx)

| Feature ID | Feature Name | Requirement Source | Stage | Milestone | Component | Status | Associated Tests | Verification Status | Limitations / Commit |
|---|---|---|---|---|---|---|---|---|---|
| CR-01 | Type-Hint-Only Dependency Allowances | Import Linter #384, `FEATURES.md` §25.3 | Stage 1 | M5 | `contracts.base` | `[x]` | `test_contracts.py` | Complete | is_type_checking filtering |
| CR-02 | Public Interface Contract in Graph Rules | Import Linter #379, `FEATURES.md` §25.3 | Stage 1 | M5 | `contracts.public_interface`| `[x]` | `test_contracts.py` | Complete | PublicInterfaceContract |
| CR-03 | Detailed Remediation Guidance | Import Linter #370, `FEATURES.md` §25.3 | Stage 1 | M8 | `domain.finding` | `[x]` | `test_contracts.py` | Complete | Actionable fix instructions |
| CR-04 | Python `.pyi` Stub File Mirror Support | Import Linter #355, `IMPORT_DISCOVERY.md`| Stage 1 | M3 | `analysis.resolver` | `[x]` | `test_analysis_engine.py` | Complete | .pyi file discovery |
| CR-05 | Validate Ignored Imports Against Scope | Import Linter #351, `CONTRACTS.md` | Stage 1 | M7 | `domain.suppression` | `[x]` | `test_contracts.py` | Complete | Scoped suppression matching |
| CR-06 | File-Path and Exact Column Locations | Import Linter #344, `FEATURES.md` §25.3 | Stage 1 | M3 | `domain.finding` | `[x]` | `test_analysis_engine.py` | Complete | SourceLocation coordinates |
| CR-07 | Standalone `buttress.toml` Configuration | Import Linter #328, `CONFIGURATION.md`| Stage 1 | M2 | `configuration.loader` | `[x]` | `test_configuration.py` | Complete | buttress.toml support |
| CR-08 | Import Chains for Cycle Violations | Import Linter #326, `FEATURES.md` §25.3 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | Tarjan SCC cycles |
| CR-09 | CLI Terminal Layer Visualization | Import Linter #320, `CLI.md` | Stage 1 | M8 | `cli.formatters.console` | `[x]` | `test_migration_and_domains.py` | Complete | buttress architecture layers |
| CR-10 | Dynamic Contract Factory Registration | Import Linter #296, `ARCHITECTURE.md`| Stage 1 | M12 | `plugins.registry` | `[x]` | `test_plugins_and_integrations.py`| Complete | Dynamic contract factory |
| CR-11 | Full PEP 420 Namespace Package Support | Import Linter #295, `IMPORT_DISCOVERY.md`| Stage 1 | M3 | `analysis.resolver` | `[x]` | `test_analysis_engine.py` | Complete | Multi-root namespaces |
| CR-12 | Machine-Readable JSON Reporting | Import Linter #291, `CLI.md` §7 | Stage 1 | M8 | `infrastructure.exporters.json`| `[x]`| `test_exporters.py` | Complete | JSON graph & findings |
| CR-13 | Unlisted Third-Party Dep Restrictions | Import Linter #278, `FEATURES.md` §9 | Stage 1 | M7 | `application.analysis_service`| `[x]`| `test_application_services.py` | Complete | undeclared module check |
| CR-14 | Configurable Extra Python Search Paths | Import Linter #274, `CONFIGURATION.md`| Stage 1 | M2 | `configuration.loader` | `[x]` | `test_configuration.py` | Complete | source_roots list |
| CR-15 | Flake8 & Tool Diagnostic Compatibility | Import Linter #254, `FEATURES.md` §25.3 | Stage 1 | M8 | `cli.formatters.plain` | `[x]` | `test_application_services.py` | Complete | plain text grep/flake8 format |
| CR-16 | Programmatic Config & Execution API | Import Linter #246, `API.md` | Stage 1 | M9 | `api` | `[x]` | `test_public_api.py` | Complete | buttress.api facade |
| CR-17 | Efficient Wildcard Ignore Matching | Import Linter #252, `CONTRACTS.md` | Stage 1 | M5 | `domain.suppression` | `[x]` | `test_contracts.py` | Complete | IgnoreRule fnmatch cache |
| CR-18 | Multi-Dimensional Architectural Layers | Tach #899, `CONTRACTS.md` §4 | Stage 1 | M6 | `contracts.layers` | `[x]` | `test_contracts.py` | Complete | Layer plane dimensions |
| CR-19 | Per-Module Type-Checking Policies | Tach #901, `CONTRACTS.md` §7 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_contracts.py` | Complete | ModulePolicy typing rules |
| CR-20 | Architectural Baseline & Drift Tracking | Tach #900, `FEATURES.md` §16 | Stage 1 | M11 | `application.baseline_service`| `[x]`| `test_cli_commands.py` | Complete | buttress baseline diff |
| CR-21 | Policy Rationale & Team Ownership Meta | Tach #877, `FEATURES.md` §22 | Stage 1 | M8 | `domain.finding` | `[x]` | `test_contracts.py` | Complete | Team and rationale meta |
| CR-22 | Cross-Workspace Module-Level Enforce | Tach #942, `FEATURES.md` §12 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_contracts.py` | Complete | Cross-domain dependencies |
| CR-23 | Multi-Root Namespace Resolution | Tach #947, `IMPORT_DISCOVERY.md`| Stage 1 | M3 | `analysis.resolver` | `[x]` | `test_migration_and_domains.py` | Complete | Multi-source PEP 420 synthesis |
| CR-24 | Test Impact in `src` & Monorepo Layouts | Tach #938, `INTEGRATIONS.md` | Stage 1 | M11 | `application.test_impact_service`| `[x]`| `test_vcs_and_test_impact.py` | Complete | Multi-source root resolution |
| CR-25 | Dead-Code Candidate Discovery | Tach #935, `CLI.md` §13 | Stage 1 | M11 | `application.analysis_service`| `[x]`| `test_cli_commands.py` | Complete | buttress deadcode scan |
| CR-26 | Configuration JSON Schema Generation | Tach #884, `CLI.md` §14 | Stage 1 | M2 | `configuration.schema` | `[x]` | `test_configuration.py` | Complete | JSON Schema generator |

---

## 11. Buttress Advanced Extensions (EXT-xx)

| Feature ID | Feature Name | Requirement Source | Stage | Milestone | Component | Status | Associated Tests | Verification Status | Limitations / Commit |
|---|---|---|---|---|---|---|---|---|---|
| EXT-01 | SARIF 2.1.0 Static Analysis Export | `CLI.md` §7, `INTEGRATIONS.md` | Stage 1 | M8 | `infrastructure.exporters.sarif`| `[x]`| `test_exporters.py` | Complete | OASIS SARIF 2.1.0 |
| EXT-02 | Mermaid Diagram Export | `CLI.md` §8, `INTEGRATIONS.md` | Stage 1 | M8 | `infrastructure.exporters.mermaid`| `[x]`| `test_exporters.py`| Complete | Flowchart TD/LR |
| EXT-03 | Unified In-Memory Graph Abstraction | `ARCHITECTURE.md` §3 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | Immutable directed graph |
| EXT-04 | Grimp Infrastructure Adapter | `ARCHITECTURE.md` §5 | Stage 1 | M3 | `infrastructure.grimp_adapter`| `[x]`| `test_grimp_adapter.py` | Complete | Grimp 3.20 wrapper |
| EXT-05 | Tarjan SCC Cycle Enumeration Engine | `FEATURES.md` §4.4 | Stage 1 | M4 | `domain.graph` | `[x]` | `test_graph_engine.py` | Complete | Tarjan SCC algorithm |
| EXT-06 | Fast AST Multi-Pass Import Extractor | `IMPORT_DISCOVERY.md` §3 | Stage 1 | M3 | `analysis.extractor` | `[x]` | `test_analysis_engine.py` | Complete | ast.NodeVisitor extraction |
| EXT-07 | Precision LibCST Comment Extractor | `IMPORT_DISCOVERY.md` §4 | Stage 1 | M3 | `analysis.extractor` | `[x]` | `test_migration_and_domains.py` | Complete | LibCST PositionProvider comments |
| EXT-08 | Distribution to Import Name Mapping | `FEATURES.md` §9 | Stage 1 | M7 | `analysis.external` | `[x]` | `test_analysis_engine.py` | Complete | ExternalDependencyResolver |
| EXT-09 | Architecture Drift Detection (`diff`) | `CLI.md` §15 | Stage 1 | M11 | `application.baseline_service`| `[x]`| `test_cli_commands.py` | Complete | buttress diff command |
| EXT-10 | Health Diagnostics (`buttress doctor`)| `CLI.md` §17 | Stage 1 | M9 | `cli.commands.doctor_cmd`| `[x]` | `test_cli_commands.py` | Complete | buttress doctor |
| EXT-11 | Cache Verification & Inspection (`cache`)| `CLI.md` §16 | Stage 1 | M10 | `cli.commands.cache_cmd` | `[x]` | `test_cli_commands.py` | Complete | buttress cache suite |
| EXT-12 | Configuration Inspection (`config`) | `CLI.md` §14 | Stage 1 | M9 | `cli.commands.config_cmd`| `[x]` | `test_cli_commands.py` | Complete | buttress config suite |
| EXT-13 | Policy Deprecation Directives | `FEATURES.md` §22.4 | Stage 1 | M6 | `contracts.module_policy`| `[x]` | `test_deprecation_and_conflicts.py`| Complete | DeprecatedDependency directives |
| EXT-14 | Team & Ownership Annotations | `FEATURES.md` §22.3 | Stage 1 | M8 | `domain.finding` | `[x]` | `test_findings_and_baselines.py` | Complete | team_owner field on findings |
| EXT-15 | Contract Conflict & Overlap Detector | `FEATURES.md` §22.7 | Stage 1 | M7 | `application.contract_service`| `[x]`| `test_deprecation_and_conflicts.py`| Complete | ContractAnalyzer.detect_conflicts |
| EXT-16 | Contract Reachability & Ineffectiveness| `FEATURES.md` §22.8 | Stage 1 | M7 | `application.contract_service`| `[x]`| `test_deprecation_and_conflicts.py`| Complete | ContractAnalyzer.detect_ineffective_contracts |
| EXT-17 | Atomic TOML Writer for `sync` | `FEATURES.md` §8 | Stage 1 | M7 | `infrastructure.atomic_file`| `[x]` | `test_application_services.py` | Complete | tomli_w atomic replacement |
| EXT-18 | GitHub Action Step Annotations | `INTEGRATIONS.md` §2 | Stage 1 | M12 | `integrations.github_actions`| `[x]`| `test_plugins_and_integrations.py` | Complete | ::error and ::warning annotations |
| EXT-19 | Cross-Platform Path Normalizer | `ARCHITECTURE.md` | Stage 1 | M1 | `domain.module` | `[x]` | `test_migration_and_domains.py` | Complete | path_utils cross-platform normalizer |
| EXT-20 | Shell Completion Providers | `CLI.md` §19 | Stage 1 | M9 | `cli.utils.completion` | `[x]` | `test_cli_commands.py` | Complete | Click shell completion |

---

## 12. Stage 2 Visual UI Features (Deferred)

| Feature ID | Feature Name | Requirement Source | Stage | Milestone | Component | Status | Associated Tests | Verification Status | Limitations / Commit |
|---|---|---|---|---|---|---|---|---|---|
| UI-01 | Interactive Dependency Explorer | `FEATURES.md` §23.1 | Stage 2 | Stage 2 | `ui.explorer` | `[ ]` | UI integration tests | Deferred | Requires Stage 2 webapp |
| UI-02 | Visual Architecture Graph Canvas | `FEATURES.md` §23.2 | Stage 2 | Stage 2 | `ui.graph` | `[ ]` | Canvas rendering tests | Deferred | WebGL/SVG visualization |
| UI-03 | Visual Layer Diagram View | `FEATURES.md` §23.2 | Stage 2 | Stage 2 | `ui.layers` | `[ ]` | Layer diagram tests | Deferred | Multi-dimensional layers |
| UI-04 | Interactive Contract Management UI | `FEATURES.md` §23.3 | Stage 2 | Stage 2 | `ui.contracts` | `[ ]` | Contract form tests | Deferred | Interactive policy editor |
| UI-05 | Architecture Health Dashboard | `FEATURES.md` §23.4 | Stage 2 | Stage 2 | `ui.dashboard` | `[ ]` | Metric component tests| Deferred | Violation metrics & trends |
| UI-06 | Visual Violation Remediation Wizard| `FEATURES.md` §23.5 | Stage 2 | Stage 2 | `ui.diagnostics` | `[ ]` | Wizard workflow tests | Deferred | Step-by-step fix guides |
| UI-07 | Visual Configuration Editor | `FEATURES.md` §23.4 | Stage 2 | Stage 2 | `ui.config` | `[ ]` | Form validation tests | Deferred | Visual TOML generator |
| UI-08 | Web Server Backend for UI (`buttress show`) | `FEATURES.md` §23 | Stage 2 | Stage 2 | `ui.server` | `[ ]` | API endpoint tests | Deferred | Local HTTP API server |

---

## 13. Verification & Maintenance Log

- **2026-11-16:** Initialized live feature tracking with 8 M0 items, 39 Import Linter parity items, 38 Tach parity items, 26 Community requests, 20 Buttress extensions, and 8 Stage 2 deferred items. Milestone 0 fully signed off.
- **2026-11-16:** Milestones 1 through 6 completed and pushed. Core domain entities, configuration precedence resolver, AST/LibCST import discovery, Grimp adapter, directed graph engine with Tarjan SCC cycles, and full Import Linter + Tach contract suites verified.
- **2026-11-16:** Milestones 7 through 10 completed and pushed. Application services (`AnalysisService`, `ContractService`, `BaselineService`, `SyncService`, `ReportService`), 17 Click CLI commands, Public Python API, and SQLite incremental caching verified.
- **2026-11-16:** Milestone 11 completed and pushed. Git VCS adapter, test impact analysis engine, and native Pytest integration plugin verified.
- **2026-11-16:** Milestone 12 completed and verified. PluginManager custom contract discovery/registration, `.pre-commit-hooks.yaml` and `buttress install pre-commit`, GitHub Actions step annotations (`::error`, `::warning`), INI-to-TOML migration (`buttress config migrate`), decentralized `domain.toml` discovery, cross-platform path normalizer, and terminal layer visualizer verified.
- **2026-11-16:** Milestone 13 completed and verified. Competitor parity test fixtures (Import Linter & Tach) and 1,000-module large-scale monorepo performance benchmark suite verified.
- **2026-11-16:** Stage 1 Core Product complete and signed off! 100% of Stage 1 features implemented and verified across 182 tests. Prepared for release `v0.1.0a1`.
- **2026-11-16:** Stage 1 Independent Verification, CI Repair & Release Readiness Audit completed (`docs/STAGE_1_INDEPENDENT_AUDIT.md`):
  - Resolved Python 3.10 CI failures via Issue #1 (`ce82b2a`, `36cc85f`); GitHub Actions run `43811542386` 100% green across all 8 matrix jobs.
  - Verified clean wheel packaging, isolated venv installation, and zero UI contamination.
  - Formally approved Stage 2 entry gate (`STAGE 1 APPROVED`).
