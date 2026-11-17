# Buttress — Integrations Specification

**Product:** Buttress  
**Document:** Developer Tools and Ecosystem Integrations  
**Stage:** Stage 1 — Core Integrations  
**Future Stage:** Stage 2 — Visual and IDE Experiences

---

# 1. Purpose

Buttress must integrate with existing Python development workflows so developers can enforce architectural boundaries without manually running commands every time.

The integrations must support:

- Git and Git-based revision analysis.
- Pre-commit.
- Pytest.
- GitHub Actions.
- GitLab CI.
- Jenkins.
- Azure Pipelines.
- Generic CI/CD systems.
- SARIF-based reporting.
- Editor and IDE tooling.
- External Python applications.
- Custom integrations through the public API.

All integrations must reuse the same Buttress analysis engine.

No integration may create its own dependency graph or independently implement architectural rules.

# 2. Integration Principles

## 2.1 Shared analysis engine

Every integration must use the same:

- Source discovery.
- Import resolver.
- Dependency graph.
- Contract engine.
- Finding model.
- Suppression processor.
- Baseline comparator.

## 2.2 Minimal installation complexity

Users should not need to install multiple unnecessary packages.

Optional integration dependencies should be provided through documented extras where appropriate.

## 2.3 Non-invasive operation

Buttress must not unexpectedly:

- Modify source files.
- Rewrite project configuration.
- Skip tests without explicit permission.
- Change Git history.
- Upload source code.
- Make remote network requests during ordinary local checks.

## 2.4 Structured diagnostics

All integrations should consume normalized findings with:

- Stable identifiers.
- File paths.
- Line and column positions.
- Severity.
- Dependency chains.
- Remediation guidance.

## 2.5 Integration failure handling

Distinguish:

- Architectural violations.
- Integration configuration errors.
- Analysis errors.
- External tool failures.
- Infrastructure failures.

One integration failing must not corrupt the underlying analysis result.

---

# 3. Git Integration

**Priority: Critical**

Git integration is required for incremental analysis, test-impact selection, baseline comparisons and architecture drift detection.

## 3.1 Repository discovery

Detect:

- Git repository root.
- Current branch.
- Current commit.
- Default branch where detectable.
- Working tree changes.
- Staged changes.
- Unstaged changes.
- New files.
- Deleted files.
- Renamed files.
- Untracked relevant files.

Buttress must continue to work in directories that are not Git repositories for non-Git-dependent functionality.

## 3.2 Changed-file analysis

Support:

```bash
buttress scan --changed
```

Identify changed Python files and configuration files.

Convert changed source files into affected module identities.

A changed `pyproject.toml`, source-root declaration or domain configuration file must trigger appropriate wider invalidation.

## 3.3 Revision comparison

Support:

```bash
buttress check --changed --base main
```

And:

```bash
buttress architecture diff \
    --base main \
    --head HEAD
```

Allow explicit base and head revisions.

The default head may represent the current working filesystem, not just the latest committed revision.

Clearly document how uncommitted modifications are handled.

## 3.4 Rename and deletion handling

Git renames and deleted files must be handled correctly.

A removed module must not remain in the cached graph.

A renamed module must invalidate relationships associated with its previous identity.

## 3.5 Git safety

- Do not modify Git history.
- Do not create commits.
- Do not reset or checkout files.
- Do not automatically switch branches.
- Do not stash working changes.
- Do not execute arbitrary Git hooks.
- Validate revision inputs.
- Use repository-relative paths consistently.

---

# 4. Pre-commit Integration

**Priority: Critical**

Buttress must work with the official pre-commit framework.

Reference: https://pre-commit.com/

## 4.1 Installation

Developers must be able to install pre-commit separately:

```bash
pip install pre-commit
```

Buttress should be installed in the project's development environment.

## 4.2 Recommended local hook

Example:

```yaml
repos:
  - repo: local
    hooks:
      - id: buttress
        name: Buttress Architecture Check
        entry: buttress check
        language: system
        types_or: [python, pyi, toml]
        always_run: true
        pass_filenames: false
```

The hook is intentionally configured with:

- `always_run: true`, because an architecture-wide check may need to run even when filenames are filtered or files are deleted.
- `pass_filenames: false`, because graph-based dependency analysis cannot safely assume that all relevant files are supplied by pre-commit.
- `language: system`, because Buttress should run from the project's installed environment.

These options follow the pre-commit hook model. <Cite refs={["turn164776view2","turn887413search12"]}/>

## 4.3 Hook behaviour

The hook must:

1. Discover the project.
2. Load configuration.
3. Reuse a valid graph cache.
4. Evaluate configured architectural rules.
5. Display findings.
6. Return the appropriate exit code.

## 4.4 Changed-file optimization

A future optimization may use changed filenames to invalidate only relevant source-analysis cache entries.

However, the hook must still perform enough graph analysis to detect indirect dependencies and cross-package effects.

Filename filtering must never cause architecture violations to be missed.

## 4.5 Separate hook identifiers

Support independently configurable hooks where they provide genuine value.

Suggested hooks:

```text
buttress-check
buttress-check-external
buttress-config-validate
buttress-baseline-check
```

The recommended default remains one full architecture check.

## 4.6 Parallel execution

pre-commit may execute multiple hooks concurrently.

Buttress must therefore make its cache concurrency-safe and prevent concurrent runs from corrupting analysis data.

## 4.7 Installation helper

Provide:

```bash
buttress install pre-commit
```

This command should:

- Detect an existing pre-commit configuration.
- Suggest the appropriate hook.
- Display the proposed YAML.
- Avoid overwriting existing hooks.
- Require approval before modifying configuration.

A manual configuration option must remain available.

---

# 5. Pytest Integration

**Priority: Critical**

Buttress must provide a native pytest plugin.

This is one of the most useful integrations because architecture analysis can be combined with test-impact analysis.

Reference: https://docs.pytest.org/en/stable/how-to/writing_plugins.html

## 5.1 Plugin packaging

Use pytest's documented `pytest11` entry-point mechanism.

Proposed packaging:

```toml
[project.optional-dependencies]

pytest = [
    "pytest>=8"
]

[project.entry-points.pytest11]

buttress = "buttress.integrations.pytest.plugin"
```

The plugin module should only load when pytest discovers the entry point.

Core Buttress functionality must not require pytest to be installed.

pytest discovers installed plugins through packaging entry points; its official documentation also provides the `pytester` utility for testing plugin behaviour. <Cite refs={["turn164776view3","turn190039view4"]}/>

## 5.2 Activation

The plugin must not unexpectedly alter ordinary pytest behaviour merely because Buttress is installed.

Recommended activation:

```toml
[tool.buttress.tests.pytest]

enabled = true

mode = "report"
```

If the plugin finds no Buttress configuration and receives no explicit Buttress options, it must remain inactive.

## 5.3 Default report-only mode

When enabled, the plugin may calculate potential test impact and display which tests appear unaffected.

However, the default behaviour must continue running the complete test suite.

Example:

```text
Buttress Test Impact Analysis

Changed modules:
  app.services.orders
  app.database.connection

Selected tests:
  18 files
  92 tests

Potentially unaffected:
  8 files
  34 tests

Test skipping is disabled.

Use --buttress-skip-unaffected to enable
impact-based test selection.
```

This design is inspired by Tach's report-first pytest behaviour. <Cite refs={["turn102135search7","turn190039view2"]}/>

## 5.4 Explicit test skipping

Provide:

```bash
pytest --buttress-skip-unaffected
```

This explicitly enables impact-based test deselection.

Additional options:

```bash
pytest --buttress-base main
```

```bash
pytest --buttress-head HEAD
```

```bash
pytest --buttress-report-impact
```

```bash
pytest --buttress-fallback-all
```

Exact option names should be finalized during plugin implementation.

## 5.5 Test-impact algorithm

The plugin must:

1. Discover changed modules.
2. Build or reuse the dependency graph.
3. Identify reverse dependencies.
4. Identify tests that import affected modules directly.
5. Identify tests that depend on them indirectly.
6. Account for shared test fixtures.
7. Account for relevant `conftest.py` files.
8. Include tests that are themselves modified.
9. Include tests affected by changed test utilities.
10. Produce a safe selection decision.

The impact engine must use the same graph model as Buttress.

## 5.6 Conservative test selection

The plugin must never incorrectly assume that a test is unaffected if dependency information is incomplete.

Important cases include:

- Dynamic imports.
- Reflection.
- Dependency injection.
- Plugin registration.
- Shared fixtures.
- Global configuration.
- Environment-dependent imports.
- External resources.
- Changed test infrastructure.
- Namespace package resolution.

When uncertainty exists, the affected set must expand or the complete suite must run.

## 5.7 Pytest option compatibility

Buttress must not interfere unnecessarily with ordinary pytest behaviour.

Preserve:

- Existing command-line options.
- Test selection expressions.
- Markers.
- Fixtures.
- Plugin hooks.
- Normal pytest reporting.
- Parallel testing through supported plugins.

Any test deselection must use pytest's supported collection and reporting hooks.

## 5.8 Pytest summary

Provide a concise terminal summary.

Example:

```text
Buttress Impact Summary

Changed modules: 3
Selected tests: 74
Deselected tests: 21

Analysis certainty:
  Complete

Time saved:
  Not measured

All selected tests passed.
```

Only display a time-saving estimate if Buttress has actual, relevant timing data. Never invent a performance improvement.

## 5.9 Standalone test command

Also support:

```bash
buttress test --base main --run
```

This must use the same test-impact engine.

The command should execute pytest through the project's Python environment, ideally with process isolation to avoid reentrant pytest execution and plugin state conflicts.

## 5.10 Pytest testing

Test the plugin against:

- Normal Python projects.
- `src/` layouts.
- Multiple source roots.
- Monorepositories.
- Shared fixtures.
- Parametrized tests.
- Nested `conftest.py` files.
- Dynamic dependencies.
- Changed test files.
- Deleted source files.
- Incomplete analysis.

Use pytest's plugin-testing facilities and isolated project fixtures.

---

# 6. GitHub Actions Integration

**Priority: Critical**

Buttress must work in GitHub Actions without requiring a special hosted service.

## 6.1 Basic workflow

Example:

```yaml
name: Buttress Architecture

on:
  pull_request:
  push:
    branches:
      - main

jobs:
  architecture:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout
        uses: actions/checkout@v6

      - name: Set up Python
        uses: actions/setup-python@v6
        with:
          python-version: "3.12"

      - name: Install Buttress
        run: pip install buttress

      - name: Validate Configuration
        run: buttress config validate

      - name: Check Architecture
        run: buttress check
```

For reproducible production pipelines, use an explicitly selected and tested Buttress version rather than an unpinned installation.

## 6.2 Pull request analysis

Support:

- Pull-request changes.
- Base and head revisions.
- Newly introduced violations.
- Existing baseline violations.
- Resolved violations.
- Changed dependency relationships.
- Cross-workspace impact.
- New circular dependencies.

Example:

```yaml
- name: Architecture Diff
  run: |
    buttress architecture diff \
      --base "${{ github.event.pull_request.base.sha }}" \
      --head "${{ github.event.pull_request.head.sha }}" \
      --format json \
      --output architecture-diff.json
```

Untrusted pull-request input must never be passed into shell commands through unsafe string interpolation.

The workflow must use safe argument handling.

## 6.3 SARIF generation

Produce SARIF 2.1.0-compatible results.

Example:

```bash
buttress check \
    --format sarif \
    --output buttress-results.sarif
```

The SARIF output must contain:

- Rule identifiers.
- Descriptions.
- Severity levels.
- Source locations.
- Related import locations.
- Stable finding fingerprints.
- Remediation guidance where supported.

Use repository-relative file locations where possible.

Avoid absolute machine-specific paths.

## 6.4 GitHub Code Scanning

GitHub supports uploading SARIF produced by external analysis tools through its code scanning workflow.

Example:

```yaml
permissions:
  contents: read
  actions: read
  security-events: write

steps:
  - name: Upload Buttress Results
    if: always()
    uses: github/codeql-action/upload-sarif@v4
    with:
      sarif_file: buttress-results.sarif
      category: buttress-architecture
```

The upload must be configured with a unique category when multiple analyses or repository slices are uploaded for the same commit.

Code scanning availability depends on repository type and GitHub Code Security entitlements. Buttress must not promise that SARIF upload is universally available for every private repository. <Cite refs={["turn164776view4","turn190039view5","turn887413search2"]}/>

## 6.5 Pull request annotations

Support two approaches:

**Approach A — SARIF code scanning**

Preferred for persistent repository-level findings and source-linked alerts.

**Approach B — GitHub workflow annotations**

Provide a supported output adapter that emits GitHub Actions workflow commands for relevant findings.

Example:

```text
::error file=src/app/database.py,line=18,title=Buttress::Database cannot import API modules
```

The adapter must correctly escape special characters and handle file paths safely.

Do not duplicate the analysis engine to implement annotations.

## 6.6 GitHub Actions reusable integration

Provide a reusable workflow example in the project documentation.

Eventually, Buttress may provide a dedicated GitHub Action.

The initial implementation does not need a separate marketplace action because the Python package and CLI are sufficient.

---

# 7. GitLab CI Integration

**Priority: High**

Provide a generic GitLab CI example.

```yaml
stages:
  - quality

buttress:
  stage: quality

  image: python:3.12

  before_script:
    - pip install buttress

  script:
    - buttress config validate
    - buttress check --format json --output buttress-results.json

  artifacts:
    when: always
    paths:
      - buttress-results.json
```

Requirements:

- Appropriate exit codes.
- Structured artifact generation.
- Repository-relative paths.
- CI-safe execution.
- Full monorepo support.
- Baseline comparisons.
- Merge-request-compatible reporting.

## 7.1 GitLab Code Quality

Consider an optional Code Climate-compatible JSON exporter for GitLab Code Quality integration.

This must be a separate, explicitly documented output format.

Do not label ordinary Buttress JSON as GitLab Code Quality JSON.

Validate the export against GitLab's supported schema and behaviour before advertising compatibility.

---

# 8. Jenkins Integration

Provide a straightforward pipeline example.

```groovy
pipeline {
    agent any

    stages {
        stage('Architecture Check') {
            steps {
                sh 'python -m pip install buttress'
                sh 'buttress config validate'
                sh 'buttress check'
            }
        }
    }

    post {
        always {
            archiveArtifacts(
                artifacts: 'buttress-results.*',
                allowEmptyArchive: true
            )
        }
    }
}
```

Required functionality:

- CLI invocation.
- Correct exit status.
- JSON and SARIF artifact generation.
- Workspace-specific analysis.
- Environment configuration.
- Baseline support.

Optional Jenkins warning and annotation integration may be implemented through a separate adapter.

---

# 9. Azure Pipelines Integration

Provide an Azure Pipelines example.

```yaml
trigger:
  - main

pool:
  vmImage: ubuntu-latest

steps:
  - task: UsePythonVersion@0
    inputs:
      versionSpec: '3.12'

  - script: |
      python -m pip install buttress
      buttress config validate
      buttress check
    displayName: Buttress Architecture Check
```

Requirements:

- Support pipeline failure on configured violations.
- Generate downloadable reports.
- Support repository-specific configuration.
- Support multi-package environments.
- Provide SARIF output where applicable.

---

# 10. Generic CI/CD Integration

Buttress must not depend on any specific CI provider.

Any system capable of running Python and shell commands should be able to run it.

Basic command:

```bash
pip install buttress

buttress config validate

buttress check
```

All CI integrations should use this underlying workflow.

The CLI must support:

- Non-interactive execution.
- Stable exit codes.
- Machine-readable reports.
- Explicit configuration paths.
- Cache controls.
- Worker-count controls.
- Debugging output.

The tool must also handle environments in which Git history is shallow or unavailable.

Git-dependent features must report their limitations clearly.

---

# 11. SARIF Integration

**Priority: Critical**

SARIF is the primary interoperability format for static-analysis reporting.

Buttress must generate valid SARIF 2.1.0 documents for supported findings.

## 11.1 Supported information

Include:

- Tool name and version.
- Rules.
- Rule descriptions.
- Severity.
- Finding messages.
- Physical locations.
- Source file paths.
- Line and column numbers.
- Related locations.
- Import-chain context.
- Stable fingerprints.
- Remediation information where supported.

## 11.2 Stable fingerprints

Use stable rule and finding identities so subsequent scans can identify recurring findings.

Avoid creating a completely new alert every time an unrelated line changes above an import.

## 11.3 Path handling

- Prefer repository-relative source paths.
- Normalize path separators.
- Avoid machine-specific absolute paths.
- Preserve accurate source positions.
- Handle file renames deliberately.

## 11.4 Validation

Validate generated output against the supported SARIF 2.1.0 schema and GitHub's documented subset where GitHub compatibility is claimed.

## 11.5 Multiple analyses

Support different categories or analysis identifiers for:

- Separate workspaces.
- Separate policy domains.
- Separate configuration profiles.

Avoid accidental overwriting or conflation of independent analysis results.

---

# 12. Editor and IDE Integration Architecture

**Priority: Stage 2 for native UI, Stage 1 for API readiness**

Buttress must be designed to integrate with editors without embedding editor-specific logic in the core.

Potential editors:

- Visual Studio Code.
- PyCharm.
- Other editors supporting language-server or diagnostic integrations.

## 12.1 Stage 1 requirements

Provide the underlying capabilities:

- Structured findings.
- File and line locations.
- Severity.
- Stable finding IDs.
- Incremental analysis.
- Fast configuration validation.
- Graph query API.
- Public Python API.
- Machine-readable output.

## 12.2 Stage 2 or later

Consider:

- VS Code extension.
- PyCharm plugin.
- Language Server Protocol integration.
- On-save analysis.
- Inline diagnostics.
- Code action suggestions.
- Dependency navigation.
- Interactive architecture exploration.

Do not implement a separate editor-side import scanner.

The editor must consume Buttress results and graph services.

---

# 13. External Python Application Integration

Any Python application must be able to integrate Buttress through its public API.

Example:

```python
from buttress.api import check_project

result = check_project("/workspace/application")

if not result.passed:
    raise RuntimeError(
        "Architecture validation failed."
    )
```

Support:

- Build-system integrations.
- Custom development scripts.
- Internal developer portals.
- Repository-management automation.
- Enterprise architecture governance tools.
- Custom CI wrappers.

The API must be independent of terminal formatting.

---

# 14. Integration Plugin Architecture

Provide extension points for third-party integrations.

Potential entry-point group:

```toml
[project.entry-points."buttress.integrations"]

custom_ci = "custom_ci.plugin:register"
```

An integration must be able to:

- Receive structured results.
- Invoke application services.
- Register configuration fields.
- Export findings.
- Provide integration-specific diagnostics.

Integrations must not implement independent analysis logic.

Plugins must declare their supported extension API version.

Untrusted repository-local code must never be loaded automatically as an integration.

---

# 15. Installation and Optional Dependencies

Keep the core package lightweight.

Recommended extras:

```bash
pip install buttress
```

```bash
pip install "buttress[pytest]"
```

```bash
pip install "buttress[all]"
```

The exact optional-extra groups should be based on actual dependency requirements.

Examples:

| Component | Dependency strategy |
|---|---|
| CLI | Included in core |
| Import graph | Included in core |
| Configuration | Included in core |
| JSON/SARIF | Included in core |
| Pytest integration | Pytest integration dependency as needed |
| Pre-commit | Installed separately by users |
| Git integration | System Git, with clear availability checks |
| Future frontend | Separate extra or distribution in Stage 2 |
| Editor extension | Separately packaged in its appropriate ecosystem |

Ordinary architecture checking must not require pytest, GitHub libraries or browser dependencies.

---

# 16. Integration Testing

Integrations must have their own test suite.

## 16.1 Git integration

Test:

- Modified files.
- New files.
- Deleted files.
- Renamed files.
- Shallow clones.
- Missing Git executable.
- Different branches.
- Uncommitted changes.

## 16.2 Pre-commit

Test:

- Local hook execution.
- Full repository scanning.
- No filename forwarding.
- Non-zero exit status.
- Concurrent hook execution.
- Existing pre-commit configurations.
- Windows and Unix environments.

## 16.3 Pytest

Test:

- Plugin auto-discovery.
- Disabled configuration.
- Report-only mode.
- Explicit test skipping.
- Base/head revision options.
- Dynamic import uncertainty.
- Shared fixtures.
- Parametrized tests.
- `src/` layout.
- Monorepositories.
- Fallback to all tests.
- Compatibility with other pytest plugins.

## 16.4 GitHub Actions

Test:

- Successful execution.
- Failed architecture checks.
- Artifact generation.
- SARIF validity.
- Multiple workspaces.
- Baseline comparison.
- Pull-request revision handling.

## 16.5 Cross-platform testing

Run integration tests on supported environments:

- Linux.
- Windows.
- macOS.

At minimum, core CLI and pytest integration must behave consistently across supported platforms.

---

# 17. Integration Security

Buttress must respect the security boundaries of the user's environment.

Requirements:

- Do not transmit source code to remote services.
- Do not require GitHub credentials for local checks.
- Do not upload results without explicit CI configuration.
- Avoid unsafe shell interpolation.
- Avoid running untrusted project code.
- Avoid mutating Git state.
- Avoid exposing sensitive environment variables in logs.
- Keep credentials outside project configuration.
- Never store access tokens in the cache.
- Validate externally supplied paths.

GitHub and GitLab reporting integrations may transmit analysis findings to their respective platforms, but only through an explicitly configured workflow.

---

# 18. Integration Rollout

All Stage 1 integrations should be part of the completed core product.

Recommended implementation sequence:

## Foundation

1. Stable public API.
2. Normalized findings.
3. JSON reporter.
4. SARIF reporter.
5. Git provider.

## Local developer workflow

6. Pre-commit hook.
7. Pytest plugin.
8. Test-impact selection.
9. CLI integration helpers.

## CI/CD

10. GitHub Actions examples.
11. GitHub SARIF upload compatibility.
12. GitLab CI examples.
13. Jenkins examples.
14. Azure Pipelines examples.
15. Generic CI documentation.

## Advanced integrations

16. Code Climate-compatible reporting.
17. GitHub workflow annotations.
18. External integration plugin API.
19. Editor-facing API improvements.
20. Stage 2 IDE and visual integrations.

The sequence is an implementation recommendation, not permission to omit required Stage 1 integrations.

---

# 19. Integration Acceptance Criteria

An integration is complete when:

- It uses the shared analysis engine.
- It does not duplicate contract evaluation.
- It has documented installation instructions.
- It has working examples.
- It handles configuration errors.
- It handles incomplete analysis safely.
- It uses stable exit codes.
- It provides structured results where applicable.
- It works in non-interactive environments.
- It is tested on realistic projects.
- It has appropriate security controls.
- It works with large repositories.
- It is documented independently of frontend functionality.

For pytest test skipping, the additional requirement is that uncertainty must result in running more tests rather than silently excluding potentially affected tests.

For CI integrations, the additional requirement is that a failed architecture check must produce a reliable, actionable failure status.

---

# 20. Final Integration Requirement

Buttress must become a natural part of the development lifecycle.

The ideal developer workflow is:

```text
Write Python code
       |
       v
Pre-commit
       |
       v
Buttress architecture check
       |
       v
Pytest and test-impact analysis
       |
       v
Pull request
       |
       v
GitHub Actions / CI
       |
       v
SARIF and structured diagnostics
       |
       v
Merge only when required checks pass
```

The same analysis engine must power every stage.

No external service or frontend should be necessary for ordinary usage.

**Buttress should work wherever Python development happens: locally, inside editors, before commits, during testing and throughout CI/CD.**