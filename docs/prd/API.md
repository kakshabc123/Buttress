# Buttress — Public Python API and Extensibility Specification

**Product:** Buttress  
**Document:** API and Extensibility  
**Package:** `buttress`  
**Primary Language:** Python  
**Stage:** Stage 1  
**API Style:** Python-first, typed, modular and extensible

---

# 1. Purpose

Buttress must expose a comprehensive public Python API that makes the complete analysis engine accessible to external applications and developers.

The API must expose:

- Project initialization and discovery.
- Configuration loading and validation.
- Python source analysis.
- Import discovery.
- Dependency resolution.
- Dependency graph construction.
- Graph querying and traversal.
- Contract execution.
- Public-interface validation.
- Module dependency validation.
- External dependency validation.
- Suppression management.
- Baseline comparison.
- Architecture drift analysis.
- Test-impact analysis.
- Dependency synchronization.
- Structured reporting.
- Custom contract registration.
- Extension and plugin management.

The CLI, integrations and external Python applications must use the same application services and underlying analysis engine.

The API must not be a separate implementation of Buttress functionality.

# 2. API Design Principles

The public API must follow these principles.

## 2.1 Python-first

The API must feel natural to Python developers.

Use:

- Clear function and class names.
- Type hints.
- Predictable return values.
- Python exceptions.
- Context managers where resources need lifecycle management.
- Dataclasses or equivalent well-defined value objects.
- Documentation and executable examples.

Avoid exposing internal parser objects or raw third-party dependency graph objects.

## 2.2 Stable interfaces

The public API must be treated as a product interface.

Breaking changes must follow a documented compatibility policy.

Internal modules may evolve independently as long as public interfaces remain compatible.

## 2.3 No subprocess dependency

A Python application should be able to use Buttress directly:

```python
from buttress.api import check_project

result = check_project(".")
```

This must perform the analysis within the Python process, not launch `buttress check` as a subprocess.

Subprocess execution may be used by integrations when isolation is necessary, but it must not be required for ordinary API usage.

## 2.4 Shared execution engine

All API functions must invoke application services.

Do not implement separate scanners, graphs or contract evaluators for the API.

## 2.5 Structured results

Every API operation should return documented Python objects.

Avoid requiring consumers to parse:

- Terminal output.
- Rich console strings.
- Human-readable messages.
- Internal debug logs.

# 3. Public API Package Structure

Recommended public package structure:

```text
buttress/
│
├── api/
│   ├── __init__.py
│   │
│   ├── project.py
│   ├── configuration.py
│   ├── analysis.py
│   ├── graph.py
│   ├── contracts.py
│   ├── findings.py
│   ├── reporting.py
│   ├── baselines.py
│   ├── synchronization.py
│   ├── test_impact.py
│   ├── plugins.py
│   │
│   └── exceptions.py
│
├── domain/
├── application/
├── analysis/
└── infrastructure/
```

The `api` package is the public facade.

The internal implementation must remain behind this facade.

Not every internal object needs to become publicly accessible.

# 4. Public API Layers

Expose the API at three levels.

## 4.1 High-level API

For common operations.

Example:

```python
from buttress.api import check_project

result = check_project(".")

if not result.passed:
    print("Architecture violations detected.")
```

This should be the recommended entry point for ordinary users.

## 4.2 Workflow API

For developers who want control over the analysis process.

Example:

```python
from buttress.api import Project, AnalysisEngine

project = Project.open(".")

engine = AnalysisEngine(project)

analysis = engine.scan()

result = engine.check(analysis=analysis)
```

This allows users to reuse one analysis snapshot across several operations.

## 4.3 Extension API

For developers creating:

- Custom contracts.
- Custom import resolvers.
- Custom source analyzers.
- Custom report exporters.
- Additional integrations.

Extension APIs must be documented independently of the ordinary user API.

# 5. Project API

## 5.1 Project discovery

Provide a public method to open an existing project.

```python
from buttress.api import Project

project = Project.open(".")
```

Supported inputs:

- Project directory.
- Explicit configuration file.
- Project object created programmatically.

Example:

```python
project = Project.open(
    root="/workspace/application",
    config="buttress.toml",
)
```

## 5.2 Project metadata

Provide access to:

- Project name.
- Project root.
- Configuration location.
- Source roots.
- Root packages.
- Workspaces.
- Exclusions.
- Target Python version.
- Analysis settings.

Example:

```python
print(project.name)
print(project.root)
print(project.source_roots)
print(project.workspaces)
```

## 5.3 Project validation

```python
result = project.validate()
```

Return structured validation information.

Validation should distinguish:

- Successful validation.
- Warnings.
- Configuration errors.
- Project discovery errors.
- Incomplete project information.

## 5.4 Context manager support

Where project or analysis objects acquire resources, support deterministic cleanup.

```python
with Project.open(".") as project:
    result = project.analyze()
```

The context manager must close only resources owned by the relevant object.

---

# 6. Configuration API

Provide public methods for loading, creating and validating configuration.

## 6.1 Load configuration

```python
from buttress.api import load_config

config = load_config("buttress.toml")
```

Also support:

```python
config = load_config(".")
```

The loader must apply the normal discovery and precedence rules.

## 6.2 Programmatic configuration

Allow users to build configuration in memory.

```python
from buttress.api import ButtressConfig

config = ButtressConfig(
    root_packages=["app"],
    source_roots=["src"],
)
```

Contracts should be addable through typed models.

```python
config.add_contract(
    type="forbidden",
    id="database-isolation",
    source_modules=["app.database"],
    forbidden_modules=["app.api"],
)
```

The public API should provide typed contract configuration models rather than requiring developers to construct arbitrary nested dictionaries.

## 6.3 Validate

```python
result = config.validate()
```

Validation must return:

- Validity status.
- Errors.
- Warnings.
- Affected configuration locations.
- Suggested corrections where appropriate.

## 6.4 Serialization

```python
toml_text = config.to_toml()

json_schema = config.to_json_schema()
```

Configuration serialization must preserve documented semantics.

Do not expose an undocumented internal serialization format as the public API.

---

# 7. Analysis API

## 7.1 High-level project analysis

```python
from buttress.api import analyze_project

analysis = analyze_project(".")
```

This performs:

1. Project discovery.
2. Source inventory.
3. Import extraction.
4. Import normalization.
5. Dependency resolution.
6. Graph construction.
7. Analysis completeness evaluation.

The returned result should contain an immutable analysis snapshot.

## 7.2 Configurable analysis

```python
analysis = analyze_project(
    ".",
    include_external=True,
    include_tests=False,
    incremental=True,
)
```

Supported options must correspond to documented analysis settings.

Do not expose arbitrary internal flags that may change without notice.

## 7.3 Analysis snapshot

Expose a documented `AnalysisSnapshot` model.

It should provide:

- Project identity.
- Analysis ID.
- Graph snapshot.
- Source inventory summary.
- Analysis timestamp.
- Target Python version.
- Configuration fingerprint.
- Analysis completeness.
- Unresolved imports.
- Ambiguous dependencies.
- Performance metrics.

The snapshot should be immutable.

## 7.4 Reusing analysis results

Allow multiple checks to reuse one analysis.

```python
from buttress.api import analyze_project, check_contract

analysis = analyze_project(".")

database_result = check_contract(
    analysis,
    contract_id="database-isolation",
)

layer_result = check_contract(
    analysis,
    contract_id="application-layers",
)
```

Reusing the analysis must not rebuild the import graph unnecessarily.

---

# 8. Dependency Graph API

The graph API must expose comprehensive dependency information without requiring users to understand the underlying graph library.

## 8.1 Basic access

```python
analysis = analyze_project(".")

graph = analysis.graph
```

## 8.2 Direct dependencies

```python
dependencies = graph.direct_dependencies(
    "app.services.orders"
)
```

## 8.3 Direct dependents

```python
dependents = graph.direct_dependents(
    "app.database"
)
```

## 8.4 Transitive dependencies

```python
dependencies = graph.transitive_dependencies(
    "app.api"
)
```

## 8.5 Transitive dependents

```python
dependents = graph.transitive_dependents(
    "app.database"
)
```

## 8.6 Import chains

```python
chain = graph.find_chain(
    source="app.api",
    target="app.database",
)
```

Return:

- Module sequence.
- Import sites.
- Source paths.
- Dependency classifications.
- Direct and indirect relationship information.

## 8.7 Multiple paths

```python
paths = graph.find_paths(
    source="app.api",
    target="app.database",
    max_paths=10,
)
```

All-path queries must have bounded defaults.

## 8.8 Cycle analysis

```python
cycles = graph.find_cycles()
```

Provide access to strongly connected components and relevant cycle paths.

Do not make a public API promise that every possible simple cycle can be enumerated efficiently for arbitrary graphs.

## 8.9 Graph filtering

Support filters based on:

- Workspace.
- Package.
- Module patterns.
- First-party/external classification.
- Runtime/type-only imports.
- Eager/lazy imports.
- Test modules.
- Source roots.

## 8.10 Graph export

```python
graph.export(
    format="json",
    output="dependency-map.json",
)
```

Supported formats:

- JSON.
- DOT.
- Mermaid.

The result must be deterministic for the same graph snapshot and export settings.

---

# 9. Contract Execution API

Expose high-level methods for checking all contracts or selected contracts.

## 9.1 Check all contracts

```python
from buttress.api import check_project

result = check_project(".")
```

## 9.2 Check selected contracts

```python
result = check_project(
    ".",
    contracts=[
        "database-isolation",
        "application-layers",
    ],
)
```

## 9.3 Check individual contracts

```python
from buttress.api import check_contract

result = check_contract(
    analysis,
    contract_id="database-isolation",
)
```

## 9.4 Check contract categories

Allow selected categories such as:

- Import Linter contracts.
- Module dependency policies.
- Interfaces.
- External dependencies.
- Circular dependencies.
- Custom contracts.

## 9.5 Contract result

Each contract result must provide:

- Contract ID.
- Contract type.
- Execution status.
- Findings.
- Error count.
- Warning count.
- Suppressed count.
- Baseline count.
- Execution time.
- Analysis completeness.

## 9.6 Aggregate check result

A project check should return a unified `AnalysisResult`.

It must distinguish:

- Passed checks.
- Failed contracts.
- Skipped contracts.
- Contract execution errors.
- Incomplete analysis.
- New baseline violations.
- Existing baseline violations.
- Suppressed findings.

The result must not indicate success when mandatory policies could not be evaluated.

---

# 10. Findings API

Findings are the common language between the analysis engine and all consumers.

Expose documented, typed finding models.

## 10.1 Finding attributes

A finding should include:

- `finding_id`
- `fingerprint`
- `contract_id`
- `rule_id`
- `source_module`
- `target_module`
- `location`
- `dependency_chain`
- `message`
- `severity`
- `rationale`
- `guidance`
- `suppression_status`
- `baseline_status`
- `analysis_confidence`

Optional fields must be represented explicitly rather than populated with fabricated values.

## 10.2 Finding inspection

```python
for finding in result.findings:
    print(finding.message)

    print(finding.location)

    print(finding.severity)
```

## 10.3 Filtering

Support:

```python
errors = result.filter(
    severity="error"
)
```

```python
findings = result.filter(
    contract_id="database-isolation"
)
```

```python
new_findings = result.filter(
    status="new"
)
```

## 10.4 Suppression access

Allow callers to inspect all findings, including suppressed findings.

Suppression must not delete the original finding from the underlying analysis result.

---

# 11. Reporting API

Expose reporting as a separate public capability.

```python
from buttress.api import export_report

export_report(
    result,
    format="json",
    output="report.json",
)
```

Support:

- Terminal.
- Text.
- JSON.
- SARIF.
- Graphviz DOT.
- Mermaid.

Custom reporters may be registered.

Reporting must operate on normalized data models.

It must not rerun the complete dependency analysis unless the requested report explicitly requires additional data.

---

# 12. Baseline API

Provide programmatic baseline management.

```python
from buttress.api import create_baseline

baseline = create_baseline(result)

baseline.save(".buttress/baseline.json")
```

Comparison:

```python
from buttress.api import compare_baseline

comparison = compare_baseline(
    current_result,
    baseline,
)
```

Support:

- Creation.
- Loading.
- Comparison.
- Updates.
- Stale-entry inspection.
- New and resolved finding detection.
- Workspace filtering.

Baseline updates must be explicit.

---

# 13. Dependency Synchronization API

Provide programmatic configuration synchronization.

```python
from buttress.api import preview_sync

proposal = preview_sync(project)
```

The proposal must contain:

- Added dependencies.
- Removed dependencies.
- Missing modules.
- Unused declarations.
- Validation warnings.
- Configuration changes.

Apply changes only through an explicit operation:

```python
proposal.apply()
```

Application must validate the resulting configuration and use atomic file updates.

The preview operation must never modify project files.

---

# 14. Test Impact API

```python
from buttress.api import analyze_test_impact

impact = analyze_test_impact(
    project,
    base="main",
    head="HEAD",
)
```

The result must identify:

- Changed modules.
- Selected tests.
- Potentially unaffected tests.
- Dependency paths.
- Selection reasons.
- Uncertainty.
- Fallback requirements.

The API must distinguish suggested test selection from actual test execution.

Executing tests must be a separate explicit operation.

---

# 15. Public API Data Models

The following types should be part of the documented API.

| Public type | Purpose |
|---|---|
| `Project` | Represents an analysed project |
| `ButtressConfig` | Validated configuration |
| `AnalysisSnapshot` | Immutable analysis context |
| `AnalysisResult` | Aggregate analysis result |
| `DependencyGraph` | Public graph query interface |
| `Module` | Normalized module information |
| `ImportSite` | Individual import statement |
| `Dependency` | Normalized dependency relationship |
| `ImportChain` | Dependency path |
| `Contract` | Contract extension interface |
| `ContractResult` | Individual contract result |
| `Finding` | Structured architectural violation |
| `SourceLocation` | File and line information |
| `SuppressionInfo` | Suppression metadata |
| `Baseline` | Stored architectural findings |
| `BaselineComparison` | Baseline comparison result |
| `TestImpactResult` | Impacted test information |
| `SyncProposal` | Proposed configuration changes |
| `AnalysisMetrics` | Performance measurements |
| `AnalysisCompleteness` | Analysis completeness state |

The final class definitions should be designed before stabilizing the first public API release.

## 15.1 Model conventions

- Prefer immutable value objects for analysis results.
- Use explicit identifiers.
- Use enums for finite status values.
- Use typed collections.
- Avoid exposing parser-specific classes.
- Avoid leaking raw Grimp or LibCST objects.
- Preserve source-location accuracy.
- Support serialization through documented methods.

---

# 16. Error and Exception API

Provide a documented exception hierarchy.

Suggested structure:

```text
ButtressError
│
├── ConfigurationError
│   ├── ConfigurationSyntaxError
│   ├── ConfigurationSchemaError
│   └── ConfigurationConflictError
│
├── ProjectError
│   ├── ProjectDiscoveryError
│   ├── WorkspaceResolutionError
│   └── SourceRootError
│
├── AnalysisError
│   ├── ParsingError
│   ├── ImportResolutionError
│   └── GraphConstructionError
│
├── ContractError
│   ├── UnknownContractError
│   └── ContractExecutionError
│
├── CacheError
│
├── PluginError
│
└── ReportingError
```

The final hierarchy may evolve, but public exception identities must be stable once published.

## 16.1 Exception behaviour

- Provide useful error messages.
- Include contextual information.
- Preserve original causes.
- Distinguish invalid configuration from architectural failure.
- Avoid swallowing important exceptions.
- Provide machine-readable error codes where appropriate.

Actual architecture violations should normally appear in result objects, rather than being raised as unexpected programming exceptions.

---

# 17. Extension Architecture

Extensibility is mandatory.

Buttress must allow new functionality to be added without modifying the existing analysis engine.

## 17.1 Extension categories

Support extension points for:

1. Custom contract types.
2. Source analyzer adapters.
3. Import resolvers.
4. Dependency graph providers.
5. Report exporters.
6. Project metadata providers.
7. Developer-tool integrations.

## 17.2 Plugin registration

Use Python packaging entry points for discoverable extensions.

Proposed entry-point groups:

```toml
[project.entry-points."buttress.contracts"]

company_contracts = "company_contracts.plugin:register"


[project.entry-points."buttress.reporters"]

company_reporter = "company_reporter.plugin:register"


[project.entry-points."buttress.import_resolvers"]

company_resolver = "company_resolver.plugin:register"
```

Additional groups may be defined for approved extension categories.

The group names must be finalized as part of the initial extension API.

## 17.3 Explicit plugin activation

Installing a plugin must not automatically grant it unrestricted access to every project analysis.

Requirements:

- Discover installed plugin metadata.
- Validate supported API version.
- Require explicit activation where appropriate.
- Load only enabled plugins.
- Report loading failures.
- Prevent duplicate registration.
- Validate capabilities.
- Expose plugin version and identity.

Plugins execute Python code and must therefore be treated as trusted executable dependencies.

Buttress must never automatically execute arbitrary Python files discovered inside a target repository as plugins.

---

# 18. Custom Contract Development

A developer should be able to create a custom contract without writing an import scanner or graph engine.

## 18.1 Contract interface

Conceptual interface:

```python
from buttress.extensions import ContractPlugin


class NoNetworkInDatabase(ContractPlugin):

    type_name = "no_network_in_database"

    def validate_config(self, config):
        ...

    def evaluate(self, context):
        ...
```

The context should provide:

- Read-only dependency graph.
- Module matching services.
- Dependency traversal.
- Import-site information.
- Finding builder.
- Configuration.
- Cancellation and execution context.

## 18.2 Finding creation

Custom contracts must use the common finding builder.

They must not create completely unrelated result formats.

## 18.3 Custom guidance

A custom contract should be able to define:

- Description.
- Rationale.
- Severity.
- Guidance.
- Rule metadata.

## 18.4 Testing

Provide utilities or documented fixtures for testing custom contracts against sample Python projects.

A contract author should be able to validate:

- Configuration.
- Expected passing dependencies.
- Expected violating dependencies.
- Ignore behaviour.
- Error handling.

---

# 19. Extension Versioning and Compatibility

Each plugin must declare its supported Buttress extension API version.

Support:

- API version validation.
- Compatibility checks.
- Deprecation warnings.
- Plugin load errors.
- Public extension documentation.
- Compatibility tests.

Do not use Buttress's internal package version alone as the plugin compatibility contract.

Introduce a separately documented extension API version.

Breaking extension changes must require an explicit version transition.

---

# 20. Public and Internal API Boundaries

Clearly classify interfaces.

## Stable public API

- Project loading.
- Configuration loading.
- Analysis execution.
- Graph queries.
- Contract execution.
- Findings.
- Reports.
- Baseline operations.
- Test-impact analysis.
- Documented plugin interfaces.

## Internal API

- Parser internals.
- Cache implementation details.
- Graph storage representation.
- Internal indexes.
- Scheduling implementation.
- Private resolver algorithms.
- Intermediate normalized parser structures.

The internal API may evolve without guaranteeing backward compatibility.

Users must not be encouraged to import private implementation modules.

---

# 21. API Performance and Concurrency

Requirements:

- Allow graph snapshots to be reused.
- Avoid unnecessary repeated scans.
- Support efficient large-repository queries.
- Avoid returning entire source trees unnecessarily.
- Support cancellation for long-running operations.
- Track resource ownership.
- Document thread-safety guarantees.
- Make immutable analysis results safe for concurrent read access.

Stage 1 should expose a synchronous API as its primary interface.

An asynchronous API is not necessary until a concrete integration requires it.

Do not create asynchronous wrappers that simply run synchronous analysis on an event loop without a clear concurrency model.

---

# 22. API Security

- Do not execute target project source code.
- Do not automatically load arbitrary repository-local plugins.
- Validate paths and output locations.
- Treat custom plugins as trusted executable dependencies.
- Avoid unsafe deserialization.
- Do not expose unnecessary filesystem access through extension contexts.
- Avoid transmitting source contents to remote systems.
- Keep local analysis independent of external services.

---

# 23. Public API Examples

## Example 1 — Simple architecture check

```python
from buttress.api import check_project

result = check_project(".")

if not result.passed:
    for finding in result.findings:
        print(
            finding.location,
            finding.message,
        )
```

## Example 2 — Graph analysis

```python
from buttress.api import analyze_project

analysis = analyze_project(".")

graph = analysis.graph

dependencies = graph.transitive_dependencies(
    "app.api"
)

for dependency in dependencies:
    print(dependency)
```

## Example 3 — Contract-specific analysis

```python
from buttress.api import Project, analyze_project, check_contract

project = Project.open(".")

analysis = analyze_project(project)

result = check_contract(
    analysis,
    contract_id="database-isolation",
)

print(result.status)
```

## Example 4 — JSON report

```python
from buttress.api import check_project, export_report

result = check_project(".")

export_report(
    result,
    format="json",
    output="buttress-report.json",
)
```

## Example 5 — Custom dependency analysis

```python
from buttress.api import analyze_project

analysis = analyze_project(".")

chain = analysis.graph.find_chain(
    "app.api",
    "app.database",
)

if chain:
    for module in chain.modules:
        print(module)
```

These examples are the intended public usage patterns. The exact exported names must be finalized and tested before the public API is declared stable.

---

# 24. API Acceptance Requirements

The public API is complete when:

- A complete analysis can be run without a CLI subprocess.
- Configuration can be loaded and constructed programmatically.
- Graph queries are available.
- Individual and complete contract checks work.
- Findings are structured and typed.
- Results can be exported.
- Baselines are accessible.
- Test-impact analysis is accessible.
- Dependency synchronization is accessible.
- Custom contracts can be developed and registered.
- Extension version compatibility is enforced.
- Errors are documented.
- Analysis snapshots can be reused.
- Large repositories can be analysed through the same API.
- Public API stability rules are documented.
- Tests cover all supported entry points.

---

---

# 26. Architecture Auto-Remediation and Safe Repair API

The programmatic interface enables applications, CI hooks, and development tools to safely repair detected architectural violations.

## Python API Usage

```python
from buttress.api import Project

project = Project.open(".")

# 1. Evaluate fixability across active violations
plan = project.evaluate_remediations(scope="project")
print(f"Total violations: {plan.total_violations}, Eligible: {len(plan.eligible_proposals)}")

# 2. Preview diff for a specific finding
proposal = project.preview_remediation("forbidden_app_billing_app_core")
if proposal and proposal.diff:
    print(proposal.diff.unified_diff)

# 3. Apply approved repairs under atomic transaction with post-fix verification
record, verification = project.apply_remediations(plan=plan)
print(f"Transaction ID: {record.tx_id}")
print(f"Verification: {verification.message}")

# 4. Safely undo/rollback if needed
record, verif = project.rollback_remediation(record.tx_id)
```

## REST API Endpoints

- `GET /api/v1/remediations/rules`: Introspect all active built-in and plugin-provided remediation rules.
- `GET /api/v1/remediations/plan`: Compute proposals, fixability classifications, and conflict matrix.
- `GET /api/v1/remediations/preview/{finding_id}`: Fetch detailed line-level unified diff preview.
- `POST /api/v1/remediations/apply`: Apply approved modifications under atomic transaction.
- `GET /api/v1/remediations/history`: Retrieve audit trail of past transactions.
- `POST /api/v1/remediations/undo`: Rollback a specific transaction with conflict protection.

---

# 27. Final API and Extensibility Requirement

The Buttress API must make the entire analysis engine reusable as a Python library.

External developers should be able to build tools on top of Buttress without accessing private implementation details or copying its analysis logic.

The extension mechanism must allow new architectural policies and integrations while preserving the integrity of the core.

**Buttress must be an extensible Python architecture platform, not merely a CLI application with a collection of command wrappers.**