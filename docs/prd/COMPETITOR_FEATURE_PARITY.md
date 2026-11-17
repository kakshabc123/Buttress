# Buttress — Competitor Feature Parity and Gap Analysis

**Product:** Buttress  
**Document:** Competitor Feature Parity  
**Primary Competitors:** Import Linter and Tach  
**Scope:** Complete Stage 1 functional parity, community-requested enhancements and Buttress-specific improvements  
**Stage 1:** CLI, Python API and core engine — no frontend  
**Stage 2:** UI, frontend and visual architecture exploration  
**Research Snapshot:** November 15, 2026

---

# 1. Purpose

This document defines the functionality Buttress must provide in comparison with Import Linter and Tach.

The objective is to establish a detailed parity specification so that important competitor capabilities are not overlooked during architecture design and implementation.

Buttress must provide:

1. All relevant non-UI functionality of Import Linter.
2. All relevant non-UI functionality of Tach.
3. Valuable features requested by developers through public GitHub issues and discussions.
4. Additional capabilities that improve reliability, scalability, maintainability and enterprise usability.

This document is not a proposal to copy the source code or internal architecture of either competitor.

Buttress must independently implement equivalent functionality through its own well-structured and extensible architecture.

## 1.1 Meaning of feature parity

Feature parity means that users must be able to achieve the same architectural analysis and enforcement outcomes available through the relevant competitor feature.

For example:

- If Import Linter can enforce forbidden dependencies, Buttress must enforce equivalent restrictions.
- If Tach can define explicit module dependencies, Buttress must support equivalent dependency declarations.
- If Tach can enforce public interfaces, Buttress must provide equivalent public-interface enforcement.
- If Import Linter supports exhaustive layers, Buttress must support exhaustive layer validation with equivalent semantics.
- If Tach supports test-impact analysis, Buttress must offer equivalent functionality through its own pytest integration.

Merely implementing a command or configuration property with the same name does not constitute parity.

The implementation must correctly reproduce the expected behaviour, including edge cases, validation and error handling.

## 1.2 Classification

| Classification | Meaning |
|---|---|
| IL parity | Import Linter functionality required in Buttress |
| Tach parity | Tach functionality required in Buttress |
| Both | Functionality available in both competitors, potentially through different mechanisms |
| Community gap | A capability requested by developers that is not fully covered by the existing tools |
| Buttress enhancement | An additional capability planned for Buttress |
| Stage 2 | Visual UI or frontend functionality deliberately deferred |

---

# 2. Competitor Research Snapshot

The following versions and documentation are the baseline for this parity analysis.

| Competitor | Reference version | Research reference |
|---|---|---|
| Import Linter | 2.16 | Released November 6, 2026 |
| Tach | 0.35.3 | Released October 6, 2026 |

Official repositories:

- Import Linter: https://github.com/seddonym/import-linter
- Import Linter documentation: https://import-linter.readthedocs.io/en/stable/
- Tach: https://github.com/tach-org/tach
- Tach documentation: https://docs.gauge.sh/

These versions are research baselines, not permanent compatibility targets. Before implementation and release, inspect the latest stable release, documentation, source code and relevant pull requests again.

## 2.1 Fundamental difference between the competitors

Import Linter focuses on analysing Python import relationships and validating architectural contracts against an import graph.

Tach focuses on explicit modular boundaries, declared dependencies, public interfaces and dependency enforcement between modules.

Both solve overlapping architectural problems, but they approach configuration and enforcement differently.

Buttress must combine both approaches instead of choosing one and omitting the other.

---

# 3. High-Level Feature Comparison

| Feature area | Import Linter | Tach | Buttress requirement |
|---|---|---|---|
| Python import discovery | Yes | Yes | Full |
| Dependency graph | Grimp-based | Native graph engine | Full unified graph |
| Direct dependency analysis | Yes | Yes | Full |
| Indirect dependency analysis | Yes | Graph-based analysis | Full |
| Forbidden dependencies | Yes | Equivalent through dependency restrictions | Full |
| Protected modules | Yes | Equivalent through visibility policies | Full |
| Explicit dependencies | Not its primary model | Yes | Full |
| Layered architecture | Yes | Yes | Full |
| Multiple independent layers | Yes | Yes, with different semantics | Full |
| Multi-dimensional layers | Not native | Requested | Enhanced |
| Module independence | Yes | Expressible through policies | Full |
| Circular dependency detection | Yes | Yes | Full |
| Public interfaces | Community request | Yes | Full |
| Module visibility | Related protected policy | Yes | Full |
| Utility modules | Not native equivalent | Yes | Full |
| Unchecked modules | Not native equivalent | Yes | Full |
| Dependency deprecation | Not equivalent natively | Yes | Full |
| Import suppression | Yes | Yes | Full |
| Unused suppression detection | Yes, unmatched import checking | Yes | Full |
| External dependency analysis | Optional external import graph | Yes | Full |
| Dependency synchronization | No equivalent first-class command | Yes | Full |
| Test-impact analysis | No first-class equivalent | Yes | Full |
| Pytest integration | No equivalent built-in plugin | Yes | Full |
| JSON dependency map | Feature request for JSON reports; graph export available | Yes | Full |
| JSON violation reports | Requested | Structured capabilities differ | Full |
| DOT graph export | Yes | Yes | Full |
| Mermaid export | Not the primary documented format | Yes | Full |
| Interactive graph exploration | Yes | Yes | Stage 2 |
| CLI initialization | Basic configuration workflow | Interactive initialization | Full |
| Interactive terminal configuration | Configuration-file driven | Yes | Full |
| Multiple source roots | Limited compared with Tach | Yes | Full |
| Domain-based configuration | Not native equivalent | Yes | Full |
| Cross-workspace module rules | Limited | Known open limitation | Full |
| Custom contract types | Yes | Different extension/configuration model | Full |
| Python programmatic API | Limited documented API | Python pytest integration and configuration model | Full |
| Caching | Import graph caching | Computation cache | Enhanced |
| IDE integration | Community requested | VS Code extension | Stage 2 integration |
| Configuration schema | Field validation | JSON Schema support | Full |

A crucial point: some features have similar names but different semantics. Buttress must support the underlying behaviour of both rather than simply merging configuration options.

---

# 4. Import Linter — Complete Parity Requirements

**Reference:** https://github.com/seddonym/import-linter

**Official documentation:** https://import-linter.readthedocs.io/en/stable/

Import Linter's central concept is the architectural contract.

Buttress must preserve the full capability of its five built-in contract types, their shared options and custom contract extension system.

## 4.1 Import graph construction

Import Linter uses Grimp to construct its Python import graph.

Buttress must provide an equivalent or more capable graph abstraction.

Required capabilities:

- Discover Python modules and packages.
- Discover imports across configured root packages.
- Support one root package.
- Support multiple root packages.
- Support package descendants.
- Build direct dependency relationships.
- Build transitive dependency relationships.
- Resolve import chains.
- Analyse dependency direction.
- Include external packages when configured.
- Support type-checking import exclusion.
- Preserve module and package identities.
- Support graph reuse across multiple contracts.
- Expose graph queries to custom contracts and programmatic consumers.

### Root package configuration

Import Linter supports both `root_package` and `root_packages`.

Buttress must support equivalent configuration.

It must not assume that every Python project contains exactly one top-level package.

### External package inclusion

Import Linter supports `include_external_packages`.

Buttress must support an equivalent capability to include external imports in the graph and architectural checks.

This must be configurable because scanning every external dependency can significantly increase graph size.

### Type-checking exclusion

Import Linter supports `exclude_type_checking_imports` as a top-level configuration option.

Buttress must support the same global behaviour and extend it to per-module and per-contract policies.

The more advanced policy is covered in the community-request section.

## 4.2 Forbidden contract

**Reference:** https://import-linter.readthedocs.io/en/stable/contract_types/forbidden/

Required parity:

- Define source modules.
- Define forbidden modules.
- Support multiple modules on both sides.
- Detect direct imports.
- Detect indirect dependency chains.
- Support descendants by default.
- Allow module-only matching using an equivalent of `as_packages = false`.
- Support wildcard module expressions.
- Support overlapping source and forbidden module scopes.
- Support external modules when external graph inclusion is enabled.
- Support ignored import expressions.
- Validate unmatched ignore expressions.
- Provide complete violation explanations.

Buttress must reproduce the documented package-descendant and overlapping-module behaviour, not implement a simplified one-to-one comparison.

**Acceptance example:**

If `app.database` is forbidden from depending on `app.api`, the violation must also be detected when:

```text
app.database.connection
    -> app.services.account
        -> app.api.auth
```

The report must identify the offending relationship and explain the chain.

## 4.3 Protected contract

**Reference:** https://import-linter.readthedocs.io/en/stable/contract_types/protected/

Required parity:

- Define protected modules.
- Define allowed importers.
- Support multiple protected modules.
- Support multiple allowed importers.
- Support wildcard expressions.
- Support package descendants by default.
- Support module-only matching.
- Support explicit ignore rules.
- Support external protected modules where configured.
- Report unauthorized importers.
- Explain why an importer is not permitted.

Important semantic distinction:

A protected contract restricts which modules may import a protected module.

This is not interchangeable with public-interface enforcement.

Buttress must retain this as an independently configurable policy.

## 4.4 Layers contract

**Reference:** https://import-linter.readthedocs.io/en/stable/contract_types/layers/

Required parity:

- Ordered layer definitions.
- Higher-to-lower dependency enforcement.
- Detection of forbidden reverse dependencies.
- Transitive dependency checking.
- Multiple modules within one layer.
- Multiple independent sibling modules within a layer.
- Optional layers.
- Multiple containers.
- Container-relative layer definitions.
- Exhaustive layer declarations.
- Exhaustive ignores.
- Layer validation.
- Cross-root-package layer definitions.
- Ignored import relationships.
- Appropriate validation for missing or repeated modules.

### Optional layers

Import Linter supports optional layers using parentheses around layer names.

Equivalent behaviour must exist in Buttress.

### Containers

Containers allow developers to define repeated layer structures beneath different parent packages.

Buttress must support this because large codebases often repeat the same architecture across multiple domains.

### Exhaustive contracts

The exhaustive mode must detect package modules that were added without being included in the declared layer architecture.

Allow explicit exclusions for modules that should not be included.

### Multiple items in one layer

Import Linter supports multiple sibling modules within one layer using `|` or `:` separators.

Such siblings are treated as independent.

Buttress must provide an equivalent capability.

## 4.5 Independence contract

**Reference:** https://import-linter.readthedocs.io/en/stable/contract_types/independence/

Required parity:

- Declare a group of independent modules.
- Prevent dependencies between group members.
- Detect dependencies in either direction.
- Detect indirect dependencies.
- Support nested package descendants.
- Support wildcard module names.
- Support ignored relationships.
- Explain the dependency path causing an independence violation.

Example:

```text
payments
notifications
authentication
```

These three modules must not depend on one another directly or transitively.

## 4.6 Acyclic siblings contract

**Reference:** https://import-linter.readthedocs.io/en/stable/contract_types/acyclic_siblings/

Required parity:

- Accept one or more ancestor packages.
- Inspect dependencies between sibling packages.
- Detect cycles between siblings.
- Include imports from their descendants when calculating package dependencies.
- Support configurable depth.
- Default depth equivalent to Import Linter's documented default of 10.
- Support skipped descendants.
- Preserve dependency information from deeper nested imports.
- Identify cycles.
- Identify dependencies responsible for cycles.
- Support ignored import expressions.

Buttress must distinguish between module-level cycles and cycles between package siblings.

These represent different architectural problems.

## 4.7 Shared contract configuration options

Import Linter provides shared options across contracts.

Buttress must provide equivalents for:

- `ignore_imports`.
- Wildcard ignore expressions.
- `unmatched_ignore_imports_alerting`.
- Error, warning and disabled alerting behaviour.
- `broken_contract_guidance`.

Ignored imports must be counted and visible in results.

Buttress should improve this mechanism by supporting:

- Global guidance.
- Contract-specific guidance.
- Policy-specific guidance.
- Suppression reasons.
- Suppression expiry.
- Unused-ignore detection.
- Scope validation.

Import Linter's unmatched-ignore behaviour is an important parity requirement. Buttress must not silently accept ineffective suppressions.

## 4.8 Custom contract types

**Reference:** https://import-linter.readthedocs.io/en/stable/custom_contract_types/

Import Linter provides a custom contract extension system.

Buttress must provide equivalent and more extensible functionality.

Required capabilities:

- Custom contract base class or protocol.
- Contract registration.
- Configuration-based contract discovery.
- Custom configuration fields.
- Validation of custom configuration.
- Access to the shared dependency graph.
- Structured contract results.
- Custom guidance.
- Custom reporting metadata.
- Documentation for contract authors.
- A stable public extension API.

Import Linter documents fields such as:

- `StringField`
- `BooleanField`
- `IntegerField`
- `EnumField`
- `ModuleField`
- `ModuleExpressionField`

Buttress should provide equivalent field validation through a consistent typed configuration model.

A custom contract must not have to implement its own import scanner or report renderer.

---

# 5. Import Linter — CLI, Configuration and Other Capabilities

## 5.1 Configuration formats

Import Linter currently documents support for:

- `setup.cfg`
- `.importlinter`
- `pyproject.toml`

Buttress must provide:

- Primary TOML configuration.
- `pyproject.toml` integration.
- Standalone TOML configuration.
- Explicit configuration file paths.
- Deterministic discovery order.
- Configuration validation.
- Clear migration guidance.
- Multiple configuration files where required.

Suggested primary format:

```text
pyproject.toml

[tool.buttress]
```

Buttress should additionally support a standalone configuration file for large repositories that prefer separating architecture policies from build configuration.

## 5.2 CLI capabilities

Import Linter offers:

- `lint-imports`
- `import-linter lint`
- Contract-specific selection.
- Custom configuration paths.
- Cache-directory selection.
- Cache disabling.
- Debug mode.
- Timing output.
- Verbose mode.
- Logo suppression.
- Version information.
- Pre-commit usage.

Buttress must support all equivalent capabilities.

The actual CLI should use Buttress-specific command names.

## 5.3 Graph drawing

Import Linter has a `drawgraph` command that exports graph data in DOT format.

Buttress must support:

- DOT output.
- Import totals.
- Module counts.
- Lazy-import indication.
- Cycle-breaker identification.
- Multiple package graph exports.
- Output to standard output.
- Output to a specified file.

Equivalent graph data and export capabilities belong to Stage 1.

## 5.4 Interactive graph exploration

Import Linter provides browser-based architecture exploration through its `explore` command.

This is explicitly Stage 2.

The graph data, import information, metadata and analysis endpoints required for exploration must be designed in Stage 1.

No browser UI implementation is required in Stage 1.

## 5.5 Caching

**Reference:** https://import-linter.readthedocs.io/en/stable/caching/

Import Linter caches the graph-building phase through its Grimp-based implementation.

Buttress must support:

- Persistent import graph caching.
- Reuse across contract checks.
- Configurable cache location.
- Cache disabling.
- Cache invalidation.
- Cache integrity.
- Cache statistics.
- Performance timings.

Buttress should improve on Import Linter's documented limitations by providing safe concurrency behaviour.

A particularly important detail: Import Linter's documentation states that its cache is not currently concurrency-safe. Buttress must not reproduce this limitation.

## 5.6 Python API

Import Linter exposes a limited documented Python API, including configuration reading.

Buttress must provide a complete programmatic API.

Users must be able to:

- Define configuration in memory.
- Load configuration.
- Build an import graph.
- Inspect dependencies.
- Execute contracts.
- Access findings.
- Generate reports.
- Create custom contracts.
- Execute selected analysis workflows.

The API must be usable without launching a CLI subprocess.

---

# 6. Tach — Complete Parity Requirements

**Repository:** https://github.com/tach-org/tach

**Documentation:** https://docs.gauge.sh/

Tach must be treated as a complete architectural-policy system, not merely a faster version of Import Linter.

Buttress must support its module-oriented approach as well as its CLI capabilities.

## 6.1 Explicit module configuration

Tach defines Python modules and their permitted dependency relationships through `tach.toml`.

Buttress must provide equivalent explicit module declarations.

Supported configuration properties must include:

### Module path

Identify a module by its Python import path.

### Grouped paths

Allow multiple modules to share the same policy configuration where appropriate.

### `depends_on`

Define modules that are permitted dependencies.

### `cannot_depend_on`

Define explicitly prohibited dependencies.

Prohibited dependencies must take precedence over permitted dependency declarations.

### `layer`

Assign a module to a configured architectural layer.

### `visibility`

Restrict which other modules can import the declared module.

### `utility`

Mark a utility module as available to other modules without requiring each consumer to declare a separate dependency.

Utility privileges must not bypass explicitly forbidden architectural rules.

### `unchecked`

Allow a module to participate in the architecture model without having its outgoing dependencies checked.

Unchecked modules must remain visible in reports and must be distinguishable from unconfigured modules.

### Glob patterns

Support glob expressions for module declarations and dependencies.

More specific declarations must have documented, deterministic precedence over broad patterns.

### Exact dependency validation

Detect both:

- Actual imports that violate declared dependency permissions.
- Declared dependency permissions that are no longer used.

Support strict and non-strict validation.

## 6.2 Public interfaces

**Reference:** https://docs.gauge.sh/usage/interfaces/

This is one of Tach's most important capabilities.

Buttress must implement a complete public-interface enforcement mechanism.

Required functionality:

- Define interfaces independently of module declarations.
- Define public symbols.
- Define permitted submodules.
- Support regular-expression patterns.
- Restrict which external modules can use an interface.
- Restrict the modules to which an interface applies.
- Support exclusive interfaces.
- Support multiple interfaces for one module.
- Detect imports that bypass a public interface.
- Identify non-public imported members.
- Provide precise file and line diagnostics.
- Support cross-package interfaces.

### Interface visibility

Define which modules are allowed to use a particular interface.

### Exclusive interfaces

When an interface is exclusive for a specified consumer, access through alternative non-approved interfaces must be rejected according to the configured policy.

### Multiple interface definitions

Support multiple matching interface definitions and implement the documented rule that an import matching an applicable allowed interface can be accepted.

Do not merge interface definitions in a way that accidentally exposes every internal symbol.

### Public interface and protected contract are separate

Buttress must provide both:

1. Protected-module policies: who can import a module.
2. Public-interface policies: which parts of a module a consumer may access.

These concepts must coexist.

## 6.3 Layered architecture

**Reference:** https://docs.gauge.sh/usage/layers/

Tach supports ordered architectural layers.

Buttress must provide equivalent support.

Required behaviour:

- Configure ordered layers.
- Assign modules to layers.
- Higher layers may depend on lower layers.
- Lower layers may not depend on higher layers.
- Support multiple modules in a layer.
- Support same-layer dependencies through explicit declarations.
- Support closed layers.
- Support strict dependency declaration across layers.
- Validate invalid layer assignments.
- Detect cycles where configured.

### Closed layers

Closed layers require consumers to use the immediate architectural boundary instead of bypassing intermediate layers.

Example:

```text
UI
 |
Commands
 |
Core
```

Under closed-layer rules, UI may access Commands, but it may not bypass Commands and access Core directly.

### Explicit cross-layer dependencies

Tach supports `layers_explicit_depends_on`.

Buttress must support an equivalent setting that determines whether cross-layer relationships also need explicit dependency declarations.

### Multi-dimensional layers

This extends the ordinary ordered layer model.

Buttress must support independent architectural dimensions, such as:

- Responsibility.
- Stability.
- Security boundary.
- Deployment boundary.
- Ownership domain.

One module can belong to one architectural category within each configured dimension.

This is an additional requirement informed by Tach issue #899.

## 6.4 Root-module handling

Tach provides policies for handling code inside source roots that is not explicitly assigned to a module.

Buttress must support equivalent behaviour.

Required modes:

- Ignore.
- Allow.
- Dependencies only.
- Forbid.

The default and strict behaviour must be configurable.

This is important because large repositories often contain scripts, shared files and transitional code outside explicitly managed modules.

## 6.5 Circular dependency enforcement

Tach supports a global circular-dependency enforcement setting.

Buttress must provide:

- Acyclic graph validation.
- Direct circular dependency detection.
- Indirect circular dependency detection.
- Cross-module cycles.
- Cross-package cycles.
- Strongly connected component identification.
- Clear cycle paths.
- Optional cycle-breaking analysis.
- Configurable policy severity.

The system must also support Import Linter's more specific acyclic-sibling contract.

---

# 7. Tach — Module Lifecycle, Exceptions and Governance

## 7.1 Utility modules

Support Tach's utility-module semantics.

Requirements:

- Declare modules as utilities.
- Allow other modules to use utilities without individually listing them in `depends_on`.
- Make utility status visible.
- Allow explicit restrictions to take precedence.
- Avoid accidental unrestricted dependency access.

## 7.2 Unchecked modules

Support incremental adoption.

Requirements:

- Mark a module unchecked.
- Avoid enforcing its outgoing dependencies where configured.
- Preserve its incoming dependency relationships.
- Keep it visible in the graph and reports.
- Identify unchecked modules in reports.
- Provide a way to transition checked modules into enforcement.
- Support strict enforcement over time.

Unchecked modules must not disappear from the architecture model.

## 7.3 Dependency deprecation

**Reference:** https://docs.gauge.sh/usage/deprecate/

Tach allows individual dependency relationships to be marked deprecated.

Buttress must provide equivalent functionality.

Requirements:

- Mark selected dependencies deprecated.
- Continue allowing them temporarily.
- Report each use.
- Provide migration guidance.
- Support optional removal deadlines.
- Support severity settings.
- Allow deprecated dependencies to become forbidden later.

A deprecated dependency must be clearly distinguished from a prohibited dependency.

## 7.4 Inline ignore directives

**Reference:** https://docs.gauge.sh/usage/tach-ignore/

Buttress must support source-level suppression directives.

Required functionality:

- Inline suppression comments.
- Rule-specific suppression.
- Optional reasons.
- Suppression validation.
- Unused-ignore reporting.
- Configurable severity for unused suppressions.
- Consistent handling across contracts.
- Suppression reports.

These directives must integrate with the shared suppression engine rather than each contract inventing a separate mechanism.

---

# 8. Tach — External Dependency Management

**Reference:** `tach check-external`

Buttress must provide equivalent third-party dependency validation.

Requirements:

- Detect imports from external Python packages.
- Identify the corresponding installed distributions.
- Compare imports with declared project dependencies.
- Support `pyproject.toml`.
- Support `requirements.txt`.
- Support package-specific dependency declarations.
- Support optional dependency groups.
- Support exclusions.
- Support module-to-distribution-name mapping.
- Handle differences between import names and package distribution names.
- Support namespace packages.
- Support multi-package repositories.
- Report undeclared dependencies.
- Report unused declared dependencies where appropriate.

Example:

```python
from PIL import Image
```

The imported module name is `PIL`, while its distribution name is `pillow`.

Buttress must not assume that the two names are identical.

### External dependency checks in monorepos

For a repository containing multiple packages, validate dependencies against the appropriate package's dependency declarations.

An import from another workspace package must not be incorrectly treated as an arbitrary installed third-party dependency.

Cross-package dependency relationships must also be visible to the main architecture engine.

---

# 9. Tach — Dependency Synchronization

**Reference:** `tach sync`

Tach provides an important workflow for synchronizing architecture declarations with discovered imports.

Buttress must provide equivalent functionality with safer change management.

Required functionality:

- Discover actual module dependencies.
- Compare discovered dependencies with configured dependencies.
- Add missing dependency declarations.
- Identify unused dependency declarations.
- Remove deleted modules from configuration when explicitly requested.
- Support exclusions.
- Support selected module synchronization.
- Preserve unrelated configuration.
- Validate the generated result.
- Generate a clear diff.
- Support dry-run.
- Require explicit approval before applying destructive changes.

### Synchronization safety

A synchronization command must never automatically weaken architecture restrictions without making that change visible.

It must distinguish between:

- Observed dependencies.
- Permitted dependencies.
- Intended architectural dependencies.

The existence of an import does not automatically mean that the dependency should be allowed.

---

# 10. Tach — CLI and Reporting Parity

Buttress must implement the non-UI capabilities of Tach's documented CLI.

| Tach command | Buttress capability | Stage |
|---|---|---|
| `tach init` | Initialize project configuration | 1 |
| `tach mod` | Interactive terminal module configuration | 1 |
| `tach sync` | Synchronize declared and actual dependencies | 1 |
| `tach check` | Enforce module and interface boundaries | 1 |
| `tach check-external` | Check external dependency declarations | 1 |
| `tach report` | Generate dependency, usage and external reports | 1 |
| `tach map` | Export JSON dependency maps | 1 |
| `tach test` | Run impacted tests | 1 |
| `tach install` | Install developer workflow integrations | 1 |
| `tach show --mermaid` | Equivalent textual graph export | 1 |
| `tach show` interactive visualization | Interactive graph interface | 2 |
| `tach show --web` | Browser-based visualization | 2 |

## 10.1 Initialization

Provide guided initialization.

Requirements:

- Detect project root.
- Detect Python source roots.
- Discover package boundaries.
- Identify existing modules.
- Suggest an initial architecture configuration.
- Validate suggested configuration.
- Allow manual adjustments.
- Provide a non-interactive mode.

## 10.2 Interactive module editor

Provide a terminal-based module editor.

This is not the Stage 2 frontend.

Requirements:

- Navigate repository folders.
- Mark module boundaries.
- Select source roots.
- Mark utility modules.
- Mark unchecked modules.
- Configure dependencies.
- Save and validate configuration.

## 10.3 Dependency reports

Support reporting for:

- Module dependencies.
- Module usages.
- External dependencies.
- Direct import locations.
- Module grouping.
- Selected dependency modules.
- Selected usage modules.
- Raw output.

Reports must identify actual source locations and be useful for manual investigation.

## 10.4 Dependency map

Provide machine-readable JSON mapping between files and their dependencies.

Support:

- Dependency direction.
- Reverse dependency direction.
- Dependency closure.
- Output to stdout.
- Output to a file.
- Filtering.
- Deterministic key ordering.

## 10.5 Integration installation

Provide a convenient way to install Buttress into supported developer workflows.

Examples include:

- Pre-commit.
- Development environment.
- CI configuration templates.

Installation commands must not silently overwrite an existing configuration.

---

# 11. Tach — Test-Impact Analysis and Pytest

**Reference:** `tach test` and Tach's pytest plugin.

This is a significant feature and must not be omitted from parity merely because Import Linter does not offer an equivalent built-in workflow.

## 11.1 Changed-code analysis

Determine which Python modules changed between a base revision and a target revision.

Support:

- Git base revision.
- Git head revision.
- Current filesystem state.
- Changed and deleted files.
- Module path resolution.
- Multiple source roots.
- Monorepositories.

## 11.2 Impact analysis

Use dependency relationships to identify tests potentially affected by changed modules.

Requirements:

- Identify direct dependents.
- Identify transitive dependents.
- Identify impacted test modules.
- Handle test fixtures and shared utilities.
- Include tests that depend indirectly on changed code.
- Explain why a test was selected.

## 11.3 Pytest integration

Provide a pytest plugin.

Requirements:

- Work with normal pytest execution.
- Identify tests that are potentially unaffected.
- Provide an observation-only mode.
- Provide an explicit test-skipping mode.
- Accept base and head revisions.
- Allow verbose reports.
- Support standard pytest arguments.
- Provide a way to disable the plugin.
- Fall back safely when impact analysis cannot be trusted.

## 11.4 Safe test selection

Test-impact analysis must be conservative.

Buttress must not incorrectly exclude tests because of:

- Dynamic imports.
- Reflection.
- Shared fixtures.
- Plugin registration.
- Runtime dependency injection.
- Global configuration.
- External test resources.
- Changed test infrastructure.
- Unresolved dependencies.

When correctness is uncertain, select more tests rather than fewer.

## 11.5 Test-result caching

Provide caching based on the relevant analysis and execution inputs.

Potential cache inputs:

- Python interpreter version.
- Source contents.
- Tests.
- Dependency declarations.
- Explicitly configured file dependencies.
- Environment variable dependencies.
- Git base and head revisions.
- Relevant configuration.

Unlike a simplistic command-output cache, Buttress should maintain enough metadata to determine whether reuse is safe.

---

# 12. Tach — Configuration, Workspaces and Ownership

## 12.1 Configuration file

Tach uses `tach.toml`.

Buttress should provide its own documented TOML configuration while supporting equivalent configuration functionality.

## 12.2 Source roots

Support multiple source roots.

Examples:

```text
packages/core/src
packages/api/src
packages/payments/src
```

Module resolution must be correct even when Python code is distributed across separate directories.

## 12.3 Excluded paths

Support:

- Directory exclusions.
- File exclusions.
- Glob patterns.
- Generated-code exclusions.
- Test-directory exclusions.
- Build-directory exclusions.
- Configurable `.gitignore` behaviour.

Tach supports configurable Git-ignore handling, so Buttress must provide equivalent control.

## 12.4 Workspace packages

Support repositories containing multiple `pyproject.toml` files and independently packaged Python projects.

Requirements:

- Detect each workspace package.
- Identify first-party source roots.
- Resolve dependencies across packages.
- Associate dependencies with the correct package.
- Apply architecture rules across package boundaries.
- Preserve a unified graph.
- Support independent package configurations.
- Support repository-wide validation.

## 12.5 Namespace packages

Support namespace packages, including PEP 420 behaviour.

Requirements:

- Discover packages without `__init__.py` files.
- Handle multiple namespace-package locations.
- Support namespace packages spread across workspace packages.
- Avoid confusing separate distributions sharing the same namespace.
- Resolve import ownership using source paths and reliable metadata.
- Handle external namespace packages.
- Avoid relying exclusively on `top_level.txt`.

## 12.6 Domain configuration

Support decentralized configuration similar to Tach's `tach.domain.toml`.

Requirements:

- Allow local architecture configuration files.
- Allow teams to own module policies.
- Support domain-relative module paths.
- Support references across domains.
- Support shared root configuration.
- Detect conflicting declarations.
- Support workspace-wide validation.
- Integrate with repository ownership metadata such as `CODEOWNERS`.

This is essential for enterprise codebases with different teams maintaining independent modules.

---

# 13. Community-Requested Capabilities

The following gaps are based on actual developer requests in public repositories.

They must be considered during Buttress design and implementation.

The issue links are references to the original requests, not proof that the feature is still missing in every subsequent release. Recheck issue activity and merged pull requests before treating any as an unimplemented feature.

## 13.1 Import Linter requests

| Issue | Requested capability | Buttress requirement |
|---|---|---|
| [#384](https://github.com/seddonym/import-linter/issues/384) | Allow imports for type hints | Per-policy type-only dependency allowances |
| [#380](https://github.com/seddonym/import-linter/issues/380) | Expand a package in-place at mixed graph depths | Stage 2 mixed-depth graph exploration |
| [#379](https://github.com/seddonym/import-linter/issues/379) | Public interface contract | Stage 1 public-interface enforcement |
| [#370](https://github.com/seddonym/import-linter/issues/370) | Common instructions argument for contracts | Shared and contract-specific remediation guidance |
| [#355](https://github.com/seddonym/import-linter/issues/355) | `.pyi` file support | Stub-file import analysis |
| [#351](https://github.com/seddonym/import-linter/issues/351) | Reject ignored imports outside contract scope | Scope-aware suppression validation |
| [#344](https://github.com/seddonym/import-linter/issues/344) | Show file path instead of only module name | File and line-level diagnostics |
| [#328](https://github.com/seddonym/import-linter/issues/328) | Separate TOML configuration | Standalone configuration file |
| [#326](https://github.com/seddonym/import-linter/issues/326) | Show imports responsible for acyclic-sibling violations | Detailed cycle dependency paths |
| [#320](https://github.com/seddonym/import-linter/issues/320) | Visualize layers through CLI | Stage 1 terminal layer representation |
| [#296](https://github.com/seddonym/import-linter/issues/296) | Dynamic contracts | In-memory configuration, Python API and contract-generation hooks |
| [#295](https://github.com/seddonym/import-linter/issues/295) | Full namespace package support | Strong namespace and multi-source resolution |
| [#291](https://github.com/seddonym/import-linter/issues/291) | JSON output | Structured findings and machine-readable reporting |
| [#278](https://github.com/seddonym/import-linter/issues/278) | Forbid all third-party imports without enumerating each | Third-party category policies |
| [#274](https://github.com/seddonym/import-linter/issues/274) | Additional source paths | Configurable source roots and monorepo support |
| [#254](https://github.com/seddonym/import-linter/issues/254) | Flake8 / editor integration | Structured diagnostics and future editor integration |
| [#252](https://github.com/seddonym/import-linter/issues/252) | Optimize wildcard ignore processing | Efficient matching and ignore evaluation |
| [#260](https://github.com/seddonym/import-linter/issues/260) | Improve performance of large forbidden contracts | Large-graph optimization |
| [#258](https://github.com/seddonym/import-linter/issues/258) | Benchmarking with CodSpeed | Performance regression benchmarks |
| [#246](https://github.com/seddonym/import-linter/issues/246) | Configure and run programmatically | Complete Python API |

### Important interpretation

#### Type-hint-only imports

Import Linter's `exclude_type_checking_imports` is global.

The request in #384 is more specific: certain package relationships should be permissible only for type-hint purposes.

Buttress should distinguish:

1. Imports guarded by `TYPE_CHECKING`.
2. Ordinary runtime imports used in annotations.
3. Forward-reference annotations.
4. Type-only dependencies detected through static analysis.

An import that executes at module initialization must not automatically be treated as safe merely because its imported object appears in a type annotation.

Policies must make this distinction explicit.

#### Dynamic contracts

Issue #296 discusses making contracts configurable through runtime Python APIs or hooks, rather than relying solely on static configuration files.

This must be addressed through Buttress's programmatic API and extensible contract-generation system.

#### Namespace package support

Import Linter 2.9 introduced support for namespace packages as root packages, but issue #295 asks for broader support for independently evolving modules under shared namespaces.

Buttress must support the broader use case rather than merely checking whether the top-level namespace can be supplied.

#### File-level diagnostics

The requested improvement in #344 is important because module names alone are inconvenient for developers and integrations.

Buttress must identify the exact importing file, line and import statement.

#### Ignore validation

Issue #351 specifically identifies ignores which refer to existing imports but have no relevance to the contract's scope.

Buttress should validate both the existence and actual effectiveness of suppression expressions.

---

## 13.2 Tach requests

| Issue | Requested capability | Buttress requirement |
|---|---|---|
| [#947](https://github.com/tach-org/tach/issues/947) | Namespace resolution fails for packages lacking `top_level.txt` | Metadata-independent namespace resolution |
| [#942](https://github.com/tach-org/tach/issues/942) | Module-level rules across workspace packages | Unified cross-workspace graph and enforcement |
| [#938](https://github.com/tach-org/tach/issues/938) | Pytest plugin skips changed module's own tests with `src` layout | Correct source-root-aware test selection |
| [#935](https://github.com/tach-org/tach/issues/935) | Dead-code discovery | Candidate module and symbol discovery |
| [#905](https://github.com/tach-org/tach/issues/905) | Place modules into layer-specific graph subgroups | Stage 2 graph visualization |
| [#901](https://github.com/tach-org/tach/issues/901) | Per-module `ignore_type_checking_imports` | Granular type-checking policy |
| [#899](https://github.com/tach-org/tach/issues/899) | Multi-dimensional layers | Independent architecture dimensions |
| [#886](https://github.com/tach-org/tach/issues/886) | Pre-commit hook concerns | Reliable pre-commit integration and documented installation |
| [#894](https://github.com/tach-org/tach/issues/894) | Prefer pytest plugin over a separate test runner | First-class pytest integration |

### Additional interpretation

#### Cross-workspace policies

Tach already supports source roots and cross-package external dependency checks.

However, issue #942 identifies a gap in applying the module-level dependency graph and architecture constraints across workspace packages.

Buttress must use one logical graph across all configured first-party workspaces.

#### Namespace resolution

Issue #947 identifies false positives where namespace-package resolution is confused by installed external packages sharing the same top-level namespace.

Buttress must not rely only on distribution metadata to establish which source owns a module.

#### Test-impact analysis

Issue #938 identifies an important correctness problem involving `src/` layouts.

Buttress's tests must verify that changed source modules and their own tests are not incorrectly excluded.

#### Dead-code discovery

Issue #935 correctly recognizes that Python's dynamic nature prevents guaranteed dead-code determination through static analysis alone.

Buttress must report potentially unused modules and symbols as candidates, not guaranteed dead code.

#### Multi-dimensional layers

Issue #899 requests architectural dimensions beyond a single vertically ordered layer list.

Buttress must support multiple independent dimensions.

#### Per-module type-checking policy

Issue #901 identifies the limitation of applying one `ignore_type_checking_imports` setting globally.

Buttress must allow different modules and contracts to use different policies.

### Important clarification regarding Tach issue #900

https://github.com/tach-org/tach/issues/900

This issue is titled "implement a baseline system for new python code", but its body concerns enforcing Tach's own migration from Python to Rust.

It should not be treated as a request for a conventional architectural violation baseline.

Buttress's proposed baseline feature remains valuable as an independent enhancement for teams adopting architecture rules incrementally.

---

# 14. Buttress-Specific Improvements Beyond Competitor Parity

The following are requirements that should make Buttress more complete than a direct combination of Import Linter and Tach.

## 14.1 Unified dependency representation

Rather than maintaining separate graph models for different contracts, build one normalized dependency graph.

It must support:

- Module dependencies.
- Package dependencies.
- File-level relationships.
- Symbol-level import information where available.
- Runtime imports.
- Type-only imports.
- Lazy imports.
- Conditional imports.
- First-party dependencies.
- External dependencies.
- Namespace relationships.
- Workspace relationships.

All policies must use this shared representation.

## 14.2 Finding and diagnostic engine

Build one normalized finding model.

A finding must contain, where applicable:

- Finding identifier.
- Contract identifier.
- Rule identifier.
- Source module.
- Destination module.
- Source file.
- Line and column.
- Import statement.
- Dependency chain.
- Severity.
- Policy description.
- Policy rationale.
- Suppression information.
- Remediation guidance.

Terminal, JSON, SARIF, pytest integration and future frontend reporting must consume this same finding model.

## 14.3 General architecture baseline

Allow teams to introduce Buttress to repositories with existing violations.

Requirements:

- Generate a baseline.
- Compare subsequent analysis to the baseline.
- Identify newly introduced violations.
- Identify resolved violations.
- Update the baseline explicitly.
- Integrate with CI.
- Support contract-specific baselines.
- Keep baseline entries inspectable and version-controlled.

## 14.4 Architecture drift detection

Compare different code revisions.

Identify:

- New import relationships.
- Removed relationships.
- Newly introduced cycles.
- Newly forbidden dependencies.
- New external imports.
- Changes to public interfaces.
- Changes to declared dependencies.
- Changes in ownership or architectural grouping.

## 14.5 Better diagnostics and explanations

Provide commands for explaining dependency relationships and violations.

Developers must understand:

- What imported what.
- How the dependency chain was formed.
- Which rule was violated.
- Why the rule exists.
- Which file contains the offending import.
- How to resolve it.

## 14.6 Policy effectiveness analysis

Detect:

- Contracts matching no modules.
- Rules referencing nonexistent modules.
- Redundant rules.
- Conflicting rules.
- Ineffective ignores.
- Unused policies.
- Modules without an intended policy.
- Excessive unrestricted access.
- Unchecked modules that remain ungoverned.

## 14.7 Enterprise scalability

The complete engine must support:

- Thousands of files.
- Large module counts.
- Extensive dependency graphs.
- Multiple packages.
- Large monorepositories.
- Many architectural contracts.
- Large numbers of wildcard expressions.
- Reliable concurrent CI execution.
- Incremental analysis.
- Safe persistent caching.

---

# 15. Features Excluded from Stage 1

Stage 1 is the complete non-UI product.

The following graphical interfaces are deferred.

| Feature | Reference | Stage |
|---|---|---|
| Import Linter browser exploration | `import-linter explore` | 2 |
| Import Linter interactive graph UI | Import Linter UI | 2 |
| Tach web graph viewer | `tach show --web` | 2 |
| Interactive browser graph navigation | Both | 2 |
| Visual layer graph | Both | 2 |
| Graph expansion and collapse interface | Import Linter #380 | 2 |
| Layer-specific graph subgroups | Tach #905 | 2 |
| Contract management dashboard | Buttress | 2 |
| Visual architecture dashboard | Buttress | 2 |
| VS Code visual diagnostics extension | Tach / Import Linter requests | 2 |

However, Stage 1 must provide the underlying functionality needed for Stage 2.

The following remain in Stage 1:

- Graph construction.
- Graph traversal.
- DOT export.
- Mermaid export.
- JSON dependency maps.
- Terminal layer representation.
- Text-based dependency reports.
- Programmatic analysis interfaces.
- Normalized findings.
- Stable result schemas.
- Graph serialization.

The frontend must not implement a separate dependency engine.

---

# 16. Consolidated Feature Parity Matrix

This is the main implementation checklist for Stage 1.

| ID | Capability | Reference | Stage 1 requirement |
|---|---|---|---|
| P01 | Python import discovery | Both | Required |
| P02 | Direct dependency analysis | Both | Required |
| P03 | Transitive dependency analysis | Both | Required |
| P04 | Dependency graph | Both | Required |
| P05 | Multiple root packages | IL | Required |
| P06 | Multiple source roots | Tach | Required |
| P07 | External dependency discovery | Both | Required |
| P08 | Forbidden contract | IL | Required |
| P09 | Protected contract | IL | Required |
| P10 | Layer contract | Both | Required |
| P11 | Independence contract | IL | Required |
| P12 | Acyclic siblings contract | IL | Required |
| P13 | Explicit module dependencies | Tach | Required |
| P14 | Prohibited module dependencies | Tach | Required |
| P15 | Public interfaces | Tach | Required |
| P16 | Visibility restrictions | Tach | Required |
| P17 | Utility modules | Tach | Required |
| P18 | Unchecked modules | Tach | Required |
| P19 | Dependency deprecation | Tach | Required |
| P20 | Closed layers | Tach | Required |
| P21 | Exhaustive layers | IL | Required |
| P22 | Optional layers | IL | Required |
| P23 | Containers | IL | Required |
| P24 | Multi-item independent layers | IL | Required |
| P25 | Multi-dimensional layers | Community | Required |
| P26 | Custom contracts | IL | Required |
| P27 | Shared contract options | IL | Required |
| P28 | Inline ignores | Tach | Required |
| P29 | Configuration-based ignores | IL | Required |
| P30 | Unused suppression validation | Both | Required |
| P31 | Scope-aware ignore validation | IL request | Required |
| P32 | External dependency validation | Tach | Required |
| P33 | Third-party category restrictions | IL request | Required |
| P34 | Dependency synchronization | Tach | Required |
| P35 | Dependency map | Tach | Required |
| P36 | Dependency and usage reports | Tach | Required |
| P37 | JSON output | Both / IL request | Required |
| P38 | DOT output | Both | Required |
| P39 | Mermaid output | Tach | Required |
| P40 | File-level diagnostics | Tach / IL request | Required |
| P41 | Import-chain explanation | IL / Tach | Required |
| P42 | Configuration discovery and validation | Both | Required |
| P43 | Standalone configuration | IL request | Required |
| P44 | Domain configuration | Tach | Required |
| P45 | Namespace package support | Both / requests | Required |
| P46 | Cross-workspace module policies | Tach request | Required |
| P47 | Incremental architecture adoption | Tach | Required |
| P48 | General architecture baseline | Buttress | Required |
| P49 | Test-impact analysis | Tach | Required |
| P50 | Pytest plugin | Tach | Required |
| P51 | Test execution caching | Tach | Required |
| P52 | Custom dependency policies | Buttress | Required |
| P53 | Python programmatic API | Both / IL request | Required |
| P54 | Plugin and extension architecture | IL | Required |
| P55 | Pre-commit integration | Both | Required |
| P56 | CI integration | Both | Required |
| P57 | Deprecation warnings | Tach | Required |
| P58 | Dead-code candidates | Tach request | Required |
| P59 | `.pyi` support | IL request | Required |
| P60 | Per-module type-checking policy | Community | Required |
| P61 | Dynamic contract generation | IL request | Required |
| P62 | Performance benchmarks | Both / IL request | Required |
| P63 | Persistent graph cache | IL | Required |
| P64 | Cache concurrency safety | Buttress enhancement | Required |
| P65 | Architecture drift detection | Buttress | Required |
| P66 | Policy conflict detection | Buttress | Required |
| P67 | JSON Schema configuration | Tach ecosystem | Required |
| P68 | SARIF reporting | Buttress | Required |
| P69 | Mixed-depth interactive graph | IL request | Stage 2 |
| P70 | Interactive graph explorer | Both | Stage 2 |
| P71 | Browser-based architecture dashboard | Buttress | Stage 2 |
| P72 | Visual contract management | Buttress | Stage 2 |
| P73 | VS Code extension | Tach / community request | Stage 2 |

---

# 17. Required Implementation Order

This document defines parity, not the exact implementation sequence.

The dependency structure of the system should determine the implementation order.

Recommended order:

## Foundation

1. Source discovery and resolution.
2. Import parsing and normalization.
3. Unified dependency graph.
4. File-level import metadata.
5. Configuration validation.
6. Shared findings model.

## Architecture enforcement

7. Forbidden and protected contracts.
8. Explicit module dependencies.
9. Public interfaces.
10. Layer contracts.
11. Independence and acyclic-sibling contracts.
12. Ignores and suppressions.
13. Custom contract system.

## Project and dependency management

14. External dependency analysis.
15. Workspace and namespace support.
16. Domain configuration.
17. Dependency synchronization.
18. Baselines.
19. Deprecation and policy effectiveness.

## Developer tooling

20. CLI.
21. Dependency reports.
22. JSON, SARIF, DOT and Mermaid exports.
23. Python API.
24. Pre-commit and CI integration.
25. Pytest impact analysis.
26. Cache and performance optimization.

## Advanced capabilities

27. Stub-file analysis.
28. Type-aware policies.
29. Dead-code discovery.
30. Architecture drift analysis.
31. Advanced diagnostics and performance hardening.

All features remain Stage 1 requirements, regardless of their position in this suggested sequence.

---

# 18. Acceptance Criteria for Competitor Parity

A feature must not be marked complete just because an equivalent configuration option or command exists.

Every parity implementation must satisfy these requirements.

## Functional verification

- Correct behaviour for ordinary cases.
- Correct behaviour for edge cases.
- Correct handling of direct and indirect relationships.
- Correct package-descendant behaviour.
- Correct wildcard semantics.
- Correct ignore semantics.
- Correct configuration validation.
- Correct error reporting.

## Compatibility verification

Where applicable, create test fixtures based on equivalent configurations in Import Linter and Tach.

For each supported feature:

1. Create a representative Python project.
2. Configure the equivalent policy in the reference tool.
3. Run the reference tool.
4. Run Buttress against the same project.
5. Compare architectural outcomes.
6. Investigate differences.
7. Add regression tests.

The tools do not need identical output formatting, but they must enforce equivalent architectural behaviour.

## Scalability verification

Test all important contracts and policies against:

- Small projects.
- Medium repositories.
- Large repositories.
- Multiple packages.
- Large monorepositories.
- Namespace packages.
- Deep dependency chains.
- Cyclic dependency graphs.
- Extensive wildcard configurations.

## Integration verification

Verify:

- CLI execution.
- Python API execution.
- CI execution.
- Pre-commit execution.
- JSON generation.
- SARIF generation.
- Pytest integration.
- Cache invalidation.
- Concurrent analysis.

## Stage 2 readiness

Verify:

- Stable graph data structures.
- Stable finding schemas.
- Public analysis APIs.
- Graph serialization.
- No dependency on frontend-specific code.
- No duplicated analysis logic.

---

# 19. Final Competitor-Parity Definition

Buttress Stage 1 is complete when it provides comprehensive non-UI functional parity with Import Linter and Tach, incorporates the selected community-requested capabilities, and delivers its additional enterprise-oriented functionality.

It must combine:

- Import Linter's contract-based architecture enforcement.
- Tach's explicit module dependencies and public-interface enforcement.
- Tach's dependency synchronization and external dependency checks.
- Tach's test-impact analysis and pytest integration.
- Both tools' layered architecture and dependency graph capabilities.
- Community-requested support for better type-aware policies, file-level diagnostics, namespaces, `.pyi`, dynamic rules and improved configuration.
- Buttress-specific improvements for large workspaces, baselines, architecture drift, performance, diagnostics and extensibility.

Stage 1 must be independently usable without any frontend.

Stage 2 will add visual functionality to the existing engine.

**The governing principle is that Buttress must not sacrifice existing competitor functionality to implement new features. It must combine those capabilities into one coherent, reliable and maintainable product.**

---

# 20. Research Sources

## Import Linter — Official documentation

- [Repository](https://github.com/seddonym/import-linter)
- [Contract types](https://import-linter.readthedocs.io/en/stable/contract_types/)
- [Forbidden contract](https://import-linter.readthedocs.io/en/stable/contract_types/forbidden/)
- [Protected contract](https://import-linter.readthedocs.io/en/stable/contract_types/protected/)
- [Layers contract](https://import-linter.readthedocs.io/en/stable/contract_types/layers/)
- [Independence contract](https://import-linter.readthedocs.io/en/stable/contract_types/independence/)
- [Acyclic siblings](https://import-linter.readthedocs.io/en/stable/contract_types/acyclic_siblings/)
- [Custom contracts](https://import-linter.readthedocs.io/en/stable/custom_contract_types/)
- [Python API](https://import-linter.readthedocs.io/en/stable/api/)
- [Configuration](https://import-linter.readthedocs.io/en/stable/get_started/configure/)
- [CLI](https://import-linter.readthedocs.io/en/stable/get_started/run/)
- [Caching](https://import-linter.readthedocs.io/en/stable/caching/)
- [Release notes](https://import-linter.readthedocs.io/en/stable/release_notes/)

## Import Linter — Community requests

- [#384](https://github.com/seddonym/import-linter/issues/384)
- [#380](https://github.com/seddonym/import-linter/issues/380)
- [#379](https://github.com/seddonym/import-linter/issues/379)
- [#370](https://github.com/seddonym/import-linter/issues/370)
- [#355](https://github.com/seddonym/import-linter/issues/355)
- [#351](https://github.com/seddonym/import-linter/issues/351)
- [#344](https://github.com/seddonym/import-linter/issues/344)
- [#328](https://github.com/seddonym/import-linter/issues/328)
- [#326](https://github.com/seddonym/import-linter/issues/326)
- [#320](https://github.com/seddonym/import-linter/issues/320)
- [#296](https://github.com/seddonym/import-linter/issues/296)
- [#295](https://github.com/seddonym/import-linter/issues/295)
- [#291](https://github.com/seddonym/import-linter/issues/291)
- [#278](https://github.com/seddonym/import-linter/issues/278)
- [#274](https://github.com/seddonym/import-linter/issues/274)
- [#260](https://github.com/seddonym/import-linter/issues/260)
- [#258](https://github.com/seddonym/import-linter/issues/258)
- [#254](https://github.com/seddonym/import-linter/issues/254)
- [#252](https://github.com/seddonym/import-linter/issues/252)
- [#246](https://github.com/seddonym/import-linter/issues/246)

## Tach — Official documentation

- [Repository](https://github.com/tach-org/tach)
- [Introduction](https://docs.gauge.sh/getting-started/introduction/)
- [Commands](https://docs.gauge.sh/usage/commands/)
- [Configuration](https://docs.gauge.sh/usage/configuration/)
- [Interfaces](https://docs.gauge.sh/usage/interfaces/)
- [Layers](https://docs.gauge.sh/usage/layers/)
- [Deprecation](https://docs.gauge.sh/usage/deprecate/)
- [Unchecked modules](https://docs.gauge.sh/usage/unchecked-modules/)
- [Caching](https://docs.gauge.sh/usage/caching/)
- [VS Code integration](https://docs.gauge.sh/usage/vscode/)

## Tach — Community requests

- [#947](https://github.com/tach-org/tach/issues/947)
- [#942](https://github.com/tach-org/tach/issues/942)
- [#938](https://github.com/tach-org/tach/issues/938)
- [#935](https://github.com/tach-org/tach/issues/935)
- [#905](https://github.com/tach-org/tach/issues/905)
- [#901](https://github.com/tach-org/tach/issues/901)
- [#900](https://github.com/tach-org/tach/issues/900)
- [#899](https://github.com/tach-org/tach/issues/899)
- [#894](https://github.com/tach-org/tach/issues/894)
- [#886](https://github.com/tach-org/tach/issues/886)