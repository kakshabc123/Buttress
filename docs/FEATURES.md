# Buttress — Complete Feature Specification

**Product:** Buttress  
**Category:** Python Architecture Analysis and Enforcement  
**Distribution:** PyPI  
**Primary Interface:** CLI and Python API  
**Development Stages:** Stage 1 — Core Engine | Stage 2 — UI and Frontend  
**Document Type:** Product Requirements and Feature Specification

---

# 1. Product Scope

Buttress is an enterprise-grade Python architecture analysis and enforcement tool.

Its functionality is inspired by, and must achieve comprehensive non-UI feature parity with:

1. Import Linter — https://github.com/seddonym/import-linter
2. Tach — https://github.com/tach-org/tach

In addition, Buttress must implement useful capabilities requested by developers through their public GitHub issues, discussions and feature requests, along with additional features that improve its usefulness for real-world Python projects.

Buttress must not be developed as a basic clone of either tool.

The goal is to build a complete, reliable, extensible and high-performance architecture analysis product suitable for individual developers, large engineering teams, monorepositories and enterprise Python codebases.

## 1.1 Development stages

### Stage 1 — Complete Core Product

All features specified in this document belong to Stage 1 unless explicitly marked Stage 2.

Stage 1 must include:

- All non-UI capabilities of Import Linter.
- All non-UI capabilities of Tach.
- Community-requested capabilities.
- Buttress-specific advanced features.
- Complete import discovery and dependency analysis.
- Complete contract and policy evaluation engine.
- CLI and programmatic API.
- Configuration and configuration validation.
- Reporting and dependency exports.
- Caching and incremental analysis.
- CI/CD and pre-commit integrations.
- Test-impact analysis and pytest integration.
- Extensibility and custom contract support.
- Production-grade error handling, testing and documentation.

**Stage 1 must be a complete and independently usable product.**

No browser-based frontend, web dashboard or interactive visual graph interface is required in this stage.

### Stage 2 — UI and Frontend

Stage 2 will introduce a visual interface built on top of the stable core developed in Stage 1.

The core graph model, contract engine, analysis results and reporting interfaces must already be designed to support the frontend.

The UI must not contain duplicated implementations of the analysis engine.

Features such as interactive dependency graphs, graphical architecture exploration, visual contract management and dashboards are reserved for Stage 2.

---

# 2. Feature Classification

Every feature in this specification belongs to one of the following categories.

| Classification | Meaning |
|---|---|
| Import Linter parity | Existing Import Linter functionality that Buttress must support |
| Tach parity | Existing Tach functionality that Buttress must support |
| Community request | A capability requested or discussed by developers in public issues or discussions |
| Buttress extension | Additional functionality proposed to make Buttress more comprehensive |
| Stage 2 | Functionality requiring the future UI or frontend |

A feature may belong to multiple categories.

The objective is functional parity, not identical source code, configuration syntax or internal implementation.

---

# 3. Import Discovery and Source Analysis

**Priority: Critical**

The import discovery system is the foundation of Buttress.

It must accurately identify Python dependencies and provide enough information for all other components to perform architecture analysis.

## 3.1 Python source discovery

- Automatically discover Python source files within configured project directories.
- Support standard Python project structures.
- Support `src/` layouts.
- Support traditional flat layouts.
- Support nested packages and subpackages.
- Support multiple independent package roots.
- Support namespace packages.
- Support multiple source roots.
- Support monorepositories containing multiple Python projects.
- Support workspace packages that depend on one another.
- Support packages that are not installed into the current environment.
- Support editable installations.
- Allow explicit inclusion and exclusion of directories and files.
- Ignore irrelevant directories such as virtual environments, build outputs and generated caches according to configuration.
- Avoid scanning the same source file multiple times.
- Identify modules independently of their physical filesystem location.

## 3.2 Import statement analysis

Discover and analyse all supported standard Python import forms:

```python
import os
import package.module

from package import module
from package.module import function

from . import module
from ..package import module

import package.module as alias
from package.module import function as alias
```

The scanner must correctly resolve:

- Absolute imports.
- Relative imports.
- Parent-relative imports.
- Multiple imports in a single statement.
- Aliased imports.
- Module imports.
- Symbol imports.
- Imports from package `__init__.py` files.
- Imports involving re-exported modules.
- Imports inside functions and classes.
- Imports inside conditional branches.
- Imports inside exception handlers.

Import discovery must preserve information about the original import statement rather than storing only a source module and destination module.

## 3.3 Import source locations

Every discovered import should retain:

- Source module.
- Destination module.
- Source file path.
- Relative and normalized file paths.
- Starting line number.
- Ending line number where applicable.
- Column information where available.
- Original import statement.
- Imported symbol names.
- Aliases.
- Import category.
- Conditional context.
- Whether the import is direct or discovered as part of an indirect dependency chain.

This information must be available to the contract engine and reporting system.

It is particularly important for precise diagnostics, JSON/SARIF output and future editor integrations.

## 3.4 Dynamic import discovery

Support commonly used dynamic import mechanisms.

Examples:

```python
import importlib

module = importlib.import_module("payments.gateway")
```

```python
module = __import__("payments.gateway")
```

```python
from importlib import import_module

module = import_module("authentication.tokens")
```

Requirements:

- Detect imports whose module names are statically known.
- Resolve constant string arguments.
- Recognize supported aliases of dynamic import functions.
- Detect dynamic import calls in commonly used expressions.
- Record their source locations.
- Distinguish resolved dynamic imports from unresolved dynamic imports.
- Identify expressions whose target cannot be reliably determined statically.
- Report unresolved cases separately rather than silently treating them as safe.
- Never invent a dependency when its target cannot be established.

Arbitrary computed module names cannot always be resolved through static analysis. Buttress must make this limitation explicit and provide optional reporting or conservative policy handling.

## 3.5 Conditional imports

Recognize imports inside:

- `if TYPE_CHECKING` blocks.
- Platform-specific branches.
- Version-specific branches.
- Optional dependency branches.
- `try/except ImportError`.
- Feature-specific conditionals.
- Other ordinary conditional statements.

Each import must retain its conditional context so policies can distinguish runtime dependencies from conditional or optional dependencies.

## 3.6 Type-checking imports

Provide functionality for distinguishing imports used exclusively for static type checking.

Support:

- `typing.TYPE_CHECKING`.
- Qualified forms such as `typing.TYPE_CHECKING`.
- Recognized type-checking-only import blocks.
- Per-module type-checking policies.
- Per-contract type-checking policies.
- Explicit rules allowing an import only for annotations.
- Type-checking dependencies that must not become runtime dependencies.
- Reporting of type-only dependencies separately from runtime dependencies.

A particularly important requirement is to distinguish an import inside a `TYPE_CHECKING` block from an ordinary import that is used only in type annotations.

These are different cases and must not be treated as interchangeable.

## 3.7 Lazy imports

Handle supported lazy-import mechanisms.

Requirements:

- Recognize imports executed lazily inside functions.
- Retain the location and conditional execution context.
- Identify module-level lazy loading patterns where statically recognizable.
- Support Python's supported lazy-import semantics in versions where available.
- Represent eager and lazy dependencies distinctly.
- Allow architectural rules to include or exclude lazy dependencies.
- Export the information through graph and reporting interfaces.

## 3.8 Import resolution and classification

Every discovered dependency must be classified appropriately.

Categories should include:

- First-party package.
- First-party module.
- External third-party dependency.
- Python standard-library module.
- Namespace package.
- Unresolved dependency.
- Dynamic dependency.
- Optional dependency.
- Type-only dependency.

Resolution must not depend exclusively on distribution metadata such as `top_level.txt`.

Namespace packages, workspace packages and installed distributions must be resolved using robust source and metadata-based strategies.

## 3.9 Standard library detection

- Identify Python standard-library imports.
- Account for the Python version selected for the analysis.
- Distinguish standard-library modules from third-party packages.
- Handle modules whose names may overlap with third-party packages.
- Avoid incorrectly classifying first-party packages as standard-library dependencies.

## 3.10 Re-exports and public symbols

Analyse package exports and re-exports.

Support:

- Imports exposed through `__init__.py`.
- Common re-export patterns.
- Explicit `__all__` declarations.
- Known public module declarations.
- Public and internal module distinctions.
- Exported symbols from package facades.

This information will be used by public-interface contracts.

---

# 4. Dependency Graph Engine

**Priority: Critical**

Buttress must maintain a normalized dependency graph representing the relationships between Python modules and packages.

The graph is the shared foundation for contract evaluation, dependency reports, graph exports, test-impact analysis and future visual exploration.

## 4.1 Graph construction

- Construct a directed dependency graph.
- Represent Python modules as graph nodes.
- Represent import relationships as directed edges.
- Support package-level and module-level relationships.
- Maintain relationships between parent packages and subpackages.
- Support multiple root packages.
- Support cross-package relationships.
- Support first-party workspace dependencies.
- Optionally include external package relationships.
- Support direct and transitive dependency queries.
- Avoid duplicate dependency edges when multiple imports represent the same relationship, while retaining all underlying import locations.
- Preserve node and edge metadata.

## 4.2 Dependency queries

The graph engine must support:

- Direct dependencies of a module.
- Direct dependents of a module.
- Transitive dependencies.
- Transitive dependents.
- All paths between two modules.
- Shortest dependency path.
- Import chain between two modules.
- Circular dependency detection.
- Reachability queries.
- Descendant and ancestor queries.
- Package-level dependency aggregation.
- Module-level dependency aggregation.
- Dependency closure.
- Graph traversal with configurable depth.
- Filtering by package, path and dependency category.

## 4.3 Import chain analysis

Given:

```text
api.routes
    -> services.orders
        -> database.repositories
            -> database.connection
```

Buttress must be able to explain the complete dependency chain.

It must identify:

- The original importing module.
- The final imported module.
- Each intermediate module.
- The import statement responsible for each edge.
- The corresponding source locations.
- Alternative dependency paths where relevant.

This information should power the `explain` command and violation reports.

## 4.4 Circular dependency analysis

- Detect direct cycles.
- Detect indirect cycles.
- Detect cycles involving multiple packages.
- Detect cycles across workspace boundaries.
- Identify strongly connected components.
- Report the modules participating in a cycle.
- Provide the import paths responsible for the cycle.
- Identify possible dependency relationships whose removal or restructuring could break the cycle.
- Avoid reporting unrelated dependency chains as cycle causes.

Cycle detection must be designed for large graphs and must avoid unnecessarily enumerating an exponential number of possible paths.

## 4.5 Graph metadata

Graph nodes and edges should retain sufficient information for future features.

Node metadata should include:

- Module name.
- Package name.
- File location.
- Source root.
- Workspace/package identity.
- First-party or external classification.
- Module visibility.
- Architectural layer.
- Configured ownership where available.
- Checked or unchecked state.

Edge metadata should include:

- Import locations.
- Import type.
- Runtime or type-only classification.
- Eager or lazy classification.
- Conditional context.
- Deprecated status.
- Declared or undeclared status.
- Relevant policy metadata.

## 4.6 Graph output and serialization

Stage 1 must support non-UI graph exports:

- JSON.
- Graphviz DOT.
- Mermaid text.
- Machine-readable dependency maps.
- Filtered graph exports.
- Dependency direction selection.
- Transitive dependency closure.

Exports must be deterministic and suitable for automation.

The underlying graph representation must remain independent of any particular output format.

---

# 5. Architectural Contract and Policy Engine

**Priority: Critical**

The contract engine enforces the architecture defined by developers.

It must support the existing Import Linter contract types, Tach's module dependency and interface policies, and additional Buttress-specific policy types.

Every contract must use a common interface and return normalized findings.

## 5.1 Forbidden contract

**Source: Import Linter**

Prevent specified modules or packages from importing other specified modules or packages.

Example:

```toml
[[tool.buttress.contracts]]
name = "Database cannot depend on API"
type = "forbidden"

source_modules = ["app.database"]
forbidden_modules = ["app.api"]
```

Requirements:

- Define source modules.
- Define forbidden modules.
- Detect direct forbidden imports.
- Detect indirect forbidden imports.
- Detect imports through intermediate modules.
- Support package descendants.
- Support explicitly selected modules without automatically including descendants.
- Support configurable direct-only and indirect dependency behaviour.
- Support multiple source modules and forbidden modules.
- Support wildcard module patterns.
- Support overlapping module groups.
- Support external package restrictions when external analysis is enabled.
- Report complete offending import chains.
- Support scoped ignore rules.

Equivalent functionality to Import Linter's `forbidden` contract is mandatory.

## 5.2 Protected contract

**Source: Import Linter**

Restrict which modules may import a particular protected module or package.

Example:

```toml
[[tool.buttress.contracts]]
name = "Internal authentication protection"
type = "protected"

protected_modules = ["app.authentication.internal"]

allowed_importers = [
    "app.authentication",
    "app.bootstrap"
]
```

Requirements:

- Define protected modules.
- Define allowed importers.
- Detect unauthorized direct imports.
- Detect unauthorized indirect imports where applicable.
- Support package descendants.
- Support multiple protected modules.
- Support wildcard module patterns.
- Support external importers when enabled.
- Provide exact violations and import chains.
- Support ignored relationships with validation.

**Important distinction:** A protected contract determines who is allowed to import a protected module. It is not equivalent to a public-interface contract, which determines which symbols outsiders are allowed to import.

## 5.3 Layers contract

**Sources: Import Linter and Tach**

Enforce dependency direction between architectural layers.

Example:

```toml
[[tool.buttress.contracts]]
name = "Application architecture"
type = "layers"

layers = [
    ["app.api"],
    ["app.services"],
    ["app.repositories"],
    ["app.database"]
]
```

The ordering defines which layers may depend on which other layers.

Requirements:

- Define an ordered list of layers.
- Allow multiple modules or packages within a layer.
- Enforce dependency direction.
- Prevent lower layers from importing higher layers.
- Allow dependencies in the permitted direction.
- Support optional layers.
- Support multiple modules in the same layer.
- Support wildcard module patterns.
- Support container modules.
- Support exhaustive layer configuration.
- Detect modules assigned to multiple conflicting positions.
- Validate repeated module definitions.
- Support sibling independence policies.
- Support closed layers where configured.
- Explain violations with complete dependency chains.

### Optional layers

Allow layers that may not exist in every project configuration.

### Containers

Allow a parent package to define a layer containing multiple descendant modules or packages.

### Exhaustive configuration

Support a mode in which relevant modules must be explicitly included in the layer configuration.

### Multi-dimensional layers

**Source: Tach community request — #899**

Support multiple independent architectural dimensions.

Example:

```text
Dimension 1: Architectural responsibility

API
Services
Repositories
Database

Dimension 2: Stability

Stable
Experimental
Internal
```

A module may belong to one architectural position in each dimension.

An import must satisfy the applicable dependency restrictions across every configured dimension.

The implementation must not assume that all architecture rules can be represented by one ordered list.

## 5.4 Independence contract

**Source: Import Linter**

Ensure selected modules or packages do not depend on one another.

Requirements:

- Define a group of independent modules.
- Detect direct dependencies between members.
- Detect indirect dependencies.
- Support module groups.
- Support package descendants.
- Support wildcard patterns.
- Report the complete path responsible for the violation.
- Support valid exceptions through ignore rules.

This contract protects architectural independence between components.

## 5.5 Acyclic siblings contract

**Source: Import Linter**

Ensure sibling modules or packages do not form circular dependencies.

Requirements:

- Define sibling modules or packages.
- Detect circular relationships.
- Support nested package structures.
- Support configurable analysis depth.
- Identify cycles and relevant import chains.
- Report dependency paths responsible for the cycles.
- Identify possible cycle-breaking relationships.
- Avoid excessive graph traversal for large projects.

## 5.6 Custom contract engine

**Source: Import Linter**

Provide a formal extension mechanism for creating custom contract types.

Requirements:

- Common contract base interface.
- Contract registration mechanism.
- Contract discovery.
- Contract configuration schema.
- Typed contract fields.
- Field defaults.
- Required-field validation.
- Enumeration fields.
- Integer, string, boolean and structured fields.
- Contract-specific validation.
- Access to the normalized dependency graph.
- Standard finding generation.
- Custom remediation guidance.
- Unit-testable contract implementations.
- Stable extension API.
- Clear plugin loading and error handling.

A custom contract must not need to reimplement import discovery, graph construction or report formatting.

---

# 6. Tach-Compatible Module Dependency Policies

**Priority: Critical**

Tach uses an explicit module-oriented model in which modules declare which other modules they may depend on.

Buttress must support this capability in addition to Import Linter-style contracts.

## 6.1 Explicit module declarations

Allow modules to declare:

- Module path.
- Multiple source paths.
- Allowed dependencies.
- Disallowed dependencies.
- Architectural layer.
- Visibility.
- Utility status.
- Unchecked status.
- Module ownership.
- Metadata and policy descriptions.

Support module paths containing wildcard patterns.

## 6.2 Allowed dependencies

Support `depends_on`-style policies.

Requirements:

- Declare which modules a module may depend on.
- Support direct and indirect relationships.
- Support package-level patterns.
- Support wildcard patterns.
- Support cross-workspace dependencies.
- Validate declared relationships against actual dependencies.

## 6.3 Forbidden dependencies

Support `cannot_depend_on`-style policies.

Requirements:

- Explicitly prohibit selected dependencies.
- Allow forbidden policies to take precedence over permitted policies.
- Support wildcard package patterns.
- Support useful violation messages.
- Explain why the dependency is prohibited.

## 6.4 Utility modules

Support utility modules that may be imported by other modules without requiring every consumer to declare an individual dependency.

Requirements:

- Explicitly mark utility modules.
- Preserve forbidden and other mandatory policies.
- Make utility status visible in reports.
- Prevent utility status from becoming an unrestricted bypass of architecture rules.

## 6.5 Unchecked modules

Support gradual introduction of architecture restrictions.

Requirements:

- Allow selected modules to be marked unchecked.
- Exclude their dependency validation where configured.
- Keep them represented in the graph.
- Report their unchecked status.
- Make exclusions discoverable.
- Provide a way to identify when unchecked modules can be brought under enforcement.
- Support migration from unchecked to checked status.

Unchecked must never mean invisible.

## 6.6 Root-module policy

Support configurable handling of modules that are not covered by explicit declarations.

Provide strict and permissive policies.

Requirements:

- Allow explicit rejection of undeclared modules.
- Allow controlled acceptance of undeclared modules.
- Report uncovered modules.
- Support gradual adoption.
- Avoid silently treating an unknown module as correctly configured.

## 6.7 Glob patterns

Support predictable wildcard matching for:

- Modules.
- Packages.
- Descendants.
- Dependency groups.
- Module ownership domains.
- Source roots where appropriate.

Pattern matching must be documented, consistent and efficient.

## 6.8 Module visibility

Support visibility policies to distinguish public and internal modules.

Requirements:

- Mark modules as public, internal or otherwise configured.
- Prevent unauthorized access to internal modules.
- Support visibility restrictions across module boundaries.
- Integrate with the interface and dependency contract systems.

---

# 7. Public Interface and API Enforcement

**Sources: Tach parity and Import Linter community request #379**

**Priority: Critical**

Enforce which public symbols or interfaces other modules may use.

This capability must be independent of the protected contract.

Requirements:

- Define public interfaces.
- Associate interfaces with source modules.
- Define which symbols or submodules are exposed.
- Support regular-expression-based export patterns.
- Restrict which modules may use a given interface.
- Support exclusive interfaces.
- Identify internal symbols being imported externally.
- Detect imports bypassing public facades.
- Support multiple interfaces.
- Resolve matching rules consistently.
- Report the importing module, imported symbol and source location.
- Support explicit public API declarations.
- Work with `__init__.py` re-exports.
- Work with explicit `__all__`.
- Detect internal module imports that bypass the intended public API.
- Support interface-specific remediation guidance.

Example:

```toml
[[tool.buttress.interfaces]]
name = "Public authentication API"
from = ["app.authentication"]
expose = [
    "authenticate",
    "create_token",
    "Token"
]
visibility = ["app.api"]

[[tool.buttress.interfaces]]
name = "Internal authentication API"
from = ["app.authentication"]
expose = ["*"]
visibility = ["app.authentication"]
```

This is particularly important for libraries and large projects with formal module boundaries.

---

# 8. Dependency Synchronization and Configuration Generation

**Source: Tach parity**

**Priority: High**

Provide functionality equivalent to Tach's dependency synchronization.

The command should compare actual discovered imports with configured module dependencies.

Requirements:

- Identify dependencies missing from configuration.
- Identify declared dependencies that are no longer used.
- Identify modules missing from configuration.
- Generate proposed configuration changes.
- Add missing dependencies when explicitly requested.
- Remove stale dependencies when explicitly requested.
- Preserve manual metadata and comments wherever possible.
- Avoid overwriting unrelated configuration.
- Support dry-run mode.
- Display a human-readable diff before applying changes.
- Validate the generated configuration.
- Support workspace and multi-file configurations.
- Avoid automatically weakening restrictive policies.

Synchronization must not be an uncontrolled rewrite of the architecture policy.

It must distinguish between generating the initial dependency map and accepting the generated dependency map as the intended architecture.

---

# 9. External Dependency Analysis

**Sources: Tach parity and Import Linter community request #278**

**Priority: High**

Analyse the relationship between Python imports and declared third-party project dependencies.

Requirements:

- Detect external imports.
- Distinguish external dependencies from first-party packages.
- Compare discovered imports with declared project dependencies.
- Inspect `pyproject.toml` dependency declarations.
- Support requirements files where applicable.
- Detect missing dependency declarations.
- Detect potentially unused declared dependencies.
- Detect dependency declarations with mismatching distribution/import names.
- Account for packages whose PyPI distribution name differs from their Python import name.
- Support installed package metadata.
- Handle namespace packages.
- Handle workspace packages that should be classified as first-party.
- Allow configured external dependency exclusions.
- Produce actionable reports.
- Support dependency groups and optional dependencies.
- Support rules restricting which modules may import third-party packages.

### External dependency restrictions

Example:

```text
app.database:
    May not import external packages.

app.api:
    May import external packages from an approved set.

app.services:
    May use only explicitly approved external packages.
```

It must be possible to express restrictions without enumerating every external package individually.

---

# 10. Import Ignore and Suppression System

**Sources: Import Linter and Tach parity**

**Priority: High**

Support intentional architectural exceptions without allowing suppressions to become invisible technical debt.

## 10.1 Configuration-based ignores

- Ignore selected importer/imported relationships.
- Support exact module matches.
- Support wildcard package matches.
- Support recursive descendant matching.
- Scope ignores to specific contracts or policies.
- Preserve unmatched-ignore reporting.

## 10.2 Inline ignore directives

Support suppression directives close to the relevant import statement.

Example:

```python
from app.internal import legacy_adapter  # buttress: ignore[forbidden] -- temporary migration
```

Requirements:

- Support general suppressions where appropriate.
- Support contract-specific suppressions.
- Support symbol-specific suppression where an import statement contains multiple symbols.
- Require or encourage a reason.
- Support an expiry date.
- Identify stale suppressions.
- Identify unused suppressions.
- Support suppression validation.
- Report suppressed violation counts.

## 10.3 Unmatched suppression detection

A configured ignore that matches no applicable import must be reported according to the configured policy.

Provide:

- `error`
- `warning`
- `off`

The validation must also identify suppressions that match an import but are irrelevant to the selected contract.

Where relevance cannot be determined reliably, Buttress must explain the uncertainty rather than silently accepting the suppression.

## 10.4 Suppression auditing

Provide a report of:

- All active ignores.
- Their locations.
- Reasons.
- Expiry dates.
- Contracts affected.
- Matching imports.
- Unused ignores.
- Expired ignores.
- Suppressed violation counts.

---

# 11. Configuration System

**Priority: Critical**

Configuration must support simple projects as well as enterprise repositories with many independently maintained packages.

## 11.1 Configuration formats

Support:

- `pyproject.toml`.
- Standalone TOML configuration.
- Clearly documented configuration discovery.
- Explicit configuration paths.
- Multiple configuration files where required by workspace/domain configuration.

Suggested configuration files:

```text
pyproject.toml
buttress.toml
.buttress.toml
```

Define and document deterministic configuration precedence.

## 11.2 Configuration sections

Support:

- Project settings.
- Python version and source-root configuration.
- Package/module declarations.
- Contracts.
- Interfaces.
- Layer definitions.
- External dependencies.
- Exclusions.
- Ignore rules.
- Cache configuration.
- Reporting configuration.
- Integration settings.
- Domain-specific settings.

## 11.3 Configuration validation

Validate:

- Unknown keys.
- Missing required fields.
- Incorrect field types.
- Duplicate contract identifiers.
- Duplicate module definitions.
- Conflicting module declarations.
- Invalid wildcard patterns.
- Invalid module names.
- Unknown source roots.
- Missing configured modules.
- Conflicting layer membership.
- Circular configuration references.
- Invalid ignore rules.
- Invalid ownership references.

Errors must identify the configuration file, section and relevant property.

Do not silently ignore invalid configuration.

## 11.4 Configuration schema generation

Generate a machine-readable JSON Schema from the same authoritative configuration models used by the application.

Requirements:

- Keep schema and implementation synchronized.
- Support editor autocompletion.
- Validate configuration using the same definitions.
- Document configuration versions.
- Avoid separately hand-maintained schemas becoming inconsistent.

Inspired by Tach community request #884.

## 11.5 Domain and decentralized configuration

Support repository configurations in which different teams manage their own architectural domains.

Requirements:

- Support domain-level configuration files.
- Allow local module declarations.
- Allow local contracts and interfaces where appropriate.
- Support references between domains.
- Support repository-wide validation.
- Detect conflicting ownership or declarations.
- Support explicit root-domain declarations.
- Maintain a predictable configuration hierarchy.
- Provide useful diagnostics when cross-domain policies conflict.

This capability is particularly useful for large monorepositories.

---

# 12. Monorepository and Workspace Support

**Priority: Critical**

Buttress must support repositories containing multiple Python packages and separately maintained application components.

Requirements:

- Multiple source roots.
- Multiple first-party packages.
- Independent package configurations.
- Workspace-level configuration.
- Shared configuration.
- Namespace packages spanning multiple source roots.
- Cross-workspace dependency discovery.
- Cross-workspace contract enforcement.
- Cross-workspace cycle detection.
- Shared dependency graph.
- Per-package reports.
- Repository-wide reports.
- Explicit first-party and third-party classification.
- Support for separately installed and editable workspace packages.
- Domain-specific architecture ownership.

All first-party workspace packages must be capable of participating in one logical dependency graph.

A package must not become incorrectly classified as external simply because it lives in a different source root or workspace.

This is particularly important in light of Tach issue #942, which identifies cross-workspace module-level dependency limitations.

---

# 13. CLI

**Priority: Critical**

The CLI is the primary interface during Stage 1.

It must be professional, predictable, scriptable and useful for both individual developers and automated pipelines.

Suggested command structure:

```text
buttress
│
├── init
├── configure
├── scan
├── check
├── sync
├── check-external
├── report
├── map
├── graph
├── explain
├── test
├── deadcode
├── cache
└── install
```

Exact command names and aliases may be refined during CLI design, but the capabilities must be preserved.

## 13.1 Initialization

```bash
buttress init
```

Requirements:

- Detect existing Python packages.
- Identify likely source roots.
- Suggest a basic configuration.
- Identify project structure.
- Help establish initial module boundaries.
- Detect existing dependencies.
- Generate an initial configuration.
- Allow non-interactive initialization.
- Avoid overwriting existing configuration without explicit approval.

## 13.2 Configuration management

Provide CLI support for:

- Displaying configured modules.
- Adding modules.
- Editing module policies.
- Removing configuration entries.
- Validating configuration.
- Inspecting domain configuration.
- Generating configuration templates.

Interactive terminal configuration is permitted in Stage 1 because it does not require a frontend.

## 13.3 Scan

```bash
buttress scan
```

Build or refresh the dependency graph.

Support:

- Full scanning.
- Incremental scanning.
- Specific source roots.
- Selected packages.
- Cache controls.
- Timing information.
- Machine-readable output.

Scanning and policy checking should be separate operations so that graph construction can be reused.

## 13.4 Check

```bash
buttress check
```

Run configured architectural policies.

Requirements:

- Run all contracts.
- Run selected contracts.
- Filter by module or package.
- Support exact module filtering.
- Support dependency and interface filtering.
- Support excluded modules.
- Show pass/fail information.
- Provide actionable diagnostics.
- Return meaningful exit codes.
- Support quiet and verbose modes.

Provide a mode equivalent to Tach's exact dependency validation, identifying declared dependencies that do not match actual dependencies.

## 13.5 Sync

```bash
buttress sync
buttress sync --add
buttress sync --dry-run
```

Implement the dependency synchronization capabilities described in Section 8.

## 13.6 External dependency checking

```bash
buttress check-external
```

Compare actual third-party imports with declared project dependencies and report inconsistencies.

## 13.7 Report

```bash
buttress report app.services.orders
```

Requirements:

- Display dependencies of the selected module.
- Display modules depending on the selected module.
- Display direct dependencies.
- Display transitive dependencies.
- Display imported symbols.
- Display usage relationships where statically available.
- Display external dependencies.
- Show import source locations.
- Support filtering.
- Support raw and machine-readable output.

## 13.8 Dependency map

```bash
buttress map app.services.orders
```

Provide dependency mapping with:

- Dependency direction.
- Reverse dependency direction.
- Direct dependencies.
- Transitive dependency closure.
- Package-level mapping.
- File-level mapping.
- JSON output.
- Optional output-file destination.

## 13.9 Graph export

```bash
buttress graph --format dot
buttress graph --format json
buttress graph --format mermaid
```

Export dependency relationships without requiring a graphical interface.

Support filtering and graph metadata options.

## 13.10 Explain

```bash
buttress explain app.api app.database
```

Explain why one module depends on another.

Requirements:

- Find dependency paths.
- Show import chains.
- Identify source locations.
- Show direct and indirect relationships.
- Explain the contract or policy violated.
- Include configured policy rationale.
- Provide remediation instructions where configured.

## 13.11 Help and diagnostics

Provide:

- Clear help output.
- Version information.
- Configuration diagnostics.
- Verbose and debug modes.
- Timings.
- Cache controls.
- Detailed internal error reporting when debugging is enabled.
- Stable exit-code conventions.

CLI output must remain useful for both humans and CI systems.

---

# 14. Dependency Reporting and Structured Output

**Sources: Import Linter community request #291 and Tach parity**

**Priority: Critical**

Do not make external applications parse terminal-formatted text.

Provide a stable internal result model and multiple output formats.

## 14.1 Terminal output

Use professional terminal formatting.

Display:

- Contract name.
- Contract status.
- Violation count.
- Affected modules.
- Import paths.
- Source locations.
- Explanation.
- Remediation guidance.
- Suppression information.
- Execution time where useful.

Support concise and detailed reports.

## 14.2 JSON output

Provide structured JSON for:

- Import graph.
- Dependency maps.
- Contract results.
- Violations.
- Source locations.
- Module information.
- External dependencies.
- Configuration validation.
- Cache statistics.
- Test-impact information.

Requirements:

- Version the output schema.
- Ensure deterministic serialization.
- Avoid unstable internal object representations.
- Preserve backward compatibility where possible.
- Include machine-readable error codes.
- Support direct consumption by CI and external tools.

## 14.3 SARIF output

Provide SARIF output for static-analysis reporting and compatible code-scanning workflows.

Include:

- Rule identifiers.
- Finding descriptions.
- Severity.
- File paths.
- Line and column positions.
- Related locations.
- Relevant import chains.
- Remediation guidance.

## 14.4 Graph output

Support JSON, DOT and Mermaid output.

Do not require a browser to generate or inspect the exported formats.

---

# 15. File-Level Diagnostics and Remediation

**Sources: Import Linter community request #344 and Tach dependency reports**

**Priority: Critical**

Architecture violations must be understandable and actionable.

A violation should identify the actual import statement responsible for the problem.

Every finding should contain, where available:

- Unique finding identifier.
- Contract identifier.
- Rule identifier.
- Source module.
- Imported module.
- Source file.
- Line number.
- Column.
- Import statement.
- Dependency chain.
- Violation description.
- Policy rationale.
- Severity.
- Suppression status.
- Suggested remediation.
- Custom instructions.

## 15.1 Multiple violation locations

A single architecture violation may be caused by multiple import statements.

Report all relevant locations or provide a clear grouped summary with access to the individual findings.

## 15.2 Custom guidance

Support reusable instructions associated with contracts and rules.

Inspired by Import Linter #370.

Example:

```text
Violation:
The repository layer imports from the API layer.

Guidance:
Move the shared functionality into the service layer.
Do not introduce another dependency from the repository layer.
```

Guidance must be displayed consistently in terminal, JSON and SARIF reports where the format permits it.

## 15.3 Policy rationale

Allow developers to attach explanations to dependency rules.

Inspired by Tach #877.

For example:

```text
Rule:
app.database cannot depend on app.api

Reason:
The database layer must remain independent of HTTP and presentation concerns.
```

The rationale should appear when a violation is reported.

---

# 16. Baseline and Gradual Adoption

**Source: Tach community request #900 and Buttress extension**

**Priority: High**

Large, existing repositories may already contain architectural violations.

Buttress must make it possible to introduce architectural enforcement without requiring a team to resolve every historical problem before adopting the tool.

Requirements:

- Generate a baseline of existing findings.
- Store baseline data in a version-controlled format.
- Compare current findings with the baseline.
- Identify new violations.
- Identify resolved violations.
- Identify modified violations.
- Fail CI when new violations appear.
- Allow teams to enforce selected contracts gradually.
- Support baseline updates through explicit commands.
- Detect stale baseline entries.
- Preserve traceability between findings and source code.

Provide a mode for analysing changed modules or files.

The baseline must not become a mechanism for permanently hiding violations without visibility.

It must be possible to inspect, review and update baseline contents deliberately.

---

# 17. Test Impact Analysis and Pytest Integration

**Source: Tach parity**

**Priority: High**

Provide functionality to identify which tests are potentially affected by changes to Python modules.

This is especially useful in large repositories where executing the entire test suite can be expensive.

## 17.1 Dependency-based test selection

Requirements:

- Analyse dependencies between source modules and tests.
- Identify tests depending directly on changed modules.
- Identify tests depending indirectly on changed modules.
- Include relevant dependents.
- Support reverse dependency traversal.
- Work with monorepositories.
- Support multiple test directories.
- Integrate with Git changes.
- Support base and head revisions.
- Support explicit changed-file lists.
- Allow configurable dependency closure.

## 17.2 Pytest plugin

Provide a pytest plugin capable of:

- Identifying tests affected by changed source files.
- Selecting affected tests.
- Reporting skipped tests.
- Running a conservative dry-run.
- Integrating with existing pytest arguments.
- Supporting CI workflows.
- Displaying why a test was selected or skipped.

## 17.3 Safety and correctness

Test selection must be conservative.

Requirements:

- Avoid skipping tests when dependencies cannot be resolved reliably.
- Account for test modules that import shared fixtures.
- Handle dynamically declared test dependencies conservatively.
- Support indirect dependencies.
- Detect changes to global configuration and shared infrastructure.
- Account for plugins, reflection and dynamic test discovery where possible.
- Provide a safe fallback to running all tests.
- Clearly distinguish proven dependencies from uncertain relationships.

A false negative that skips a required test is more dangerous than running an unnecessary test.

## 17.4 Test selection diagnostics

Provide:

- Changed modules.
- Selected tests.
- Excluded tests.
- Reasons for selection.
- Dependency paths.
- Cache status.
- Time saved estimates where defensible.

Do not claim a guaranteed execution-time saving without measured data.

---

# 18. Dead-Code and Unused-Module Discovery

**Source: Tach community request #935 and Buttress extension**

**Priority: Medium to High**

Analyse modules and symbols that appear unreferenced.

Requirements:

- Detect modules with no discovered incoming imports.
- Identify potentially unused package members.
- Identify unreferenced internal functions and classes where reliable static analysis is possible.
- Identify packages with no internal dependents.
- Report entry points and externally exposed modules.
- Distinguish likely dead code from intentionally public code.
- Support exclusion rules.
- Allow configurable entry-point declarations.

Important limitations:

Dynamic imports, frameworks, plugin registration, reflection, dependency injection, command-line entry points and external consumers may create references that static analysis cannot see.

Therefore:

- Results must be labelled as candidates.
- Buttress must not automatically delete files.
- Uncertain cases must be identified.
- Entry points and externally exposed APIs must be protected from incorrect dead-code classification.

This capability is for analysis and discovery, not automatic code removal.

---

# 19. Performance, Caching and Scalability

**Priority: Critical**

Buttress must be designed for large Python codebases from the beginning.

Performance must be considered an architectural requirement, not a future optimization.

## 19.1 Efficient scanning

- Avoid repeatedly parsing unchanged Python files.
- Avoid unnecessary filesystem traversal.
- Minimize repeated import resolution.
- Reuse graph structures where appropriate.
- Avoid inefficient repeated wildcard matching.
- Avoid unnecessary transitive-path enumeration.
- Support selected-package analysis.
- Support incremental analysis.
- Keep memory usage under control.

## 19.2 Dependency graph caching

Provide persistent caching of graph and analysis data.

Support:

- Content-aware cache keys.
- File modification tracking.
- File-content hashing where required.
- Configuration-based invalidation.
- Python-version-based invalidation.
- Source-root invalidation.
- External dependency metadata invalidation.
- Manual cache clearing.
- Cache disabling.
- Cache statistics.
- Cache debugging.

## 19.3 Incremental analysis

When one file changes:

- Identify the changed file.
- Reanalyse the required dependency information.
- Update affected graph data.
- Update reverse dependency relationships.
- Re-evaluate affected contracts.
- Preserve unaffected cached analysis.
- Handle file creation and deletion.
- Handle package renaming and structural changes.
- Rebuild the entire graph when incremental correctness cannot be guaranteed.

Incremental analysis must always produce results consistent with a fresh full analysis.

## 19.4 Concurrency safety

- Support safe concurrent analysis where appropriate.
- Avoid partially written cache files.
- Use atomic cache updates.
- Prevent corrupt cache reads.
- Handle multiple processes sharing cache locations.
- Provide appropriate file locking or equivalent safeguards.
- Support configurable parallelism.

## 19.5 Performance instrumentation

Expose useful timings for:

- File discovery.
- Parsing.
- Import resolution.
- Graph construction.
- Cache operations.
- Contract evaluation.
- Reporting.

Maintain performance benchmarks for repositories of different sizes and complexity.

Include regression benchmarks for expensive wildcard policies, circular dependency checks and large forbidden contracts.

## 19.6 Scalability testing

Test using realistic projects containing:

- Thousands of Python files.
- Large numbers of packages.
- Deeply nested modules.
- Multiple source roots.
- Large dependency graphs.
- Many contracts.
- Heavy wildcard usage.
- Namespace packages.
- Extensive cross-package dependencies.

Do not optimize exclusively for small example projects.

---

# 20. Extensibility and Public Python API

**Sources: Import Linter community request #246 and custom-contract support**

**Priority: Critical**

Buttress must expose a stable programmatic API.

Requirements:

- Load configuration programmatically.
- Create configurations in memory.
- Discover imports programmatically.
- Build dependency graphs.
- Query dependency relationships.
- Execute individual contracts.
- Execute all configured contracts.
- Inspect normalized findings.
- Generate reports.
- Export graph data.
- Access performance information.
- Register custom contracts.
- Register extensions through documented mechanisms.

A developer should be able to run architecture analysis from another Python application without launching a subprocess or parsing CLI text.

## 20.1 Extension interfaces

Clearly define interfaces for:

- Import discovery backends.
- Source resolvers.
- Graph providers.
- Contract implementations.
- Policy evaluators.
- Report exporters.
- Configuration extensions.
- Integration plugins.

## 20.2 API stability

- Version public interfaces.
- Clearly distinguish public and internal APIs.
- Document deprecation policies.
- Avoid exposing internal implementation details unnecessarily.
- Provide compatibility tests for public APIs.

---

# 21. IDE, CI/CD and Developer Tool Integrations

**Sources: Tach parity, Import Linter community request #254 and Buttress extensions**

**Priority: High**

## 21.1 Pre-commit integration

Support running Buttress before commits.

Requirements:

- Pre-commit hook.
- Configurable commands and arguments.
- Useful terminal output.
- Proper exit codes.
- Selected-file or incremental workflows where safe.

## 21.2 GitHub Actions

Support:

- Installation in CI.
- Contract checking.
- Failure on violations.
- JSON and SARIF artifacts.
- Pull-request annotations through an integration layer.
- Baseline comparisons.
- Changed-file analysis.
- Cache reuse where safe.

## 21.3 Generic CI support

The core CLI must also work in generic CI systems without requiring GitHub-specific functionality.

## 21.4 Editor integrations

Import Linter has a community request for Flake8/VS Code integrations, and Tach has a VS Code extension.

Stage 1 must provide the capabilities necessary for editor integrations:

- Structured diagnostics.
- File and line locations.
- Stable finding identifiers.
- Efficient incremental analysis.
- Machine-readable output.
- Programmatic API.

Actual VS Code frontend/extension functionality is reserved for the later integration phase alongside Stage 2.

The architecture must not require the editor to independently implement dependency analysis.

## 21.5 Diagnostic interoperability

Design normalized findings so they can eventually be consumed through an editor protocol such as LSP.

The protocol integration should not become a second independent implementation of the contract engine.

---

# 22. Additional Enterprise Features

**Priority: High**

The following features extend Buttress beyond basic feature parity.

## 22.1 Architecture policy severity

Support configurable severities where appropriate:

- Error.
- Warning.
- Informational.

Allow CI policies to determine which severities cause failure.

Critical architectural contracts must not be silently downgraded.

## 22.2 Policy metadata

Allow contracts to include:

- Description.
- Rationale.
- Owner.
- Severity.
- Remediation guidance.
- Documentation URL.
- Tags.
- Creation metadata.

Display relevant metadata in reports.

## 22.3 Team and module ownership

Allow modules, packages and architectural domains to identify responsible teams or owners.

Use ownership information to:

- Group policy violations.
- Identify responsible teams.
- Generate ownership-oriented reports.
- Support decentralized architecture configuration.
- Help teams maintain their own package boundaries.

## 22.4 Deprecation policies

**Source: Tach parity**

Allow dependencies to be marked deprecated without necessarily failing checks immediately.

Requirements:

- Deprecate selected module relationships.
- Provide a reason.
- Optionally specify a removal date.
- Warn when deprecated relationships are used.
- Report affected import locations.
- Support migration guidance.
- Support eventual enforcement.

## 22.5 Dependency inventory

Provide comprehensive dependency inventory capabilities.

Include:

- Internal package relationships.
- External dependencies.
- First-party package relationships.
- Direct dependencies.
- Transitive dependencies.
- Undeclared dependencies.
- Unused declarations.
- Deprecated dependencies.
- Type-only relationships.
- Dynamic or unresolved relationships.

## 22.6 Architecture drift detection

Compare architecture state across revisions.

Requirements:

- Compare dependency graphs.
- Detect new dependency edges.
- Detect removed dependencies.
- Detect new cycles.
- Detect new contract violations.
- Detect newly introduced external dependencies.
- Identify changes in module ownership and policy where possible.

## 22.7 Policy conflict detection

Detect conflicting or redundant rules.

Examples:

- A dependency is simultaneously allowed and forbidden.
- A module is declared in conflicting layers.
- Two policies impose contradictory interface restrictions.
- An ignore rule makes an entire contract ineffective.
- A module is configured both as unchecked and explicitly restricted.

Provide explanations instead of silently selecting one policy.

## 22.8 Contract reachability and effectiveness

Detect contracts that:

- Match no project modules.
- Reference missing modules.
- Contain unused rules.
- Are completely bypassed by ignores.
- Have ineffective exclusions.
- Have conflicting configurations.

This helps ensure that a large policy configuration remains meaningful.

## 22.9 Security-conscious analysis

- Do not execute analysed project source code by default.
- Do not import arbitrary project modules merely to discover their dependencies.
- Avoid evaluating arbitrary configuration expressions.
- Validate plugin loading boundaries.
- Treat repository source and configuration as potentially untrusted input.
- Avoid leaking source contents into remote services.
- Keep source analysis local by default.
- Do not transmit telemetry without explicit, documented consent.

---

# 23. Stage 2 — UI and Frontend Features

The following capabilities are explicitly excluded from Stage 1.

They must be built in Stage 2 using the existing graph engine, normalized findings and public APIs.

## 23.1 Interactive dependency explorer

- Interactive package graph.
- Module-level dependency exploration.
- Expand and collapse package hierarchies.
- Mixed-depth graph expansion.
- Dependency filtering.
- Search modules.
- Show direct and transitive relationships.
- Inspect specific import chains.
- Explore dependencies in multiple directions.

Inspired by Import Linter #380.

## 23.2 Architecture visualization

- Layer diagrams.
- Multi-dimensional layer visualization.
- Module grouping.
- Package boundaries.
- Cycle visualization.
- Graph filtering.
- Import-chain highlighting.
- Dependency direction visualization.

## 23.3 Contract management interface

- Browse contracts.
- Inspect contract details.
- View violations.
- Explore configuration.
- Understand failed policies.
- Navigate between contracts and affected modules.

## 23.4 Analysis dashboard

- Dependency statistics.
- Module counts.
- Violation summaries.
- Circular dependency statistics.
- External dependency inventory.
- Architecture drift.
- Ownership-oriented views.
- Baseline and migration progress.

## 23.5 Visual diagnostics

- Clickable violation findings.
- Source-location navigation.
- Dependency path visualization.
- Remediation guidance.
- Related-module exploration.

The frontend must consume Stage 1 functionality through stable interfaces.

It must not duplicate graph construction or contract evaluation.

---

# 24. Feature Acceptance Requirements

A feature is not complete merely because a command, class or configuration option exists.

Every feature must meet the following applicable requirements:

1. Functional implementation.
2. Configuration validation.
3. Appropriate error handling.
4. Unit tests.
5. Integration tests.
6. Regression tests.
7. Documentation.
8. CLI or API exposure where relevant.
9. Large-project performance consideration.
10. Deterministic and reproducible behaviour.
11. Compatibility with the common finding and reporting architecture.
12. No production placeholder or fabricated result.

For example, implementing `buttress check` without actual contract evaluation is not a completed feature.

Likewise, implementing a JSON flag that simply serializes terminal text is not a proper JSON reporting implementation.

A feature must perform its advertised functionality correctly.

---

# 25. Competitor Feature-Parity Checklist

This section is the final functional parity checklist.

All non-UI capabilities must be accounted for.

## 25.1 Import Linter parity

- [ ] Root package configuration.
- [ ] Multiple root package configuration.
- [ ] External package inclusion.
- [ ] Type-checking import exclusion.
- [ ] Forbidden contract.
- [ ] Protected contract.
- [ ] Layers contract.
- [ ] Independence contract.
- [ ] Acyclic siblings contract.
- [ ] Optional layers.
- [ ] Layer containers.
- [ ] Exhaustive layers.
- [ ] Multiple modules per layer.
- [ ] Package descendant handling.
- [ ] Direct and indirect dependency detection.
- [ ] Wildcard module patterns.
- [ ] Import ignore rules.
- [ ] Recursive ignore patterns.
- [ ] Unmatched ignore reporting.
- [ ] Unmatched-ignore alerting levels.
- [ ] Broken-contract guidance.
- [ ] Custom contract types.
- [ ] Typed contract fields.
- [ ] Configuration validation.
- [ ] INI-to-TOML configuration migration considerations.
- [ ] `pyproject.toml` configuration.
- [ ] Custom configuration paths.
- [ ] CLI contract filtering.
- [ ] Cache controls.
- [ ] Cache directory configuration.
- [ ] Execution timing output.
- [ ] Verbose and debugging modes.
- [ ] Import graph caching.
- [ ] Graph export through DOT.
- [ ] Lazy import awareness.
- [ ] Import totals and module counts.
- [ ] Python programmatic configuration/API capabilities.
- [ ] Pre-commit workflow.
- [ ] Clear failure guidance.

The browser-based `explore` command is Stage 2, but its underlying graph and analysis functionality belongs to Stage 1.

## 25.2 Tach parity

- [ ] Module-based architecture configuration.
- [ ] Explicit allowed dependencies.
- [ ] Explicit forbidden dependencies.
- [ ] Wildcard dependency patterns.
- [ ] Module visibility.
- [ ] Utility modules.
- [ ] Unchecked modules.
- [ ] Root module policy.
- [ ] Module layers.
- [ ] Layer dependency direction.
- [ ] Closed-layer policies.
- [ ] Public interfaces.
- [ ] Symbol exposure patterns.
- [ ] Interface visibility.
- [ ] Exclusive interfaces.
- [ ] Inline ignore directives.
- [ ] Dependency deprecation warnings.
- [ ] Dependency synchronization.
- [ ] Configuration initialization.
- [ ] Interactive terminal module configuration.
- [ ] External dependency checking.
- [ ] Dependency reports.
- [ ] Usage reports.
- [ ] External dependency reports.
- [ ] JSON dependency maps.
- [ ] Dependency direction selection.
- [ ] Transitive dependency closure.
- [ ] Test impact analysis.
- [ ] Git base/head comparison.
- [ ] Pytest integration.
- [ ] Safe test-selection behaviour.
- [ ] Pre-commit installation.
- [ ] Multiple source roots.
- [ ] Workspace support.
- [ ] Domain-level configuration.
- [ ] Cross-domain dependency references.
- [ ] Cache support for analysis workflows.
- [ ] VS Code-compatible diagnostics and integration architecture.

The interactive graphical `show` interface is Stage 2.

Mermaid and other textual graph exports remain part of Stage 1.

## 25.3 Community-requested feature checklist

- [ ] Type-hint-only dependency allowances — Import Linter #384.
- [ ] Public-interface contract — Import Linter #379.
- [ ] Detailed contract instructions — Import Linter #370.
- [ ] Python `.pyi` file support — Import Linter #355.
- [ ] Validate ignored imports against contract scope — Import Linter #351.
- [ ] File-path and source-location reporting — Import Linter #344.
- [ ] Separate TOML configuration — Import Linter #328.
- [ ] Import chains for circular dependency violations — Import Linter #326.
- [ ] CLI layer visualization — Import Linter #320.
- [ ] Dynamic contract definitions — Import Linter #296.
- [ ] Full namespace package support — Import Linter #295.
- [ ] JSON reporting — Import Linter #291.
- [ ] Restrictions for unlisted third-party dependencies — Import Linter #278.
- [ ] Configurable additional Python paths — Import Linter #274.
- [ ] IDE and Flake8-compatible integration — Import Linter #254.
- [ ] Programmatic configuration and execution — Import Linter #246.
- [ ] Efficient wildcard-ignore evaluation — Import Linter #252.
- [ ] Multi-dimensional architectural layers — Tach #899.
- [ ] Per-module type-checking import policies — Tach #901.
- [ ] Baseline and gradual enforcement — Tach #900.
- [ ] Improved metadata and policy rationale — Tach #877.
- [ ] Cross-workspace module-level enforcement — Tach #942.
- [ ] Robust namespace package resolution — Tach #947.
- [ ] Reliable test-impact selection in `src` layouts — Tach #938.
- [ ] Dead-code discovery — Tach #935.
- [ ] Configuration JSON Schema generation — Tach #884.

Community requests should be rechecked against the latest releases before implementation. A request being present in an issue tracker does not necessarily mean the capability remains unimplemented.

---

# 26. Final Stage 1 Definition of Done

Stage 1 is considered complete only when the following conditions are met.

### Core functionality

- All required non-UI Import Linter capabilities are implemented.
- All required non-UI Tach capabilities are implemented.
- All selected community-requested capabilities are implemented.
- All accepted Buttress-specific Stage 1 features are implemented.
- The core functionality works without the frontend.

### Architecture

- Import discovery, graph construction and contract evaluation are independent components.
- Reporting does not duplicate business logic.
- A stable Python API exists.
- Extension interfaces are documented.
- The architecture supports Stage 2 without a major rewrite.

### Reliability

- No mock analysis results.
- No placeholder contract implementations presented as functional.
- No silently ignored configuration errors.
- No fabricated dependency relationships.
- No false claim of certainty for unresolved dynamic imports.
- Comprehensive automated tests.
- Accurate source locations.
- Deterministic results where applicable.

### Performance

- Full and incremental analysis work correctly.
- Caching is safe and effective.
- Large-repository benchmarks exist.
- Graph traversal and contract checking are efficient.
- Memory consumption is measured and controlled.

### Developer experience

- CLI is complete and documented.
- Installation through PyPI works.
- Pre-commit and CI workflows work.
- JSON and SARIF outputs are usable.
- Diagnostics explain violations.
- Python API and custom contracts are usable.

### Stage 2 readiness

- Graph data can be serialized.
- Findings have stable structures.
- Public analysis interfaces exist.
- The frontend will not require a new import scanner or independent contract engine.

---

# 27. Research References

The following are the primary sources used to establish the feature requirements. Issue trackers are living documents, so their current implementation status must be checked before each relevant feature is developed.

## Import Linter

**Repository and documentation**

- https://github.com/seddonym/import-linter
- https://import-linter.readthedocs.io/en/stable/
- https://import-linter.readthedocs.io/en/stable/release_notes/
- https://import-linter.readthedocs.io/en/stable/get_started/configure/
- https://import-linter.readthedocs.io/en/stable/contract_types/
- https://import-linter.readthedocs.io/en/stable/custom_contract_types/
- https://import-linter.readthedocs.io/en/stable/caching/
- https://import-linter.readthedocs.io/en/stable/api/

**Relevant community requests**

- https://github.com/seddonym/import-linter/issues/384
- https://github.com/seddonym/import-linter/issues/380
- https://github.com/seddonym/import-linter/issues/379
- https://github.com/seddonym/import-linter/issues/370
- https://github.com/seddonym/import-linter/issues/355
- https://github.com/seddonym/import-linter/issues/351
- https://github.com/seddonym/import-linter/issues/344
- https://github.com/seddonym/import-linter/issues/328
- https://github.com/seddonym/import-linter/issues/326
- https://github.com/seddonym/import-linter/issues/320
- https://github.com/seddonym/import-linter/issues/296
- https://github.com/seddonym/import-linter/issues/295
- https://github.com/seddonym/import-linter/issues/291
- https://github.com/seddonym/import-linter/issues/278
- https://github.com/seddonym/import-linter/issues/274
- https://github.com/seddonym/import-linter/issues/254
- https://github.com/seddonym/import-linter/issues/252
- https://github.com/seddonym/import-linter/issues/246

## Tach

**Repository and documentation**

- https://github.com/tach-org/tach
- https://docs.gauge.sh/
- https://docs.gauge.sh/getting-started/introduction/

**Relevant community requests**

- https://github.com/tach-org/tach/issues/942
- https://github.com/tach-org/tach/issues/947
- https://github.com/tach-org/tach/issues/938
- https://github.com/tach-org/tach/issues/935
- https://github.com/tach-org/tach/issues/901
- https://github.com/tach-org/tach/issues/900
- https://github.com/tach-org/tach/issues/899
- https://github.com/tach-org/tach/issues/884
- https://github.com/tach-org/tach/issues/877

---

**Final product requirement:** Buttress must combine comprehensive import analysis, explicit dependency policies, advanced architectural contracts, dependency management, detailed diagnostics, test-impact analysis, extensibility and enterprise-grade scalability into one coherent Python architecture enforcement product.

Stage 1 must deliver the entire non-UI product. Stage 2 must extend it with a frontend, not repair or replace an incomplete core.