# Buttress — System Architecture

**Product:** Buttress  
**Document:** Technical Architecture and System Design  
**Architecture Style:** Modular Layered Architecture with Domain Separation  
**Distribution:** PyPI  
**Primary Language:** Python  
**Stage 1:** Complete Core Engine, CLI and Programmatic API  
**Stage 2:** UI and Frontend  
**Architecture Goal:** Enterprise-grade scalability, correctness, extensibility and maintainability.

---

# 1. Architectural Overview

## 1.1 Purpose

Buttress must use a modular architecture in which every major responsibility has a clear boundary.

The system must support a wide range of capabilities, including:

- Python source discovery.
- Import statement analysis.
- Import and dependency resolution.
- Dependency graph construction.
- Architectural contract evaluation.
- Explicit module dependency enforcement.
- Public-interface enforcement.
- External dependency analysis.
- Configuration management.
- Dependency synchronization.
- Test-impact analysis.
- CLI execution.
- Programmatic API access.
- Structured reporting.
- Persistent caching.
- Incremental analysis.
- Plugin extensions.
- CI/CD integrations.

These functionalities must not be implemented as one large application or tightly coupled collection of modules.

Instead, Buttress must have independently maintainable components connected through clearly defined interfaces.

## 1.2 Core architectural principle

**One analysis engine, one normalized dependency graph, one contract evaluation system, multiple consumers.**

Every major operation must use the same underlying analysis infrastructure.

For example:

- The CLI must not implement its own dependency discovery.
- The JSON reporter must not reconstruct dependencies independently.
- The pytest plugin must not implement a separate dependency graph.
- Custom contracts must not implement their own import scanners.
- The future frontend must not duplicate contract evaluation.

All consumers must use the shared core.

## 1.3 High-level architecture

```text
                    BUTTRESS
                        |
            +-----------+-----------+
            |                       |
       Stage 1                   Stage 2
            |                       |
    +-------+--------+          Frontend
    |                |          Dashboard
   CLI          Python API      Graph UI
    |                |          Insights UI
    +-------+--------+
            |
    +-------+--------------------------------+
    |              APPLICATION LAYER         |
    |                                        |
    | Analysis Service                       |
    | Configuration Service                 |
    | Graph Query Service                   |
    | Contract Execution Service            |
    | Reporting Service                     |
    | Test Impact Service                   |
    | Dependency Synchronization Service    |
    +--------------------+-------------------+
                         |
    +--------------------+-------------------+
    |                 DOMAIN LAYER           |
    |                                        |
    | Project and Workspace Model           |
    | Source and Module Model               |
    | Import Model                           |
    | Dependency Graph Model                |
    | Contract and Policy Model             |
    | Finding and Diagnostic Model           |
    | Suppression and Baseline Model         |
    +--------------------+-------------------+
                         |
    +--------------------+-------------------+
    |              INFRASTRUCTURE LAYER      |
    |                                        |
    | Source Discovery                       |
    | Parsing and Import Extraction          |
    | Module Resolution                      |
    | Graph Backend                          |
    | Cache Provider                         |
    | Filesystem Provider                    |
    | Git Provider                           |
    | Package Metadata Provider              |
    | Configuration Reader                   |
    | Report Serialization                   |
    +----------------------------------------+
```

The diagram describes logical responsibilities, not a requirement to put every component in a separate service or process.

Buttress should initially be a single installable Python application with modular internal components.

Do not introduce unnecessary microservices, network communication or distributed infrastructure.

---

# 2. Architectural Principles

Every implementation decision must follow these principles.

## 2.1 Separation of concerns

Each component must have one clearly defined responsibility.

Examples:

- Import discovery discovers source files and imports.
- Resolution determines what discovered imports refer to.
- Graph management stores relationships.
- Contracts evaluate architectural policies.
- Findings describe the results.
- Reporters present those results.

A contract must not directly traverse the filesystem to discover dependencies.

A reporter must not execute contract logic.

## 2.2 Dependency inversion

Core business logic must not depend directly on infrastructure implementations.

For example:

The contract engine must depend on an abstract dependency graph interface, not directly on Grimp.

Similarly:

- Configuration validation must not depend on the CLI.
- Reporting must not depend on Rich terminal objects.
- Test-impact analysis must not depend on pytest internals.
- Graph queries must not depend on the future frontend.
- Cache consumers must use a defined cache interface.

Infrastructure components implement interfaces defined by the core.

## 2.3 Single source of truth

Each important piece of information should have one authoritative representation.

Examples:

- Module identity comes from the project/module model.
- Import relationships come from the normalized graph.
- Contract status comes from contract evaluation.
- Violation details come from the finding model.
- Suppression status comes from the suppression engine.

Different components may derive additional views, but they must not create competing sources of truth.

## 2.4 Immutable analysis snapshots

Once an analysis graph has been built and validated, contract evaluation should operate against an immutable snapshot.

This provides:

- Predictable results.
- Safer concurrent contract evaluation.
- Reliable caching.
- Reproducibility.
- Easier debugging.
- Consistent reporting.

Graph construction and graph mutation must be separate from ordinary graph queries.

## 2.5 No unnecessary coupling to external libraries

Grimp, LibCST, Rich, Click, pytest and similar dependencies should be isolated behind appropriate internal adapters.

The rest of Buttress must use Buttress-owned interfaces and data structures.

This allows dependency replacement without rewriting the complete product.

## 2.6 Production-quality implementation

Every architectural component must include:

- Defined inputs and outputs.
- Explicit error behaviour.
- Tests.
- Appropriate logging.
- Performance considerations.
- Documentation.
- Clear dependency relationships.

Avoid generic utility modules that accumulate unrelated responsibilities.

---

# 3. Layered Internal Architecture

Buttress will use six logical architectural layers.

## Layer 1 — Interface Layer

Responsible for interacting with the user or external software.

Components:

- CLI.
- Python public API.
- Pytest plugin.
- Pre-commit integration.
- CI integration adapters.
- Future frontend integration.

Responsibilities:

- Accept commands and inputs.
- Validate interface-level arguments.
- Call application services.
- Format responses through appropriate reporters.
- Return proper exit codes or API results.

The interface layer must not contain import resolution, dependency traversal or contract evaluation algorithms.

## Layer 2 — Application Layer

Coordinates complete use cases.

Components:

- Analysis orchestration.
- Configuration management.
- Dependency graph queries.
- Contract execution.
- Dependency synchronization.
- Test-impact analysis.
- Baseline management.
- Architecture comparison.
- Report generation.

The application layer controls the order in which components execute.

For example, checking a project should invoke:

1. Configuration loading.
2. Project discovery.
3. Source analysis.
4. Dependency graph construction.
5. Contract evaluation.
6. Suppression processing.
7. Baseline comparison where configured.
8. Result aggregation.
9. Reporting.

## Layer 3 — Domain Layer

Contains the actual architectural concepts and business rules.

Components:

- Project.
- Workspace.
- Source root.
- Module.
- Import.
- Dependency.
- Dependency graph.
- Contract.
- Module policy.
- Interface.
- Layer.
- Suppression.
- Baseline.
- Finding.
- Analysis result.

This layer must remain independent of Click, Rich, Grimp, LibCST, pytest and filesystem implementation details.

## Layer 4 — Analysis Layer

Responsible for understanding Python code and creating the dependency model.

Components:

- File discovery.
- Python parsing.
- Import extraction.
- Dynamic import detection.
- Import classification.
- Relative import resolution.
- Module resolution.
- External dependency resolution.
- Dependency graph construction.
- Source metadata enrichment.

This layer provides the information used by the domain and application layers.

## Layer 5 — Infrastructure Layer

Provides external technical capabilities.

Components:

- Filesystem access.
- Python package metadata.
- Git operations.
- Cache storage.
- Configuration file parsing.
- External graph backend adapters.
- Serialization.
- Logging.
- Platform-specific paths.

Infrastructure implementations must remain interchangeable through well-defined interfaces.

## Layer 6 — Extension and Integration Layer

Provides extensibility without modifying core components.

Components:

- Custom contracts.
- Custom source analyzers.
- Custom resolvers.
- Custom report exporters.
- Optional integration plugins.
- Future analysis extensions.

Extensions must follow a documented public extension API.

---

# 4. Core System Components

## 4.1 Project Discovery Manager

**Responsibility:** Understand the structure of the Python project being analysed.

It must identify:

- Repository root.
- Python projects.
- Workspace packages.
- Source directories.
- Package roots.
- Namespace package portions.
- Project configuration files.
- Test directories.
- Excluded directories.
- Relevant dependency declaration files.

It must support:

- Standard Python packages.
- `src/` layout.
- Flat layout.
- Monorepositories.
- Multiple independent `pyproject.toml` files.
- Nested packages.
- Editable packages.
- Namespace packages.
- Multiple source roots.

It must produce a normalized project description.

The discovery component must not evaluate contracts or build reports.

## 4.2 Source Inventory Manager

**Responsibility:** Maintain an inventory of Python source files.

Each file record should contain:

- Canonical filesystem path.
- Relative project path.
- Source root.
- Workspace identity.
- Expected module name.
- File type.
- File size.
- Last modification time.
- Content hash.
- Relevant exclusion status.

The inventory will support incremental scanning and cache invalidation.

Do not use filesystem modification timestamps as the only mechanism for deciding whether a cached parse result is valid.

## 4.3 Python Analysis Engine

**Responsibility:** Extract useful information from Python source files without executing them.

It must support:

- Standard import statements.
- Relative imports.
- Aliases.
- Symbol imports.
- Import statements inside functions and classes.
- Conditional imports.
- `TYPE_CHECKING` blocks.
- Lazy imports.
- Recognized dynamic imports.
- Stub-file imports.
- Public exports.
- Relevant source locations.
- Annotation information where statically identifiable.

The engine should use a parser abstraction so the internal system is not tied to one parsing implementation.

## 4.4 Import Resolver

**Responsibility:** Determine what an imported name represents.

It must resolve:

- First-party modules.
- First-party packages.
- Workspace packages.
- Namespace packages.
- Standard-library modules.
- Third-party modules.
- Relative imports.
- Re-export patterns.
- Ambiguous imports.
- Missing modules.
- Statically resolvable dynamic imports.

The resolver must preserve ambiguity.

If two modules could satisfy the same import name, it must not arbitrarily select one and silently create an incorrect dependency.

## 4.5 Dependency Graph Manager

**Responsibility:** Build and maintain the normalized dependency graph.

It must provide:

- Nodes.
- Edges.
- Source import information.
- Dependency classification.
- Direct dependency indexes.
- Reverse dependency indexes.
- Transitive dependency queries.
- Import chains.
- Cycle analysis.
- Graph serialization.

It must provide a stable interface for contracts and other services.

## 4.6 Contract Engine

**Responsibility:** Evaluate architectural policies.

It must support:

- Import Linter-style contracts.
- Tach-style module dependency rules.
- Public interfaces.
- Layered architecture.
- External dependency policies.
- Custom contracts.
- Additional Buttress-specific policies.

Every contract must consume the same graph interface and produce normalized findings.

## 4.7 Suppression and Baseline Engine

**Responsibility:** Distinguish actionable violations from intentionally accepted or historically existing violations.

It must handle:

- Configuration-based ignores.
- Inline ignores.
- Ignore expiry.
- Unused suppression detection.
- Unmatched suppression detection.
- Baselines.
- New violation detection.
- Resolved violation detection.
- Suppressed finding tracking.

It must retain the original finding even when a suppression applies.

A suppressed violation must remain inspectable in detailed reports.

## 4.8 Reporting Engine

**Responsibility:** Convert analysis results into output formats.

Supported Stage 1 outputs:

- Rich terminal output.
- Plain-text output.
- JSON.
- SARIF.
- Graphviz DOT.
- Mermaid.
- Dependency maps.
- Structured Python objects.

The reporting engine must consume normalized results.

It must not implement analysis logic.

## 4.9 Cache Manager

**Responsibility:** Reuse valid analysis information safely.

It must handle:

- Source analysis results.
- Module resolution metadata.
- Dependency graph snapshots.
- Analysis indexes.
- Contract evaluation results where safe.
- Test-impact information.
- Cache invalidation.
- Concurrent access.
- Cache versioning.

The cache must never be considered more authoritative than the current source and configuration.

## 4.10 Integration Manager

**Responsibility:** Connect Buttress with existing developer workflows.

Initial integrations:

- Pre-commit.
- GitHub Actions.
- Generic CI.
- Pytest.
- JSON/SARIF consumers.
- Programmatic Python integrations.

All integrations must use the application services rather than directly implementing core functionality.

---

# 5. Python Import Analysis Architecture

This is one of the most technically important parts of Buttress.

## 5.1 Analysis pipeline

```text
Python Source Files
        |
        v
Source Inventory
        |
        v
Parser / Source Analyzer
        |
        v
Import Extraction
        |
        v
Import Normalization
        |
        v
Module Resolution
        |
        v
Import Classification
        |
        v
Dependency Graph Builder
        |
        v
Normalized Graph Snapshot
```

Each stage must be independently testable.

## 5.2 Parser strategy

Use a parser abstraction with support for more than one underlying analysis mechanism.

Recommended initial approach:

**Grimp + LibCST, with Python's standard AST available for targeted analysis where appropriate.**

### Grimp

Grimp is a mature import-graph library and is particularly relevant because Import Linter itself uses it.

It already provides:

- Import graph construction.
- Multiple package support.
- Direct and indirect dependency queries.
- Import-chain discovery.
- Source line information.
- Import statement contents.
- Explicit lazy-import information.
- Namespace-package handling.
- Layered graph analysis.
- A performance-oriented graph implementation.

Grimp 3.20 is the current release documented on November 15, 2026. Its graph implementation uses Rust, and its changelog records improvements to import matching and graph queries.

Buttress should initially implement a dedicated Grimp adapter instead of coupling the entire product to Grimp's public classes.

### LibCST

Use LibCST for supplemental source-level information where necessary.

Useful capabilities include:

- Precise source positions.
- Import statement analysis.
- Scope information.
- Qualified-name analysis.
- Annotation and type-hint metadata.
- Preserving original source structure.
- Custom metadata providers.

This is particularly useful for type-aware dependency policies and accurate diagnostics.

### Python AST

The standard library AST may be used for lightweight analysis where its capabilities are sufficient.

It is useful for:

- Recognized dynamic import patterns.
- Conditional structures.
- Simple declaration extraction.
- Syntax-based source analysis.
- Additional analysis without introducing another parser dependency.

The system must not maintain three independent import graphs.

All parser outputs must be normalized into one internal model.

## 5.3 Parser adapter interface

Define an internal interface similar to:

```python
class SourceAnalyzer(Protocol):

    def analyze(
        self,
        source_file: SourceFile,
        options: AnalysisOptions,
    ) -> FileAnalysis:
        ...
```

The result must contain normalized source information, not parser-specific objects.

A separate graph-provider interface should expose graph construction and query capabilities.

This allows future replacement of Grimp or introduction of another backend without changing contracts.

## 5.4 Import normalization

Different syntactic imports may refer to the same dependency.

For example:

```python
import app.database
```

```python
from app import database
```

The system must preserve the original statement and represent resolved module relationships consistently.

However, it must not incorrectly assume that every `from package import name` refers to a submodule.

The imported name may be:

- A submodule.
- A re-exported symbol.
- A package attribute.
- A dynamically provided attribute.
- An unresolved name.

Uncertain cases must be recorded instead of guessed.

## 5.5 Import classification

Every import site must support a normalized classification.

Possible attributes:

- Runtime.
- Type checking.
- Annotation-only where established.
- Lazy.
- Conditional.
- Dynamic.
- Optional.
- External.
- First-party.

An import can have multiple relevant attributes.

For example, a dynamic import inside a function may be both dynamic and lazy.

Do not force mutually compatible classifications into one simple enum.

Use explicit structured metadata.

## 5.6 Dynamic imports

Use static recognition for supported dynamic import mechanisms.

Do not execute arbitrary source code to discover dynamic dependencies.

When an expression cannot be resolved:

1. Record that a dynamic import was detected.
2. Preserve the source location.
3. Record its unresolved status.
4. Make the uncertainty accessible to policies.
5. Produce a diagnostic when the configured strictness requires it.

False certainty is unacceptable.

---

# 6. Dependency Graph Architecture

## 6.1 Graph ownership

The graph must be owned by Buttress's domain model.

External graph libraries may provide graph construction and algorithms, but they must not become the public data model.

Suggested internal interface:

```python
class DependencyGraph(Protocol):

    def modules(self) -> Iterable[ModuleNode]:
        ...

    def direct_dependencies(
        self,
        module: ModuleId,
    ) -> Iterable[ModuleId]:
        ...

    def direct_dependents(
        self,
        module: ModuleId,
    ) -> Iterable[ModuleId]:
        ...

    def transitive_dependencies(
        self,
        module: ModuleId,
    ) -> Iterable[ModuleId]:
        ...

    def transitive_dependents(
        self,
        module: ModuleId,
    ) -> Iterable[ModuleId]:
        ...

    def shortest_chain(
        self,
        source: ModuleId,
        target: ModuleId,
    ) -> ImportChain | None:
        ...

    def find_cycles(self) -> Iterable[DependencyCycle]:
        ...
```

This is a proposed conceptual interface. Final types and signatures should be settled during API design.

## 6.2 Graph nodes

A module node should identify:

- Module identity.
- Fully qualified Python import name.
- Workspace membership.
- Source root.
- Filesystem locations.
- Package status.
- First-party or external classification.
- Namespace package status.
- Visibility.
- Layer membership.
- Ownership metadata.
- Analysis completeness.

Namespace packages may have multiple source portions.

Their graph representation must retain all relevant locations rather than arbitrarily choosing one.

## 6.3 Graph edges

A dependency edge represents a normalized relationship between two modules.

It should contain:

- Importer.
- Imported module.
- Import locations.
- Import classification.
- Runtime/type information.
- Conditional context.
- Dynamic status.
- Lazy status.
- Resolution confidence.

Multiple import statements may produce one aggregated module-to-module dependency edge.

The individual import sites must remain available.

This distinction is essential for reporting accurate line numbers and identifying every source statement responsible for a violation.

## 6.4 Module identity across workspaces

Do not assume that a dotted Python import name alone is sufficient for every internal identity.

The system must distinguish:

- A module's canonical Python import name.
- Its source files.
- Its source roots.
- Its workspace membership.
- Its namespace package portions.

For ordinary modules, conflicting definitions of the same import name must be detected.

For namespace packages, multiple source portions may legitimately contribute to the same package.

The resolver must distinguish these cases.

If a name cannot be resolved uniquely, produce an ambiguity record.

## 6.5 Graph algorithms

Provide a dedicated graph-algorithm layer.

It should handle:

- Reachability.
- Direct and transitive traversal.
- Reverse traversal.
- Shortest paths.
- Import chains.
- Strongly connected components.
- Cycle detection.
- Layer violations.
- Dependency closure.
- Affected-test traversal.
- Architecture-drift comparisons.

Avoid implementing each operation independently in individual contracts.

Shared algorithms should be reusable and tested in isolation.

## 6.6 Graph immutability

After construction and normalization, the graph becomes an immutable analysis snapshot.

Changes to source code require a new graph snapshot or a controlled incremental update that produces a new immutable snapshot.

Contracts should never mutate the source graph to make their calculations easier.

---

# 7. Contract Engine Architecture

## 7.1 Contract execution pipeline

```text
Normalized Dependency Graph
             |
             v
     Contract Registry
             |
             v
     Contract Validation
             |
             v
   Contract Configuration
             |
             v
      Policy Evaluator
             |
             v
       Raw Findings
             |
             v
   Suppression Processor
             |
             v
    Baseline Comparator
             |
             v
     Final Findings
             |
             v
       Reporters
```

## 7.2 Contract interface

All built-in and custom contracts must implement a shared interface.

Conceptual example:

```python
class Contract(Protocol):

    def validate(
        self,
        config: ContractConfig,
        project: ProjectContext,
    ) -> None:
        ...

    def evaluate(
        self,
        graph: DependencyGraph,
        context: ContractContext,
    ) -> ContractResult:
        ...
```

The actual interface must support:

- Configuration validation.
- Graph access.
- Shared policy matchers.
- Finding creation.
- Custom guidance.
- Structured execution metadata.

A contract must not directly produce formatted terminal output.

## 7.3 Contract registry

Maintain one registry for all available contract types.

Include:

- Forbidden.
- Protected.
- Layers.
- Independence.
- Acyclic siblings.
- Explicit dependency policies.
- Public interfaces.
- External dependency policies.
- Additional Buttress policies.
- Custom registered contracts.

The registry must validate that a configured contract type exists.

Unknown contract types must produce clear configuration errors.

## 7.4 Shared policy services

Reusable logic must live outside individual contract implementations.

Examples:

- Module expression matcher.
- Package descendant matcher.
- Dependency traversal.
- Layer evaluator.
- Ignore resolver.
- Visibility resolver.
- External dependency classifier.
- Finding builder.

Do not copy the same matching algorithm into multiple contracts.

## 7.5 Contract isolation

Each contract should receive:

- A validated configuration.
- A read-only graph.
- A shared evaluation context.
- A cancellation mechanism where appropriate.

It should return:

- Contract status.
- Raw findings.
- Execution metadata.
- Diagnostics.
- Optional remediation guidance.

One failed contract must not corrupt the graph or results from unrelated contracts.

Configuration errors that make safe evaluation impossible must fail clearly.

---

# 8. Unified Finding and Diagnostic Architecture

Every analysis result must use a standard finding structure.

Conceptual example:

```python
@dataclass(frozen=True)
class Finding:

    finding_id: str
    rule_id: str
    contract_id: str

    source_module: str
    target_module: str | None

    location: SourceLocation | None

    message: str
    severity: Severity

    dependency_chain: ImportChain | None

    rationale: str | None
    guidance: str | None

    suppression: SuppressionInfo | None

    fingerprint: str
```

Additional metadata may be introduced as the API evolves.

## 8.1 Finding identity

Finding fingerprints must be stable enough for:

- Baseline comparison.
- SARIF reporting.
- CI annotations.
- Regression tracking.

Avoid relying exclusively on line numbers.

An unrelated line inserted above an import statement should not automatically create an entirely different finding identity.

A fingerprint should incorporate stable attributes such as:

- Contract identity.
- Rule identity.
- Source module.
- Destination module.
- Normalized import relationship.

## 8.2 Finding lifecycle

A finding must be able to represent:

- New.
- Existing.
- Resolved.
- Suppressed.
- Baselined.
- Expired suppression.
- Uncertain analysis.

The original finding must never be discarded merely because another component classifies it as suppressed or baselined.

## 8.3 Analysis completeness

Maintain explicit information about whether an analysis was complete.

Possible states:

- Complete.
- Partially complete.
- Failed.

Reasons for incomplete analysis may include:

- Parse errors.
- Unresolved imports.
- Ambiguous namespace resolution.
- Unsupported dynamic import expressions.
- Missing source roots.
- Inaccessible files.
- Unsupported source syntax.

Strict architectural checks must not silently report success when important parts of the source graph were not analysed.

---

# 9. Configuration Architecture

## 9.1 Configuration flow

```text
TOML / pyproject.toml
          |
          v
Configuration Reader
          |
          v
Raw Configuration Model
          |
          v
Schema Validation
          |
          v
Semantic Validation
          |
          v
Normalized Configuration
          |
          v
Application Services
```

## 9.2 Configuration separation

Separate the following concepts:

1. File parsing.
2. Schema validation.
3. Semantic validation.
4. Normalization.
5. Application-level consumption.

Contract implementations must receive validated configuration objects rather than arbitrary dictionaries extracted directly from TOML.

## 9.3 Configuration models

Use dedicated models for:

- Project configuration.
- Workspace configuration.
- Source roots.
- Module declarations.
- Dependency rules.
- Contract configuration.
- Layer configuration.
- Interface configuration.
- External dependencies.
- Ignore rules.
- Baselines.
- Cache settings.
- Performance settings.
- Reporting settings.

## 9.4 Configuration precedence

Establish deterministic precedence for:

- Explicit CLI overrides.
- Explicit configuration files.
- Project configuration.
- Workspace configuration.
- Domain configuration.
- Default settings.

The exact precedence must be documented and covered by tests.

Conflicting configuration must produce useful diagnostics.

## 9.5 Schema generation

Generate JSON Schema from the same authoritative configuration models used by the application.

Do not separately maintain an unrelated hand-written schema.

This supports editor autocompletion and validation.

---

# 10. Workspace and Monorepository Architecture

Large repositories require an explicit workspace model.

## 10.1 Workspace structure

Conceptual example:

```text
repository/
│
├── pyproject.toml
├── buttress.toml
│
├── packages/
│   │
│   ├── core/
│   │   ├── pyproject.toml
│   │   └── src/
│   │       └── core/
│   │
│   ├── authentication/
│   │   ├── pyproject.toml
│   │   └── src/
│   │       └── authentication/
│   │
│   └── payments/
│       ├── pyproject.toml
│       └── src/
│           └── payments/
│
├── services/
│   ├── api/
│   │   └── src/
│   └── worker/
│       └── src/
│
└── tests/
```

## 10.2 Unified repository graph

All first-party workspace packages must contribute to one logical repository graph.

The graph must understand:

- Package boundaries.
- Source roots.
- Workspace ownership.
- Inter-package dependencies.
- Namespace package portions.
- Cross-workspace imports.
- Duplicate module identities.

## 10.3 Workspace-specific policies

Allow:

- Repository-wide rules.
- Workspace-specific rules.
- Domain-specific rules.
- Cross-workspace restrictions.
- Ownership boundaries.
- Shared module declarations.
- Local exceptions.

A local configuration must not silently override a more restrictive repository-wide policy.

Define explicit precedence and conflict-resolution rules.

## 10.4 Repository ownership

Ownership metadata must be separate from dependency ownership.

The same module may be part of a technical package while being maintained by a particular team.

Support optional metadata such as:

- Team.
- Code owner.
- Domain.
- Technical responsibility.

This metadata is useful for diagnostics and future UI exploration.

---

# 11. Large-Repository Performance Architecture

Scalability is a core design requirement.

The architecture must not require a full reimplementation every time one source file changes.

## 11.1 Build the graph once per analysis snapshot

Do not rebuild the entire dependency graph for every contract.

Preferred approach:

1. Discover source files.
2. Build or load the import graph.
3. Normalize graph data.
4. Freeze the graph snapshot.
5. Evaluate all relevant contracts against that snapshot.

Individual contracts must reuse the same graph.

## 11.2 Efficient dependency indexes

Provide indexes for:

- Module identity.
- Forward adjacency.
- Reverse adjacency.
- Import-site lookup.
- Package descendants.
- Workspace ownership.
- Module expression matching.
- External dependency mapping.

This avoids repeatedly scanning the entire graph for common queries.

## 11.3 Incremental analysis

Track:

- Added files.
- Changed files.
- Deleted files.
- Renamed files.
- Changed configuration.
- Changed dependency metadata.

When a file changes:

1. Identify its source inventory record.
2. Reanalyse the file.
3. Update relevant import information.
4. Re-resolve affected dependencies.
5. Update graph relationships.
6. Invalidate dependent analysis results.
7. Re-evaluate affected contracts.
8. Produce results equivalent to a fresh full analysis.

A full rebuild must remain available.

Incremental results must be periodically cross-validated against full analysis in tests.

## 11.4 Avoid unnecessary repeated traversal

Contracts must use shared graph algorithms and indexes.

For example, a forbidden contract involving a large group of modules should not independently enumerate every possible path between every module pair if simple reachability and bounded explanation queries are sufficient.

Use:

- Reachability indexes where beneficial.
- Strongly connected component analysis.
- Efficient module matchers.
- Bounded path generation.
- Shared transitive dependency calculations.
- Batched dependency queries.

## 11.5 Parallelism

Parallelize operations only when dependencies permit it.

Potential parallel tasks:

- Source file analysis.
- Independent contract evaluation.
- Workspace inventory operations.
- Independent report serialization where appropriate.

However:

- Avoid uncontrolled nested multiprocessing.
- Avoid serializing huge graph objects unnecessarily.
- Do not make shared mutable graph state concurrently accessible.
- Respect available CPU and memory resources.
- Provide configurable worker counts.

If Grimp is already using parallelism internally, Buttress must avoid creating an uncontrolled second layer of process or thread pools.

## 11.6 Performance instrumentation

Record timing information for:

- Project discovery.
- Source inventory.
- Parsing.
- Import normalization.
- Resolution.
- Graph construction.
- Graph query operations.
- Contract evaluation.
- Cache operations.
- Reporting.

Provide an overall analysis timing report and optional detailed debug timings.

## 11.7 Performance benchmarks

Create repeatable benchmark repositories representing:

- Small applications.
- Medium libraries.
- Large package collections.
- Monorepositories.
- Namespace-heavy projects.
- Deep dependency chains.
- Large cyclic graphs.
- Many contracts and rules.

Maintain regression benchmarks across releases.

Do not introduce a performance claim without reproducible measurements.

---

# 12. Cache Architecture

## 12.1 Cache separation

Use separate cache concepts for:

**Source analysis cache**

Stores normalized file-analysis results.

**Resolution cache**

Stores source and module resolution information.

**Graph cache**

Stores reusable normalized graph snapshots.

**Contract result cache**

Stores results only when all inputs affecting the result are represented in its cache key.

**Test-impact cache**

Stores reusable dependency and test-selection information.

## 12.2 Cache invalidation

A cache entry must be invalidated when its relevant inputs change.

Possible inputs include:

- File content.
- File path.
- Source root.
- Project configuration.
- Workspace membership.
- Python target version.
- Import classification options.
- External package metadata.
- Resolver configuration.
- Contract configuration.
- Suppression configuration.

## 12.3 Cache identity

Use content-based fingerprints combined with relevant configuration fingerprints.

Avoid relying only on timestamps.

## 12.4 Cache storage strategy

Create an abstract cache interface.

The initial local implementation should use a robust persistent storage design, such as:

- SQLite for metadata and indexes.
- Content-addressed, atomic artifacts for larger analysis snapshots.
- Per-project cache identities.
- File/process locking where required.
- Versioned cache schemas.

The exact serialization format and storage layout should be finalized through a technical prototype and benchmark.

Cache data must not be treated as trusted source code.

## 12.5 Concurrency and recovery

The cache must support:

- Concurrent read operations.
- Safe write coordination.
- Atomic updates.
- Interrupted-write recovery.
- Version migration or safe invalidation.
- Cache corruption detection.
- Manual clearing.
- Disabled-cache operation.

An invalid cache must lead to a safe rebuild, not incorrect analysis.

---

# 13. Application Service Architecture

The application layer coordinates operations for the CLI, public API and integrations.

Create separate use-case services.

## 13.1 AnalysisService

Responsibilities:

- Load project context.
- Discover source files.
- Build or reuse dependency graph.
- Validate analysis completeness.
- Provide an analysis snapshot.

## 13.2 ContractExecutionService

Responsibilities:

- Load configured contracts.
- Resolve registered contract implementations.
- Execute policies.
- Aggregate results.
- Return normalized findings.

## 13.3 GraphQueryService

Responsibilities:

- Query dependencies.
- Query dependents.
- Find dependency paths.
- Calculate transitive closure.
- Find cycles.
- Produce architecture summaries.

This service must not build its own separate graph.

## 13.4 ConfigurationService

Responsibilities:

- Load configuration.
- Validate configuration.
- Normalize settings.
- Generate initial configuration.
- Synchronize configuration.
- Export schemas.

## 13.5 ReportingService

Responsibilities:

- Aggregate findings.
- Apply output filters.
- Invoke reporters.
- Produce structured results.
- Write output files safely.

## 13.6 BaselineService

Responsibilities:

- Generate baselines.
- Compare current and previous analysis.
- Identify new violations.
- Identify resolved findings.
- Update baseline files.

## 13.7 TestImpactService

Responsibilities:

- Identify changed files.
- Map changes to modules.
- Traverse reverse dependencies.
- Select potentially affected tests.
- Produce selection explanations.
- Return conservative fallback decisions.

## 13.8 DependencySyncService

Responsibilities:

- Compare declared and observed dependencies.
- Produce configuration differences.
- Validate proposed updates.
- Apply user-approved synchronization.

---

# 14. CLI and Public API Architecture

## 14.1 CLI

The CLI must be a thin application interface.

Conceptual structure:

```text
buttress
│
├── init
├── configure
├── scan
├── check
├── sync
├── report
├── map
├── graph
├── explain
├── test
├── deadcode
└── cache
```

Each command should:

1. Parse and validate arguments.
2. Create the application context.
3. Invoke the relevant application service.
4. Pass the result to the reporting layer.
5. Return a consistent exit status.

No contract implementation should live inside a CLI command.

## 14.2 Public Python API

The public API must be designed independently of the CLI.

Conceptual usage:

```python
from buttress.api import (
    load_project,
    scan,
    check,
    explain,
)

project = load_project(".")

analysis = scan(project)

result = check(
    project,
    analysis=analysis,
)

for finding in result.findings:
    print(finding.message)
```

The exact API names are illustrative and will be finalized during API design.

Users must be able to:

- Load project configuration.
- Create project configuration programmatically.
- Analyse source code.
- Inspect the dependency graph.
- Run selected contracts.
- Run the complete analysis.
- Access findings.
- Generate reports.
- Register custom contracts.

## 14.3 API boundaries

Clearly separate:

- Public stable APIs.
- Supported extension APIs.
- Internal implementation APIs.

Do not expose internal parser objects or external graph-library objects as permanent public interfaces.

---

# 15. Reporting Architecture

All reporters consume the same normalized result model.

```text
                AnalysisResult
                      |
             Normalized Findings
                      |
              Reporting Interface
                      |
       +--------------+--------------+
       |              |              |
     Rich           JSON           SARIF
       |              |              |
    Terminal       Automation     Code Scanning

                      |
              Graph Serialization
                      |
             +--------+--------+
             |        |        |
            DOT    Mermaid    JSON Graph
```

## 15.1 Reporter interface

Each reporter must implement a shared reporting interface.

Conceptually:

```python
class Reporter(Protocol):

    def render(
        self,
        result: AnalysisResult,
    ) -> ReportOutput:
        ...
```

A reporter must not modify the analysis result.

## 15.2 Output determinism

Outputs must use deterministic ordering wherever possible.

This is essential for:

- CI comparisons.
- Version-control diffs.
- Baselines.
- Automated testing.
- Reproducible analysis.

## 15.3 Future frontend compatibility

The frontend must eventually consume the same structured result and graph query services.

It should not parse terminal output or reconstruct findings from JSON text generated specifically for CLI presentation.

---

# 16. Plugin and Extension Architecture

## 16.1 Built-in contracts

Built-in contracts must use the same extension interface available to external custom contracts.

Do not create a completely separate architecture for built-in and custom contract execution.

## 16.2 Plugin categories

Support future extension points for:

- Contract providers.
- Source analyzers.
- Module resolvers.
- Graph providers.
- Report exporters.
- Developer-tool integrations.

## 16.3 Plugin registration

Use an explicit registration mechanism.

Installed plugins may be discovered through Python packaging entry points or an equivalent documented mechanism.

## 16.4 Plugin lifecycle

A plugin must:

1. Be discovered.
2. Be validated.
3. Declare its supported Buttress extension API version.
4. Register its capabilities.
5. Receive only the required application context.
6. Return validated results through the standard interfaces.

## 16.5 Security

Loading Python plugins executes Python code.

Therefore:

- Do not automatically import arbitrary modules found in an analysed repository.
- Do not silently execute project code during scanning.
- Require explicit configuration or documented trust for external plugins.
- Validate plugin configuration.
- Provide understandable loading failures.
- Avoid exposing unnecessary internal application state.

---

# 17. Git and Revision Analysis Architecture

Git operations must be isolated behind a dedicated provider.

Responsibilities:

- Identify changed files.
- Compare base and head revisions.
- Identify renames and deletions.
- Map changes to Python modules.
- Compare dependency graph snapshots.
- Calculate architecture drift.
- Support baseline comparison.
- Provide changed-module sets for test-impact analysis.

Do not embed Git subprocess calls directly inside contracts or graph algorithms.

The core analysis engine must still work without a Git repository.

Git-based features should report a clear error when the required repository context is unavailable.

---

# 18. Error Handling Architecture

Errors must be structured and categorized.

## 18.1 Error categories

**Configuration errors**

Examples:

- Missing required properties.
- Unknown contract type.
- Invalid module pattern.
- Conflicting layer declarations.

**Source analysis errors**

Examples:

- Invalid Python syntax.
- Unsupported syntax.
- Unreadable files.
- Encoding failures.

**Resolution errors**

Examples:

- Missing imported modules.
- Ambiguous modules.
- Unresolved dynamic imports.
- Conflicting workspace definitions.

**Graph errors**

Examples:

- Missing graph nodes.
- Invalid relationships.
- Inconsistent graph state.

**Contract errors**

Examples:

- Invalid policy configuration.
- Unsupported matcher.
- Custom contract failure.

**Infrastructure errors**

Examples:

- Filesystem permission errors.
- Cache corruption.
- Locking errors.
- Serialization failures.

## 18.2 Error behaviour

Requirements:

- Never silently swallow an important exception.
- Include context and the affected resource.
- Provide machine-readable error codes.
- Display understandable CLI diagnostics.
- Retain detailed causes for debug logging.
- Distinguish fatal errors from recoverable warnings.
- Preserve valid analysis information when partial analysis is allowed.
- Mark analysis completeness correctly.

## 18.3 Strictness

Provide configurable policies for incomplete analysis.

For example:

- Strict mode: incomplete analysis fails the check.
- Warning mode: produce findings and report incompleteness.
- Permissive mode: continue where explicitly safe.

The default for enterprise CI should favour correctness rather than silently passing incomplete analysis.

---

# 19. Logging and Observability

Use structured internal logging.

Log important events such as:

- Project discovery.
- Source scanning.
- Cache hits and misses.
- Graph construction.
- Contract execution.
- External resolution.
- Suppression processing.
- Baseline comparison.
- Report generation.

Logging must support:

- Normal operational mode.
- Verbose mode.
- Debug mode.
- Optional file logging.
- Component-specific diagnostics.

Do not log entire source files or sensitive project contents unnecessarily.

Performance metrics must be accessible separately from diagnostic logging.

---

# 20. Security and Trust Boundaries

Buttress is intended to analyse arbitrary Python repositories, including repositories that may not be trusted.

Therefore:

- Do not execute project source code during ordinary scanning.
- Do not execute arbitrary expressions in configuration.
- Do not automatically load repository-local plugins.
- Validate file paths and output destinations.
- Avoid unsafe deserialization.
- Protect cache integrity.
- Avoid transmitting analysed source code.
- Avoid network access during ordinary local analysis.
- Do not require external services for core contract evaluation.
- Treat installed plugin code as trusted code only after explicit enablement.

The default architecture must be local-first.

---

# 21. Testing Architecture

Testing must follow the architecture's component boundaries.

## 21.1 Unit tests

Test individual components independently.

Examples:

- Import normalization.
- Relative import resolution.
- Module matching.
- Package descendant matching.
- Dependency traversal.
- Cycle detection.
- Contract evaluation.
- Suppression matching.
- Finding fingerprint generation.
- Configuration validation.

Unit tests should not unnecessarily require a complete temporary repository.

## 21.2 Integration tests

Test interactions between real components.

Examples:

- Source discovery to graph construction.
- Graph construction to contract execution.
- Contract execution to reporting.
- Cache creation and reuse.
- Incremental graph updates.
- Git-based dependency comparison.
- Pytest integration.

## 21.3 End-to-end tests

Create actual Python projects as test fixtures.

Run Buttress through its public CLI and API.

Include realistic examples of:

- Layer violations.
- Forbidden dependencies.
- Circular imports.
- Public interface violations.
- External dependencies.
- Multiple workspaces.
- Namespace packages.
- Type-only imports.
- Dynamic imports.
- Missing modules.
- Suppressions.
- Baselines.

## 21.4 Regression tests

Every fixed bug must include a regression test.

Do not rely solely on a test demonstrating the original happy path.

## 21.5 Parity tests

Where practical, run equivalent example projects through Import Linter and Tach.

Compare functional outcomes against Buttress.

Store expected outcomes in version-controlled fixtures.

Avoid depending on competitor execution during every normal test run. Competitor parity fixtures and optional compatibility tests should be independently maintainable.

## 21.6 Performance tests

Maintain benchmark suites for graph construction, traversal, contract evaluation and cache operations.

Measure:

- Runtime.
- Memory consumption.
- Cache effectiveness.
- Incremental analysis time.
- Large graph behaviour.

---

# 22. Proposed Source Code Architecture

The source layout should reflect actual responsibilities, not merely divide code into many directories.

Recommended structure:

```text
buttress/
│
├── pyproject.toml
├── README.md
├── LICENSE
├── CHANGELOG.md
│
├── docs/
│
├── src/
│   └── buttress/
│       │
│       ├── __init__.py
│       ├── __main__.py
│       ├── version.py
│       │
│       ├── domain/
│       │   │
│       │   ├── projects/
│       │   │   ├── models.py
│       │   │   ├── workspaces.py
│       │   │   └── source_roots.py
│       │   │
│       │   ├── modules/
│       │   │   ├── models.py
│       │   │   ├── identities.py
│       │   │   └── classifications.py
│       │   │
│       │   ├── imports/
│       │   │   ├── models.py
│       │   │   ├── locations.py
│       │   │   └── classifications.py
│       │   │
│       │   ├── graph/
│       │   │   ├── models.py
│       │   │   ├── protocols.py
│       │   │   ├── snapshot.py
│       │   │   └── queries.py
│       │   │
│       │   ├── contracts/
│       │   │   ├── base.py
│       │   │   ├── registry.py
│       │   │   ├── context.py
│       │   │   └── results.py
│       │   │
│       │   ├── policies/
│       │   │   ├── dependencies.py
│       │   │   ├── visibility.py
│       │   │   ├── layers.py
│       │   │   └── interfaces.py
│       │   │
│       │   ├── findings/
│       │   │   ├── models.py
│       │   │   ├── severity.py
│       │   │   ├── fingerprints.py
│       │   │   └── completeness.py
│       │   │
│       │   ├── suppressions/
│       │   │   ├── models.py
│       │   │   └── evaluator.py
│       │   │
│       │   └── exceptions.py
│       │
│       ├── analysis/
│       │   │
│       │   ├── discovery/
│       │   │   ├── project.py
│       │   │   ├── workspaces.py
│       │   │   └── inventory.py
│       │   │
│       │   ├── parsers/
│       │   │   ├── base.py
│       │   │   ├── ast_analyzer.py
│       │   │   ├── libcst_analyzer.py
│       │   │   └── metadata.py
│       │   │
│       │   ├── imports/
│       │   │   ├── extraction.py
│       │   │   ├── normalization.py
│       │   │   ├── dynamic.py
│       │   │   └── classification.py
│       │   │
│       │   ├── resolution/
│       │   │   ├── resolver.py
│       │   │   ├── relative.py
│       │   │   ├── namespace.py
│       │   │   ├── external.py
│       │   │   └── standard_library.py
│       │   │
│       │   └── graph/
│       │       ├── builder.py
│       │       ├── normalizer.py
│       │       ├── indexes.py
│       │       └── algorithms.py
│       │
│       ├── contracts/
│       │   │
│       │   ├── import_linter/
│       │   │   ├── forbidden.py
│       │   │   ├── protected.py
│       │   │   ├── layers.py
│       │   │   ├── independence.py
│       │   │   └── acyclic_siblings.py
│       │   │
│       │   ├── tach/
│       │   │   ├── dependencies.py
│       │   │   ├── interfaces.py
│       │   │   ├── visibility.py
│       │   │   └── closed_layers.py
│       │   │
│       │   ├── external/
│       │   ├── custom/
│       │   └── evaluation.py
│       │
│       ├── application/
│       │   │
│       │   ├── services/
│       │   │   ├── analysis.py
│       │   │   ├── checking.py
│       │   │   ├── configuration.py
│       │   │   ├── graph_queries.py
│       │   │   ├── reporting.py
│       │   │   ├── synchronization.py
│       │   │   ├── baselines.py
│       │   │   ├── test_impact.py
│       │   │   └── architecture_diff.py
│       │   │
│       │   ├── contexts/
│       │   └── results/
│       │
│       ├── configuration/
│       │   ├── loader.py
│       │   ├── schema.py
│       │   ├── validator.py
│       │   ├── normalizer.py
│       │   └── models.py
│       │
│       ├── infrastructure/
│       │   │
│       │   ├── graph_backends/
│       │   │   └── grimp_adapter.py
│       │   │
│       │   ├── filesystem/
│       │   ├── package_metadata/
│       │   ├── git/
│       │   ├── cache/
│       │   ├── serialization/
│       │   └── locking/
│       │
│       ├── reporting/
│       │   ├── base.py
│       │   ├── terminal.py
│       │   ├── text.py
│       │   ├── json.py
│       │   ├── sarif.py
│       │   ├── dot.py
│       │   └── mermaid.py
│       │
│       ├── integrations/
│       │   │
│       │   ├── pytest/
│       │   │   ├── plugin.py
│       │   │   ├── selection.py
│       │   │   └── reporting.py
│       │   │
│       │   ├── pre_commit/
│       │   └── ci/
│       │
│       ├── plugins/
│       │   ├── loader.py
│       │   ├── registry.py
│       │   └── validation.py
│       │
│       ├── api/
│       │   ├── __init__.py
│       │   ├── project.py
│       │   ├── analysis.py
│       │   ├── contracts.py
│       │   ├── graph.py
│       │   └── results.py
│       │
│       └── cli/
│           ├── main.py
│           ├── context.py
│           └── commands/
│               ├── init.py
│               ├── scan.py
│               ├── check.py
│               ├── sync.py
│               ├── report.py
│               ├── map.py
│               ├── graph.py
│               ├── explain.py
│               ├── test.py
│               └── cache.py
│
├── tests/
│   │
│   ├── unit/
│   │   ├── domain/
│   │   ├── analysis/
│   │   ├── contracts/
│   │   ├── configuration/
│   │   ├── reporting/
│   │   └── application/
│   │
│   ├── integration/
│   │   ├── scanner/
│   │   ├── graph/
│   │   ├── contracts/
│   │   ├── cache/
│   │   ├── cli/
│   │   ├── api/
│   │   └── pytest_plugin/
│   │
│   ├── e2e/
│   │
│   ├── fixtures/
│   │   ├── simple_project/
│   │   ├── layered_project/
│   │   ├── monorepo/
│   │   ├── namespace_project/
│   │   ├── cyclic_project/
│   │   └── large_project/
│   │
│   └── benchmarks/
│
├── scripts/
│
└── research/
```

This is the intended logical structure, not a requirement to create empty directories or dozens of modules before implementation.

Create modules when their responsibilities are understood and tested.

Avoid both extremes:

- One enormous file containing unrelated functionality.
- Excessively fragmented files with no meaningful responsibility.

---

# 23. Dependency Direction Rules

The source architecture must enforce the following dependency direction.

```text
CLI
 |
Application
 |
Domain

API
 |
Application
 |
Domain

Integrations
 |
Application
 |
Domain

Analysis / Infrastructure
 |
Domain Interfaces
```

More specifically:

1. Domain must not depend on application.
2. Domain must not depend on infrastructure.
3. Domain must not import CLI components.
4. Domain must not import reporting libraries.
5. Contracts must not depend on Rich or Click.
6. Application services must coordinate domain interfaces and infrastructure providers.
7. Infrastructure must implement the interfaces required by the core.
8. Reporting must consume application results and domain models.
9. Integrations must call application services.
10. Custom plugins must use documented extension interfaces.

Use automated architecture checks to enforce these rules within Buttress itself.

Buttress should use its own architecture enforcement capabilities to protect its architecture.

---

# 24. Concurrency and Execution Model

Stage 1 should initially use a single-process application model with controlled internal concurrency.

Do not introduce distributed execution before benchmarks demonstrate a need.

## 24.1 Independent work

Potential parallel tasks:

- File parsing.
- Workspace inventory operations.
- Independent contract evaluation.
- Independent report preparation.

## 24.2 Shared graph access

The immutable graph snapshot can be shared safely for read-only operations.

Mutable caches and indexes must use appropriate synchronization.

## 24.3 Cancellation

Long-running operations should support graceful cancellation where practical.

Cancellation must not leave:

- Corrupted cache records.
- Partially updated graph artifacts.
- Incomplete output files presented as valid reports.

## 24.4 Memory management

Avoid unnecessary copies of:

- Complete source trees.
- Graph objects.
- Import-site collections.
- Contract results.

Use compact internal representations and release temporary parsing data when it is no longer required.

---

# 25. Stage 1 and Stage 2 Architectural Separation

The project must maintain a clear distinction between the core analysis product and the future visual interface.

## Stage 1

Contains:

- Import discovery.
- Python parsing.
- Dependency resolution.
- Graph construction.
- Contract evaluation.
- Module policies.
- Configuration.
- CLI.
- Python API.
- Reports.
- JSON/SARIF exports.
- Graph serialization.
- Cache.
- Incremental analysis.
- CI and pre-commit.
- Pytest integration.
- Plugin architecture.

## Stage 2

Contains:

- Frontend.
- Interactive dependency visualization.
- Architecture dashboards.
- Graph filtering.
- Graph expansion and collapse.
- Visual contract management.
- Visual diagnostics.
- Interactive import-chain exploration.
- Architecture statistics.
- Visual ownership and domain views.

## Future integration boundary

Stage 1 must expose:

- Graph query services.
- Graph serialization.
- Normalized finding models.
- Analysis result schemas.
- Configuration services.
- Contract inspection interfaces.
- Dependency query APIs.

The Stage 2 frontend should consume these capabilities.

The core must remain usable when the UI is absent.

No frontend framework, visual rendering library or browser server is required for Stage 1.

---

# 26. Architecture Decision Records

Important architectural decisions must be documented separately as they become final.

Create an Architecture Decision Record when a decision has long-term consequences.

Initially, the following decisions require explicit validation.

| ID | Decision | Initial direction | Validation required |
|---|---|---|---|
| ADR-001 | Overall architecture | Modular layered architecture | Yes |
| ADR-002 | Graph provider | Grimp adapter | Prototype and benchmark |
| ADR-003 | Source metadata parser | LibCST supplement | Position and annotation accuracy |
| ADR-004 | Internal graph representation | Buttress-owned normalized graph | Memory and query benchmarks |
| ADR-005 | Cache storage | SQLite metadata plus atomic artifacts | Concurrent-use benchmarks |
| ADR-006 | Configuration validation | Typed normalized models | Schema and validation tests |
| ADR-007 | Plugin registration | Explicit extension registry | Security and API design |
| ADR-008 | Module identity | Canonical identity with workspace and source metadata | Monorepo tests |
| ADR-009 | Incremental analysis | Content-aware graph invalidation | Full-scan equivalence |
| ADR-010 | Public API | Application-service-based API | Stability and usability |

These are proposed initial decisions, not immutable implementation requirements.

A decision must be finalized through a small technical prototype, documentation and tests when uncertainty could materially affect the product.

---

# 27. Non-Negotiable Architectural Constraints

The following must be respected throughout development.

1. No monolithic architecture.
2. No duplicate dependency graph implementations.
3. No duplicate contract evaluation logic in the CLI, API or integrations.
4. No direct dependency from the domain layer to external libraries.
5. No execution of project source code during ordinary analysis.
6. No arbitrary repository-local plugin loading.
7. No silent loss of unresolved or ambiguous dependencies.
8. No incorrect cache reuse.
9. No incomplete graph being treated as a successful complete scan.
10. No hardcoded assumptions that every project has one package or one source root.
11. No frontend dependency in the core package.
12. No mock analysis results or placeholder implementations presented as working functionality.
13. No uncontrolled concurrency.
14. No output formatting embedded in business logic.
15. No unnecessary abstractions that make debugging harder.
16. No public API depending on internal third-party library objects.
17. No performance optimization that silently changes analysis results.
18. No major new feature without appropriate test coverage.

---

# 28. Architecture Definition of Done

The architecture is considered properly established when:

- Every major responsibility has an identifiable owner.
- Dependency directions are documented and enforceable.
- The import-analysis pipeline is independent of contract execution.
- The graph model is independent of Grimp.
- Contracts share a common interface.
- Findings use one normalized data model.
- CLI and API share application services.
- Reporting is independent of analysis logic.
- Caching uses explicit invalidation rules.
- Workspaces are first-class project concepts.
- Incremental analysis can be validated against complete analysis.
- Custom contracts can be registered without modifying built-in contract implementations.
- Stage 2 can consume core graph and result interfaces without replacing the analysis engine.

---

# 29. Final Architectural Vision

Buttress should be built as one cohesive, modular Python architecture analysis engine rather than a collection of independent linting utilities.

Its foundation will consist of:

**Source discovery → Import analysis → Dependency resolution → Normalized graph → Contract evaluation → Findings → Reporting and integrations.**

Every feature must fit into this architecture.

The system must remain:

- Correct enough to be trusted.
- Efficient enough for large repositories.
- Modular enough to debug.
- Extensible enough to add new contracts.
- Stable enough for enterprise CI workflows.
- Independent enough from external libraries to evolve.
- Ready enough for Stage 2 to introduce a frontend without rewriting Stage 1.

**The guiding principle: Build the architecture once, then let every feature use it.**