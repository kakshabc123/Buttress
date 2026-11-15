# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Added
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
