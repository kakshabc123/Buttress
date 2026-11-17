# Buttress — Development Roadmap and Release Strategy

**Product:** Buttress  
**Category:** Python Architecture Analysis and Enforcement  
**Distribution:** PyPI  
**Development Model:** Two-stage development  
**Stage 1:** Complete Core Product — No Frontend  
**Stage 2:** UI and Frontend  
**Primary Goal:** Build a reliable, scalable, enterprise-grade Python architecture analysis platform.

---

# 1. Product Development Vision

Buttress will be developed in two major stages.

The stages represent two distinct product capabilities, not a division between a basic version and a complete version.

## Stage 1 — Complete Core Product

Stage 1 delivers the entire non-UI functionality of Buttress.

It includes:

- Complete Import Linter feature parity.
- Complete Tach non-UI feature parity.
- Selected community-requested features.
- Additional Buttress-specific capabilities.
- Python import discovery and analysis.
- Unified dependency graph.
- Complete contract and policy engine.
- Configuration and workspace management.
- CLI.
- Public Python API.
- Dependency reports.
- JSON, SARIF, DOT and Mermaid exports.
- Caching and incremental analysis.
- Dependency synchronization.
- Baseline management.
- Test-impact analysis.
- Pytest integration.
- Pre-commit integration.
- CI/CD integrations.
- Custom contracts and plugins.
- Performance optimization.
- Security and reliability hardening.

**Stage 1 must be independently usable and production-ready without any frontend.**

No core functionality should be postponed to Stage 2 merely because it is difficult to implement.

## Stage 2 — UI and Frontend

Stage 2 introduces the visual experience.

It will use the complete engine developed in Stage 1.

It includes:

- Interactive dependency graph.
- Architecture visualization.
- Layer visualization.
- Module exploration.
- Contract exploration.
- Visual violation inspection.
- Architecture dashboards.
- Visual dependency analysis.
- UI-based configuration and exploration.
- Editor-facing visual integrations where planned.

Stage 2 must extend Stage 1, not rebuild or replace it.

---

# 2. Development Rules

All development must follow these rules.

## 2.1 Feature completeness

Every feature classified as a Stage 1 requirement in `FEATURES.md` and `COMPETITOR_FEATURE_PARITY.md` must be accounted for.

A feature may be implemented through a different internal architecture than its competitor, but the required behaviour must be available.

## 2.2 No incomplete feature claims

Do not mark a feature completed merely because:

- A command exists.
- A configuration property exists.
- A Python class has been created.
- A placeholder function returns successfully.
- A sample output is displayed.

A feature is complete only when the actual functionality works, is tested and is documented.

## 2.3 Architecture before expansion

New functionality must fit into the established modular architecture.

Do not introduce features through shortcuts that create substantial technical debt.

## 2.4 Performance throughout development

Large-repository testing must begin early.

Do not wait until the final development phase to discover that the graph engine or contract evaluator cannot handle large projects.

## 2.5 Documentation alongside implementation

Update relevant Markdown specifications when implementation decisions change.

The specifications must reflect actual product behaviour rather than becoming outdated planning documents.

---

# 3. Stage 1 — Complete Core Product

Stage 1 is divided into implementation milestones.

These milestones organize development logically. They do not imply that features in later milestones may be omitted from the Stage 1 release.

## Milestone 0 — Research and Technical Foundation

**Objective:** Establish the technical decisions that influence the entire product.

### Tasks

- Study Import Linter's implementation.
- Study Tach's implementation.
- Review their current documentation.
- Review relevant open issues and discussions.
- Inspect actual contract semantics.
- Identify feature gaps.
- Identify overlapping functionality.
- Identify differences in behaviour.
- Evaluate Grimp.
- Evaluate LibCST.
- Evaluate Python AST capabilities.
- Evaluate graph data structures and algorithms.
- Evaluate cache storage options.
- Design stable internal data models.
- Establish package architecture.
- Define public API boundaries.
- Establish coding conventions.
- Establish testing infrastructure.

### Technical prototypes

Build small, disposable prototypes to answer difficult architectural questions.

Examples:

1. Can Grimp provide the required source and import information?
2. What additional source metadata is needed from LibCST?
3. How should namespaces spanning multiple source roots be represented?
4. How should dynamic imports be classified?
5. How can the graph be incrementally updated safely?
6. What graph representation performs well on large repositories?
7. What caching architecture provides concurrency safety?
8. How should Import Linter and Tach policy semantics coexist?

These prototypes are research tools, not production implementations.

### Deliverables

- Architecture decisions.
- Approved technical dependency choices.
- Core domain models.
- Initial test framework.
- CI foundation.
- Development environment.
- Initial package structure.
- Documented unresolved technical risks.

### Completion criteria

Major architectural decisions must be sufficiently validated before building the complete contract system.

---

## Milestone 1 — Repository and Application Foundation

**Objective:** Build the foundational structure of Buttress.

### Tasks

- Initialize the Python package.
- Establish the `src/` layout.
- Establish module boundaries.
- Implement exception hierarchy.
- Implement logging.
- Implement application contexts.
- Implement typed configuration models.
- Implement core domain models.
- Implement project identity.
- Implement workspace identity.
- Implement module identity.
- Implement source-location models.
- Implement normalized finding models.
- Implement public/internal API boundaries.
- Implement dependency-inversion interfaces.
- Establish unit and integration test infrastructure.
- Establish internal architecture enforcement.

### Important deliverable

The foundational models must support the requirements of all later features.

Avoid designing models that only accommodate the initial forbidden-import contract.

### Completion criteria

- Package can be installed locally.
- Source architecture is documented.
- Core models are typed.
- Application services can be invoked.
- Unit tests execute.
- Initial CI pipeline works.
- Public extension boundaries are defined.

---

## Milestone 2 — Configuration and Project Discovery

**Objective:** Establish a reliable understanding of Python projects and their architectural configuration.

### Tasks

- Implement `pyproject.toml` support.
- Implement standalone `buttress.toml`.
- Implement configuration discovery.
- Implement TOML parsing.
- Implement typed configuration validation.
- Implement semantic validation.
- Implement source-root discovery.
- Implement root-package discovery.
- Implement exclusions.
- Implement `.gitignore` handling.
- Implement project metadata discovery.
- Implement module declarations.
- Implement configuration includes.
- Implement workspace configuration.
- Implement domain configuration.
- Implement configuration precedence.
- Implement profile support.
- Implement JSON Schema generation.
- Implement configuration migration foundations.

### Completion criteria

- Both configuration locations work.
- Invalid configuration produces precise diagnostics.
- Multiple source roots are supported.
- Multiple project packages are supported.
- Workspaces can be discovered.
- Configuration models are independent of CLI code.
- Configuration fixtures pass.

---

## Milestone 3 — Import Discovery and Analysis Engine

**Objective:** Build the complete Python import analysis foundation.

### Tasks

- Integrate the selected graph-building backend through an adapter.
- Implement supplemental source analysis.
- Implement Python file discovery.
- Implement import extraction.
- Implement import normalization.
- Implement relative import resolution.
- Implement alias handling.
- Implement symbol import handling.
- Implement package re-export analysis.
- Implement dynamic import detection.
- Implement lazy import classification.
- Implement conditional import analysis.
- Implement `TYPE_CHECKING` analysis.
- Implement annotation-related metadata.
- Implement `.pyi` support.
- Implement standard-library classification.
- Implement external import classification.
- Implement namespace package resolution.
- Implement workspace package resolution.
- Implement ambiguous resolution diagnostics.
- Implement source location tracking.
- Implement unresolved dependency reporting.

### Completion criteria

- Real Python projects are successfully analysed.
- All documented import forms are covered.
- Namespace packages are handled.
- Multiple source roots work.
- Dynamic imports are not silently misrepresented.
- Unresolved imports are identifiable.
- Source locations are accurate.
- Import-analysis regression tests pass.

---

## Milestone 4 — Unified Dependency Graph

**Objective:** Build the shared dependency model used throughout Buttress.

### Tasks

- Implement normalized graph nodes.
- Implement normalized graph edges.
- Implement import-site aggregation.
- Implement direct dependency queries.
- Implement reverse dependency queries.
- Implement transitive dependencies.
- Implement transitive dependents.
- Implement reachability.
- Implement shortest paths.
- Implement import-chain queries.
- Implement strongly connected components.
- Implement cycle detection.
- Implement package-level aggregation.
- Implement graph filtering.
- Implement workspace-aware relationships.
- Implement graph immutability.
- Implement graph snapshots.
- Implement graph serialization.

### Completion criteria

- Graph relationships match the analysed imports.
- Direct and indirect dependencies work.
- Source locations are preserved.
- Cycle detection works.
- Multiple workspaces share one logical repository graph.
- Graph queries are deterministic.
- Graph algorithms pass property-based tests.

---

## Milestone 5 — Import Linter Contract Parity

**Objective:** Implement every required Import Linter contract and its important configuration semantics.

### Tasks

Implement:

1. Forbidden contract.
2. Protected contract.
3. Layers contract.
4. Independence contract.
5. Acyclic siblings contract.

Also implement:

- Direct and indirect relationship handling.
- Package descendants.
- Wildcard module expressions.
- Optional layers.
- Containers.
- Exhaustive layers.
- Multiple modules per layer.
- Import ignore expressions.
- Unmatched-ignore validation.
- Broken-contract guidance.
- Shared contract configuration.
- Custom contract interface.
- Custom contract field validation.
- Import graph options.
- External package inclusion.
- Type-checking exclusion behaviour.
- Contract selection.
- Contract-specific reports.

### Completion criteria

Each contract must reproduce its documented Import Linter behaviour for supported cases.

Equivalent configurations must produce equivalent pass/fail outcomes.

No contract should maintain an independent import graph.

---

## Milestone 6 — Tach Module and Policy Parity

**Objective:** Combine Tach's module-oriented architecture model with the existing contract engine.

### Tasks

Implement:

- Explicit module declarations.
- `depends_on`.
- `cannot_depend_on`.
- Exact dependency validation.
- Glob-based dependency patterns.
- Utility modules.
- Unchecked modules.
- Root-module policies.
- Module visibility.
- Public interfaces.
- Exclusive interfaces.
- Symbol exposure patterns.
- Closed layers.
- Explicit layer dependencies.
- Multiple layer dimensions.
- Dependency deprecation.
- Inline ignore directives.
- Layer and module conflict validation.
- Cross-workspace module policies.

### Completion criteria

- Explicit dependencies work.
- Prohibited dependencies take precedence.
- Public interfaces are enforced.
- Module visibility works independently of interface visibility.
- Utility and unchecked semantics are correct.
- Layer policies work across dimensions.
- Dependency declarations are validated.

---

## Milestone 7 — Advanced Dependencies and Configuration Management

**Objective:** Complete the dependency management capabilities required by large projects.

### Tasks

- Implement external dependency discovery.
- Implement distribution-to-import-name mapping.
- Implement dependency declaration validation.
- Implement undeclared dependency detection.
- Implement unused dependency declaration detection where reliable.
- Implement external dependency restrictions.
- Implement dependency synchronization.
- Implement dry-run proposals.
- Implement configuration diffs.
- Implement atomic configuration updates.
- Implement suppression management.
- Implement expiry handling.
- Implement strict unmatched-ignore validation.
- Implement policy conflict detection.
- Implement contract effectiveness checks.
- Implement configuration migration for supported Import Linter/Tach configurations.

### Completion criteria

Dependency synchronization must be safe, reviewable and deterministic.

Configuration modifications must never happen unexpectedly.

---

## Milestone 8 — Diagnostics and Reporting Engine

**Objective:** Make architecture violations actionable and usable by external tools.

### Tasks

- Implement normalized finding identities.
- Implement stable fingerprints.
- Implement severity handling.
- Implement import-chain explanations.
- Implement file and line locations.
- Implement custom remediation guidance.
- Implement contract rationale.
- Implement finding grouping.
- Implement terminal reporting.
- Implement plain-text reporting.
- Implement JSON reporting.
- Implement SARIF 2.1.0 reporting.
- Implement DOT export.
- Implement Mermaid export.
- Implement JSON graph export.
- Implement dependency maps.
- Implement dependency and usage reports.

### Completion criteria

All reporting formats must consume the same analysis result.

A report must never reconstruct or invent dependency relationships independently.

---

## Milestone 9 — CLI and Public Python API

**Objective:** Deliver the complete non-UI developer interface.

### CLI tasks

Implement:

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
- `baseline`
- `test`
- `deadcode`
- `config`
- `architecture diff`
- `cache`
- `doctor`

Also implement:

- Global options.
- Shared argument handling.
- Help system.
- Shell completion.
- Error suggestions.
- Interactive terminal configuration.
- Non-interactive operation.
- Stable exit codes.
- Progress reporting.
- Structured output.

### API tasks

Implement:

- Project API.
- Configuration API.
- Analysis API.
- Graph API.
- Contract API.
- Findings API.
- Reporting API.
- Baseline API.
- Synchronization API.
- Test-impact API.
- Plugin API.

### Completion criteria

- CLI and API use the same application services.
- No business logic is duplicated.
- All advertised commands work.
- Python applications can invoke the engine directly.
- CLI/API consistency tests pass.

---

## Milestone 10 — Caching and Incremental Analysis

**Objective:** Make Buttress efficient and reliable on large repositories.

### Tasks

- Implement source-analysis caching.
- Implement resolution caching.
- Implement graph caching.
- Implement safe persistent storage.
- Implement content-aware fingerprints.
- Implement configuration invalidation.
- Implement atomic cache writes.
- Implement cache locking.
- Implement concurrent access.
- Implement interrupted-write recovery.
- Implement cache integrity verification.
- Implement incremental scanning.
- Implement incremental graph updates.
- Implement affected-contract reevaluation.
- Implement full-analysis fallback.
- Implement cache performance reporting.

### Completion criteria

Incremental analysis must produce results equivalent to a fresh full analysis.

Concurrent operations must not corrupt cache data.

Caching must not change architectural results.

---

## Milestone 11 — Advanced Analysis and Test Impact

**Objective:** Implement additional capabilities that make Buttress useful beyond ordinary architecture linting.

### Tasks

- Implement baseline generation.
- Implement baseline comparison.
- Implement new violation detection.
- Implement resolved violation detection.
- Implement architecture drift analysis.
- Implement changed-module discovery.
- Implement Git revision analysis.
- Implement affected test discovery.
- Implement reverse dependency test selection.
- Implement shared fixture analysis.
- Implement pytest plugin.
- Implement safe test skipping.
- Implement conservative fallback.
- Implement dead-code candidate discovery.
- Implement symbol-level unused-code analysis where reliable.
- Implement analysis confidence and uncertainty reporting.

### Completion criteria

- Baselines retain stable finding identities.
- New violations are correctly identified.
- Test impact is conservative.
- Uncertain dependencies do not cause unsafe test skipping.
- Dead-code results are presented as candidates, not guarantees.

---

## Milestone 12 — Extensibility and Integrations

**Objective:** Complete the external developer ecosystem.

### Tasks

- Implement custom contract registration.
- Implement extension API versioning.
- Implement explicit plugin activation.
- Implement plugin compatibility validation.
- Implement custom report exporters.
- Implement custom resolver extension points.
- Implement Git integration.
- Implement pre-commit integration.
- Implement pytest integration.
- Implement GitHub Actions examples and support.
- Implement GitLab CI examples.
- Implement Jenkins examples.
- Implement Azure Pipelines examples.
- Implement generic CI support.
- Implement SARIF upload compatibility.
- Implement workflow annotations.
- Implement integration documentation.

VS Code graphical extension functionality remains Stage 2.

### Completion criteria

Integrations operate through the common analysis engine and are tested in actual workflows.

---

## Milestone 13 — Performance, Security and Reliability Hardening

**Objective:** Prepare the entire non-UI product for its stable release.

### Performance

- Benchmark representative repositories.
- Optimize graph queries.
- Optimize wildcard matching.
- Profile memory consumption.
- Optimize contract execution.
- Verify cache behaviour.
- Verify incremental analysis.
- Remove unnecessary graph copies.
- Test concurrent workloads.

### Security

- Test arbitrary repository source handling.
- Test malformed configurations.
- Test plugin activation boundaries.
- Validate cache serialization.
- Validate path handling.
- Review runtime and development dependencies.
- Review sensitive information handling.
- Ensure ordinary scans never execute target source.

### Reliability

- Run complete unit tests.
- Run integration tests.
- Run end-to-end tests.
- Run Import Linter parity tests.
- Run Tach parity tests.
- Run regression tests.
- Run concurrency tests.
- Run cross-platform tests.
- Test clean package installation.

### Completion criteria

All required Stage 1 functionality is implemented and verified.

No mandatory non-UI functionality may be deferred to Stage 2.

---

# 4. Stage 1 — Release Process

Stage 1 should use controlled pre-release cycles.

These releases provide real package installations and feedback without declaring incomplete functionality production-ready.

## 4.1 Internal development builds

Purpose:

- Test architectural decisions.
- Integrate individual subsystems.
- Validate source analysis.
- Identify design problems early.

These builds need not be published to PyPI.

## 4.2 Alpha releases

Example:

```text
0.1.0a1
0.1.0a2
0.2.0a1
```

Purpose:

- Test core workflows.
- Test configuration semantics.
- Validate graph construction.
- Exercise early contract implementations.
- Collect reproducible defects.

Alpha releases are not feature-completeness claims.

## 4.3 Beta releases

Example:

```text
0.8.0b1
0.8.0b2
```

Purpose:

- Validate broader feature coverage.
- Test competitor parity.
- Test real repositories.
- Test performance.
- Test integrations.
- Stabilize configuration.
- Stabilize public API boundaries.

By the beta stage, the complete Stage 1 feature inventory should be implemented or have clearly documented release-blocking exceptions.

## 4.4 Release candidates

Example:

```text
0.9.0rc1
0.9.0rc2
```

Purpose:

- Complete full-system testing.
- Validate package distributions.
- Confirm public API behaviour.
- Confirm configuration compatibility.
- Verify performance and security.
- Resolve release-blocking defects.

Do not add major features to a release candidate without restarting the relevant validation process.

## 4.5 Stage 1 stable release

Example:

```text
1.0.0
```

This is the complete standalone Buttress core product.

The release must include:

- All required non-UI Import Linter capabilities.
- All required non-UI Tach capabilities.
- Selected community-requested capabilities.
- Approved Buttress-specific extensions.
- Complete CLI.
- Public Python API.
- All required reports and graph exports.
- Required integrations.
- Complete testing and quality gates.
- Installation and user documentation.

**Stage 1 is not finished when the basic linter works. It is finished when the entire Stage 1 product is usable and reliable.**

---

# 5. Stage 2 — UI and Frontend

**Objective:** Add a complete visual experience to the existing Buttress engine.

Stage 2 must not replace, simplify or independently reimplement the Stage 1 core.

The UI should consume the normalized dependency graph and application APIs.

## Milestone 1 — Frontend Foundation

Tasks:

- Select frontend technology.
- Define frontend architecture.
- Establish backend/frontend communication.
- Define API endpoints or local communication interfaces.
- Implement project selection.
- Implement analysis result loading.
- Implement error handling.
- Establish authentication/security boundaries if remote operation is introduced.
- Establish frontend testing infrastructure.

The initial implementation should support local analysis without requiring developers to upload their source code.

## Milestone 2 — Dependency Graph Explorer

Implement:

- Interactive dependency graph.
- Module nodes.
- Package grouping.
- Direct dependency visualization.
- Transitive dependency exploration.
- Reverse dependency exploration.
- Search.
- Filtering.
- Expand/collapse.
- Mixed-depth expansion.
- Import-chain navigation.
- External dependency identification.
- Large graph handling.

This includes the graph visualization capabilities deliberately excluded from Stage 1.

## Milestone 3 — Architecture Visualization

Implement:

- Layer diagrams.
- Multi-dimensional layers.
- Container visualization.
- Workspace boundaries.
- Domain grouping.
- Cycle highlighting.
- Dependency direction visualization.
- Public-interface visibility.
- Module ownership.

## Milestone 4 — Contract Exploration

Implement:

- Contract listing.
- Contract details.
- Policy information.
- Contract configuration inspection.
- Violation browsing.
- Dependency-chain visualization.
- Suppression inspection.
- Baseline findings.
- Remediation guidance.

The UI must use the same result objects as the CLI.

## Milestone 5 — Architecture Dashboard

Implement meaningful summaries:

- Total modules.
- Total packages.
- Dependency counts.
- Direct and transitive relationships.
- External dependency inventory.
- Circular dependencies.
- Contract results.
- Architecture violations.
- New and resolved findings.
- Unchecked modules.
- Deprecated dependencies.
- Workspace health summaries.

All displayed statistics must be computed from actual analysis data.

No hardcoded dashboard statistics or demonstration results may be presented as real project information.

## Milestone 6 — Visual Configuration and Workflow

Implement:

- Module configuration.
- Layer configuration.
- Contract inspection.
- Policy visualization.
- Finding suppression management.
- Baseline management.
- Dependency exploration.
- Analysis execution.

Configuration changes must still pass through the Stage 1 configuration validation system.

The frontend must not implement a second configuration engine.

## Milestone 7 — Frontend Performance and Quality

Test:

- Large dependency graphs.
- Large finding collections.
- Incremental updates.
- Graph filtering.
- Browser performance.
- API failure handling.
- Workspace switching.
- Accessibility.
- Responsive behaviour.
- Security boundaries.

## Milestone 8 — Stage 2 Release

Publish the visual interface as an extension of the stable Buttress engine.

It may be distributed as:

- An optional package extra.
- A separate frontend distribution.
- An additional local application component.

The distribution choice should be made after the frontend architecture is established.

The CLI and core Python API must continue working independently.

---

# 6. Feature Allocation Across Stages

This table is the authoritative stage-allocation reference.

| Feature | Stage 1 | Stage 2 |
|---|:---:|:---:|
| Python import discovery | Yes | Reuse |
| Import resolution | Yes | Reuse |
| Dependency graph | Yes | Visual exploration |
| Forbidden contracts | Yes | Visual management |
| Protected contracts | Yes | Visual management |
| Layers contracts | Yes | Layer diagrams |
| Independence contracts | Yes | Visual inspection |
| Acyclic siblings | Yes | Cycle visualization |
| Explicit dependencies | Yes | Visual management |
| Public interfaces | Yes | Interface exploration |
| Visibility | Yes | Visual exploration |
| Utility modules | Yes | Visual configuration |
| Unchecked modules | Yes | Visual management |
| Multi-dimensional layers | Yes | Visualization |
| External dependency policies | Yes | Visual exploration |
| Type-aware dependencies | Yes | Visual diagnostics |
| `.pyi` analysis | Yes | Visual inspection |
| Namespace packages | Yes | Visual exploration |
| Workspaces and domains | Yes | Visual management |
| Custom contracts | Yes | Configuration UI |
| Configuration | Yes | Visual editor |
| CLI | Yes | Retained |
| Public Python API | Yes | Reused |
| JSON reporting | Yes | Reused |
| SARIF reporting | Yes | Reused |
| DOT export | Yes | Reused |
| Mermaid export | Yes | Reused |
| Dependency synchronization | Yes | Visual approval workflow |
| Baselines | Yes | Visual management |
| Test-impact analysis | Yes | Visual results |
| Pytest integration | Yes | Reused |
| Pre-commit | Yes | Reused |
| CI/CD | Yes | Reused |
| Graph caching | Yes | Reused |
| Incremental analysis | Yes | Reused |
| Architecture drift | Yes | Visual comparison |
| Dead-code candidates | Yes | Visual exploration |
| Interactive dependency explorer | No | Yes |
| Browser dashboard | No | Yes |
| Interactive graph expansion | No | Yes |
| Visual contract management | No | Yes |
| Visual architecture diagrams | No | Yes |
| Editor graphical extension | No | Yes |

A capability appearing in both columns means the underlying analysis belongs to Stage 1 and its visual presentation belongs to Stage 2.

---

# 7. Feature Completion and Traceability

Maintain traceability between the feature specification, competitor parity document, implementation and tests.

Every feature must have a unique internal feature identifier.

Example:

```text
FEAT-001  Python source discovery
FEAT-002  Relative import resolution
FEAT-003  Dependency graph construction
FEAT-004  Forbidden contract
FEAT-005  Protected contract
FEAT-006  Layers contract
```

Each feature record should contain:

- Feature identifier.
- Name.
- Description.
- Source or research reference.
- Stage assignment.
- Implementation milestone.
- Dependencies.
- Responsible module.
- Test references.
- Documentation reference.
- Current status.
- Known limitations.

## Feature status values

Use explicit statuses:

| Status | Meaning |
|---|---|
| `not_started` | No implementation has begun |
| `researching` | Behaviour or design is being investigated |
| `designed` | Design has been documented |
| `implementing` | Implementation is in progress |
| `implemented` | Code exists but may not have completed verification |
| `testing` | Functional verification is in progress |
| `verified` | Acceptance requirements have passed |
| `blocked` | Progress depends on an unresolved requirement |
| `deprecated` | Feature has been intentionally replaced or removed |

Only `verified` should count as a completed product feature.

Do not mark a feature complete simply because its source files exist.

---

# 8. Dependencies Between Development Milestones

The implementation order must respect technical dependencies.

For example:

```text
Configuration and Project Discovery
                 |
                 v
          Import Discovery
                 |
                 v
          Import Resolution
                 |
                 v
          Dependency Graph
                 |
                 v
            Contract Engine
                 |
                 v
       Suppression and Findings
                 |
                 v
             Reporting
                 |
                 v
          CLI and Public API
                 |
                 v
       Advanced Analysis Features
                 |
                 v
         Integrations and Tests
                 |
                 v
         Performance Hardening
                 |
                 v
          Stage 1 Release
                 |
                 v
          Stage 2 Frontend
```

Some work can happen concurrently.

For example:

- Documentation can be written alongside implementation.
- Unit tests can be created while individual components are designed.
- Benchmark infrastructure can be established during graph-engine development.
- CI integration can begin while the CLI is being built.

However, dependent components must not be treated as complete before their upstream interfaces are sufficiently stable.

---

# 9. Release Versioning

Buttress must follow Semantic Versioning for stable public releases.

Format:

```text
MAJOR.MINOR.PATCH
```

## MAJOR

Breaking changes to:

- Public Python API.
- Configuration schema.
- CLI behaviour where compatibility is promised.
- Public extension API.
- Supported result schemas.

## MINOR

Backward-compatible functionality:

- New contracts.
- New analysis capabilities.
- New integrations.
- Additional configuration options.
- Additional reporting functionality.

## PATCH

Backward-compatible fixes:

- Bug fixes.
- Incorrect diagnostics.
- Performance improvements that preserve behaviour.
- Cache reliability fixes.
- Documentation fixes.

## Pre-release identifiers

Support:

- Alpha.
- Beta.
- Release candidate.

Examples:

```text
0.1.0a1
0.5.0b1
0.9.0rc1
1.0.0
```

The initial public stable release should be 1.0.0 only when the full Stage 1 requirements and release quality gates are satisfied.

---

# 10. Configuration and API Compatibility

The configuration schema, public Python API and plugin API require explicit compatibility policies.

## Configuration

- Schema versions must be documented.
- Breaking configuration changes require migration guidance.
- Deprecated fields must produce warnings.
- Unknown future schema versions must fail safely.
- Existing configuration must not be silently rewritten.

## Public Python API

- Document stable public symbols.
- Use deprecation warnings before removing supported interfaces.
- Maintain compatibility tests.
- Separate public and internal modules.

## Plugin API

- Maintain a documented extension API version.
- Validate plugin compatibility.
- Introduce breaking extension changes deliberately.
- Document required migration steps.

## CLI

- Maintain predictable command names.
- Avoid unnecessary option renaming.
- Document deprecated commands and aliases.
- Preserve exit-code semantics.

---

# 11. Release Quality Gates

No stable release should be published until mandatory quality gates pass.

## Functional gate

- All required Stage 1 features are verified.
- Competitor parity checklist is complete.
- Community-requested features selected for Stage 1 are implemented.
- No advertised command is a placeholder.
- No analysis result is fabricated.

## Correctness gate

- Unit tests pass.
- Integration tests pass.
- End-to-end tests pass.
- Regression tests pass.
- Incremental/full analysis equivalence passes.
- Cache reliability tests pass.

## Performance gate

- Large-repository benchmarks are recorded.
- Memory consumption is measured.
- No unexplained severe performance regression remains.
- Concurrent execution is validated.

## Integration gate

- Pre-commit works.
- Pytest integration works.
- Git operations work.
- CI workflows work.
- SARIF output is validated.
- Python API works.

## Packaging gate

- Wheel builds.
- Source distribution builds.
- Clean installation succeeds.
- Supported Python versions are tested.
- CLI entry points work.
- Optional extras work.

## Documentation gate

- Installation instructions are accurate.
- All public commands are documented.
- All supported configuration fields are documented.
- Contract examples are executable.
- Python API examples work.
- Migration instructions are available.
- Known limitations are documented.

---

# 12. Publishing to PyPI

Buttress will be distributed as a standard Python package.

## Package requirements

- Valid `pyproject.toml`.
- Correct package metadata.
- License.
- README.
- Package description.
- Version.
- Runtime dependencies.
- Optional dependency groups.
- CLI entry points.
- Supported Python classifiers.
- Source distribution.
- Wheel distribution.

## Distribution validation

Before publishing:

1. Build the source distribution.
2. Build the wheel.
3. Validate distribution metadata.
4. Inspect the wheel contents.
5. Install into a clean environment.
6. Run CLI smoke tests.
7. Run a real fixture analysis.
8. Verify the published version and package metadata.

Use automated PyPI publishing through a secure trusted-publishing workflow where supported.

Never include unnecessary source files, credentials, private reports or development artifacts in the published package.

## Release artifacts

Each stable release should include:

- Published Python package.
- Release notes.
- Changelog.
- Documentation version.
- Known limitations.
- Supported Python versions.
- Compatibility information.

---

# 13. Maintenance After Stable Release

After Stage 1, development must continue.

The release of Stage 1 is not the end of core development.

Ongoing work must include:

- Python compatibility updates.
- Dependency updates.
- Bug fixes.
- Import-resolution improvements.
- Performance optimization.
- New graph capabilities.
- New contract types.
- Community-requested features.
- Configuration migrations.
- Plugin API maintenance.
- Security fixes.
- Documentation improvements.

Stage 2 must not stop improvements to Stage 1.

The core engine remains an actively maintained product.

---

# 14. Development Progress Tracking

Use the Markdown specifications as the source of truth for product requirements.

Maintain implementation status separately.

Recommended additional tracking file:

`IMPLEMENTATION_STATUS.md`

It should track:

- Feature ID.
- Feature name.
- Stage.
- Milestone.
- Implementation status.
- Tests.
- Open defects.
- Verification evidence.
- Dependencies.

Use GitHub Issues or a project board for individual engineering tasks.

Do not use the roadmap document itself as a constantly changing list of individual commits.

The roadmap establishes direction; the implementation tracker establishes current progress.

---

# 15. Scope Change Management

During development, new feature requests and technical discoveries may change the original plan.

All changes must be evaluated.

For every proposed feature:

1. Identify the problem it solves.
2. Check whether it already exists in Buttress.
3. Check Import Linter and Tach.
4. Review relevant developer requests.
5. Determine whether it belongs in Stage 1 or Stage 2.
6. Identify dependencies.
7. Evaluate implementation complexity.
8. Evaluate performance implications.
9. Update `FEATURES.md`.
10. Update the relevant technical specification.
11. Update traceability records.

A new feature must not cause existing required Stage 1 features to disappear from scope silently.

## Stage 1 scope protection

The following must remain mandatory:

- Import Linter non-UI feature parity.
- Tach non-UI feature parity.
- Selected community-requested features.
- Approved Buttress-specific core capabilities.
- CLI and Python API.
- Scalability and production quality.

Only explicitly approved visual/frontend functionality may be postponed to Stage 2 under the current two-stage scope.

---

# 16. Success Criteria

## Stage 1 success

Stage 1 is successful when developers can:

- Install Buttress from PyPI.
- Initialize a Python project.
- Configure complex architectural rules.
- Discover and analyse Python imports.
- Inspect direct and transitive dependencies.
- Enforce all required contracts and module policies.
- Detect circular dependencies.
- Enforce public interfaces.
- Analyse third-party dependencies.
- Work with multiple workspaces and namespace packages.
- Generate dependency reports.
- Generate JSON and SARIF results.
- Generate DOT and Mermaid graphs.
- Synchronize dependency declarations safely.
- Manage baselines.
- Analyse architecture changes.
- Identify affected tests.
- Run pytest integration.
- Run pre-commit integration.
- Use Buttress in CI/CD.
- Extend the tool using its public Python API.
- Create custom contracts and plugins.
- Analyse large Python codebases reliably.

All of these capabilities must work without a frontend.

## Stage 2 success

Stage 2 is successful when developers can:

- Explore architecture visually.
- Navigate module relationships.
- Understand dependency chains graphically.
- Inspect layers and architecture domains.
- Explore contract violations.
- View architecture statistics.
- Manage architectural information visually.
- Use the same analysis engine through a polished frontend.

The CLI must remain fully functional.

---

# 17. Final Development Commitment

Buttress is intended to become a serious Python architecture analysis and enforcement product.

The development strategy must not prioritize a quick demonstration over a coherent, reliable implementation.

Stage 1 must deliver the complete non-UI product, including all required Import Linter and Tach capabilities and the selected additional features identified through research.

Stage 2 adds the visual experience without destabilizing the core.

The product must remain maintainable, extensible, testable and efficient as its functionality and supported repository sizes increase.

**Stage 1 builds the complete engine. Stage 2 makes that engine visually accessible. Neither stage should compromise the quality of the other.**