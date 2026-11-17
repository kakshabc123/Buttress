# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
- **Complete Feature Implementation, Competitor Parity & Defect Elimination**:
  - **Manifest Parser & External Dependency Checking (`buttress check-external`)**:
    - Discovers and parses `pyproject.toml` (PEP 621 `[project.dependencies]`, Poetry `[tool.poetry.dependencies]`, Flit), setup.cfg, and recursive `requirements*.txt` files.
    - Implemented `ManifestParser` (`src/buttress/analysis/manifest_parser.py`) with PEP 503 package normalization and distribution-to-import mapping.
    - Eliminates false-positive undeclared dependency findings.
  - **Multi-Generational Recursive Acyclic Siblings (`AcyclicSiblingsContract`)**:
    - Implemented recursive quotient graph cycle detection across arbitrary hierarchy depths with `recursive: bool = True` and configurable `max_depth`.
  - **Multi-Dimensional & Closed Layers (`LayersContract`)**:
    - Added orthogonal multi-dimensional layer validation (`dimensions`) enforcing downward rules across multiple independent architectural planes.
    - Implemented strict adjacent downward enforcement with `closed: bool = True` to prevent skipping intermediate architectural layers.
  - **Monorepo Workspace Scoping (`--workspace`)**:
    - Plumbed `--workspace` option from CLI (`buttress check`, `buttress scan`, `buttress check-external`) down through `AnalysisService.scan_project()`, scoping scan roots and package boundaries.
  - **CLI `configure` Sub-Section Rich Renderers**:
    - Implemented structured Rich table renderers in `buttress configure` for `--section modules`, `--section contracts`, `--section layers`, `--section interfaces`, `--section forbidden`, `--section policies`, and `--section dimensions`.
  - **Atomic Contract Persistence & Dynamic UI Modal**:
    - Dynamic rule configuration inputs for all 5 contract types in web UI (`contracts.js`).
    - Added `project.save_contracts()` with atomic TOML serialization using `tomli_w` and backup safety.
    - Real-time contract editing and deletion via `POST` and `DELETE /api/v1/contracts`.
  - **Interactive Baseline Records Table in Web UI**:
    - Built searchable, filterable baseline records table in `baselines.js` with rule, module, and fingerprint inspection.
  - **Import Linter Parity**:
    - Added `as_packages: bool = True` parameter to `ForbiddenContract` and `ForbiddenContractConfig` with full wildcard expansion.
    - Added custom contract plugin discovery via `buttress.contracts` Python entry points in `ContractRegistry`.
  - **Tach Parity**:
    - Implemented `buttress mod` CLI command group (`declare`, `list`, `delete`) for declarative module boundaries.
    - Implemented `buttress sync --interactive` with interactive terminal prompts (`[y/n/a/q]`).
    - Implemented public interface symbol enforcement and private symbol (`_`) boundary violation checks in `ModulePolicyContract`.
  - **Synthetic 16-Package Monorepo Fixture & Test Suite**:
    - Synthetic 16-package monorepo fixture in `tests/unit/test_synthetic_monorepo.py`.
    - Total test suite expanded to 344 passing tests (336 unit + 8 E2E browser tests) with 100% pass rate.

### Fixed
- Fixed `DependencyGraph` method call in `buttress deadcode` CLI command.
- Fixed baseline entry dictionary value serialization in `POST /api/v1/baseline`.
- Resolved zero-badge policy and form reset references in web UI contract modal.

## [0.2.0a1] - 2026-11-16

### Added
- Completed Stage 2: Premium Desktop Visual Architecture Platform (Milestones M14–M20):
  - Local HTTP server architecture in `buttress.server.server.ButtressServer` using `ThreadingHTTPServer` with automatic port probing (`8765-8800`), daemon thread background execution, and graceful shutdown.
  - REST route dispatcher in `buttress.server.router.Router` supporting dynamic parameter regex extraction (`{module_id}`), HTTP method filtering, CORS headers, and standard JSON/error envelopes.
  - Strict security controls in `buttress.server.security`: 127.0.0.1/localhost loopback binding verification (`is_loopback_host`), CSRF `Origin`/`Referer` validation (`validate_origin`), and directory traversal prevention (`verify_sandbox_path`).
  - New Click command `buttress show [PROJECT_PATH]` in `buttress.cli.commands.show_cmd` with automatic default desktop browser launch.
  - Complete REST API endpoints under `/api/v1/*` in `buttress.server.api.handlers`:
    - `GET /api/v1/project`: Project metadata, discovered packages, total counts, and cycle metrics.
    - `POST /api/v1/scan`: Live static analysis trigger backed directly by Stage 1 `AnalysisService`.
    - `GET /api/v1/graph`: Dependency graph nodes and edges with afferent (Ca), efferent (Ce), instability, and symbol annotations.
    - `GET /api/v1/modules/{module_id}`: Deep module inspector metrics and dependency relations.
    - `GET /api/v1/cycles`: Tarjan SCC circular dependency enumeration.
    - `GET /api/v1/contracts`: Configured contract listing with types and severities.
    - `POST /api/v1/check`: Real-time contract verification backed by `ContractService.evaluate_all`.
    - `GET /api/v1/health`: Martin architecture metrics (Instability, Abstractness, Cycle density).
    - `GET /api/v1/reports/export`: Streaming multi-format architecture reports (JSON, SARIF, DOT, Mermaid, Plain text).
  - High-performance, zero-dependency vanilla JS frontend single-page application in `src/buttress/server/static/`:
    - Pure light theme adhering strictly to `#FFFFFF` background, neutral borders, restrained blue `#2563EB`, and **strictly zero badges anywhere**.
    - Interactive SVG canvas with pan, zoom, fit-to-view, transform reset, and collision-aware layout.
    - Contextual module inspector drawer, circular dependency edge visualizer, and accessible screen-reader textual alternative tables.
    - Contract management, violation diagnostics, baseline drift comparison, test impact analysis, and guided architecture remediation wizard.
  - Wheel and sdist package data inclusion: updated `pyproject.toml` to bundle `server/static/**/*`.
  - Added comprehensive server and E2E scenario test suites in `tests/unit/test_server.py` (19 tests) and `tests/unit/test_stage_2_e2e_scenarios.py` (10 real-world end-to-end integration scenarios), verifying clean projects, layer violations, 1,000-module monorepos, invalid configs, drift detection, and test-impact analysis (211 total project tests passing).
  - Hardened Tarjan's Strongly Connected Components algorithm (`find_cycles` in `buttress.domain.graph`) using an explicit iterative call stack, completely eliminating `RecursionError` on deep 1,000+ module monorepo graphs.
  - Enabled ephemeral OS port binding (`port=0`) in `ButtressServer.start` and `allow_reuse_address = True` on `ButtressThreadingServer`, preventing Windows socket port collision issues.

### Fixed
- Fixed GitHub Actions CI test failures on Python 3.10 runners ([#1](https://github.com/v3ravani/buttress/issues/1)):
  - Added conditional fallback to `tomli` for Python < 3.11 in `buttress.configuration.domain` and `buttress.cli.commands.config_cmd`.
  - Resolved `importlib.metadata.packages_distributions` flaw (bpo-46382) on Python 3.10 by augmenting `buttress.analysis.external.get_distribution_map` to discover packages from distribution files and metadata when `top_level.txt` is absent.
  - Verified 100% passing status across all 8 matrix jobs on GitHub Actions run `43811542386` (Python 3.10, 3.11, 3.12, 3.13 on Ubuntu and Windows).

### Verified
- Completed Stage 1 Independent Verification & Release Readiness Audit (`docs/STAGE_1_INDEPENDENT_AUDIT.md`):
  - Verified clean PEP 517 distribution wheel packaging and isolated virtual environment installation.
  - Re-verified all 182 tests across unit, integration, competitor parity, and performance benchmark suites.
  - Formally approved Stage 2 entry gate for UI and frontend visualization.

## [0.1.0a1] - 2026-11-16

### Added
- Completed Milestone 13: Performance, Security Hardening & Competitor Parity Signoff:
  - Implemented comprehensive competitor parity test suite in `tests/unit/test_competitor_parity.py` demonstrating complete feature parity with Import Linter 2.16 and Tach 0.35.3.
  - Implemented large-scale monorepo performance benchmark in `tests/unit/test_large_repo_benchmark.py` validating sub-second BFS shortest path queries, sub-100ms Tarjan SCC cycle detection, and sub-2.0s full contract evaluation across a synthetic 1,000-module graph.
  - Implemented path traversal security verification preventing directory escape vulnerabilities (`SecurityTraversalError`).
  - Achieved 100% verification of all Stage 1 product requirements with 182 automated tests passing.
- Completed Milestone 12: Extensibility & Ecosystem Integrations:
  - Implemented custom contract plugin architecture in `buttress.plugins.manager.PluginManager` discovering third-party contracts advertised through `buttress.contracts` packaging entry points and supporting string-based dynamic class loading.
  - Implemented Pre-commit hook configuration in `.pre-commit-hooks.yaml` and automated installer in `buttress.integrations.pre_commit.install_pre_commit_hook`.
  - Added `buttress install pre-commit` CLI command for one-command `.pre-commit-config.yaml` setup.
  - Implemented GitHub Actions workflow commands and step annotation formatter in `buttress.integrations.github_actions` supporting `::error`, `::warning`, and `::notice` with strict property character escaping.
  - Enabled `--format github` on `buttress check` and in `ReportService` for native CI/CD annotation generation.
  - Implemented configuration migration engine in `buttress.configuration.migration` supporting legacy Import Linter `.importlinter` INI and Tach `tach.toml` conversion to canonical `buttress.toml`.
  - Added `buttress config migrate` CLI command.
  - Implemented decentralized domain configuration engine in `buttress.configuration.domain.DomainConfigDiscovery` supporting `domain.toml` discovery, `module_prefix` namespace translation, and cross-domain policy merging.
  - Implemented console layer hierarchy tree visualizer in `buttress.cli.formatters.console` and added `buttress architecture layers` CLI command.
  - Implemented cross-platform path normalizer and validator in `buttress.utils.path_utils`.
  - Implemented precision LibCST comment extraction with exact column coordinates (`extract_inline_suppressions_libcst`).
  - Implemented dependency deprecation directives (`DeprecatedDependency`) with warnings and removal deadline escalations in `ModulePolicyContract`.
  - Implemented contract conflict detection (`ContractAnalyzer.detect_conflicts`) and dead/ineffective contract analysis (`ContractAnalyzer.detect_ineffective_contracts`).
  - Added unit test suites in `tests/unit/test_plugins_and_integrations.py`, `tests/unit/test_deprecation_and_conflicts.py`, and `tests/unit/test_migration_and_domains.py`.
- Completed Milestone 11: Baseline Drift, VCS Adapter & Test Impact Analysis:
  - Implemented `buttress.infrastructure.vcs.git_adapter.GitAdapter` providing subprocess-backed Git working tree inspection, commit SHA resolution, changed file discovery between revisions, and file-to-module mapping.
  - Implemented `buttress.application.test_impact_service.TestImpactService` computing impacted test suites via transitive dependent reachability on the unified dependency graph.
  - Implemented conservative test selection fallback in `TestImpactService` guaranteeing that changes to project configurations (`buttress.toml`, `pyproject.toml`), fixtures (`conftest.py`), or non-Git environments safely execute all tests.
  - Implemented Pytest integration plugin in `buttress.integrations.pytest_plugin` supporting `--buttress-impact` and `--buttress-base` with dynamic test item filtering via `pytest_collection_modifyitems`.
  - Enhanced `buttress test` and `buttress diff` CLI commands with Git diff inspection and impact diagnostics.
  - Added test suite in `tests/unit/test_vcs_and_test_impact.py` expanding test coverage to 142 passing tests.
- Completed Milestone 10: Caching and Incremental Analysis:
  - Implemented SQLite metadata caching backend in `buttress.infrastructure.cache.sqlite_store.SqliteCacheStore` with WAL mode, parameterized statements, and automatic schema migration.
  - Implemented `buttress.infrastructure.cache.models.CachedFileAnalysis` encapsulating file content hashes, import statement ASTs, public interface symbols, and inline suppressions.
  - Implemented high-level `buttress.infrastructure.cache.manager.CacheManager` coordinating cache hits and invalidations across project analysis passes.
  - Integrated incremental caching into `buttress.analysis.scanner.ProjectScanner` allowing unchanged files to bypass AST parsing and file I/O completely.
  - Connected `buttress cache status`, `buttress cache clear`, and `buttress cache verify` to `CacheManager` inspection primitives.
  - Added unit test suite in `tests/unit/test_caching.py` bringing the automated test suite to 133 passing tests.
- Completed Milestone 9: CLI Commands Surface & Public Python API:
  - Implemented the full suite of 17 Click-based commands under `buttress.cli.commands`:
    - `buttress init`: Project initialization, automated source root and package detection, configuration templates (`default`, `layered`, `empty`).
    - `buttress configure`: Interactive and non-interactive module boundary inspection and configuration.
    - `buttress scan`: Source discovery, import parsing, graph construction metrics and JSON output.
    - `buttress check`: Architectural enforcement engine across all contracts and module policies, baseline filtering, multi-format output (terminal, text, json, sarif), and failure thresholds.
    - `buttress explain`: Precise BFS import chain diagnostics with exact file/line coordinates and incoming/outgoing relationship queries.
    - `buttress report`: Detailed per-module dependency and usage reports with transitive closures.
    - `buttress map`: Machine-readable structured JSON dependency maps with directional filtering (`dependencies`, `dependents`, `both`).
    - `buttress graph`: Visual architecture diagram exports in Graphviz DOT (`--format dot`), Mermaid (`--format mermaid`), and JSON (`--format json`).
    - `buttress sync`: Automated dependency synchronization with dry-run diff preview and atomic configuration file updates.
    - `buttress check-external`: Third-party external package validation against declared project dependencies.
    - `buttress baseline`: Existing violation management with `create`, `update`, `diff`, and `inspect` subcommands.
    - `buttress test`: Test impact analysis identifying affected pytest test files with conservative dependency closures.
    - `buttress deadcode`: Unreferenced module and dead-code candidate discovery (`deadcode scan`).
    - `buttress config`: Configuration utilities with `validate`, `show`, and `schema` subcommands.
    - `buttress diff` & `buttress architecture diff`: Cross-revision architectural drift analysis.
    - `buttress cache`: Metadata cache management with `status`, `clear`, and `verify` subcommands.
    - `buttress doctor`: Comprehensive environment diagnostics verifying Python version, runtime, Grimp backend, configuration, Git, Pytest, and cache permissions.
  - Implemented full Public Python API facade under `buttress.api`:
    - `Project`: Object-oriented project handle supporting `.open()`, `.scan()`, `.check()`, and `.sync()`.
    - High-level standalone functions: `check_project()`, `scan_project()`, `build_dependency_graph()`, `evaluate_contracts()`, `generate_baseline()`, `compare_baseline()`, `synchronize_dependencies()`, `check_external_dependencies()`.
    - Re-exported domain models, contract entities, and exception hierarchy.
  - Standardized deterministic exit codes conforming to CLI.md Section 23 (0: pass, 1: violations, 2: usage error, 3: config error, 4: analysis error, 5: operational error).
  - Expanded automated unit and functional test suite to 127 passing tests across `tests/unit/`.
- Completed Milestone 7 & 8: Application Services, Synchronization & Multi-Format Diagnostics:
  - Implemented `buttress.application.analysis_service.AnalysisService` orchestrating source scanning, module graph building, and third-party external package verification (`check_external_dependencies`).
  - Implemented `buttress.application.contract_service.ContractService` orchestrating contract generation from configuration declarations, module policy contract integration, and suppression-aware evaluation (`evaluate_all`).
  - Implemented `buttress.application.baseline_service.BaselineService` managing baseline snapshot loading, atomic JSON persistence, and baseline drift comparison (`compare_findings`).
  - Implemented `buttress.application.sync_service.SyncService` computing actual source code dependencies per module and atomically updating `buttress.toml` or `pyproject.toml` via `tomli_w`.
  - Implemented `buttress.application.report_service.ReportService` rendering Rich terminal reports with remediation guidance, grep/flake8-compatible plain text, SARIF 2.1.0, JSON reports, DOT diagrams, Mermaid flowcharts, dependency maps (`buttress map`), and relationship explanations (`buttress explain`).
  - Expanded automated unit test suite to 97 passing tests across `tests/unit/`.
- Completed Milestone 5: Import Linter Contract Parity:
  - Implemented `buttress.contracts.forbidden.ForbiddenContract` supporting direct and indirect reachability checks, `allow_indirect` option, pattern-based ignore rules (`ignore_imports`), and unmatched ignore detection.
  - Implemented `buttress.contracts.protected.ProtectedContract` safeguarding internal packages from unauthorized external consumers while allowing internal package cohesion and authorized importers.
  - Implemented `buttress.contracts.layers.LayersContract` enforcing downward-only architectural dependency flow with support for package containers, optional layers, exhaustive layer validation, composite sibling layers, upward import violations, and sibling import violations.
  - Implemented `buttress.contracts.independence.IndependenceContract` ensuring zero direct or indirect coupling between pairwise distinct modules or module groups.
  - Implemented `buttress.contracts.acyclic_siblings.AcyclicSiblingsContract` detecting circular dependencies between direct subpackages of a parent package using collapsed Tarjan SCC cycle detection.
  - Implemented shared contract evaluator base infrastructure and ignore rule matching in `buttress.contracts.base` (`IgnoreRule`, `expand_module_patterns`, `create_unmatched_ignore_findings`).
- Completed Milestone 6: Tach Module and Policy Parity:
  - Implemented `buttress.contracts.module_policy.ModulePolicyContract` enforcing explicit module boundary declarations (`depends_on`), explicitly prohibited dependencies (`cannot_depend_on`), prohibition precedence, module visibility rules (`visibility`), and utility / unchecked module semantics.
  - Implemented `buttress.contracts.public_interface.PublicInterfaceContract` enforcing encapsulation boundaries and restricting external consumers to declared public interface symbols and package roots (`exclusive` interfaces).
  - Implemented central contract evaluator registry and dynamic factory in `buttress.contracts.registry.ContractRegistry`.
  - Expanded automated unit test suite to 83 passing tests across `tests/unit/`.
- Completed Milestone 3: Import Discovery and Analysis Engine:
  - Implemented Python source file inventory discovery in `buttress.analysis.discovery.SourceInventoryScanner` with gitignore pathspec filtering, `.py` and `.pyi` detection, and chunked SHA-256 file hashing.
  - Implemented multi-pass AST-based import extractor in `buttress.analysis.extractor.ImportExtractorVisitor` capturing direct imports, from-imports, relative imports, aliases, `if TYPE_CHECKING:` guards, dynamic imports (`importlib.import_module`, `__import__`), and conditional environment guards.
  - Implemented tokenizer-based inline comment extractor capturing `# buttress: ignore` and `# buttress: ignore[RuleName]` directives with exact line and column coordinates.
  - Implemented public interface and symbol exposure analysis in `buttress.analysis.interfaces.extract_public_interface` extracting `__all__` lists and public non-underscore symbols.
  - Implemented Python standard library classifier in `buttress.analysis.stdlib.is_stdlib_module` backed by `sys.stdlib_module_names`.
  - Implemented external third-party dependency resolver in `buttress.analysis.external.ExternalDependencyResolver` mapping imported package roots to PyPI distribution names via `importlib.metadata`.
  - Implemented relative import resolution with out-of-bounds traversal validation (`InvalidRelativeImportError`) and submodule symbol elevation in `buttress.analysis.resolver.ImportResolver`.
  - Implemented high-level project scanner orchestrator in `buttress.analysis.scanner.ProjectScanner` producing `ScanResult`.
  - Implemented Grimp infrastructure adapter in `buttress.infrastructure.grimp_adapter.GrimpAdapter` wrapping Grimp 3.20 import graph construction.
- Completed Milestone 4: Unified Dependency Graph Engine & Exporters:
  - Implemented immutable `DependencyGraph` with forward and reverse adjacency indices, direct dependency/dependent queries, transitive closure queries, BFS shortest-path import chain finding, depth-bounded all-chains finding, and Tarjan's Strongly Connected Components (SCC) elementary cycle detection.
  - Implemented Graphviz DOT format exporter in `buttress.infrastructure.exporters.dot.export_graphviz_dot`.
  - Implemented Mermaid flowchart diagram exporter in `buttress.infrastructure.exporters.mermaid.export_mermaid`.
  - Implemented machine-readable JSON graph and finding report exporter in `buttress.infrastructure.exporters.json_export`.
  - Implemented OASIS SARIF 2.1.0 static analysis report exporter in `buttress.infrastructure.exporters.sarif.export_sarif` with code flow import chains and rule metadata.
  - Expanded automated unit test suite to 70 passing tests across `tests/unit/`.
- Completed Milestone 2: Configuration and Project Discovery:
  - Implemented standalone `buttress.toml` and `pyproject.toml` (`[tool.buttress]`) configuration loading in `buttress.configuration.loader`.
  - Implemented configuration discovery upward walker (`buttress.configuration.discovery.find_config_file`) and project root / source root auto-discovery (`discover_source_roots` supporting `src/` and flat package layouts).
  - Implemented automatic top-level package discovery (`discover_project_packages`).
  - Implemented strongly typed Pydantic V2 configuration models in `buttress.configuration.models`: `ButtressConfig`, `ModuleConfig`, `ForbiddenContractConfig`, `ProtectedContractConfig`, `LayersContractConfig`, `IndependenceContractConfig`, `AcyclicSiblingsContractConfig`.
  - Implemented deep semantic configuration validator (`buttress.configuration.validator.validate_configuration_semantics`), preventing duplicate contract names, unknown contract types, insufficient layer counts (<2), duplicate layer names, and conflicting `depends_on` vs `cannot_depend_on` definitions.
  - Implemented recursive configuration includes (`includes = [...]`) and environment profile overrides (`[profiles.<name>]`).
  - Implemented 5-tier configuration precedence resolver in `buttress.configuration.precedence.resolve_project_configuration`.
  - Implemented official JSON Schema generation and export in `buttress.configuration.schema` for IDE autocomplete.
  - Added 18 unit tests in `tests/unit/test_configuration.py` bringing the test suite to 53 passing tests.
- Completed Milestone 1: Repository and Application Foundation:
  - Configured modern PEP 517/518/621 packaging via `pyproject.toml` with setuptools backend, defining core dependencies (`click`, `rich`, `pydantic`, `grimp`, `libcst`, `tomli-w`, `pathspec`, `networkx`) and development dependencies.
  - Established clean hexagonal package layout under `src/buttress/` (`py.typed`, `version.py`, `__main__.py`, `__init__.py`).
  - Implemented domain exception hierarchy in `buttress.domain.exceptions` categorized by error codes (`CFG_xxx`, `SRC_xxx`, `RES_xxx`, `GRP_xxx`, `CTR_xxx`, `INF_xxx`) with resource context and actionable remediation advice.
  - Implemented core domain models in `buttress.domain.module`: `SourceLocation`, `ModuleId` (with parent/root navigation, subpackage checking, and glob/wildcard pattern matching), `SourceFile`, `Module`, `SourceRoot`, `WorkspaceId`, and `Project`.
  - Implemented import extraction domain representations in `buttress.domain.import_statement`: `ImportKind` (DIRECT, FROM, RELATIVE, DYNAMIC, TYPE_CHECKING, LAZY, CONDITIONAL) and `ImportStatement`.
  - Implemented normalized finding and deterministic SHA-256 fingerprinting in `buttress.domain.finding`: `Severity` and `Finding`.
  - Implemented contract and modular policy domain abstractions: `BaseContract`, `ContractResult`, `EvaluationSummary` in `buttress.domain.contract`, and `ModulePolicy` (Tach `depends_on`, `cannot_depend_on`, and `visibility`) in `buttress.domain.policy`.
  - Implemented suppression and baseline models in `buttress.domain.suppression` (`SuppressionManager`, `Suppression`) and `buttress.domain.baseline` (`Baseline`, `BaselineEntry`, `BaselineComparisonResult` for gradual adoption and drift detection).
  - Implemented pure in-memory unified dependency graph engine in `buttress.domain.graph`: `DependencyGraph`, `DependencyEdge`, `ImportSite` supporting bidirectional adjacency, transitive closures, BFS shortest-path import chains, and Tarjan's Strongly Connected Components (SCC) elementary cycle detection.
  - Implemented application execution context in `buttress.application.context` (`ApplicationContext`).
  - Implemented root Click CLI entrypoint in `buttress.cli.entrypoint` with global options (`--config`, `--root`, `--verbose`, `--quiet`, `--no-cache`, `--cache-dir`, `--version`) and structured console error formatting.
  - Implemented initial Pytest integration plugin in `buttress.integrations.pytest_plugin` registering `--buttress-impact`.
  - Created GitHub Actions CI matrix workflow in `.github/workflows/ci.yml` testing against Python 3.10–3.13 on Linux and Windows.
  - Created 35 unit tests across `tests/unit/` verifying all models, graph algorithms, exception formatting, CLI flags, and internal architectural boundary decoupling.
- Completed comprehensive architectural and product documentation review covering 13 specifications in `docs/`:
  - Product rules and engineering discipline (`docs/RULES.MD`).
  - High-level system overview and two-stage roadmap (`docs/OVERVIEW.md`).
  - Complete feature specification across 27 sections (`docs/FEATURES.md`).
  - Detailed competitor parity analysis covering Import Linter 2.16 and Tach 0.35.3 (`docs/COMPETITOR_FEATURE_PARITY.md`).
  - Six-layer hexagonal architecture specification (`docs/ARCHITECTURE.md`).
  - Import discovery and source resolution algorithms (`docs/IMPORT_DISCOVERY.md`).
  - Contract semantics for Forbidden, Protected, Layers, Independence, Acyclic Siblings, and Tach module policies (`docs/CONTRACTS.md`).
  - Configuration schema, precedence, parsing, and migration rules (`docs/CONFIGURATION.md`).
  - CLI specification with 17 commands, options, and exit codes (`docs/CLI.md`).
  - Public Python API design (`docs/API.md`).
  - Pytest, pre-commit, and CI/CD integration designs (`docs/INTEGRATIONS.md`).
  - Testing strategy, test pyramid, and quality standards (`docs/TESTING_&_QUALITY.md`).
  - Development roadmap from Milestone 0 through Milestone 13 and Stage 2 (`docs/ROADMAP_&_RELEASES.md`).
- Authored master engineering execution plan (`docs/IMPLEMENTATION_PLAN.md`) with 23 mandatory sections including architectural decision records (ADRs), risk register, and milestone acceptance criteria.
- Authored live implementation and feature tracking inventory (`docs/IMPLEMENTATION_STATUS.md`) cataloging 140+ discrete capabilities across Import Linter parity, Tach parity, community requests, Buttress extensions, and Stage 2 features.
- Initialized changelog adhering strictly to Keep a Changelog and Semantic Versioning standards.

### Changed
- Verified Git remote connection to `https://github.com/v3ravani/buttress.git` on branch `main` with authenticated credentials.
