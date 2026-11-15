# Buttress — Engineering Implementation Plan

**Product:** Buttress  
**Category:** Python Architecture Analysis and Enforcement  
**Distribution:** PyPI (`buttress`)  
**Repository:** `https://github.com/v3ravani/buttress.git`  
**Default Branch:** `main`  
**License:** Apache 2.0  
**Development Scope:** Stage 1 — Complete Core Product (CLI, API, Engine, Caching, Integrations; strictly no UI)  
**Document Status:** Approved Engineering Execution Plan  

---

## 1. Product Understanding

Buttress is an enterprise-grade static architecture analysis and enforcement system for Python. It addresses the architectural drift, circular dependencies, modular boundary erosion, and unmaintainable coupling that plague growing Python systems.

Existing tools in this domain take distinct, historically segregated approaches:
- **Import Linter** (focus on graph contracts: forbidden, protected, layers, independence, acyclic siblings evaluated over an import graph generated via Grimp).
- **Tach** (focus on declared modular boundaries: `depends_on`, `cannot_depend_on`, explicit public interfaces, module visibility, utility/unchecked modules, test impact analysis).

Buttress is designed not as a shallow clone of either tool, but as a unified architectural platform that merges and surpasses both paradigms into a cohesive, high-performance engine. It enforces both relationship-based graph contracts and explicit modular boundary policies over a single, deterministic, immutable dependency graph.

### Core Non-Negotiable Tenets
1. **Zero Compromise on Correctness:** Python's dynamic nature introduces intricate import semantics: namespace packages (PEP 420), relative imports, aliases, symbol re-exports, conditional imports (`sys.version_info`), `TYPE_CHECKING` guards, lazy imports (`importlib.import_module`, PEP 690 / PEP 708), and `.pyi` type stubs. Buttress models and tracks these semantics with exact source locations (file, line, column).
2. **Immutable Snapshots:** All contract evaluation, reporting, and exports operate on an immutable `DependencyGraph` snapshot constructed from an immutable `Project` model. No contract modifies or mutates graph state.
3. **Normalized Findings:** Every violation, regardless of originating contract type (layer breach, forbidden import, public interface bypass, circular dependency, undeclared dependency), is converted into a normalized, strongly-typed `Finding` domain entity with a deterministic fingerprint, precise source location, severity, failure guidance, and rationale.
4. **Zero Placeholders:** No synthetic mock data, no simulated checks, no stubbed CLI commands. Every capability advertised in the CLI or API is backed by a fully functional implementation.
5. **Strict Stage Separation:** Stage 1 delivers 100% of the non-UI core product. No HTML dashboards, React applications, or web servers are created in Stage 1. Machine-readable and text-based outputs (Terminal Rich, plain text, JSON, SARIF 2.1.0, DOT, Mermaid) fulfill all reporting requirements in Stage 1. Stage 2 (UI and visual graph exploration) will build strictly on top of Stage 1's public API.

---

## 2. Repository Audit

A comprehensive repository audit was conducted on November 16, 2026:
- **Remote & Authentication:** Git remote `origin` is mapped to `https://github.com/v3ravani/buttress.git`. Remote branch `main` is tracked. GitHub CLI (`gh`) is authenticated with `v3ravani` with `repo` and `workflow` scopes.
- **License:** Remote repository contains `LICENSE` (Apache License Version 2.0, January 2004), verified and intact.
- **Specifications:** Complete specifications reside in `docs/`:
  - `docs/RULES.MD`: Strict development rules (thorough reading, testing, zero placeholders, no UI in Stage 1, Git workflow).
  - `docs/OVERVIEW.md`: High-level vision and two-stage roadmap.
  - `docs/FEATURES.md`: Full feature inventory across 27 sections.
  - `docs/COMPETITOR_FEATURE_PARITY.md`: Parity analysis against Import Linter 2.16 and Tach 0.35.3.
  - `docs/ARCHITECTURE.md`: Six-layer architecture, domain models, services, extension points.
  - `docs/IMPORT_DISCOVERY.md`: Source discovery, import extraction, resolution algorithms, edge cases.
  - `docs/CONTRACTS.md`: Semantics for all built-in contracts and module policies.
  - `docs/CONFIGURATION.md`: Configuration schema, precedence, parsing, and migration.
  - `docs/CLI.md`: Full CLI specification (17 top-level commands, flags, exit codes).
  - `docs/API.md`: Public Python API specification.
  - `docs/INTEGRATIONS.md`: Pytest, pre-commit, GitHub Actions, CI/CD, SARIF.
  - `docs/TESTING_&_QUALITY.md`: Test pyramid, fixtures, parity tests, performance benchmarks.
  - `docs/ROADMAP_&_RELEASES.md`: Milestone definitions (M0–M13) and release lifecycle.
- **Python Environments:** Available Python runtimes: Python 3.14 (system default), Python 3.13, and Python 3.11. Target compatibility: Python 3.10+.
- **Packaging State:** Prior to Milestone 1, no source code, `pyproject.toml`, or `.gitignore` was present.

---

## 3. Confirmed Technical Architecture

Buttress adheres strictly to a clean, decoupled six-layer hexagonal architecture:

```
┌────────────────────────────────────────────────────────────────────────┐
│                        1. INTERFACE LAYER                              │
│   CLI (Click / Rich)  │  Public API  │  Pytest Plugin  │  Pre-commit   │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
┌────────────────────────────────────▼───────────────────────────────────┐
│                        2. APPLICATION LAYER                            │
│   AnalysisService  │ ContractExecutionService │ ConfigService         │
│   BaselineService  │ TestImpactService        │ SyncService           │
│   DiagnosticService│ CacheService             │ ReportService         │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
┌────────────────────────────────────▼───────────────────────────────────┐
│                           3. DOMAIN LAYER                              │
│   Project, Workspace, Module, SourceFile, ImportStatement              │
│   DependencyGraph (Immutable Node/Edge/Chain queries)                 │
│   Contract, Policy, Finding, Severity, Fingerprint, Baseline          │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
┌────────────────────────────────────▼───────────────────────────────────┐
│                          4. ANALYSIS LAYER                             │
│   ProjectDiscovery │ SourceScanner (AST & LibCST)                      │
│   ImportExtractor  │ ImportResolver (PEP 420, Relative, Stubs)         │
│   DynamicClassifier│ PublicInterfaceAnalyzer │ ExternalDependencyMap   │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
┌────────────────────────────────────▼───────────────────────────────────┐
│                       5. INFRASTRUCTURE LAYER                          │
│   GrimpAdapter     │ SQLiteCacheStore │ AtomicFileWriter               │
│   GitVcsAdapter    │ Serializers (JSON, SARIF, DOT, Mermaid)           │
└────────────────────────────────────┬───────────────────────────────────┘
                                     │
┌────────────────────────────────────▼───────────────────────────────────┐
│                         6. EXTENSION LAYER                             │
│   ContractPluginRegistry │ ResolverPluginRegistry │ HookSystem         │
└────────────────────────────────────────────────────────────────────────┘
```

### Architectural Principles
- **Dependency Rule:** Inner layers (Domain) have zero knowledge of outer layers (Infrastructure, Interface). Application services coordinate domain logic and infrastructure ports via dependency inversion.
- **Pure Domain Operations:** Graph algorithms (Tarjan's SCC, Dijkstra shortest path, BFS reachability, cycle enumeration) operate purely on in-memory domain models.
- **No Direct Grimp Leaks:** Grimp is treated strictly as an infrastructure engine adapter. Domain code and contracts interact exclusively with Buttress `DependencyGraph` and `Module` abstractions.
- **No Source Execution:** Code is analyzed purely via static analysis (AST, LibCST, tokenizer). User code is never imported, evaluated, or executed during scans.

---

## 4. Technical Dependency Choices

All runtime dependencies are chosen based on enterprise stability, cross-platform reliability, minimal supply chain attack surface, and performance:

| Dependency | Version / Constraint | Purpose & Justification |
|---|---|---|
| `python` | `>=3.10` | Baseline runtime supporting modern typing (`|`, `TypeAlias`, `ParamSpec`). |
| `click` | `>=8.1.0` | Industry-standard CLI framework with rich nesting, parameter validation, and shell completion. |
| `rich` | `>=13.0.0` | High-fidelity terminal formatting, tables, syntax highlighting, progress bars, and accessible plain-text fallbacks. |
| `pydantic` | `>=2.5.0` | Strict, high-performance data validation for configuration schemas, domain models, and JSON schema generation. |
| `grimp` | `>=3.2.0` | High-performance underlying import graph builder; wrapped via `GrimpAdapter`. |
| `libcst` | `>=1.1.0` | Concrete Syntax Tree parser used for comment preservation, inline `# buttress: ignore` extraction, and atomic AST modifications (e.g. `sync`). |
| `tomli` | `>=2.0.0; python_version < "3.11"` | Fast, standard-compliant TOML parser for Python 3.10 (built-in `tomllib` used on Python 3.11+). |
| `tomli-w` | `>=1.0.0` | Formatting-preserving TOML writer for configuration synchronization (`buttress sync` and `buttress init`). |
| `networkx` | Optional / Internal | Pure graph algorithms are implemented natively in Buttress for zero overhead, using `networkx` optionally if external graph export conversions are requested. |
| `pytest` | `>=7.0.0` (Optional) | Required only for the `buttress-pytest` test-impact analysis plugin. |

---

## 5. Internal Module Structure

The codebase is organized under `src/buttress/` using a clean namespace layout:

```text
src/buttress/
├── __init__.py
├── __main__.py                      # python -m buttress entry point
├── py.typed                         # PEP 561 typing marker
├── version.py                       # Single source of truth for version
│
├── api/                             # Public Programmatic API
│   ├── __init__.py
│   ├── analysis.py
│   ├── baseline.py
│   ├── contracts.py
│   ├── graph.py
│   └── project.py
│
├── application/                     # Application Services (Use Cases)
│   ├── __init__.py
│   ├── analysis_service.py
│   ├── baseline_service.py
│   ├── cache_service.py
│   ├── config_service.py
│   ├── contract_service.py
│   ├── diagnostic_service.py
│   ├── report_service.py
│   ├── sync_service.py
│   └── test_impact_service.py
│
├── cli/                             # Click CLI Command Implementations
│   ├── __init__.py
│   ├── entrypoint.py                # Root click group & global options
│   ├── commands/
│   │   ├── init_cmd.py
│   │   ├── configure_cmd.py
│   │   ├── scan_cmd.py
│   │   ├── check_cmd.py
│   │   ├── explain_cmd.py
│   │   ├── report_cmd.py
│   │   ├── map_cmd.py
│   │   ├── graph_cmd.py
│   │   ├── sync_cmd.py
│   │   ├── check_external_cmd.py
│   │   ├── baseline_cmd.py
│   │   ├── test_cmd.py
│   │   ├── deadcode_cmd.py
│   │   ├── config_cmd.py
│   │   ├── diff_cmd.py
│   │   ├── cache_cmd.py
│   │   └── doctor_cmd.py
│   ├── formatters/
│   │   ├── console.py               # Rich terminal output formatting
│   │   └── plain.py                 # Clean plain-text formatting
│   └── utils/
│       ├── completion.py
│       └── error_handler.py
│
├── configuration/                   # Configuration Models, Parsing, Validation
│   ├── __init__.py
│   ├── discovery.py                 # pyproject.toml vs buttress.toml lookup
│   ├── loader.py                    # Multi-file, include, and domain loader
│   ├── models.py                    # Pydantic configuration schemas
│   ├── precedence.py                # CLI > Env > Local > Domain > Global
│   ├── schema.py                    # JSON schema generator
│   └── validator.py                 # Semantic validation (cyclic layers, etc.)
│
├── domain/                          # Core Domain Entities & Value Objects
│   ├── __init__.py
│   ├── baseline.py                  # Baseline & drift models
│   ├── contract.py                  # Contract base class & contract types
│   ├── exceptions.py                # Complete typed exception hierarchy
│   ├── finding.py                   # Normalized Finding & Fingerprint
│   ├── graph.py                     # Immutable DependencyGraph & queries
│   ├── import_statement.py          # Detailed import representations
│   ├── module.py                    # Module, Package, Workspace, Project
│   ├── policy.py                    # Tach-style module policies
│   └── suppression.py               # Ignore rules & inline suppressions
│
├── analysis/                        # Static Analysis & Import Resolution
│   ├── __init__.py
│   ├── discovery.py                 # File & package discovery
│   ├── dynamic.py                   # Dynamic import detection & warning
│   ├── external.py                  # External dependency classification
│   ├── extractor.py                 # LibCST / AST visitor for imports
│   ├── interfaces.py                # __all__ and public interface analyzer
│   ├── lazy.py                      # Lazy import detection
│   ├── parser.py                    # AST / LibCST multi-pass parser
│   ├── resolver.py                  # PEP 420, relative, stub resolution
│   ├── stdlib.py                    # Standard library module catalog
│   └── typing_guard.py              # TYPE_CHECKING block detector
│
├── contracts/                       # Built-in Contract Implementations
│   ├── __init__.py
│   ├── registry.py                  # Contract type registry
│   ├── base.py                      # Contract evaluator interface
│   ├── acyclic_siblings.py          # Acyclic siblings contract
│   ├── forbidden.py                 # Forbidden dependencies contract
│   ├── independence.py              # Independence contract
│   ├── layers.py                    # Layered architecture contract
│   ├── module_policy.py             # Tach module policy evaluator
│   ├── protected.py                 # Protected modules contract
│   └── public_interface.py          # Public interface enforcement
│
├── infrastructure/                  # Adapters, Caching, Storage, Serializers
│   ├── __init__.py
│   ├── cache/
│   │   ├── sqlite_store.py          # SQLite metadata & cache index
│   │   ├── atomic_file.py           # Atomic write with file locking
│   │   └── fingerprint.py           # Content hash & cache invalidator
│   ├── grimp_adapter.py             # Grimp graph builder adapter
│   ├── vcs/
│   │   └── git_adapter.py           # Git diff & branch inspector
│   └── exporters/
│       ├── dot.py                   # Graphviz DOT exporter
│       ├── json_export.py           # JSON graph & report exporter
│       ├── mermaid.py               # Mermaid diagram exporter
│       └── sarif.py                 # SARIF 2.1.0 exporter
│
├── integrations/                    # Tool Integrations
│   ├── __init__.py
│   ├── pytest_plugin.py             # Pytest impact analysis plugin
│   ├── pre_commit.py                # Pre-commit hook handler
│   └── github_actions.py            # Workflow annotation formatter
│
└── plugins/                         # Extension & Plugin Architecture
    ├── __init__.py
    ├── base.py                      # Plugin interface definitions
    ├── loader.py                    # Entrypoint & explicit plugin loader
    └── manager.py                   # Plugin lifecycle manager
```

---

## 6. Major Implementation Components

1. **Project & Source Discovery Engine:** Recursively maps workspace directories, respecting `.gitignore` patterns, discovering source roots (`src/`, flat layouts, multi-root monorepos), identifying package structures, namespace packages (PEP 420), and `.pyi` typing stub mirrors.
2. **Import Extraction & Classification Engine:** Performs multi-pass AST and LibCST analysis. Extracts: direct imports (`import foo`), from-imports (`from foo import bar`), relative imports (`from .sub import baz`), symbol imports, alias definitions (`import numpy as np`), `__all__` definitions, dynamic import invocations (`importlib.import_module`), `if TYPE_CHECKING:` guards, conditional imports (`sys.version_info`), and inline `# buttress: ignore` comments with exact line, column, and end positions.
3. **Module Resolution Engine:** Maps raw import strings to concrete project modules, external third-party distributions (using `importlib.metadata` distribution maps), standard library modules, or unresolvable imports. Correctly resolves relative imports across parent boundaries and handles multi-directory namespace packages.
4. **Unified In-Memory Graph Engine:** Constructs an immutable directed graph representing all import relationships. Supports fast bidirectional adjacency queries, transitive closure queries, cycle detection (Tarjan's strongly connected components algorithm), shortest-path import chains, and package-level collapsed graphs.
5. **Contract & Policy Engine:** Evaluates architectural rules against the unified graph:
   - *Import Linter contracts:* Forbidden, Protected, Layers (exhaustive, optional, containers, multi-dimensional), Independence, Acyclic Siblings.
   - *Tach module policies:* `depends_on`, `cannot_depend_on`, explicit public interfaces, module visibility, utility modules, unchecked modules, root module policy.
6. **Suppression & Baseline Engine:** Manages fine-grained exceptions. Validates that inline `# buttress: ignore` or configuration ignores match active violations (raising warnings or errors on unused suppressions). Manages persistent architectural baselines (`buttress.baseline.json`) allowing legacy codebases to adopt zero-tolerance policies on newly introduced violations while tracking architectural drift.
7. **Cache & Persistence Engine:** High-performance, concurrent SQLite metadata store backed by atomic file caches in `.buttress/cache/`. Uses content-addressed hashing (SHA-256 of file content, configuration, Python version, Buttress version) to skip unchanged files and re-evaluate only affected contracts.
8. **Test Impact Analysis Engine:** Uses the unified dependency graph and Git status/diff (`GitVcsAdapter`) to compute the transitive closure of changed modules. Determines the exact subset of affected pytest test files, eliminating redundant test execution with conservative fallbacks for dynamic or untracked changes.
9. **Diagnostics & Exporters:** Formats violations with high-precision line/column coordinates, import chain paths, contract rationale, and actionable remediation instructions. Serializes results to Terminal (Rich tables and trees), plain text, JSON, SARIF 2.1.0, Graphviz DOT, and Mermaid diagrams.

---

## 7. Development Milestones

The project will be delivered in 14 strictly sequenced milestones (M0–M13) completing Stage 1:

| Milestone | Title | Focus Areas | Status |
|---|---|---|---|
| **M0** | Technical Foundation & Research | Architectural validation, dependency evaluation, ADR documentation. | `[x] Complete` |
| **M1** | Repository & Application Foundation | Packaging, `src/` layout, domain entities, exception hierarchy, testing setup. | `[x] Complete` |
| **M2** | Configuration & Project Discovery | `pyproject.toml`, `buttress.toml`, workspace discovery, validation, JSON schema. | `[x] Complete` |
| **M3** | Import Discovery & Analysis Engine | AST/LibCST extraction, PEP 420 resolution, `TYPE_CHECKING`, `.pyi`, stdlib/external classification. | `[x] Complete` |
| **M4** | Unified Dependency Graph Engine | Immutable graph, transitive closure, cycle detection (SCC), shortest path chains. | `[x] Complete` |
| **M5** | Import Linter Contract Parity | Forbidden, Protected, Layers, Independence, Acyclic Siblings, wildcard ignores. | `[x] Complete` |
| **M6** | Tach Module & Policy Parity | Explicit dependencies, public interfaces, module visibility, utility/unchecked modules. | `[x] Complete` |
| **M7** | Advanced Dependencies & Synchronization | External package checking, `buttress sync` config updates, suppression auditing. | `[x] Complete` |
| **M8** | Diagnostics & Multi-Format Reporting | Terminal formatting, JSON, SARIF 2.1.0, DOT, Mermaid, remediation guidance. | `[x] Complete` |
| **M9** | CLI & Public Python API | 17 Click commands, shell completion, programmatic API entry points. | `[x] Complete` |
| **M10** | Caching & Incremental Analysis | SQLite metadata cache, content hashing, atomic locking, incremental graph updates. | `[x] Complete` |
| **M11** | Baseline & Test Impact Analysis | Baselines, drift detection, Git diff analysis, pytest impact plugin. | `[x] Complete` |
| **M12** | Extensibility & Integrations | Custom contract registry, pre-commit hook, CI/CD templates (GitHub Actions, GitLab). | `[x] Complete` |
| **M13** | Performance, Security & Hardening | Large-repo benchmarks, fuzzing/malformed syntax handling, end-to-end verification. | `[x] Complete` |

---

## 8. Feature Implementation Order & Dependencies

```mermaid
flowchart TD
    M0["Milestone 0: Research & Foundation"] --> M1["Milestone 1: Repo & Application Setup"]
    M1 --> M2["Milestone 2: Configuration & Discovery"]
    M2 --> M3["Milestone 3: Import Discovery Engine"]
    M3 --> M4["Milestone 4: Unified Dependency Graph"]
    M4 --> M5["Milestone 5: Import Linter Parity"]
    M4 --> M6["Milestone 6: Tach Module Policy Parity"]
    M5 & M6 --> M7["Milestone 7: Advanced Dependencies & Sync"]
    M5 & M6 --> M8["Milestone 8: Diagnostics & Reporting"]
    M7 & M8 --> M9["Milestone 9: CLI & Public API"]
    M4 & M9 --> M10["Milestone 10: Caching & Incremental Analysis"]
    M9 & M10 --> M11["Milestone 11: Baseline & Test Impact"]
    M9 & M11 --> M12["Milestone 12: Extensibility & Integrations"]
    M12 --> M13["Milestone 13: Hardening & Stage 1 Completion"]
```

---

## 9. Dependencies Between Milestones

1. **M1 (Application Foundation)** provides the core domain abstractions (`Module`, `ImportStatement`, `Finding`, `Project`) required by all subsequent modules.
2. **M2 (Configuration)** provides typed configurations needed to guide project discovery, source root detection, and rule definitions.
3. **M3 (Import Discovery)** consumes project files and produces raw import statements and resolutions; it is the sole data producer for the graph.
4. **M4 (Dependency Graph)** synthesizes raw imports into the queryable, immutable graph model.
5. **M5 & M6 (Contracts & Policies)** execute rule evaluations against the in-memory graph snapshot from M4.
6. **M7 (Advanced Dependencies)** requires contract and graph evaluation to synchronize declared dependencies back to configuration files.
7. **M8 (Reporting)** formats the normalized findings produced by M5, M6, and M7 into standard output formats.
8. **M9 (CLI & API)** exposes application services orchestrating M2–M8 to end users and external scripts.
9. **M10 (Caching)** optimizes M3 and M4 by caching AST extractions and subgraphs.
10. **M11 (Baseline & Test Impact)** builds upon graph traversal (M4), findings serialization (M8), and Git VCS integration.
11. **M12 (Integrations)** packages CLI/API capabilities into pre-commit hooks, pytest plugins, and CI actions.
12. **M13 (Hardening)** validates the entire unified system against real-world repositories and performance benchmarks.

---

## 10. Import Discovery Strategy

- **Parser Architecture:** A multi-pass parsing strategy:
  1. *Primary AST pass:* Fast `ast.parse()` extracts module docstrings, `import` statements, `from ... import` statements, alias mappings, and identifies AST nodes wrapped in `if TYPE_CHECKING:` or conditional guards (`if sys.version_info >= ...:`).
  2. *LibCST pass:* Executed on files containing inline directives (`# buttress: ignore`) or when comment preservation and AST rewrite are required (such as in `buttress sync`).
- **Resolution Algorithm:**
  - *Absolute Imports:* Checked against project source roots (`src/`, detected package roots). If matched, mapped to internal `ModuleId`. If not, checked against Python's standard library list (`sys.stdlib_module_names` on Python 3.10+). If not standard library, classified as third-party external package.
  - *Relative Imports:* Resolved using the source file's package depth. A relative import `from ..sibling import foo` within `pkg.sub.mod` resolves to `pkg.sibling.foo`. Out-of-bounds relative imports trigger explicit diagnostic findings.
  - *Namespace Packages (PEP 420):* Supported across multiple source roots. Modules sharing a top-level folder without `__init__.py` across different directories are merged under a common logical namespace.
  - *Type Stubs (`.pyi`):* Parsed alongside `.py` files. If a `.pyi` file exists for a `.py` module, type signatures and re-exports in the stub are integrated into symbol resolution.
  - *Dynamic Imports:* Calls to `importlib.import_module()` or `__import__()` with literal arguments are detected and analyzed; calls with dynamic non-literal arguments are classified as dynamic imports with warning diagnostics.

---

## 11. Graph Engine Strategy

- **Graph Structure:** Pure in-memory directed graph represented by typed node maps and adjacency index structures (forward adjacency for dependency analysis, reverse adjacency for dependent/impact analysis).
- **Node Model:** `ModuleNode` uniquely identified by fully qualified module name (`a.b.c`), with attributes: `file_path`, `is_package`, `is_external`, `is_stdlib`, `source_root`, `workspace`.
- **Edge Model:** `DependencyEdge` connecting source module to target module, containing a collection of `ImportSite` records (line, column, imported symbol, alias, is_type_checking, is_lazy, is_dynamic).
- **Core Algorithms:**
  - *Transitive Closure / Reachability:* BFS/DFS traversal with cycle guarding.
  - *Shortest Path / Import Chain:* Breadth-first search finding the minimal sequence of module imports linking violating module A to prohibited module B.
  - *Cycle Detection:* Tarjan's Strongly Connected Components (SCC) algorithm, identifying all non-trivial components and listing elementary cycles.
  - *Package Aggregation:* Collapsing module-level edges into package-level or layer-level directed multigraphs.
- **Snapshot Immutability:** Once constructed, the `DependencyGraph` cannot be mutated. Queries return immutable views or newly allocated collections, ensuring thread safety during parallel contract execution.

---

## 12. Contract Implementation Strategy

- **Uniform Evaluator Interface:**
  ```python
  class BaseContract(ABC):
      @abstractmethod
      def evaluate(self, graph: DependencyGraph, context: EvaluationContext) -> ContractResult:
          ...
  ```
- **Contract Classes:**
  1. `ForbiddenContract`: Checks direct or indirect reachability between source modules matching pattern $S$ and target modules matching pattern $T$.
  2. `ProtectedContract`: Validates that modules matching pattern $P$ are only imported by authorized parent or sibling modules.
  3. `LayersContract`: Defines an ordered list of layers $L_1, L_2, \dots, L_k$. Enforces that layer $L_i$ may only import from $L_{i+1}, \dots, L_k$ (downward only). Supports optional layers, containers, exhaustive coverage (erroring if an uncovered module is found), and multi-dimensional layer planes.
  4. `IndependenceContract`: Asserts that a set of modules $M_1, M_2, \dots, M_n$ have zero direct or indirect dependencies between each other.
  5. `AcyclicSiblingsContract`: Prohibits circular dependencies among subpackages of a common parent package.
  6. `ModulePolicyContract`: Implements Tach semantics: for every declared module, validates that outgoing imports match `depends_on`, never match `cannot_depend_on`, and respect target `visibility` and `public_interface` symbol rules.
- **Evaluation Isolation:** Contracts receive an immutable snapshot of the graph and have no side effects.

---

## 13. Configuration Implementation Strategy

- **Configuration Files:** Supported in `pyproject.toml` (under `[tool.buttress]`) or standalone `buttress.toml`.
- **Precedence Order:**
  1. CLI Flags (`--config`, `--root`, `--verbose`).
  2. Environment Variables (`BUTTRESS_*`).
  3. Domain / Local Configuration (`buttress.toml` or workspace file).
  4. Project Root Configuration (`pyproject.toml` / root `buttress.toml`).
  5. Built-in Defaults.
- **Pydantic Validation:** All configuration tables are parsed into strongly-typed Pydantic V2 models (`ButtressConfig`, `ModuleConfig`, `LayerConfig`, `ContractConfig`). Invalid fields, conflicting contract options, or ill-formed regex/glob patterns produce clear semantic errors before analysis runs.
- **JSON Schema:** Automated generation of `buttress.schema.json` via Pydantic schema generation, enabling IDE autocompletion in VS Code, PyCharm, and other editors.

---

## 14. CLI Implementation Strategy

- **Framework:** Click with custom command grouping and rich error formatting.
- **Commands (17 Top-Level Commands):**
  1. `buttress init`: Initializes configuration (detecting source roots and creating `buttress.toml` or updating `pyproject.toml`).
  2. `buttress configure`: Interactive terminal-driven wizard to configure modules, layers, and contracts.
  3. `buttress scan`: Inspects source code and outputs discovered modules, imports, and resolution summary.
  4. `buttress check`: Evaluates all contracts and policies, exiting with code 0 on success, code 1 on violations.
  5. `buttress explain`: Explains why a dependency relationship exists or why a contract violation was reported (displaying import chains).
  6. `buttress report`: Generates full architectural violation reports in terminal, plain text, JSON, or SARIF.
  7. `buttress map`: Outputs the module dependency map and relationship hierarchy.
  8. `buttress graph`: Exports the dependency graph in DOT, Mermaid, or JSON format.
  9. `buttress sync`: Automatically updates declared `depends_on` lists in `buttress.toml` to match current code reality.
  10. `buttress check-external`: Validates third-party package usage against declared requirements and policies.
  11. `buttress baseline`: Creates or updates the architectural baseline file (`buttress.baseline.json`).
  12. `buttress test`: Runs test-impact analysis, executing only tests affected by changed files.
  13. `buttress deadcode`: Identifies unreferenced modules and candidates for dead code elimination.
  14. `buttress config`: Inspects, validates, or queries the active resolved configuration.
  15. `buttress diff`: Compares architecture between Git branches or revisions to detect drift.
  16. `buttress cache`: Manages the local analysis cache (clear, inspect, verify).
  17. `buttress doctor`: Diagnoses environment setup, Python path, parser integrity, and project structure.
- **Standardized Output & Exit Codes:**
  - `0`: Success (no violations).
  - `1`: Contract violations detected.
  - `2`: Configuration or usage error.
  - `3`: Internal analysis failure or unexpected exception.

---

## 15. Public API Strategy

- **Stable Python Interface:** Exposed under `buttress.api`:
  - `analyze_project(path: Path, config: Optional[ButtressConfig] = None) -> AnalysisResult`
  - `build_dependency_graph(project: Project) -> DependencyGraph`
  - `evaluate_contracts(graph: DependencyGraph, contracts: Sequence[BaseContract]) -> ContractEvaluationResult`
  - `generate_baseline(result: AnalysisResult, baseline_path: Path) -> Baseline`
  - `find_affected_tests(repo_path: Path, base_ref: str, head_ref: str) -> Set[Path]`
- **Typing & Stability:** All API functions use strict type annotations with `py.typed` published in the package. Internal classes outside `buttress.api` are marked private or documented as internal.

---

## 16. Integration Strategy

- **Pytest Integration:** `pytest-buttress` plugin registering `--buttress-impact` flag. In `pytest_collection_modifyitems`, the plugin queries `TestImpactService` with Git diff and filters test items whose imported dependencies do not intersect with modified modules.
- **Pre-commit Hook:** Provided `.pre-commit-hooks.yaml` allowing easy integration with `repo: https://github.com/v3ravani/buttress` running `buttress check`.
- **CI/CD Integrations:**
  - GitHub Actions: SARIF report upload (`--format sarif --output buttress.sarif`) and direct workflow step annotations (`::error file=...::`).
  - GitLab CI: Code climate / JSON report compatibility.
  - Jenkins / Azure Pipelines: Plain text and JUnit/SARIF reporting formats.

---

## 17. Testing Strategy

A rigorous test pyramid following `docs/TESTING_&_QUALITY.md`:
1. **Unit Tests (`tests/unit/`):** Isolated verification of parsers, AST visitors, resolver algorithms, graph queries, configuration parsing, and individual contract evaluation with synthetic graph fixtures.
2. **Integration Tests (`tests/integration/`):** Full end-to-end evaluation on synthetic fixture repositories (nested packages, namespace packages, relative import trees, `TYPE_CHECKING` guards, invalid layer structures).
3. **Competitor Parity Tests (`tests/parity/`):**
   - Import Linter parity suite: Reproducing test scenarios from Import Linter 2.16 (forbidden, protected, layers, acyclic siblings, containers, exhaustiveness).
   - Tach parity suite: Reproducing test scenarios from Tach 0.35.3 (`depends_on`, public interfaces, module visibility, utility modules).
4. **End-to-End CLI Tests (`tests/e2e/`):** Invoking CLI commands via `click.testing.CliRunner` and validating exit codes, stdout formatting, and generated output files.
5. **Performance & Scalability Benchmarks (`tests/performance/`):** Synthetic repositories with 1,000+ files and 50,000+ import edges to verify cache hit latency and Tarjan cycle detection complexity.

---

## 18. Performance Strategy

- **Fast AST Tokenization:** Use standard `ast.parse` for 95% of scanning tasks; invoke heavier `libcst` parsing only when comment inspection or CST modification is required.
- **SQLite Metadata Index:** Metadata and dependency hashes stored in an optimized SQLite database with indexes on `file_path`, `content_hash`, and `mtime`.
- **Atomic Concurrency:** File locks (`fcntl` on POSIX, `msvcrt` on Windows) during cache updates to ensure concurrent CI/CLI runs do not corrupt cache artifacts.
- **Lazy Graph Path Calculation:** Compute transitive closures and shortest path chains on-demand rather than precomputing the full all-pairs reachability matrix for large graphs.

---

## 19. Security Strategy

- **No Code Execution:** Never import or execute scanned modules. Analysis is 100% static AST/CST inspection.
- **Path Traversal Protection:** Sanitize and canonicalize all project and source root paths. Prevent directory traversal attacks (`../`) in configuration paths and cache keys.
- **Safe Serialization:** Use JSON and SQLite only. Never use `pickle` for cache persistence or baseline files.
- **Plugin Sandbox Isolation:** Require explicit configuration opt-in (`plugins = [...]`) to activate third-party plugins. Validate plugin signatures and interfaces before execution.

---

## 20. Git and Release Workflow

- **Branching Model:** Development on `main`. High-velocity, small, verified commits.
- **Commit Verification:** Every commit must be tested and verified locally before push. No non-functional placeholder code.
- **Version Management:** Semantic versioning starting with `0.1.0a1` (internal development & alpha), through beta (`0.8.0b1`), release candidate (`0.9.0rc1`), to `1.0.0` stable for Stage 1.
- **Changelog Maintenance:** Every significant addition, modification, or fix is logged in `CHANGELOG.md` following the Keep a Changelog standard.

---

## 21. Architectural Decision Records (ADRs)

- **ADR-001: Hexagonal Layered Architecture.** Decoupled domain models from Grimp, LibCST, Click, and file storage. Ensures testability and enables Stage 2 UI to integrate without modifying the core engine.
- **ADR-002: AST as Primary Parser with LibCST as Precision Fallback.** AST is significantly faster than LibCST for raw import extraction. LibCST is reserved for comment extraction (`# buttress: ignore`) and code refactoring (`buttress sync`).
- **ADR-003: SQLite + Atomic Content-Addressed Files for Caching.** Replaces fragile single-file pickling with SQLite index and content-hashed JSON shards. Resilient to unexpected interrupts and supports concurrent reads.
- **ADR-004: Unified In-Memory Graph with Pure Python Algorithms.** Wraps external backends through an adapter while providing pure-Python graph traversal (Tarjan SCC, BFS shortest path) to eliminate hard coupling to third-party graph library internals.
- **ADR-005: Normalized Finding Entity for All Architectural Violations.** Unifies Import Linter contract failures and Tach module policy violations under a single, rich `Finding` abstraction with stable fingerprints for baseline comparison and SARIF export.

---

## 22. Technical Risks & Mitigation

| Risk | Impact | Likelihood | Mitigation Strategy |
|---|---|---|---|
| **PEP 420 Namespace Resolution Drift** | High | Medium | Comprehensive test fixtures modeling multi-root namespace packages with and without `__init__.py`. |
| **Large-Repo Graph Traversal Latency** | High | Low | On-demand pathfinding using BFS; avoid full transitive closure precomputation; cache module-level subgraphs. |
| **Cache Invalidation Misses** | High | Low | Fingerprints include file content SHA-256, active configuration hash, Python version, and Buttress version. |
| **Windows Path & File Locking Glitches** | Medium | Medium | Cross-platform path normalization (`Path.as_posix()`) and cross-platform atomic file lock implementations. |
| **Dynamic Import Blind Spots** | Medium | High | Surface dynamic imports (`importlib.import_module`) as explicit warnings/diagnostics rather than silently dropping them. |

---

## 23. Acceptance Criteria for Each Milestone

- **M0:** Technical architecture documented, ADRs approved, prototype benchmarks completed.
- **M1:** Package installs in editable mode (`pip install -e .`), domain models typed, unit tests pass.
- **M2:** `buttress.toml` and `pyproject.toml` parsing passes semantic validation tests; source roots correctly discovered.
- **M3:** AST/LibCST extracts all documented Python import patterns; PEP 420, relative, `.pyi`, and `TYPE_CHECKING` resolutions verified.
- **M4:** Immutable graph queries, Tarjan SCC cycle detection, and shortest path import chains pass property-based tests.
- **M5:** 100% Import Linter parity verified against official IL contract test scenarios.
- **M6:** 100% Tach module policy parity verified against official Tach test scenarios.
- **M7:** `buttress sync` atomically updates config; external dependencies verified against `importlib.metadata`.
- **M8:** Terminal, Plain, JSON, SARIF 2.1.0, DOT, and Mermaid exports pass schema and snapshot tests.
- **M9:** All 17 CLI commands function with accurate exit codes and interactive/non-interactive options.
- **M10:** Cache hits achieve $>10\times$ speedup on re-analysis; concurrent runs verified safe from corruption.
- **M11:** Baselines track architectural drift; pytest impact analysis selects exactly the affected test subset.
- **M12:** Custom plugins load cleanly; pre-commit and CI/CD workflows run successfully in simulated environments.
- **M13:** Full benchmark suite passes on 10,000+ file mock repo; zero security vulnerabilities; Stage 1 Definition of Done signed off.

