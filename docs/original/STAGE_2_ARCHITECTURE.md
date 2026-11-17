# Buttress — Stage 2 Architecture Specification

**Product:** Buttress  
**Stage:** Stage 2 — Premium UI & Visual Architecture Platform  
**Target Release:** `v0.2.0`  
**Distribution:** PyPI (`buttress`)  
**Interfaces:** Desktop Visual Interface (`buttress show`), Local HTTP REST API, Public Python API  

---

## 1. System Overview & Principles

Stage 2 transforms Buttress into a desktop-first visual architecture workspace. The core architectural principle of Stage 2 is **absolute fidelity to Stage 1**:

1. **Stage 1 is the Single Source of Truth:**
   The visual interface is an interactive projection of the Stage 1 Python architecture engine. It consumes real application services (`AnalysisService`, `ContractService`, `BaselineService`, `SyncService`, `ReportService`, `TestImpactService`, and `CacheManager`).
2. **Zero JS Re-implementation of Engine Logic:**
   No graph traversal, cycle detection, import resolution, contract evaluation, or baseline diffing is re-implemented in JavaScript. All semantic data is computed by the Python backend and delivered to the frontend via strongly validated, typed JSON responses.
3. **Decoupled Client-Server Boundary:**
   The frontend communicates with a dedicated local HTTP API server (`buttress.server`) exposed via `buttress show`.
4. **Desktop-First, Fully Responsive:**
   Optimized for large desktop displays and laptop workstations while gracefully adapting to tablets and mobile viewports.
5. **Zero External Runtime Dependencies for Users:**
   The local server is built with standard Python library networking (`http.server.ThreadingHTTPServer`) with zero heavy framework bloat. All frontend static assets are bundled inside the Python distribution package (`buttress/server/static/`), requiring no Node.js or npm on the end-user machine.

---

## 2. Component Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           Desktop Browser / Webview                         │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                    Buttress Visual Platform (SPA)                     │  │
│  │  ┌───────────────┐ ┌───────────────────────────┐ ┌─────────────────┐  │  │
│  │  │ App Shell /   │ │       Core Views:         │ │ Graph Engine:   │  │  │
│  │  │ Navigation    │ │ • Overview    • Contracts │ │ • Interactive   │  │  │
│  │  │ • Sidebar     │ │ • Arch Graph  • Violations│ │   SVG Canvas    │  │  │
│  │  │ • Topbar      │ │ • Dep Explorer• Baselines │ │ • Force/Layer   │  │  │
│  │  │ • Project Bar │ │ • Test Impact • Reports   │ │ • Neighborhood  │  │  │
│  │  │ • Shortcuts   │ │ • Diagnostics • Settings  │ │ • Side Inspector│  │  │
│  │  └───────────────┘ └───────────────────────────┘ └─────────────────┘  │  │
│  │  ┌─────────────────────────────────────────────────────────────────┐  │  │
│  │  │              API Client & State Store (Vanilla ESM)             │  │  │
│  │  └─────────────────────────────────────────────────────────────────┘  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────┬──────────────────────────────────────┘
                                       │ HTTP / JSON (Localhost Only)
                                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    Buttress Local HTTP Server (`buttress.server`)           │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │ Route Dispatcher, CORS/Origin Validator, CSRF & Sandbox Security      │  │
│  └───────────────────────────────────┬───────────────────────────────────┘  │
│                                      │ Dispatches to Services                │
│                                      ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                  Stage 1 Application Services Layer                   │  │
│  │  • AnalysisService      • ContractService      • BaselineService      │  │
│  │  • SyncService          • ReportService        • TestImpactService    │  │
│  │  • CacheManager         • PluginManager                               │  │
│  └───────────────────────────────────┬───────────────────────────────────┘  │
│                                      │ Consumes Models                       │
│                                      ▼                                       │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                   Stage 1 Domain & Infrastructure                     │  │
│  │  • DependencyGraph      • BaseContract         • Finding              │  │
│  │  • AST/LibCST Extractor • SQLite Metadata Cache• Git VCS Adapter      │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Local HTTP Server Architecture (`buttress.server`)

### 3.1 Network & Process Lifecycle
- **Entry Command:** `buttress show [PROJECT_PATH] [--port PORT] [--host HOST] [--no-browser]`
- **Server Implementation:** `buttress.server.server.ButtressServer` built upon Python's `http.server.ThreadingHTTPServer` with connection pooling, keep-alive support, and multithreaded request handling.
- **Port Strategy:** Default port `8765`. If busy, automatically probes `8766..8799` and reports the bound port to standard out.
- **Graceful Shutdown:** Clean SIGINT / SIGTERM handling, terminating threads and closing cache database connections safely.

### 3.2 Security Architecture
1. **Localhost Binding:** Binds strictly to `127.0.0.1` (or user-specified `--host`). Refuses non-loopback connections unless explicitly configured.
2. **Origin & Referer Validation:** Enforces that incoming `Origin` and `Referer` headers match the loopback authority to prevent cross-site request forgery (CSRF).
3. **Filesystem Sandbox Protection:** All file operations are checked against the project root via `resolve_safe_relative_path()`. Access outside the project root raises HTTP 403 Forbidden.
4. **Zero Code Execution:** The server never executes Python source code or evaluates arbitrary expressions. Analysis is purely static.
5. **No Secret Leaks:** Analysis results exclude environment variables, auth tokens, and `.env` contents.

---

## 4. REST API Specification

All endpoints are versioned under `/api/v1/`.

### 4.1 Project & Analysis Endpoints
- `GET /api/v1/project`
  - Returns project metadata: root path, name, package count, module count, edge count, cache status, last scan timestamp.
- `POST /api/v1/scan`
  - Runs full or incremental project scan. Supports optional query param `?force=true` to bypass cache.
  - Returns scan summary and graph metrics.
- `GET /api/v1/graph`
  - Returns full or filtered dependency graph: `{ nodes: [...], edges: [...], packages: [...] }`.
  - Supports filters: `?package=...`, `?depth=...`, `?module=...`, `?direction=in|out|both`.
- `GET /api/v1/modules/{module_id}`
  - Returns complete module details: direct imports, imported by, incoming/outgoing edges, assigned layer, policies, active violations.
- `GET /api/v1/cycles`
  - Returns all Tarjan strongly connected components (circular dependency cycles) with exact module chains.

### 4.2 Contract & Violation Endpoints
- `GET /api/v1/contracts`
  - Returns all active contracts and module policies declared in configuration, along with their types and rules.
- `POST /api/v1/contracts`
  - Creates or updates a contract in `buttress.toml` or `pyproject.toml` after semantic validation.
- `DELETE /api/v1/contracts/{contract_name}`
  - Deletes a contract definition with atomic file write.
- `POST /api/v1/check`
  - Evaluates all active contracts against the current dependency graph.
  - Returns `{ active_violations: [...], suppressed_violations: [...], summary: {...} }`.
- `GET /api/v1/violations/{finding_id}`
  - Returns deep violation diagnostics: rule name, severity, source location, imported symbol, full BFS dependency path, rationale, and remediation suggestions.

### 4.3 Baseline & Synchronization Endpoints
- `GET /api/v1/baseline`
  - Returns current baseline status and stored finding count.
- `POST /api/v1/baseline`
  - Generates or updates the baseline file (`buttress.baseline.json`) from current violations.
- `GET /api/v1/baseline/diff`
  - Returns baseline drift: new violations introduced, resolved violations, and unchanged baseline entries.
- `GET /api/v1/sync/preview`
  - Returns proposed dependency additions and removals per module.
- `POST /api/v1/sync/apply`
  - Atomically applies dependency sync proposals to `buttress.toml` or `pyproject.toml`.

### 4.4 Test Impact & Reports Endpoints
- `GET /api/v1/test-impact`
  - Queries `TestImpactService` with Git diff to compute affected modules and impacted test files.
- `GET /api/v1/reports/export?format=json|sarif|dot|mermaid|plain`
  - Generates and streams standard report representations directly from Stage 1 `ReportService`.

---

## 5. Frontend Architecture

### 5.1 Technology Selection Justification
- **Architecture:** Modular Single-Page Application (SPA) using standard ECMAScript Modules (ESM).
- **Styling:** CSS variables design token system + responsive layout utilities.
- **Zero Framework Bloat:** High performance, instant initial load (< 50ms), zero Webpack/Vite bundler build step required for deployment, zero client hydration latency.
- **Graph Engine:** Custom Interactive SVG Graph Engine with transform matrix (zoom, pan, fit-to-view), force-directed relaxation, and layer-constrained layouts.
- **Accessibility:** Semantic HTML elements, keyboard shortcuts, focus visible management, ARIA live announcements, and accessible textual representations for all graph structures (WCAG 2.2 AA).

### 5.2 Directory Structure
```
src/buttress/server/
├── __init__.py
├── server.py              # ThreadingHTTPServer implementation
├── router.py              # URL route matching and request dispatching
├── api/                   # REST API handlers
│   ├── __init__.py
│   ├── project_handler.py
│   ├── graph_handler.py
│   ├── contract_handler.py
│   ├── violation_handler.py
│   ├── baseline_handler.py
│   ├── sync_handler.py
│   ├── test_impact_handler.py
│   └── report_handler.py
├── security.py            # Origin, CSRF, and path sandbox guards
└── static/                # Packaged web application assets
    ├── index.html         # Application shell
    ├── css/
    │   ├── reset.css      # Baseline CSS reset
    │   ├── tokens.css     # Design tokens (colors, typography, spacing)
    │   ├── layout.css     # App shell, sidebar, topbar, responsive grid
    │   ├── components.css  # Buttons, inputs, tables, panels, dialogs
    │   └── graph.css      # Graph node, edge, and canvas styling
    └── js/
        ├── app.js         # Application bootstrap and router
        ├── api.js         # Strongly typed HTTP API client
        ├── state.js       # Centralized reactive state store
        ├── icons.js       # Lucide vector icon library
        ├── graph/         # Interactive graph visualization engine
        │   ├── canvas.js  # SVG viewport, pan/zoom, matrix transform
        │   ├── layout.js  # Force-directed & hierarchical layer layout
        │   ├── renderer.js# Node, edge, and arrow rendering
        │   └── inspector.js# Selected module side panel
        └── views/         # Page controllers
            ├── overview.js
            ├── architecture.js
            ├── dependencies.js
            ├── contracts.js
            ├── violations.js
            ├── test_impact.js
            ├── baselines.js
            ├── reports.js
            ├── health.js
            ├── remediation.js
            └── settings.js
```

---

## 6. Performance & Scalability Strategy

1. **Graph Level of Detail (LOD):**
   - High Zoom: Render full node labels, package prefixes, and individual import sites.
   - Low Zoom: Collapse individual modules into package cluster boundaries; collapse multi-edges into weighted single edges.
2. **Neighborhood Subgraph Exploration:**
   - Instead of rendering an unreadable 10,000-edge hairball on initial view, Buttress defaults to package-level architecture or the local $k$-hop neighborhood of the active module.
3. **Asynchronous Background Analysis:**
   - Long-running scans on multi-thousand module repositories execute asynchronously in Python worker threads, reporting progress via polling or SSE so the UI remains completely responsive.
4. **Caching & E-Tags:**
   - Static assets and immutable scan results return `ETag` headers for local browser caching.

