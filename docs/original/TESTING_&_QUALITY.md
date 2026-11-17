# Buttress — Testing and Quality Assurance

**Product:** Buttress  
**Document:** Testing and Quality Assurance Strategy  
**Stage:** Stage 1 and Stage 2  
**Primary Language:** Python  
**Quality Standard:** Production-grade, enterprise-oriented reliability  
**Testing Philosophy:** Correctness first, comprehensive validation, measurable performance and regression prevention.

---

# 1. Purpose

This document defines the testing strategy and quality requirements for Buttress.

Buttress is a Python architecture analysis and enforcement product. Its correctness directly affects architectural decisions, CI pipelines and developer workflows.

The testing system must establish that:

- Python imports are discovered correctly.
- Module identities are resolved correctly.
- Dependency relationships are represented accurately.
- Architectural contracts enforce their intended rules.
- Configuration is validated correctly.
- Findings identify the actual source of violations.
- Suppressions do not conceal unrelated violations.
- Baselines identify new and resolved findings reliably.
- Large repositories can be analysed efficiently.
- Incremental analysis produces results consistent with full analysis.
- Cache operations never produce stale or incorrect results.
- CLI and Python API behaviour remain consistent.
- Integrations do not introduce unsafe behaviour.
- New releases do not regress previously supported functionality.

Testing must be treated as a continuous engineering activity, not a final step before publishing to PyPI.

# 2. Quality Principles

## 2.1 Correctness over speed

A faster analysis that produces incorrect results is not an improvement.

Performance optimizations must preserve the correctness of import discovery, graph construction and policy evaluation.

## 2.2 No fabricated functionality

The production product must never substitute:

- Hardcoded dependency relationships.
- Sample findings.
- Fabricated graph nodes.
- Predefined test results.
- Placeholder contract outcomes.
- Simulated successful scans.

Every reported dependency must originate from actual analysis, explicitly declared metadata or a documented external source.

## 2.3 Real source-code testing

Tests must use actual Python source files.

For example, to test a forbidden contract, create a real temporary Python project containing the relevant import statements and analyse it through Buttress.

Do not test a contract merely by inserting a fabricated graph result and assuming the parser works.

## 2.4 Independent and layered testing

Each component must be testable independently.

However, unit tests alone are insufficient.

A feature may pass its unit tests while failing when integrated with source discovery, configuration, the graph engine and reporting.

Therefore, maintain unit, integration, end-to-end, regression, parity and performance tests.

## 2.5 Reproducibility

The same source code and configuration should produce deterministic architectural results.

Differences caused by operating systems, filesystem ordering or cache state must not change contract outcomes.

## 2.6 Regression prevention

Every fixed defect must have an associated regression test.

Previously implemented functionality must remain operational when new features are introduced.

---

# 3. Testing Technology Stack

The following is the recommended testing stack.

| Tool | Responsibility |
|---|---|
| pytest | Primary test framework |
| pytest-cov | Coverage measurement |
| pytest-xdist | Parallel test execution |
| Hypothesis | Property-based testing |
| pytest-benchmark | Performance benchmarks |
| coverage.py | Detailed coverage analysis |
| Ruff | Linting and formatting |
| mypy or Pyright | Static type checking |
| tox or Nox | Multi-environment testing |
| pre-commit | Development quality checks |
| GitHub Actions | Automated CI |
| Build | Python package build validation |
| Twine | Distribution validation |

Exact versions must be pinned or constrained through the project's dependency policy and regularly updated.

Optional testing dependencies must not become runtime dependencies of the Buttress package.

---

# 4. Testing Architecture

Testing must mirror the actual source architecture.

Recommended test structure:

```text
tests/
│
├── conftest.py
│
├── unit/
│   │
│   ├── domain/
│   │   ├── modules/
│   │   ├── imports/
│   │   ├── graph/
│   │   ├── contracts/
│   │   └── findings/
│   │
│   ├── analysis/
│   │   ├── discovery/
│   │   ├── parsers/
│   │   ├── resolution/
│   │   └── graph/
│   │
│   ├── configuration/
│   ├── suppressions/
│   ├── baselines/
│   ├── cache/
│   ├── reporting/
│   └── application/
│
├── integration/
│   │
│   ├── source_analysis/
│   ├── import_resolution/
│   ├── dependency_graph/
│   ├── contracts/
│   ├── configuration/
│   ├── workspaces/
│   ├── cache/
│   ├── incremental/
│   ├── reporting/
│   ├── cli/
│   ├── api/
│   ├── pytest_plugin/
│   └── pre_commit/
│
├── e2e/
│   │
│   ├── project_initialization/
│   ├── complete_analysis/
│   ├── architecture_enforcement/
│   ├── monorepository/
│   ├── migration/
│   └── developer_workflows/
│
├── parity/
│   │
│   ├── import_linter/
│   └── tach/
│
├── regression/
│
├── performance/
│
├── security/
│
├── fixtures/
│   │
│   ├── basic_project/
│   ├── layered_project/
│   ├── forbidden_project/
│   ├── protected_project/
│   ├── independent_packages/
│   ├── cyclic_project/
│   ├── public_interfaces/
│   ├── type_checking/
│   ├── dynamic_imports/
│   ├── namespace_packages/
│   ├── src_layout/
│   ├── multi_workspace/
│   ├── external_dependencies/
│   └── large_repository/
│
└── benchmarks/
```

Tests must be grouped by responsibility.

A graph-engine regression should be discoverable without searching through unrelated CLI tests.

---

# 5. Unit Testing

**Priority: Critical**

Unit tests validate individual components in isolation.

## 5.1 Domain model tests

Test:

- Module identity.
- Package identity.
- Workspace ownership.
- Import metadata.
- Dependency models.
- Graph nodes.
- Graph edges.
- Contract configuration models.
- Finding models.
- Severity classification.
- Suppression models.
- Baseline models.
- Analysis completeness.

Verify invalid states are rejected where appropriate.

## 5.2 Import extraction tests

Test every supported Python import form.

Example:

```python
import os

import app.database

from app.services import orders

from app.services.orders import create_order

from . import database

from ..services import payments

import app.authentication as authentication

from app.utils import helper as utility
```

Also test:

- Multiple imports in one statement.
- Imports in functions.
- Imports in classes.
- Imports in conditional branches.
- Imports in `try/except` blocks.
- Imports in nested functions.
- Imports inside `TYPE_CHECKING`.
- Qualified `typing.TYPE_CHECKING`.
- Lazy imports.
- Recognized dynamic imports.
- Import aliases.
- Package re-exports.

Verify:

- Imported names.
- Target candidates.
- Source paths.
- Line numbers.
- Column positions where available.
- Import categories.
- Conditional metadata.

## 5.3 Import normalization tests

Different statements may produce related dependencies.

Test that normalization:

- Preserves the original import statement.
- Resolves known module targets consistently.
- Retains imported symbol names.
- Does not guess ambiguous symbols.
- Does not discard source locations.
- Does not create duplicate graph edges unnecessarily.

## 5.4 Module resolver tests

Test:

- Absolute imports.
- Relative imports.
- Parent-relative imports.
- `src/` layouts.
- Flat layouts.
- Multiple source roots.
- Namespace packages.
- Workspace packages.
- Editable packages.
- External modules.
- Standard-library imports.
- Re-exported modules.
- Ambiguous import names.
- Missing modules.
- Case-sensitive filesystem behaviour.

## 5.5 Graph engine tests

Test:

- Node insertion.
- Edge insertion.
- Duplicate relationships.
- Direct dependencies.
- Direct dependents.
- Transitive dependencies.
- Transitive dependents.
- Reachability.
- Shortest paths.
- Bounded path enumeration.
- Strongly connected components.
- Circular dependencies.
- Package aggregation.
- Graph immutability.
- Serialization.
- Deterministic graph construction.

## 5.6 Contract tests

Every built-in contract must have isolated unit tests.

Test both passing and failing cases.

A contract that only has passing tests is not adequately tested.

### Forbidden

- Direct prohibited import.
- Indirect prohibited import.
- Multiple sources.
- Multiple targets.
- Exact modules.
- Package descendants.
- Wildcards.
- Ignored imports.
- Overlapping expressions.
- External targets.
- Direct-only behaviour.
- Missing target modules.

### Protected

- Allowed importer.
- Unauthorized importer.
- Package descendants.
- Wildcards.
- Multiple protected modules.
- Direct versus transitive semantics.
- External importers.
- Scoped ignores.

### Layers

- Valid downward imports.
- Invalid upward imports.
- Same-layer independence.
- Multiple modules per layer.
- Optional layers.
- Containers.
- Exhaustive layers.
- Explicit dependencies.
- Closed layers.
- Multi-dimensional layers.
- Missing modules.
- Overlapping assignments.

### Independence

- Independent modules.
- Direct coupling.
- Indirect coupling.
- Dependencies outside the group.
- Multiple independent groups.
- Package descendants.

### Acyclic siblings

- Acyclic sibling packages.
- Two-module cycles.
- Larger cycles.
- Deep descendant dependencies.
- Configured depth.
- Skipped descendants.
- Multiple ancestors.

### Tach-compatible policies

Test:

- Explicit dependencies.
- Forbidden dependencies.
- Exact dependency enforcement.
- Utility modules.
- Unchecked modules.
- Root-module policies.
- Public interfaces.
- Multiple interfaces.
- Visibility.
- Exclusive interfaces.
- Deprecated dependencies.
- Closed layers.

### Buttress-specific policies

Test:

- External dependency restrictions.
- Type-aware dependencies.
- General circular dependency enforcement.
- Baseline comparison.
- Architecture drift.
- Module coverage.
- Dynamic contracts.

## 5.7 Configuration tests

Test:

- Valid TOML.
- Invalid TOML.
- Missing required fields.
- Unknown fields.
- Duplicate identifiers.
- Invalid module patterns.
- Conflicting dependencies.
- Invalid layer declarations.
- Configuration includes.
- Include cycles.
- Workspace declarations.
- Domain declarations.
- Configuration precedence.
- Schema compatibility.
- Migration output.

## 5.8 Findings tests

Test:

- Stable finding identities.
- Fingerprints.
- Severity.
- Source locations.
- Dependency chains.
- Suppression status.
- Baseline status.
- Serialization.
- Sorting.
- Grouping.

---

# 6. Integration Testing

**Priority: Critical**

Integration tests verify that real system components work together.

These tests must use actual temporary Python projects and real source files.

## 6.1 Source-to-graph integration

Build a sample project:

```text
sample/
│
├── src/
│   └── app/
│       ├── api/
│       │   └── routes.py
│       │
│       ├── services/
│       │   └── orders.py
│       │
│       └── database/
│           └── connection.py
│
└── pyproject.toml
```

Create real imports between these modules.

Verify that Buttress discovers the files and builds the correct graph.

## 6.2 Graph-to-contract integration

Verify that a dependency discovered from real source code causes the expected contract result.

For example:

```python
# src/app/database/connection.py

from app.api.routes import router
```

The database isolation contract must detect this violation.

## 6.3 Contract-to-finding integration

Verify that the contract engine generates normalized findings with:

- Correct contract ID.
- Correct source module.
- Correct target module.
- Correct source location.
- Correct import chain.
- Correct severity.

## 6.4 Finding-to-report integration

Use the same finding result to generate:

- Terminal output.
- Text output.
- JSON.
- SARIF.

Verify that all formats represent the same underlying findings.

Formatting may differ, but the actual results must not.

## 6.5 Configuration-to-application integration

Test that:

- Configuration files load.
- Models validate.
- Defaults are applied.
- Workspace configuration is resolved.
- Contracts are registered.
- Application services receive the normalized configuration.

## 6.6 API-to-engine integration

Run analysis using the public Python API and compare it with equivalent CLI operations.

The two interfaces must produce equivalent analysis results for the same project and settings.

## 6.7 Cache integration

Test:

1. First scan creates cache data.
2. Second scan reuses valid cache data.
3. Modified source invalidates affected records.
4. Deleted source removes obsolete graph relationships.
5. Changed configuration invalidates relevant analysis.
6. Corrupt cache entries are detected.
7. Full analysis works when caching is disabled.
8. Cache reuse produces results equivalent to a fresh scan.

## 6.8 Integration isolation

Tests must use temporary project directories and temporary cache directories.

Never allow one test to modify another test's source or shared cache.

---

# 7. End-to-End Testing

**Priority: Critical**

End-to-end tests validate actual user workflows.

These tests must invoke Buttress through its documented public interfaces.

## 7.1 New project workflow

Simulate:

```bash
buttress init
buttress config validate
buttress scan
buttress check
```

Verify configuration creation, successful analysis and expected results.

## 7.2 Existing project workflow

Use a real existing Python fixture with dependencies and configuration.

Verify that Buttress can be introduced without modifying the source code.

## 7.3 Failed architecture workflow

Create a project containing actual violations.

Run:

```bash
buttress check
```

Verify:

- Non-zero exit code.
- Correct finding count.
- Accurate source locations.
- Correct dependency chains.
- Correct terminal diagnostics.

## 7.4 Dependency synchronization workflow

Run:

```bash
buttress sync
```

Then:

- Inspect proposed changes.
- Verify no files were modified.
- Apply approved changes.
- Validate the updated configuration.
- Rerun architecture checking.

## 7.5 Baseline workflow

Run:

```bash
buttress baseline create
buttress check
```

Introduce an additional violation and verify that the new finding is distinguished from existing baseline findings.

## 7.6 Monorepository workflow

Use a repository containing multiple Python packages, source roots and workspace configurations.

Verify:

- Package discovery.
- Workspace identities.
- Cross-workspace dependencies.
- Unified graph construction.
- Cross-workspace contracts.
- External dependency classification.

## 7.7 CI workflow

Run the installed Buttress package inside a clean CI-like environment.

Verify:

- Installation.
- Configuration validation.
- Analysis.
- Exit codes.
- Artifact generation.
- Cache behaviour.
- Non-interactive operation.

---

# 8. Real-World Python Project Fixtures

Buttress must have a comprehensive fixture library.

The fixtures must contain real, parsable Python source files.

Each fixture should have:

- A documented purpose.
- Actual source files.
- Actual configuration.
- Expected analysis behaviour.
- Expected findings.
- Regression test coverage.

Important fixtures:

| Fixture | What it validates |
|---|---|
| Basic application | Ordinary import discovery |
| Layered application | Layer enforcement |
| Circular packages | Cycle detection |
| Large package hierarchy | Descendant matching |
| Namespace package | PEP 420 resolution |
| Multi-root package | Source-root correctness |
| Monorepository | Cross-workspace dependencies |
| Public interfaces | Symbol visibility |
| Dynamic imports | Static uncertainty handling |
| Type-checking project | Type-only dependencies |
| Stub project | `.pyi` analysis |
| External packages | Distribution mapping |
| Plugin project | Custom contract loading |
| Legacy project | Baseline adoption |
| Large repository | Performance and memory |

Tests must also cover problematic repository structures rather than only ideal examples.

---

# 9. Competitor Parity Testing

**Priority: Critical**

Buttress must provide comprehensive feature parity with Import Linter and Tach.

This requires a dedicated parity test suite.

## 9.1 Import Linter parity

Create fixtures matching representative Import Linter contract behaviour.

Cover:

- Forbidden.
- Protected.
- Layers.
- Independence.
- Acyclic siblings.
- Package descendants.
- Wildcard expressions.
- Optional layers.
- Containers.
- Exhaustive configuration.
- Ignore expressions.
- Unmatched-ignore behaviour.
- External packages.
- Type-checking exclusion.
- Multiple roots.
- Custom contract extension points.
- Cache-related behaviour.

## 9.2 Tach parity

Create fixtures matching Tach's behaviour.

Cover:

- Explicit dependencies.
- Forbidden dependencies.
- Module declarations.
- Root-module policies.
- Utility modules.
- Unchecked modules.
- Public interfaces.
- Visibility.
- Layer direction.
- Closed layers.
- Explicit layer dependencies.
- Dependency deprecation.
- Inline suppressions.
- Dependency synchronization.
- External dependency checking.
- Dependency reports.
- Dependency maps.
- Test-impact analysis.
- Pytest integration.
- Multiple source roots.
- Workspaces.
- Domain configurations.

## 9.3 Differential testing

Where practical, execute the same Python fixture with the competitor and Buttress.

Compare:

- Whether the dependency relationship is detected.
- Whether the contract passes or fails.
- Which modules are involved.
- Whether direct and indirect cases behave correctly.
- Whether exclusions and suppressions work.

Output formatting does not need to match.

Architecture enforcement behaviour must be equivalent for supported cases.

## 9.4 Version pinning

Parity test environments must record the exact competitor versions used.

Do not silently compare against whichever version happens to be installed.

Maintain a documented compatibility matrix.

## 9.5 Unavailable or differing functionality

If competitors use different semantics, record the expected behaviour explicitly.

Do not force different concepts into false equivalence.

For example, an Import Linter protected contract and a Tach public interface are different features and must be compared independently.

---

# 10. Property-Based Testing

**Priority: High**

Use Hypothesis to test algorithms over many generated inputs.

Useful targets:

- Module expression matching.
- Package descendant matching.
- Dependency closure.
- Reverse dependency traversal.
- Reachability.
- Path queries.
- Strongly connected components.
- Cycle detection.
- Graph serialization.
- Finding fingerprints.
- Suppression matching.
- Configuration normalization.

## 10.1 Graph properties

Examples:

- A module must not be its own direct dependency unless a real self-import is represented.
- Reverse edges must correspond to forward edges.
- Transitive reachability must be consistent.
- A detected cycle must contain a valid sequence of graph edges.
- Graph serialization followed by supported deserialization must preserve relationships.
- Immutable snapshots must not change during contract evaluation.

## 10.2 Contract properties

For generated valid module groups:

- Adding an unrelated module must not create a violation.
- Removing a prohibited edge must resolve the corresponding finding where no alternative path remains.
- Adding a second forbidden path must not incorrectly remove the first finding.
- An applicable suppression must affect only the intended finding.

Property-based tests must preserve failing examples so discovered bugs become regression tests.

---

# 11. Fuzz Testing and Adversarial Inputs

Test Buttress with unusual or malformed inputs.

## 11.1 Python source cases

- Deeply nested syntax.
- Large source files.
- Multiple imports.
- Unusual aliases.
- Unicode identifiers where supported.
- Conditional imports.
- Complex annotations.
- Dynamic import expressions.
- Syntax errors.
- Encoding problems.
- Generated Python files.

## 11.2 Configuration cases

- Very large TOML files.
- Deeply nested tables.
- Excessive wildcard expressions.
- Duplicate module patterns.
- Include cycles.
- Invalid paths.
- Invalid Unicode.
- Malformed configuration.
- Contradictory policies.

## 11.3 Graph cases

- Long dependency chains.
- Dense graphs.
- Large connected components.
- Many cycles.
- Duplicate relationships.
- Disconnected components.
- Self-references.
- Large namespace package structures.

The parser and configuration loader must fail safely on malicious or pathological inputs.

---

# 12. Incremental Analysis Testing

**Priority: Critical**

Incremental analysis must produce results equivalent to fresh full analysis.

This is a strict correctness requirement.

## 12.1 File changes

Test:

- File creation.
- File modification.
- File deletion.
- File rename.
- Package creation.
- Package deletion.
- `__init__.py` addition.
- `__init__.py` deletion.
- Relative import modification.
- Dynamic import modification.

## 12.2 Configuration changes

Test invalidation after changes to:

- Source roots.
- Exclusions.
- Python version.
- Workspace configuration.
- Module declarations.
- Contracts.
- External dependency mappings.
- Type-checking settings.
- Namespace resolution settings.

## 12.3 Equivalence testing

For each test scenario:

1. Run a fresh full scan.
2. Run an initial cached scan.
3. Modify the source or configuration.
4. Run incremental analysis.
5. Run another fresh full scan.
6. Compare normalized graphs.
7. Compare contract results.
8. Compare findings and completeness states.

The results must be equivalent.

## 12.4 Fallback behaviour

When Buttress cannot reliably determine which cached information remains valid, it must perform a broader reanalysis.

Correctness takes priority over incremental speed.

---

# 13. Cache Testing

Cache correctness must be tested independently from graph correctness.

Test:

- Cache creation.
- Cache reuse.
- Source fingerprint changes.
- Configuration fingerprint changes.
- Cache schema changes.
- Version upgrades.
- Corrupt records.
- Interrupted writes.
- Concurrent readers.
- Concurrent writers.
- Lock timeouts.
- Disk permission failures.
- Cache cleanup.
- Cache disabled operation.

## 13.1 Concurrency testing

Run multiple Buttress processes against the same project and cache.

Verify:

- No corrupted cache files.
- No partially committed snapshots.
- No inconsistent graph state.
- No deadlocks.
- No incorrect cache hits.

## 13.2 Recovery testing

Deliberately corrupt or interrupt cache artifacts in controlled tests.

Verify that Buttress detects corruption and safely rebuilds affected information.

A cache failure must never silently produce a successful but incorrect analysis.

---

# 14. Large-Repository Performance Testing

**Priority: Critical**

Buttress must be designed for large codebases.

Performance testing must begin during development rather than after all features have been implemented.

## 14.1 Benchmark project sizes

Use several real or generated Python source repositories.

Recommended benchmark categories:

| Profile | Approximate Python files | Purpose |
|---|---:|---|
| Small | 100–500 | Common developer projects |
| Medium | 1,000–5,000 | Established libraries |
| Large | 10,000–25,000 | Large applications |
| Very large | 25,000–50,000+ | Enterprise-scale validation |

These are benchmark planning categories, not promised performance limits.

## 14.2 Complexity profiles

Test more than file counts.

Include:

- Shallow and deep package trees.
- Sparse dependency graphs.
- Dense dependency graphs.
- Multiple workspaces.
- Namespace packages.
- Heavy wildcard matching.
- Many contracts.
- Large external dependency sets.
- Extensive import cycles.
- Large dependency chains.

## 14.3 Metrics

Measure:

- Full-scan duration.
- Incremental-scan duration.
- Graph-construction duration.
- Contract-evaluation duration.
- Peak memory usage.
- Cache size.
- Cache-hit rate.
- Cache invalidation work.
- JSON serialization time.
- Graph export time.
- Process count and CPU usage.

## 14.4 Benchmark methodology

Every benchmark must record:

- Buttress version.
- Python version.
- Operating system.
- Hardware information.
- Repository revision.
- Repository file count.
- Graph node count.
- Graph edge count.
- Configuration complexity.
- Cache state.
- Execution mode.
- Repeated measurements.

Report median and relevant distribution statistics rather than selecting the fastest individual run.

## 14.5 Performance regression detection

Store benchmark history.

Compare new releases against a recorded baseline.

Investigate unexpected regressions in:

- Import discovery.
- Graph construction.
- Contract evaluation.
- Wildcard matching.
- Cache operations.
- Memory consumption.

Do not improve one benchmark by silently reducing analysis completeness or accuracy.

## 14.6 Performance goals

Set explicit performance targets after the first representative implementation has been benchmarked.

Targets must be based on measured workloads and documented hardware.

Do not advertise arbitrary execution times as guaranteed performance.

---

# 15. Memory and Resource Testing

Large dependency graphs can create significant memory pressure.

Test:

- Large import-site collections.
- Multiple source roots.
- Large namespace packages.
- Many simultaneous contracts.
- Large report generation.
- Repeated project scans.
- Large cache deserialization.
- Parallel file parsing.

Verify:

- Unnecessary objects are released.
- Temporary parsing information is not retained indefinitely.
- Graph snapshots are shared instead of unnecessarily duplicated.
- Memory growth is controlled across repeated operations.
- Report generation does not require excessive copies of the complete graph.

Use memory profiling during performance investigation.

---

# 16. CLI Testing

**Priority: Critical**

Test every public command through the real CLI entry point.

## 16.1 Command coverage

Test:

- `init`
- `configure`
- `scan`
- `check`
- `explain`
- `report`
- `map`
- `graph`
- `sync`
- `check-external`
- `baseline create`
- `baseline update`
- `baseline diff`
- `baseline inspect`
- `test`
- `deadcode scan`
- `config validate`
- `config show`
- `config schema`
- `architecture diff`
- `cache status`
- `cache clear`
- `cache verify`
- `doctor`

## 16.2 Input validation

Test:

- Unknown commands.
- Unknown options.
- Missing arguments.
- Invalid module expressions.
- Invalid configuration paths.
- Invalid workspaces.
- Unsupported output formats.
- Incorrect combinations of options.

## 16.3 Exit codes

Validate every documented exit code.

Test the difference between:

- Architecture violations.
- Configuration errors.
- Incomplete analysis.
- Internal errors.
- User interruption.

## 16.4 Non-interactive behaviour

Test every command in an environment without an interactive terminal.

Ensure that CI commands do not wait for user confirmation.

## 16.5 Output testing

Test:

- Terminal output.
- Plain text.
- JSON.
- SARIF.
- File output.
- Standard-output redirection.
- Colour disabling.
- Narrow terminal widths.
- Large finding counts.

JSON and SARIF output must not contain terminal decorations.

---

# 17. Python API Testing

The public Python API requires an independent test suite.

Verify:

- Project discovery.
- Configuration loading.
- In-memory configuration.
- Source analysis.
- Graph access.
- Direct and transitive queries.
- Contract execution.
- Finding access.
- Report generation.
- Baseline operations.
- Dependency synchronization.
- Test-impact analysis.
- Extension registration.
- Exception behaviour.

## 17.1 CLI/API consistency

Run equivalent analysis through:

1. CLI.
2. High-level Python API.
3. Workflow API.

Compare:

- Module identities.
- Graph relationships.
- Contract statuses.
- Finding fingerprints.
- Suppression status.
- Baseline status.

The outputs must represent equivalent analysis.

## 17.2 Public API compatibility

Maintain compatibility tests against previously released public API versions.

Do not accidentally expose unstable private classes as part of the supported public interface.

---

# 18. Integration Testing

Every integration must have actual tests.

## 18.1 Git

Test:

- Modified files.
- Added files.
- Deleted files.
- Renamed files.
- Shallow clones.
- Missing Git.
- Uncommitted changes.
- Base/head comparisons.

## 18.2 Pre-commit

Test:

- Hook installation.
- Hook execution.
- Exit codes.
- Concurrent execution.
- Existing configurations.
- Full graph analysis.
- Cache concurrency.

## 18.3 Pytest

Test:

- Entry-point discovery.
- Disabled mode.
- Report-only mode.
- Explicit test skipping.
- Changed module selection.
- `src/` layouts.
- Shared fixtures.
- Parametrization.
- Dynamic imports.
- Conservative fallback.
- Compatibility with other pytest plugins.

## 18.4 CI/CD

Test GitHub Actions, generic CI workflows and the supported reporting adapters.

Verify:

- Non-interactive execution.
- Artifact creation.
- SARIF schema validity.
- Failure status.
- Correct paths.
- Baseline behaviour.

---

# 19. SARIF and JSON Validation

Structured reporting is part of the public interface.

## JSON

Test:

- Schema validation.
- Stable structure.
- Deterministic ordering.
- Version metadata.
- Correct source locations.
- Correct contract identities.
- Finding fingerprints.
- Complete and incomplete analysis status.

## SARIF

Validate:

- SARIF 2.1.0 schema compliance.
- Rule definitions.
- Severity mapping.
- Artifact locations.
- Related locations.
- Fingerprints.
- Message encoding.
- Repository-relative paths.

Also test compatibility with the documented GitHub Code Scanning upload workflow.

---

# 20. Security Testing

Buttress analyses arbitrary Python repositories.

Security must be part of the testing process.

## 20.1 Source-code safety

Verify that normal analysis does not execute target project modules.

Test repositories containing:

- Arbitrary top-level code.
- Dangerous subprocess calls.
- Network requests.
- Import-time side effects.
- Environment-variable access.
- Filesystem modification statements.

The scanner must analyse source without triggering these effects.

## 20.2 Configuration safety

Test:

- Malformed TOML.
- Large configuration files.
- Include cycles.
- Path traversal attempts.
- Unsafe output destinations.
- Unexpected plugin declarations.

## 20.3 Plugin security

Verify:

- Explicit plugin activation.
- Entry-point validation.
- API version checks.
- Duplicate registration protection.
- Clear plugin failure reporting.

Plugins are executable Python code and must be treated as trusted dependencies.

## 20.4 Cache security

Test:

- Corrupted cache data.
- Untrusted serialized content.
- Path manipulation.
- Concurrent access.
- Unsafe deserialization.
- Cache poisoning scenarios.

Use safe serialization formats and validate stored structures.

## 20.5 Dependency security

Check direct and transitive runtime dependencies using an appropriate vulnerability scanning workflow.

Dependency updates must be reviewed and tested before release.

## 20.6 Data privacy

Verify that local analysis does not transmit:

- Source code.
- Dependency graph contents.
- Configuration.
- Findings.
- Environment variables.

Any future telemetry must be separately documented and opt-in.

---

# 21. Static Analysis and Code Quality

All contributed Buttress code must meet defined quality standards.

## 21.1 Formatting and linting

Use Ruff for:

- Formatting.
- Import organization where configured.
- Code linting.
- Common correctness diagnostics.

## 21.2 Type checking

Use mypy or Pyright.

Requirements:

- Type annotations for public APIs.
- Typed internal interfaces.
- Typed graph models.
- Typed contract interfaces.
- Typed configuration models.
- Minimal uncontrolled use of `Any`.

## 21.3 Complexity

Monitor:

- Excessively complex functions.
- Circular imports within Buttress itself.
- Large modules with unrelated responsibilities.
- Duplicate implementations.
- High coupling between layers.

## 21.4 Documentation checks

Validate:

- Public API documentation.
- CLI examples.
- Configuration examples.
- Code snippets.
- Internal architecture documentation.
- Changelog entries.

Examples in documentation must be reproducible.

---

# 22. Buttress Self-Architecture Testing

Buttress must use its own architecture enforcement capabilities to protect its internal structure.

This is especially important because Buttress itself is intended to remain modular and extensible.

Maintain internal contracts such as:

```text
CLI must not import infrastructure implementations directly.

Domain must not import application services.

Contracts must not depend on Rich or Click.

Reporting must not execute contract evaluation.

Integrations must use documented application services.

Analysis components must not depend on the CLI.
```

Run these internal checks in CI.

New code must not silently introduce circular dependencies or violate the intended architecture of Buttress.

---

# 23. Coverage Requirements

Coverage is an important quality signal, but it must not become the only measure of software quality.

## 23.1 Recommended coverage targets

| Area | Recommended line coverage target |
|---|---:|
| Domain models | 95% |
| Contract engine | 95% |
| Module resolution | 90% |
| Dependency graph algorithms | 95% |
| Configuration validation | 95% |
| Suppression and baseline logic | 95% |
| Application services | 90% |
| Reporting | 85% |
| CLI | 85% |
| Integration adapters | 80% |

These are project targets, not claims about current coverage.

## 23.2 Branch coverage

Measure branch coverage for:

- Contract evaluation.
- Policy precedence.
- Module resolution.
- Configuration validation.
- Suppression handling.
- Cache invalidation.
- Test-impact selection.

A line can be executed without its important conditions being tested.

## 23.3 Coverage interpretation

A high coverage percentage does not prove:

- Correct semantics.
- Large-repository reliability.
- Correct graph algorithms.
- Accurate import resolution.
- Complete competitor parity.

Coverage must be combined with integration, regression, property-based and parity tests.

---

# 24. Continuous Integration Testing

CI must execute the same essential quality checks for every relevant change.

## 24.1 Pull-request pipeline

Suggested workflow:

```text
Pull Request
     |
     v
Code Formatting
     |
     v
Linting
     |
     v
Type Checking
     |
     v
Unit Tests
     |
     v
Integration Tests
     |
     v
Contract Parity Tests
     |
     v
Security Checks
     |
     v
Build Validation
     |
     v
Merge Eligibility
```

## 24.2 Test matrix

Run the supported Python-version matrix on Linux.

Run additional cross-platform checks for Windows and macOS.

The exact supported-version range must be defined in the package support policy.

Do not advertise a Python version as supported unless CI actually tests it.

## 24.3 Selective versus full testing

A changed component may use focused tests during local development.

However:

- Pull requests must run all relevant required tests.
- Core changes must trigger broad regression tests.
- Release candidates must run the full supported test matrix.
- Graph and resolver changes must run contract parity tests.
- Cache changes must run concurrency and invalidation tests.

A selectively executed test suite must never be presented as a full test pass.

---

# 25. Release Testing

Every release candidate must undergo a complete quality review.

## Pre-release requirements

- Full unit suite.
- Full integration suite.
- End-to-end tests.
- Competitor parity tests.
- Large-repository benchmarks.
- Cache correctness checks.
- Incremental analysis equivalence tests.
- Security checks.
- Documentation validation.
- Package build.
- Wheel installation test.
- Source distribution installation test.
- Public API compatibility checks.

## Clean-environment installation

Build the actual distribution.

Install it into a clean Python environment.

Verify:

```bash
pip install buttress
```

Then execute:

```bash
buttress --version
buttress --help
buttress init --help
buttress check --help
```

Finally, run an actual analysis against a real test project.

Never treat a successful editable installation as sufficient proof that the PyPI distribution is valid.

---

# 26. Defect and Regression Management

Every discovered defect should be recorded with:

- Description.
- Reproduction steps.
- Affected version.
- Root cause.
- Severity.
- Impacted components.
- Regression test.
- Fix.
- Verification result.

## Severity levels

| Level | Description |
|---|---|
| Critical | Incorrect architecture results, data corruption or serious security problems |
| High | Major feature failure or incorrect enforcement behaviour |
| Medium | Limited feature failure or significant usability problem |
| Low | Minor defect or presentation issue |

## Bug-fixing policy

A bug is not considered fixed until:

1. The original failure is reproducible.
2. The root cause has been identified.
3. A regression test exists.
4. The fix passes related tests.
5. Full relevant checks pass.
6. Documentation is updated where behaviour has changed.

For critical correctness defects, investigate whether existing releases require a security or maintenance release.

---

# 27. No Mock Data and Placeholder Behaviour

This requirement applies to the actual product.

Buttress must never:

- Return hardcoded graph nodes.
- Return example findings as real results.
- Simulate successful contract execution.
- Replace unsupported scanning with fabricated imports.
- Pretend unresolved imports were resolved.
- Display invented performance measurements.
- Report unsupported integrations as working.
- Claim a check passed when analysis was incomplete.

Testing may use controlled test doubles to isolate a small component, but:

- A real Python fixture must be used for source-analysis integration tests.
- A real dependency graph must be exercised for contract integration tests.
- A real package build must be tested for distribution.
- Real CLI processes must be used for end-to-end CLI tests.
- Simulated CI results must not be presented as actual integration verification.

Test data must be clearly separated from production data.

---

# 28. Quality Gates

Buttress must use explicit release gates.

## Gate 1 — Code quality

- Formatting passes.
- Linting passes.
- Type checking passes.
- No unresolved critical code-quality failures.

## Gate 2 — Functional correctness

- Required unit tests pass.
- Integration tests pass.
- Critical end-to-end tests pass.
- No known critical correctness defects.

## Gate 3 — Competitor parity

- Every required parity capability has implementation evidence.
- Equivalent-behaviour tests exist.
- Unimplemented parity items are not marked complete.
- Differences in semantics are documented.

## Gate 4 — Performance

- Benchmark suite passes.
- No unexplained severe regression.
- Memory usage is measured.
- Incremental analysis matches full analysis.

## Gate 5 — Reliability and security

- Cache integrity tests pass.
- Concurrency tests pass.
- Security checks pass.
- Incomplete analysis is correctly handled.
- Source code is not executed during ordinary analysis.

## Gate 6 — Packaging

- Wheel builds.
- Source distribution builds.
- Clean installation works.
- CLI entry points work.
- Optional dependencies are correct.

## Gate 7 — Documentation

- Installation documentation is accurate.
- CLI documentation is complete.
- Configuration examples validate.
- API examples execute.
- Release notes are complete.

All mandatory gates must pass before a stable release.

---

# 29. Continuous Quality Monitoring

After the first stable release, monitor:

- Reported false positives.
- Reported false negatives.
- Import-resolution defects.
- Performance regressions.
- Cache failures.
- Memory problems.
- Integration breakages.
- Python-version compatibility.
- Configuration migration issues.
- Plugin compatibility.

Prioritize correctness defects over cosmetic changes.

Use actual user reports and reproducible repositories to improve the product.

---

# 30. Stage 2 Testing Requirements

The frontend will require a separate testing layer.

Its tests must verify:

- Graph data consistency with the core API.
- Finding consistency with CLI reports.
- Module navigation.
- Graph filtering.
- Layer visualization.
- Contract inspection.
- Violation navigation.
- Large graph responsiveness.
- API error handling.
- UI compatibility.

The frontend must use real analysis outputs.

It must never invent dependency relationships or architectural findings for visualization.

Stage 2 must reuse the Stage 1 analysis fixtures and add frontend-specific tests.

---

# 31. Testing Definition of Done

Buttress's testing system is considered complete when:

- All major components have unit tests.
- All core workflows have integration tests.
- Public commands have end-to-end tests.
- Import Linter parity tests exist.
- Tach parity tests exist.
- Community-requested features have dedicated tests.
- Property-based testing covers important graph and matching logic.
- Incremental analysis is verified against full analysis.
- Cache concurrency is tested.
- Large repositories have benchmarks.
- The complete CI quality pipeline is operational.
- Clean package installation is tested.
- Critical security requirements are covered.
- Release gates are documented and enforced.

---

# 32. Final Quality Principle

Buttress must earn developer trust through consistently accurate results.

A successful release is not defined by how many commands exist or how many features are advertised.

It is defined by whether those capabilities work correctly against real Python projects, remain reliable as repositories grow, and continue to produce trustworthy results as the product evolves.

**Correctness, reproducibility and reliability take priority over feature count and superficial development speed.**