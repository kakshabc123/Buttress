# Buttress — Complete Features and Usage Guide

> **Enterprise-Grade Python Architecture Analysis, Enforcement, and Auto-Remediation Platform**  
> *Version:* `0.2.0a1` | *Python Compatibility:* `>= 3.10` | *License:* `Apache-2.0`

---

## Table of Contents

1. [Project Overview & Architectural Design](#1-project-overview--architectural-design)
   - [System Architecture (7-Layer Model)](#system-architecture-7-layer-model)
   - [Source Code Organization & Directory Structure](#source-code-organization--directory-structure)
2. [Installation & Setup](#2-installation--setup)
   - [Prerequisites](#prerequisites)
   - [Installation Methods](#installation-methods)
   - [Verification](#verification)
3. [Configuration Reference](#3-configuration-reference)
   - [Configuration Discovery & Order of Precedence](#configuration-discovery--order-of-precedence)
   - [Full `buttress.toml` Configuration Schema](#full-buttress-toml-configuration-schema)
   - [`pyproject.toml` Alternative Configuration](#pyproject-toml-alternative-configuration)
   - [Environment Profiles & Multi-Configuration Includes](#environment-profiles--multi-configuration-includes)
   - [Monorepository Workspaces Configuration](#monorepository-workspaces-configuration)
4. [Architectural Contracts Reference](#4-architectural-contracts-reference)
   - [1. Forbidden Dependencies (`forbidden`)](#1-forbidden-dependencies-forbidden)
   - [2. Protected Packages (`protected`)](#2-protected-packages-protected)
   - [3. Layered Architecture (`layers`)](#3-layered-architecture-layers)
   - [4. Mutual Independence (`independence`)](#4-mutual-independence-independence)
   - [5. Acyclic Siblings (`acyclic_siblings`)](#5-acyclic-siblings-acyclic_siblings)
   - [6. Module Boundary Policies (`module_policy`)](#6-module-boundary-policies-module_policy)
   - [7. Public Interface Surface (`public_interface`)](#7-public-interface-surface-public_interface)
   - [Common Contract Parameters & Ignored Imports](#common-contract-parameters--ignored-imports)
5. [Custom Contracts & Plugin Architecture](#5-custom-contracts--plugin-architecture)
   - [Plugin Loading Mechanisms](#plugin-loading-mechanisms)
   - [The `ContractBase` Subclassing Model](#the-contractbase-subclassing-model)
   - [Dynamic Schema Introspection](#dynamic-schema-introspection)
   - [Authoring Custom Contract Plugins (Tutorial & Examples)](#authoring-custom-contract-plugins-tutorial--examples)
   - [Registering Custom Remediation Rules](#registering-custom-remediation-rules)
6. [One-Click Architecture Auto-Remediation Engine](#6-one-click-architecture-auto-remediation-engine)
   - [Lifecycle of a Remediation](#lifecycle-of-a-remediation)
   - [Fixability & Safety Classifications](#fixability--safety-classifications)
   - [The 6 Built-in Remediation Rules](#the-6-built-in-remediation-rules)
   - [Atomic Transactions, Conflict Detection & Rollback](#atomic-transactions-conflict-detection--rollback)
   - [Using Auto-Remediation via CLI](#using-auto-remediation-via-cli)
7. [Comprehensive CLI Command Reference](#7-comprehensive-cli-command-reference)
   - [Global Options & Exit Code Standards](#global-options--exit-code-standards)
   - [Command Index & Usage Syntax](#command-index--usage-syntax)
8. [Python SDK Reference](#8-python-sdk-reference)
   - [High-Level Functional API](#high-level-functional-api)
   - [The `Project` Class](#the-project-class)
   - [Domain Entities & Graph Models](#domain-entities--graph-models)
   - [Programmatic Remediation API](#programmatic-remediation-api)
9. [REST API Endpoints Reference](#9-rest-api-endpoints-reference)
   - [Server Lifecycle & Authentication](#server-lifecycle--authentication)
   - [Endpoint Matrix (All 27 API Routes)](#endpoint-matrix-all-27-api-routes)
   - [Request & Response Payloads with Examples](#request--response-payloads-with-examples)
10. [Visual Web UI Platform Guide](#10-visual-web-ui-platform-guide)
    - [Starting the Visual Server](#starting-the-visual-server)
    - [Application Layout & State Management](#application-layout--state-management)
    - [Walkthrough of all 11 Web Views](#walkthrough-of-all-11-web-views)
11. [CI/CD & Tooling Integrations](#11-cicd--tooling-integrations)
    - [Pytest Plugin (`pytest-buttress`)](#pytest-plugin-pytest-buttress)
    - [Git Pre-Commit Hook Integration](#git-pre-commit-hook-integration)
    - [GitHub Actions Workflow](#github-actions-workflow)
12. [Known Boundaries & Unsupported Functionality](#12-known-boundaries--unsupported-functionality)

---

## 1. Project Overview & Architectural Design

Buttress is a static architecture analysis, contract enforcement, and automated code repair platform for Python codebases. It combines the declarative contract paradigms of tools like Import-Linter with the fine-grained module boundary policies of Tach, and adds an AST-based transformation engine capable of safely repairing architectural violations without corrupting source code.

### System Architecture (7-Layer Model)

Buttress strictly enforces a 7-layer unidirectional architecture. Lower layers never depend on or import from higher layers:

```
┌────────────────────────────────────────────────────────────────────────┐
│ Layer 1: Interfaces (CLI, REST API Handlers, Web UI Static Assets, Pytest)│
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│ Layer 2: Application Services                                          │
│   (AnalysisService, ContractService, BaselineService, SyncService,     │
│    ReportService, TestImpactService, RemediationService)               │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│ Layer 3: Contracts & Policy Engine (Built-ins, Plugin Loader, Registry)│
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│ Layer 4: Auto-Remediation Engine                                       │
│   (AST Symbol Tracker, LibCST Transformers, Conflict Resolver, Verifier)│
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│ Layer 5: Static Analysis & Graph Engine                                │
│   (Scanner, CST Extractor, Module Resolver, DependencyGraph, Caching)  │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│ Layer 6: Domain Core                                                   │
│   (Project, Module, Finding, DependencyEdge, Baseline, Suppression)    │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
┌───────────────────────────────────▼────────────────────────────────────┐
│ Layer 7: Configuration & Infrastructure (Pydantic Models, Atomic Writes)│
└────────────────────────────────────────────────────────────────────────┘
```

### Source Code Organization & Directory Structure

```text
src/buttress/
├── __init__.py                 # Root package exports (domain entities, Project, plugins)
├── __main__.py                 # python -m buttress entrypoint
├── version.py                  # Package semantic versioning (__version__, VERSION)
├── analysis/                   # Layer 5: Source scanning, import extraction, resolution
│   ├── discovery.py            # Package root and filesystem module discovery
│   ├── external.py             # Third-party package boundary inspection
│   ├── extractor.py            # LibCST visitor for AST import statement extraction
│   ├── interfaces.py           # Scanner and resolver interface protocols
│   ├── manifest_parser.py      # Dependency manifest parsing (pyproject.toml, requirements.txt)
│   ├── resolver.py             # Relative/absolute module import resolution engine
│   ├── scanner.py              # Parallel source scanner and caching coordinator
│   └── stdlib.py               # Python standard library module catalog (Python 3.10-3.14)
├── api/                        # Layer 1 & 2: Public programmatic Python SDK
│   ├── analysis.py             # High-level scan_project, build_dependency_graph
│   ├── baselines.py            # High-level generate_baseline, compare_baseline
│   ├── contracts.py            # High-level check_project, evaluate_contracts
│   ├── project.py              # The primary stateful Project container class
│   └── synchronization.py      # High-level synchronize_dependencies
├── application/                # Layer 2: Domain orchestration services
│   ├── analysis_service.py     # Graph construction and external dependency checks
│   ├── baseline_service.py     # Baseline creation, comparison, and fingerprinting
│   ├── context.py              # ApplicationContext runtime state container
│   ├── contract_service.py     # Contract instantiation, evaluation, and aggregation
│   ├── report_service.py       # Exporter coordinator (JSON, SARIF, Markdown, CSV, HTML)
│   ├── sync_service.py         # Automatic policy synchronization service
│   └── test_impact_service.py  # VCS-aware test impact analysis service
├── cli/                        # Layer 1: Click-based terminal CLI
│   ├── entrypoint.py           # Root CLI group, exit code mapping, global options
│   └── commands/               # Modular command implementations (23 commands/groups)
├── configuration/              # Layer 7: Pydantic configuration schemas & loaders
│   ├── discovery.py            # Config file search (buttress.toml, pyproject.toml)
│   ├── loader.py               # TOML parsing, profile inheritance, file inclusion
│   ├── models.py               # Pydantic v2 schemas for all contracts and settings
│   └── validator.py            # Semantic configuration integrity validator
├── contracts/                  # Layer 3: Architectural contract implementations
│   ├── acyclic_siblings.py     # Acyclic siblings contract
│   ├── analyzer.py             # Contract contradiction and dead rule detection
│   ├── base.py                 # ContractBase, IgnoreRule, glob pattern expansion
│   ├── forbidden.py            # Forbidden dependencies contract
│   ├── independence.py         # Mutual independence contract
│   ├── layers.py               # Layered architecture (single and multi-dimensional)
│   ├── module_policy.py        # Explicit Tach-compatible boundary policy contract
│   ├── protected.py            # Protected internal package access contract
│   ├── public_interface.py     # Public interface export contract
│   └── registry.py             # ContractRegistry, introspected ContractMetadata
├── domain/                     # Layer 6: Pure domain entities and graph abstractions
│   ├── baseline.py             # Baseline entity and comparison models
│   ├── contract.py             # BaseContract abstract protocol, ContractResult
│   ├── exceptions.py           # Typed domain exceptions and error code catalog
│   ├── finding.py              # Finding entity, Severity enum, fingerprinting
│   ├── graph.py                # DependencyGraph (NetworkX-backed Directed Graph)
│   ├── import_statement.py     # ImportStatement, ImportKind, ImportSite
│   ├── module.py               # Module, ModuleId, SourceFile, SourceLocation
│   ├── policy.py               # ModulePolicy, DeprecatedDependency
│   └── suppression.py          # Inline suppression comments (# buttress: ignore)
├── infrastructure/             # Layer 7: File I/O, caching, and VCS adapters
│   ├── cache.py                # Hash-based incremental AST and graph disk cache
│   ├── exporters/              # Format exporters (JSON, SARIF, Markdown, CSV, HTML)
│   ├── grimp_adapter.py        # Adapter layer for Grimp graph integration
│   └── vcs.py                  # Git repository inspector and diff extractor
├── integrations/               # Layer 1: Third-party ecosystem integrations
│   └── pytest_plugin.py        # Pytest plugin (--buttress)
├── plugins/                    # Layer 3: Custom contract and remediation rule loader
│   ├── loader.py               # Dynamic file/module plugin loader with traversal checks
│   └── manager.py              # Plugin lifecycle and hook manager
├── remediation/                # Layer 4: One-Click Architecture Auto-Remediation Engine
│   ├── conflicts.py            # AST edit overlap and conflicting rule detection
│   ├── diff.py                 # Unified diff generation and coloring
│   ├── models.py               # RemediationPlan, RemediationProposal, FileEdit
│   ├── service.py              # RemediationService application orchestrator
│   ├── transaction.py          # Atomic file editing, backup directory, rollback
│   ├── transformer.py          # LibCST transformation pipeline and CST formatting
│   ├── verifier.py             # Post-fix verification engine (re-scans modified code)
│   └── rules/                  # AST transformation rules
│       ├── ast_utils.py        # CST search and insertion helpers
│       ├── base.py             # BaseRemediationRule abstract class
│       ├── registry.py         # RemediationRuleRegistry
│       └── builtin/            # 6 built-in production remediation rules
├── server/                     # Layer 1: Local HTTP visual web server & REST API
│   ├── router.py               # Zero-dependency HTTP router and request/response
│   ├── security.py             # Path traversal and host binding protections
│   ├── server.py               # Multi-threaded HTTPServer lifecycle manager
│   ├── api/                    # REST API handlers (/api/v1/...)
│   └── static/                 # Embedded visual web UI (HTML, CSS, Vanilla JS)
└── utils/                      # Layer 7: Shared utilities
    ├── atomic_write.py         # Inter-process transactional atomic file writes
    └── path_utils.py           # Path normalization and cross-platform globbing
```

---

## 2. Installation & Setup

### Prerequisites

- **Python:** `3.10`, `3.11`, `3.12`, `3.13`, or `3.14`
- **Operating Systems:** Linux, macOS, Windows (cross-platform path normalization included)
- **Core Dependencies:**
  - `click >= 8.1.0` (CLI parsing)
  - `rich >= 13.0.0` (Terminal formatting and tables)
  - `pydantic >= 2.5.0` (Configuration validation)
  - `grimp >= 3.2.0` (Dependency graph engine)
  - `libcst >= 1.1.0` (Concrete Syntax Tree parsing and AST rewriting)
  - `networkx >= 3.0` (Cycle detection and topological analysis)
  - `tomli-w >= 1.0.0` (Atomic TOML writing)
  - `pathspec >= 0.11.0` (Gitignore-compatible path matching)

### Installation Methods

#### Standard Installation from Source or Git
```bash
git clone https://github.com/virajravani/buttress.git
cd buttress
pip install -e .
```

#### Verification
Confirm the CLI is correctly installed and accessible:
```bash
buttress --version
# Output: buttress version 0.2.0a1
```

Run the built-in system diagnostics tool:
```bash
buttress doctor
```

---

## 3. Configuration Reference

### Configuration Discovery & Order of Precedence

When executing commands, Buttress locates project configuration in the following order:
1. Explicit CLI argument: `-c / --config <path>`
2. `buttress.toml` in the project root directory
3. `pyproject.toml` containing a `[tool.buttress]` table
4. If no configuration file is found, Buttress uses safe defaults and automatically detects Python source packages under `src/` or the current directory.

### Full `buttress.toml` Configuration Schema

Below is an annotated, production-grade `buttress.toml` demonstrating all configuration fields:

```toml
# ==============================================================================
# BUTTRESS ARCHITECTURAL CONFIGURATION
# ==============================================================================

# Directories containing Python packages (relative to project root)
source_roots = ["src"]

# Top-level Python packages that belong to this project
project_packages = ["myapp"]

# Files and directories excluded from scanning and analysis (glob patterns)
exclude_patterns = [
    "tests/**",
    ".*/**",
    "build/**",
    "dist/**",
    "__pycache__/**",
    "*.egg-info/**"
]

# Include imports guarded by 'if TYPE_CHECKING:' blocks (default: true)
include_type_checking = true

# Include external third-party dependencies in graph and rules (default: false)
include_external = false

# Strict mode: fails if an import cannot be resolved to a known module (default: true)
strict = true

# Treat warnings as non-zero exit code failures in CI (default: false)
treat_warnings_as_errors = false

# Custom directory for incremental caching (default: .buttress/cache)
cache_dir = ".buttress/cache"

# Custom path to baseline violations file (default: buttress.baseline.json)
baseline_file = "buttress.baseline.json"

# Custom contract plugins to load (files or installed modules)
plugins = [
    "examples/plugins/naming_convention.py"
]

# Additional configuration files to merge
includes = []

# ==============================================================================
# ARCHITECTURAL CONTRACTS
# ==============================================================================

[[contracts]]
name = "Presentation Cannot Import Database"
type = "forbidden"
severity = "error"
source_modules = ["myapp.presentation", "myapp.api"]
forbidden_modules = ["myapp.data", "myapp.database"]
allow_indirect = false
as_packages = true
guidance = "Route data access through application service interfaces."
ignore_imports = [
    "myapp.presentation.helpers -> myapp.data.types"
]

[[contracts]]
name = "Core Layering Flow"
type = "layers"
severity = "error"
containers = ["myapp"]
layers = [
    "presentation",
    "services",
    "domain",
    "data"
]
closed = false
exhaustive = false

[[contracts]]
name = "Protected Security Core"
type = "protected"
severity = "error"
packages = ["myapp.security.internal"]
allowed_importers = ["myapp.security.facade", "myapp.main"]

[[contracts]]
name = "Domain Module Independence"
type = "independence"
severity = "error"
modules = [
    "myapp.billing",
    "myapp.shipping",
    "myapp.inventory"
]

[[contracts]]
name = "Acyclic Domain Packages"
type = "acyclic_siblings"
severity = "error"
parent_package = "myapp.domain"
recursive = true

[[contracts]]
name = "Strict Service API Export"
type = "public_interface"
severity = "error"
module_path = "myapp.services.user_service"
public_interface = ["UserService", "UserDTO", "authenticate_user"]
exclusive = true

# ==============================================================================
# EXPLICIT MODULE BOUNDARIES (TACH PARITY)
# ==============================================================================

[[modules]]
path = "myapp.domain"
depends_on = ["myapp.common"]
cannot_depend_on = ["myapp.data", "myapp.presentation"]
visibility = ["*"]
is_utility = false
is_unchecked = false

[[modules]]
path = "myapp.common"
depends_on = []
cannot_depend_on = ["myapp.domain", "myapp.services"]
visibility = ["*"]
is_utility = true

# ==============================================================================
# ENVIRONMENT PROFILES
# ==============================================================================

[profiles.ci]
treat_warnings_as_errors = true
strict = true

[profiles.dev]
treat_warnings_as_errors = false
strict = false
```

### `pyproject.toml` Alternative Configuration

Buttress supports running entirely out of `pyproject.toml` under `[tool.buttress]`:

```toml
[tool.buttress]
source_roots = ["src"]
project_packages = ["myapp"]
strict = true

[[tool.buttress.contracts]]
name = "Enforce Layer Hierarchy"
type = "layers"
containers = ["myapp"]
layers = ["api", "core", "db"]
```

### Monorepository Workspaces Configuration

For monorepositories containing multiple decoupled applications or services:

```toml
[[workspaces]]
name = "billing-service"
path = "services/billing"
packages = ["billing"]
source_roots = ["services/billing/src"]

[[workspaces]]
name = "auth-service"
path = "services/auth"
packages = ["auth"]
source_roots = ["services/auth/src"]
```

---

## 4. Architectural Contracts Reference

Buttress includes 7 built-in contract evaluators implementing distinct architectural rules:

### 1. Forbidden Dependencies (`forbidden`)

Prohibits dependencies originating in `source_modules` from importing modules within `forbidden_modules`.

- **Configuration Fields:**
  - `source_modules` (`list[str]`, required): List of source modules or glob patterns.
  - `forbidden_modules` (`list[str]`, required): List of prohibited target modules.
  - `allow_indirect` (`bool`, optional, default `false`): When `false`, prohibits both direct imports and transitive import chains. When `true`, allows indirect dependencies as long as direct imports do not exist.
  - `as_packages` (`bool`, optional, default `true`): When `true`, automatically treats modules as packages, matching all nested submodules.

### 2. Protected Packages (`protected`)

Ensures that internal or sensitive packages can only be imported by an explicit allowlist of authorized callers.

- **Configuration Fields:**
  - `packages` (`list[str]`, required): List of protected package roots.
  - `allowed_importers` (`list[str]`, required): List of authorized modules or packages permitted to import from the protected packages. All other modules in the codebase are prohibited.

### 3. Layered Architecture (`layers`)

Enforces strict unidirectional downward architecture flow across declared layers. Modules in higher layers may import lower layers, but lower layers may never import upper layers.

- **Configuration Fields:**
  - `layers` (`list[str | list[str]]`, required): Ordered list of layers from top to bottom. Sibling submodules in the same layer can be grouped as a sub-list (e.g. `["web", ["billing", "auth"], "db"]`).
  - `containers` (`list[str]`, optional): Parent package roots inside which the layers apply.
  - `closed` (`bool`, optional, default `false`): When `true`, enforces strict closed layers where a layer may only import the immediately adjacent layer below it (no skipping layers).
  - `exhaustive` (`bool`, optional, default `false`): When `true`, every submodule located inside `containers` must belong to a declared layer.
  - `exhaustive_ignores` (`list[str]`, optional): Modules exempted from exhaustive verification.
  - `dimensions` (`list[DimensionConfig]`, optional): Enables multi-dimensional layering (e.g. orthogonal horizontal technical layers and vertical domain slices).

### 4. Mutual Independence (`independence`)

Enforces total isolation across a set of peer modules or domains. No module in the group may import any other module in the group in either direction.

- **Configuration Fields:**
  - `modules` (`list[str]`, required): List of mutually isolated modules or packages.

### 5. Acyclic Siblings (`acyclic_siblings`)

Asserts the complete absence of circular dependencies among peer subpackages sharing a common parent root.

- **Configuration Fields:**
  - `parent_package` (`str`, required): The parent package root.
  - `recursive` (`bool`, optional, default `true`): Evaluates cycles across all nested child package depths under the parent.
  - `max_depth` (`int`, optional, default `None`): Optional maximum nesting depth to inspect.

### 6. Module Boundary Policies (`module_policy`)

Enforces explicit, Tach-compatible module boundaries, depends-on allowlists, cannot-depend-on denylists, and visibility declarations.

- **Configuration Fields:**
  - `policies` (`list[ModuleConfig]`): List of module policy objects, each specifying:
    - `path`: Target module path.
    - `depends_on`: Modules this module is explicitly allowed to import.
    - `cannot_depend_on`: Modules explicitly forbidden.
    - `visibility`: Modules allowed to import this module (default: `["*"]`).
    - `is_utility`: If `true`, any module may import it, but it cannot import project modules.
    - `is_unchecked`: If `true`, exempt from boundary checking.

### 7. Public Interface Surface (`public_interface`)

Restricts cross-module imports to symbols explicitly exported in a module's public interface or `__all__`.

- **Configuration Fields:**
  - `module_path` (`str`, required): The target module or package.
  - `public_interface` (`list[str]`, required): List of exported symbol names or submodules.
  - `exclusive` (`bool`, optional, default `true`): Disallows importing any symbol or submodule not explicitly declared in `public_interface`.

### Common Contract Parameters & Ignored Imports

Every contract type inherits the following common configuration options:
- `name` (`str`, required): Unique human-readable rule name.
- `severity` (`str`, optional, default `"error"`): Severity level: `"error"` or `"warning"`.
- `guidance` (`str`, optional): Actionable instruction displayed to the developer when a violation occurs.
- `rationale` (`str`, optional): Architectural reason for the rule.
- `team_owner` (`str`, optional): Owning team for notifications and reports.
- `ignore_imports` (`list[str]`, optional): Specific dependency edges to ignore within this contract, written as `"source -> target"` or `"source"` (e.g. `"myapp.web.views -> myapp.db.models"`).
- `unmatched_ignore_severity` (`str`, optional, default `"warning"`): Severity reported if an ignore rule is no longer active in the codebase.

---

## 5. Custom Contracts & Plugin Architecture

Buttress includes a custom contract and plugin architecture allowing organizations to define bespoke architectural evaluators.

### Plugin Loading Mechanisms

Plugins can be loaded through three distinct mechanisms:

1. **Local Python Files:** Defined in `buttress.toml` using relative paths:
   ```toml
   plugins = ["plugins/custom_rules.py"]
   ```
   *Security Note:* Buttress validates all file paths against project root boundaries to prevent path traversal exploits.
2. **Installed Python Modules:** Dotted module path of an installed package:
   ```toml
   plugins = ["my_company_lints.contracts"]
   ```
3. **Python Entry Points:** Registered in `pyproject.toml` under the `buttress.contracts` group:
   ```toml
   [project.entry-points."buttress.contracts"]
   custom_rule = "my_package.rules:MyCustomContract"
   ```

### The `ContractBase` Subclassing Model

To implement a custom contract, subclass `buttress.contracts.base.ContractBase` and implement the `evaluate()` method:

```python
from __future__ import annotations
from typing import Any
from buttress.contracts.base import ContractBase, ContractResult
from buttress.domain.finding import Finding, Severity
from buttress.domain.graph import DependencyGraph

class MaxDependenciesContract(ContractBase):
    """Enforces an upper limit on direct dependencies (efferent coupling Ce) per module."""

    contract_type = "max_dependencies"
    description = "Restricts the maximum number of direct imports per module."
    required_fields = ("max_imports",)
    optional_fields = ("severity", "guidance")

    def __init__(
        self,
        name: str,
        max_imports: int,
        severity: Severity = Severity.WARNING,
        guidance: str = "Refactor this module into smaller cohesive units.",
        **kwargs: Any,
    ) -> None:
        super().__init__(name=name, severity=severity, guidance=guidance, **kwargs)
        self.max_imports = int(max_imports)

    def evaluate(self, graph: DependencyGraph, context: Any = None) -> ContractResult:
        findings: list[Finding] = []

        for node in sorted(graph.nodes):
            direct_imports = graph.direct_dependencies(node)
            if len(direct_imports) > self.max_imports:
                findings.append(
                    self.create_finding(
                        message=(
                            f"Module '{node}' imports {len(direct_imports)} modules, "
                            f"exceeding threshold of {self.max_imports}."
                        ),
                        source_module=node,
                        severity=self.severity,
                        guidance=self.guidance,
                    )
                )

        return self.create_result(passed=len(findings) == 0, findings=findings)
```

### Dynamic Schema Introspection

`ContractRegistry` automatically inspects custom contract classes. It examines:
- Constructor parameters via `inspect.signature`
- Parameter type annotations (`str`, `int`, `bool`, `Sequence[str]`, `dict`)
- Default parameter values
- Class docstrings and parameter descriptions

Custom plugins can also provide an explicit `fields_schema` dictionary:

```python
class MyRule(ContractBase):
    contract_type = "my_rule"
    fields_schema = {
        "pattern": {
            "type": "string",
            "required": True,
            "label": "Pattern",
            "description": "Module matching pattern",
            "placeholder": "myapp.*"
        }
    }
```

This schema is exposed via `GET /api/v1/contracts/types` and used by the Web UI and CLI.

---

## 6. One-Click Architecture Auto-Remediation Engine

Buttress includes an automated remediation engine capable of modifying Python code to resolve detected architectural violations.

### Lifecycle of a Remediation

```
Violation Detected ──► Fixability Classification ──► AST Rule Selection
                             │
                             ▼
Preview Unified Diff ◄── CST Code Transformation
        │
User Approval (CLI -y or Web UI Click)
        │
        ▼
Pre-Modification Backup (.buttress/backups/)
        │
Atomic Transactional Write
        │
Post-Fix Verification (Graph Re-scan)
        │
Transaction Logged (.buttress/remediation_history.json)
        │
Undo / Rollback Available (`buttress fix --undo <ID>`)
```

### Fixability & Safety Classifications

Every detected finding is classified into one of three statuses:
1. `AUTOMATIC`: A deterministic AST transformation rule exists and can be applied safely.
2. `MANUAL_GUIDANCE`: The violation requires human architectural redesign; actionable refactoring steps are provided.
3. `UNFIXABLE`: A fundamental cycle or conflicting requirement that cannot be automatically resolved.

Rules carry safety classifications:
- `SAFE`: Guarantees runtime semantic equivalence (e.g. moving a type-only annotation into `if TYPE_CHECKING:`).
- `REVIEW_REQUIRED`: Structural modifications that alter runtime import timing (e.g. moving an import inside a function).

### The 6 Built-in Remediation Rules

| Rule ID | Rule Name | Target Violation | Safety | Description |
|---|---|---|---|---|
| `TC001` | `type_checking_guard` | Type-only forbidden/layer import | `SAFE` | Wraps the import inside `if TYPE_CHECKING:` using LibCST, ensuring typing symbols remain available while eliminating runtime coupling. |
| `LZ001` | `lazy_import_wrapper` | Cyclic or layer import used only in functions | `REVIEW_REQUIRED` | Defers an import statement from module scope into the body of the function or method where it is consumed. |
| `RM001` | `remove_unused_forbidden_import` | Unused forbidden import | `SAFE` | Detects when a forbidden imported symbol is not referenced in the module AST and deletes the import statement cleanly. |
| `FC001` | `replace_with_public_facade` | Import of protected internal module | `REVIEW_REQUIRED` | Rewrites an import referencing an internal private submodule to import the symbol from the package's approved public facade (`__init__.py`). |
| `DP001` | `module_policy_deprecation` | Import of deprecated target | `REVIEW_REQUIRED` | Rewires an import to the recommended replacement module path specified in the deprecation directive. |
| `SC001` | `remove_stale_ignore_comment` | Stale `# buttress: ignore` comment | `SAFE` | Removes `# buttress: ignore` suppression comments that no longer match active violations. |

### Atomic Transactions, Conflict Detection & Rollback

- **Atomic Writes:** All code modifications are written through transactional temporary files and renamed atomically across processes using file locks (`src/buttress/utils/atomic_write.py`).
- **Conflict Detection:** Before applying multiple edits, Buttress inspects CST line and character offsets to ensure no two rules modify overlapping code regions.
- **Backups & Undo:** Before touching any user file, Buttress creates a backup in `.buttress/backups/<transaction_id>/`. Any transaction can be rolled back at any time:
  ```bash
  buttress fix --undo <transaction_id>
  ```

### Using Auto-Remediation via CLI

#### 1. List All Active Violations and Fixability
```bash
buttress fix --list
```

#### 2. Preview Proposed Diffs Without Modifying Code
```bash
buttress fix --preview
```

#### 3. Preview Fixes for a Specific Contract or File
```bash
buttress fix --preview --contract "Presentation Cannot Import Database"
buttress fix --preview --file "src/myapp/api/views.py"
```

#### 4. Apply Fixes with Interactive Confirmation
```bash
buttress fix --apply
```

#### 5. Apply All Automatically Fixable Violations in CI / Non-Interactive Mode
```bash
buttress fix --apply --all --yes
```

#### 6. Inspect History and Rollback
```bash
buttress fix --history
buttress fix --undo tx_20261118_142530_a1b2
```

---

## 7. Comprehensive CLI Command Reference

### Global Options & Exit Code Standards

All commands support the following global options:
- `-c, --config <path>`: Path to `buttress.toml` or `pyproject.toml`.
- `-r, --root <path>`: Project root directory (default: current working directory).
- `-v, --verbose`: Enable diagnostic output and full tracebacks.
- `-q, --quiet`: Suppress non-essential output; only print violations and errors.
- `--no-cache`: Bypass and do not write to the analysis cache.
- `--cache-dir <path>`: Custom cache directory location.
- `-h, --help`: Display command documentation.

#### Standard Exit Codes
- `0`: Success (No violations detected, checks passed).
- `1`: Architectural contract violation detected.
- `2`: CLI usage or argument syntax error.
- `3`: Configuration file error or schema validation failure.
- `4`: Analysis error (syntax error in user source code, unresolvable import).
- `5`: Operational or infrastructure error (I/O failure, permission denied).
- `130`: Process interrupted by user (SIGINT / Ctrl+C).

---

### Command Index & Usage Syntax

#### 1. `buttress init`
Initializes a new Buttress configuration by scanning existing project packages.
```bash
buttress init
buttress init --pyproject       # Configure in pyproject.toml instead of buttress.toml
buttress init --force           # Overwrite existing configuration
```

#### 2. `buttress scan`
Parses Python source files, constructs the dependency graph, and reports statistics.
```bash
buttress scan
buttress scan --json            # Output graph nodes and edges as JSON
buttress scan --packages        # Display package-level aggregated view
buttress scan --force           # Force complete re-scan, ignoring disk cache
```

#### 3. `buttress check`
Evaluates all configured architectural contracts against the project dependency graph.
```bash
buttress check
buttress check --contract "Core Layering Flow"   # Filter to a specific contract
buttress check --strict                          # Fail on unresolvable imports
buttress check --profile ci                      # Use configuration profile 'ci'
buttress check --json                            # Output violations as structured JSON
buttress check --sarif                           # Output violations as SARIF (for GitHub/GitLab)
```

#### 4. `buttress explain`
Provides in-depth diagnostic analysis and explanation for a specific violation finding or rule.
```bash
buttress explain <finding_id_or_rule_name>
```

#### 5. `buttress fix`
Inspects, previews, applies, and reverts automated code repairs.
```bash
buttress fix --list                              # List fixable violations
buttress fix --preview                           # Preview unified diffs
buttress fix --apply --all --yes                 # Automatically fix all safe violations
buttress fix --history                           # View audit log of applied fixes
buttress fix --undo <transaction_id>             # Rollback a previous fix
```

#### 6. `buttress report`
Generates comprehensive architectural reports in various formats.
```bash
buttress report --format json -o report.json
buttress report --format sarif -o report.sarif
buttress report --format markdown -o report.md
buttress report --format html -o report.html
buttress report --format csv -o report.csv
```

#### 7. `buttress map`
Displays a high-level architectural map of packages and inter-module dependencies.
```bash
buttress map
buttress map --packages-only
```

#### 8. `buttress graph`
Renders the dependency graph directly in the terminal.
```bash
buttress graph
buttress graph --cycles                          # Highlight cyclic dependency loops
buttress graph --focus myapp.core               # Focus graph on a specific module
```

#### 9. `buttress sync`
Analyzes existing source code and synchronizes explicit `[[modules]]` policies in `buttress.toml`.
```bash
buttress sync
buttress sync --dry-run                          # Preview changes without modifying config
buttress sync --prune                            # Remove unused module policy declarations
```

#### 10. `buttress mod`
Manages Tach-compatible explicit module boundary declarations.
```bash
buttress mod myapp.domain --depends-on myapp.common
```

#### 11. `buttress check-external`
Audits third-party external dependencies imported in code against package manifests.
```bash
buttress check-external
buttress check-external --manifest pyproject.toml
```

#### 12. `buttress baseline`
Manages architectural drift baselines, allowing legacy projects to adopt Buttress without immediately fixing thousands of preexisting violations.
```bash
buttress baseline create                         # Record all current violations into baseline
buttress baseline update                         # Update baseline with active violations
buttress baseline diff                           # Compare active violations against baseline
buttress baseline inspect                        # Inspect contents of the baseline file
```

#### 13. `buttress test`
Executes VCS-aware test impact analysis, running only the test suites affected by modified files.
```bash
buttress test
buttress test --base-branch main                 # Compare against main branch
buttress test --dry-run                          # Print affected tests without executing pytest
```

#### 14. `buttress deadcode`
Scans the project for unreachable or unused Python modules.
```bash
buttress deadcode scan
```

#### 15. `buttress config`
Validates, displays, or migrates Buttress configuration.
```bash
buttress config validate                         # Validate syntax and integrity of buttress.toml
buttress config show                             # Display resolved configuration
buttress config schema                           # Print JSON Schema for buttress.toml
buttress config migrate                          # Migrate legacy configuration format
```

#### 16. `buttress configure`
Interactive configuration wizard that inspects code imports and suggests appropriate contracts.
```bash
buttress configure
```

#### 17. `buttress architecture`
Inspects layered architectures and compares architecture definitions across Git branches.
```bash
buttress architecture layers                     # Inspect defined layers and containers
buttress architecture diff --base main           # Diff architecture against main branch
```

#### 18. `buttress diff`
Quickly compares architecture violations between two Git commits or branches.
```bash
buttress diff --base origin/main
```

#### 19. `buttress cache`
Manages the incremental analysis cache.
```bash
buttress cache status                            # Show cache size and hit rate
buttress cache clear                             # Wipe the cache directory
buttress cache verify                            # Verify cache artifact integrity
```

#### 20. `buttress contracts`
Lists all available built-in and custom plugin contract evaluators.
```bash
buttress contracts list
buttress contracts list --json
buttress contracts list --builtin-only
buttress contracts list --plugins-only
```

#### 21. `buttress doctor`
Performs an environment health check (Python version, dependencies, file permissions, Git status).
```bash
buttress doctor
```

#### 22. `buttress show`
Launches the embedded visual web UI platform server on a local port.
```bash
buttress show
buttress show --port 8080 --host 127.0.0.1
buttress show --no-browser                       # Do not automatically open browser
```

#### 23. `buttress install pre-commit`
Generates and installs a Git pre-commit hook that runs `buttress check` automatically before every commit.
```bash
buttress install pre-commit
```

---

## 8. Python SDK Reference

Buttress can be consumed programmatically as a Python library for automation scripts, custom CI pipelines, or internal developer platforms.

### High-Level Functional API

```python
from buttress import (
    check_project,
    scan_project,
    build_dependency_graph,
    generate_baseline,
    compare_baseline,
    synchronize_dependencies,
    check_external_dependencies,
)

# 1. Quick Project Check
check_result = check_project(root=".", config="buttress.toml")
print(f"Passed: {check_result.passed}")
for violation in check_result.violations:
    print(f"[{violation.rule_name}] {violation.message} ({violation.source_location})")

# 2. Build Dependency Graph
scan_result = scan_project(root=".")
graph = scan_result.graph
print(f"Discovered {len(graph.nodes)} modules and {len(graph.edges)} dependency edges.")

# 3. Baseline Comparison
drift = compare_baseline(root=".")
print(f"New violations introduced: {len(drift.new_findings)}")
```

### The `Project` Class

The `Project` class is the primary stateful interface:

```python
from pathlib import Path
from buttress.api.project import Project

# Open project root
project = Project.open(root=Path("."), profile="ci")

# Scan code and construct graph
scan_res = project.scan()

# Evaluate contracts
active_violations, suppressed, summary = project.check()
print(f"Summary: {summary.total_contracts} evaluated, {summary.failed_contracts} failed.")

# Query active contracts
contracts = project.contracts()

# Dynamically add or update a contract and atomically save to buttress.toml
project.add_or_update_contract({
    "name": "Strict Service Isolation",
    "type": "forbidden",
    "source_modules": ["myapp.services"],
    "forbidden_modules": ["myapp.views"],
    "severity": "error",
})

# Delete a contract
project.delete_contract("Old Contract Name")
```

### Programmatic Remediation API

```python
from buttress.api.project import Project

project = Project.open(".")

# 1. Compute remediation plan
plan = project.evaluate_remediations(scope="project")
print(f"Total fixable violations: {plan.fixable_count}")

# 2. Preview unified diff for a finding
if plan.proposals:
    proposal = plan.proposals[0]
    preview = project.preview_remediation(finding_id=proposal.finding_id)
    print(f"File: {preview.relative_path}")
    print(preview.unified_diff)

    # 3. Apply approved proposal
    transaction = project.apply_remediations(
        proposal_ids=[proposal.finding_id],
        create_backup=True
    )
    print(f"Applied transaction ID: {transaction.transaction_id}")
    print(f"Post-fix verification status: {transaction.verification_status}")

    # 4. Rollback transaction if needed
    # project.rollback_remediation(transaction.transaction_id)
```

---

## 9. REST API Endpoints Reference

When running `buttress show`, the server exposes a complete REST API under `/api/v1/`:

### Endpoint Matrix (All 27 API Routes)

| Method | Route | Description |
|---|---|---|
| `GET` | `/api/v1/project` | Fetch project metadata, root path, and package inventory |
| `POST` | `/api/v1/scan` | Trigger full source code re-scan |
| `GET` | `/api/v1/graph` | Retrieve nodes, edges, weights, and cycle annotations for visualization |
| `GET` | `/api/v1/modules/{module_id}` | Fetch deep module inspector details, imports, dependents, and instability |
| `GET` | `/api/v1/cycles` | Return all circular dependency loops in the graph |
| `GET` | `/api/v1/contracts/types` | List all registered built-in and plugin contract types with schemas |
| `GET` | `/api/v1/contracts` | Return all configured contracts from `buttress.toml` |
| `GET` | `/api/v1/contracts/{name}` | Fetch a single contract definition by name |
| `POST` | `/api/v1/contracts` | Create a new contract atomically in `buttress.toml` |
| `PUT` | `/api/v1/contracts/{name}` | Update an existing contract definition |
| `DELETE` | `/api/v1/contracts/{name}` | Remove a contract definition from `buttress.toml` |
| `GET` | `/api/v1/violations/{finding_id}` | Get diagnostic details for a specific violation |
| `POST` | `/api/v1/check` | Execute full architecture contract evaluation |
| `GET` | `/api/v1/baseline` | Return current baseline records |
| `POST` | `/api/v1/baseline` | Update baseline with active violations |
| `GET` | `/api/v1/baseline/diff` | Return drift diff between active violations and baseline |
| `GET` | `/api/v1/sync/preview` | Preview proposed changes for policy synchronization |
| `POST` | `/api/v1/sync/apply` | Apply policy synchronization to `buttress.toml` |
| `GET` | `/api/v1/test-impact` | Query test impact analysis for changed files |
| `GET` | `/api/v1/reports/export` | Export report (`?format=json|sarif|markdown|csv|html`) |
| `GET` | `/api/v1/health` | Calculate architectural health score, coupling (Ca/Ce), and metrics |
| `GET` | `/api/v1/remediations/rules` | List registered auto-remediation rules and supported contracts |
| `GET` | `/api/v1/remediations/plan` | Compute remediation plan with fixability status |
| `GET` | `/api/v1/remediations/preview/{id}` | Generate unified diff preview for a fixable violation |
| `POST` | `/api/v1/remediations/apply` | Apply approved remediation proposals atomically |
| `GET` | `/api/v1/remediations/history` | Audit log of applied remediation transactions |
| `POST` | `/api/v1/remediations/undo` | Rollback an applied remediation transaction by ID |

### Example REST Invocation

#### Trigger Architecture Check
```bash
curl -X POST http://127.0.0.1:8080/api/v1/check
```
*Response (`200 OK`):*
```json
{
  "passed": false,
  "active_count": 1,
  "suppressed_count": 0,
  "summary": {
    "total_contracts": 5,
    "passed_contracts": 4,
    "failed_contracts": 1,
    "total_execution_time_seconds": 0.042
  },
  "violations": [
    {
      "id": "viol_a1b2c3d4",
      "rule_name": "Presentation Cannot Import Database",
      "contract_type": "forbidden",
      "severity": "error",
      "message": "Module 'myapp.api.views' directly imports forbidden module 'myapp.data.models'.",
      "source_module": "myapp.api.views",
      "target_module": "myapp.data.models",
      "source_location": "src/myapp/api/views.py:14"
    }
  ]
}
```

---

## 10. Visual Web UI Platform Guide

### Starting the Visual Server

To launch the visual platform locally:
```bash
buttress show
```
By default, the server binds to `127.0.0.1` on a dynamically allocated or configured port and opens your default browser.

### Application Layout & State Management

The Web UI is implemented using clean, zero-dependency vanilla JavaScript and HTML5 Canvas, strictly adhering to the **Zero-Badge Clean Design System**:
- **Sidebar Navigation:** 11 dedicated architectural views with responsive mobile drawer support.
- **Top Header:** Project name, root path, global check trigger, and active violation badge indicator.
- **Right Inspector Panel:** Collapsible inspector displaying afferent coupling ($C_a$), efferent coupling ($C_e$), instability metrics ($I = C_e / (C_a + C_e)$), imported symbols, and dependent modules for any selected node.

### Walkthrough of all 11 Web Views

```
┌─────────────────┬──────────────────────────────────────────────────────────────┐
│ View            │ Capabilities & Features                                      │
├─────────────────┼──────────────────────────────────────────────────────────────┤
│ 1. Overview     │ High-level project health summary, violation count,          │
│                 │ contract breakdown, and live dependency graph preview.       │
│ 2. Architecture │ Layered visualization displaying containers, defined layers, │
│                 │ and inter-layer boundary rules.                              │
│ 3. Dependencies │ Interactive 2D canvas graph supporting pan, zoom, node drag, │
│                 │ force-directed layout, circular layout, and cycle highlighting.│
│ 4. Contracts    │ Schema-driven contract manager. Create, edit, and delete     │
│                 │ contracts with automatic input generation from schemas.      │
│ 5. Violations   │ Tabular listing of architectural violations with filtering   │
│                 │ by severity, contract name, and source module.               │
│ 6. Remediation  │ One-Click Auto-Remediation console. Preview unified diffs,   │
│                 │ execute individual fixes or "Fix All", inspect transaction   │
│                 │ history, and rollback changes with one click.                │
│ 7. Baselines    │ Baseline drift management console. View baseline status,     │
│                 │ inspect new vs resolved findings, and update baselines.      │
│ 8. Test Impact  │ VCS-aware test impact viewer. Input changed files to view    │
│                 │ affected modules and precisely which test suites must run.   │
│ 9. Reports      │ Export engine for generating JSON, SARIF, Markdown, CSV,    │
│                 │ and standalone HTML reports.                                 │
│ 10. Health      │ Mathematical architectural metrics: Coupling ($C_a, C_e$),   │
│                 │ instability scores, cyclic loops, and dead code indicators.  │
│ 11. Settings    │ Visual configuration inspector displaying active settings,   │
│                 │ exclude patterns, and loaded plugin statuses.                │
└─────────────────┴──────────────────────────────────────────────────────────────┘
```

---

## 11. CI/CD & Tooling Integrations

### Pytest Plugin (`pytest-buttress`)

Buttress includes a built-in Pytest plugin. Run architectural checks alongside your standard unit tests:

```bash
pytest --buttress
```

To fail tests only on errors while ignoring warnings:
```bash
pytest --buttress --buttress-strict
```

### Git Pre-Commit Hook Integration

Add Buttress to your `.pre-commit-config.yaml`:

```yaml
repos:
  - repo: local
    hooks:
      - id: buttress-check
        name: Buttress Architecture Check
        entry: buttress check
        language: system
        pass_filenames: false
        always_run: true
```

Or install directly via CLI:
```bash
buttress install pre-commit
```

### GitHub Actions Workflow

Below is a complete, production-ready GitHub Actions workflow for pull request validation:

```yaml
name: Architecture Verification

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  architecture:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout Source Code
        uses: actions/checkout@v4
        with:
          fetch-depth: 0

      - name: Set up Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"
          cache: "pip"

      - name: Install Buttress
        run: pip install -e .

      - name: Cache Buttress Analysis
        uses: actions/cache@v4
        with:
          path: .buttress/cache
          key: buttress-cache-${{ runner.os }}-${{ hashFiles('src/**/*.py') }}
          restore-keys: |
            buttress-cache-${{ runner.os }}-

      - name: Run Architectural Contract Check
        run: buttress check --strict --profile ci

      - name: Export SARIF Security Report
        if: always()
        run: buttress report --format sarif -o buttress.sarif

      - name: Upload SARIF to GitHub Code Scanning
        if: always()
        uses: github/codeql-action/upload-sarif@v3
        with:
          sarif_file: buttress.sarif
```

---

## 12. Known Boundaries & Unsupported Functionality

To ensure transparency and predictable adoption, Buttress explicitly documents the following technical boundaries:

1. **Dynamic Runtime Import Resolution:**
   - Buttress analyzes code statically via AST (`LibCST` and `ast`). Imports constructed dynamically via string concatenation or runtime variables (e.g. `importlib.import_module("plugins." + name)`) cannot be statically determined without explicit type annotations or configuration directives.
2. **Language Scope:**
   - Buttress is exclusively focused on the Python ecosystem (`.py` and `.pyi` stub files). Polyglot projects containing mixed JavaScript/TypeScript or C-extensions will only have their Python boundaries inspected.
3. **Auto-Remediation Scope:**
   - The auto-remediation engine is purposefully restricted to deterministic structural transformations (moving imports inside `if TYPE_CHECKING:`, deferring imports to function bodies, removing dead imports, and rewriting public facades). It will never attempt unverified heuristic rewrites of business logic.
4. **Cache Backend:**
   - The incremental cache operates on the local filesystem using content hashing. Remote or distributed cache backends (such as Redis or S3) are not currently built-in.
