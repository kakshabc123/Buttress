# Buttress — Stage 2 Implementation Plan

**Product:** Buttress  
**Stage:** Stage 2 — Premium UI & Visual Architecture Platform  
**Target Release:** `v0.2.0`  
**Status:** Canonical Implementation Plan  

---

## 1. Overview and Dependencies

Stage 2 implementation delivers a production-grade, desktop-first visual architecture platform for Buttress. The engineering schedule is organized into 7 sequential milestones (M14 through M20). Every milestone builds upon verified capabilities of preceding milestones and consumes real Stage 1 Python application services.

```
M14: Foundation & Local Server
       │
       ▼
M15: Project Overview & Scanning
       │
       ▼
M16: Architecture Graph & Dependency Explorer
       │
       ▼
M17: Contract Management & Diagnostics
       │
       ▼
M18: Baselines, Test Impact & Reports
       │
       ▼
M19: Architecture Health & Guided Remediation
       │
       ▼
M20: Hardening, Packaging & Release Readiness
```

---

## 2. Detailed Milestone Specifications

### Milestone 14: Foundation, Local Server & Application Shell
- **Scope:**
  - Implement `buttress.server.server.ButtressServer` (multithreaded local HTTP server on `127.0.0.1:8765`).
  - Implement `buttress.server.router.Router` with route matching and JSON serialization.
  - Implement security middleware (`buttress.server.security`): loopback check, origin verification, sandbox path checking.
  - Implement CLI entry point `buttress show` in `buttress.cli.commands.show_cmd`.
  - Implement CSS design tokens (`tokens.css`), reset, and responsive app shell (`layout.css`, `components.css`).
  - Implement client-side router, navigation sidebar, and status bar.
  - Package static assets into `src/buttress/server/static/`.
- **Acceptance Criteria:**
  - `buttress show` boots the server, outputs the URL, opens the browser, and renders the application shell.
  - Server endpoints respond with valid JSON and headers.
  - No external JavaScript or CSS CDNs required at runtime.

### Milestone 15: Project Overview & Scanning
- **Scope:**
  - Implement `GET /api/v1/project` and `POST /api/v1/scan`.
  - Connect to `AnalysisService.scan_project()`.
  - Build `OverviewView`: project name, root directory, discovered packages, total modules, total dependency edges, active contract summary, violation counts, and cycle metrics.
  - Implement real-time scan triggering with loading indicators and error states.
- **Acceptance Criteria:**
  - Opening a real Python codebase displays accurate, genuine metrics from Stage 1 analysis.
  - Zero fabricated statistics or placeholder values.

### Milestone 16: Architecture and Dependency Visualization
- **Scope:**
  - Implement `GET /api/v1/graph`, `GET /api/v1/modules/{id}`, and `GET /api/v1/cycles`.
  - Implement interactive SVG graph canvas (`canvas.js`): pan, zoom, fit-to-view, reset.
  - Implement hierarchical layout and force-directed relaxation (`layout.js`) with package clustering.
  - Build `ArchitectureView`: interactive graph canvas, search and filter bar, package toggles.
  - Build `DependenciesView`: module lookup, direct imports, reverse dependents, transitive closure, shortest paths between modules, and circular dependency visualization.
  - Build `InspectorPanel`: side inspector revealing module file paths, incoming/outgoing edges, policies, and violations.
  - Provide accessible textual list alternative for every visual graph.
- **Acceptance Criteria:**
  - Renders and navigates dependency graphs cleanly for both small packages and 1,000-module monorepos.
  - Cycle detection highlights exact circular chains computed by Tarjan's algorithm.

### Milestone 17: Contract Management and Diagnostics
- **Scope:**
  - Implement `GET /api/v1/contracts`, `POST /api/v1/contracts`, `DELETE /api/v1/contracts/{name}`.
  - Implement `POST /api/v1/check` and `GET /api/v1/violations/{id}`.
  - Build `ContractsView`: visual management of all 8 contract types (Forbidden, Protected, Layers, Independence, Acyclic, Module Policy, Visibility, Public Interface).
  - Contract creation and editing modal forms with schema validation.
  - Build `ViolationsView`: detailed diagnostic explorer, filtering by rule name/severity/package, source file and line coordinates, visual dependency chain, and actionable explanation.
- **Acceptance Criteria:**
  - Developers can view, create, edit, and validate contracts through the UI.
  - Violations display exact file/line coordinates and full import chains.

### Milestone 18: Baselines, Test Impact and Reports
- **Scope:**
  - Implement `GET/POST /api/v1/baseline`, `GET /api/v1/baseline/diff`.
  - Implement `GET /api/v1/test-impact`.
  - Implement `GET /api/v1/reports/export`.
  - Build `BaselinesView`: view stored baseline, generate/update baseline file, inspect baseline drift (new vs resolved).
  - Build `TestImpactView`: visualize changed modules and impacted test files using `TestImpactService`.
  - Build `ReportsView`: generate and download SARIF 2.1.0, JSON, DOT, Mermaid, and plain text reports.
- **Acceptance Criteria:**
  - Baseline operations atomically update `buttress.baseline.json`.
  - Test impact visualizer accurately identifies tests impacted by Git diffs.
  - Reports match Stage 1 formats with 100% fidelity.

### Milestone 19: Architecture Health & Guided Remediation
- **Scope:**
  - Implement `GET /api/v1/health` with documented architectural formulas:
    - Instability: $I = C_e / (C_a + C_e)$
    - Abstractness / Public Exposure: ratio of exported symbols to total symbols
    - Cycle Density: ratio of cyclic nodes to total nodes
  - Build `HealthView`: clear architectural metrics with documented definitions and zero arbitrary scores.
  - Build `RemediationView`: guided step-by-step remediation wizard explaining violations, showing dependency paths, proposing fixes, and showing diff previews before writing changes.
  - Dependency synchronization wizard connected to `SyncService`.
- **Acceptance Criteria:**
  - Health metrics clearly document formulas and inputs.
  - Automated remediation previews exact file diffs and requires explicit user confirmation before applying.

### Milestone 20: Hardening, Packaging & Release Readiness
- **Scope:**
  - Security audit: CSRF, loopback binding, directory traversal resistance.
  - Performance audit: graph rendering speed on 1,000-module graph, memory profile.
  - Accessibility audit: keyboard navigation, color contrast, screen reader labels (WCAG 2.2 AA).
  - Responsive audit: verify desktop, tablet, and mobile layouts.
  - Unit, integration, and end-to-end tests for all API endpoints and frontend views.
  - Stage 1 regression tests verification (all 182 Stage 1 tests still passing).
  - Package distribution verification: build wheel with bundled static assets, install in clean venv, and run `buttress show`.
  - Complete documentation and changelog updates.
- **Acceptance Criteria:**
  - All automated test suites green.
  - Zero UI defects or placeholder functions.
  - Ready for release `v0.2.0`.

