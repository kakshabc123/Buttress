# Buttress — Stage 2 UI/UX Quality Assurance Checklist

**Product:** Buttress — Premium Desktop Visual Architecture Platform  
**Target Release:** `v0.2.0`  
**Branch:** `stage-2-ui`  
**Audit Standard:** Strict Light Theme, Zero Badges, WCAG 2.2 AA Accessibility, Desktop-first Responsive  
**Status Legend:**
- `[x]` Passed and independently verified
- `[ ]` Incomplete or unverified
- `[!]` Failed / Blocked

---

## 1. Page-by-Page Audit Inventory

| # | Page / View | Initial Render | Typography & Spacing | Interactive Actions | Responsive Behavior | Empty / Error States | Status |
|---|---|:---:|:---:|:---:|:---:|:---:|:---:|
| 1 | **Architecture Overview** | `[x]` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| 2 | **Architecture Graph** | `[x]` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| 3 | **Dependency Explorer** | `[x]` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| 4 | **Contracts & Policies** | `[x]` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| 5 | **Violations & Diagnostics** | `[x]` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| 6 | **Test Impact Analysis** | `[x]` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| 7 | **Baselines & Drift** | `[x]` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| 8 | **Reports & Exports** | `[x]` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| 9 | **Architecture Health** | `[x]` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| 10 | **Remediation & Sync** | `[x]` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| 11 | **Project Settings** | `[x]` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |

---

## 2. Reusable Component Verification

| Component | Selector / Token | Dimensions & Alignment | Hover / Active States | Focus Visibility | Zero Badges Verified | Status |
|---|---|:---:|:---:|:---:|:---:|:---:|
| **Primary Button** | `.btn.btn-primary` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Secondary Button** | `.btn.btn-secondary` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Danger Button** | `.btn.btn-danger` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Text Input** | `.input` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Select Control** | `.select` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Data Table** | `.table` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Metric Card** | `.metric-card` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Content Panel** | `.panel` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Status Indicator** | `.status-indicator` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Status Dot** | `.status-dot` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Navigation Item** | `.nav-item` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Contextual Inspector** | `#inspector-panel` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Graph Node** | `.node-box` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Graph Edge** | `.edge-line` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Cluster Boundary** | `.cluster-boundary` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |
| **Mobile Drawer** | `.sidebar.mobile-open` | `[x]` | `[x]` | `[x]` | `[x]` | `[x] Passed` |

---

## 3. Interactive Controls Inventory

| View | Control ID / Label | Trigger Action | Expected Outcome | Actual Verified Outcome | Status |
|---|---|---|---|---|:---:|
| **Topbar** | `#btn-global-scan` | Click / Shortcut `R` | Triggers `POST /api/v1/scan?force=true` | Analysis runs, updates project store, refreshes view | `[x] Passed` |
| **Topbar** | `#btn-mobile-menu` | Click | Toggles `.mobile-open` drawer | Opens responsive sidebar navigation on mobile | `[x] Passed` |
| **Navigation** | `.nav-item[data-view]` | Click | Switches active view | Correct page view rendered, active class toggled | `[x] Passed` |
| **Architecture** | `#pkg-filter-select` | Change | Filters graph by package prefix | Renders sub-graph matching selected package | `[x] Passed` |
| **Architecture** | `#btn-fit-view` | Click | Resets SVG transform matrix | Centers and fits graph to viewport (`scale=1, tx=40, ty=40`) | `[x] Passed` |
| **Architecture** | `#btn-toggle-view-mode` | Click | Switches SVG canvas / Accessible table | Toggles between interactive SVG and accessible table | `[x] Passed` |
| **Architecture** | `#btn-toggle-cycles` | Click | Queries Tarjan SCC cycles | Alerts cycle count and highlights cyclic modules | `[x] Passed` |
| **Architecture** | `.node-group` | Click | Dispatches `onSelectModule(id)` | Updates Inspector panel with module coupling & Ca/Ce | `[x] Passed` |
| **Dependencies** | `#btn-inspect-dep` | Click / Enter | Queries `GET /api/v1/modules/{id}` | Loads direct imports and incoming dependents table | `[x] Passed` |
| **Dependencies** | `button.btn-secondary` | Click | Invokes `exploreModule(targetId)` | Navigates inspector to target imported module | `[x] Passed` |
| **Contracts** | `#btn-toggle-new-contract`| Click | Toggles `#new-contract-panel` | Reveals inline contract creation form | `[x] Passed` |
| **Contracts** | `#create-contract-form` | Submit | Sends `POST /api/v1/contracts` | Appends contract definition, closes form, reloads list | `[x] Passed` |
| **Contracts** | `button (Delete)` | Click | Sends `DELETE /api/v1/contracts/{name}` | Deletes contract after confirmation prompt | `[x] Passed` |
| **Contracts** | `#btn-run-check` | Click | Sends `POST /api/v1/check` | Evaluates contracts, alerts pass/fail summary | `[x] Passed` |
| **Violations** | `#btn-recheck` | Click | Re-runs `API.runCheck()` | Refreshes active violations list and dependency chains | `[x] Passed` |
| **Baselines** | `#btn-create-baseline` | Click | Sends `POST /api/v1/baseline` | Generates or updates `buttress.baseline.json` | `[x] Passed` |
| **Reports** | `a[download]` (SARIF) | Click | Downloads `buttress-report.sarif` | Streams valid OASIS SARIF 2.1.0 JSON file | `[x] Passed` |
| **Reports** | `a[download]` (JSON) | Click | Downloads `buttress-report.json` | Streams structured JSON evaluation summary | `[x] Passed` |
| **Reports** | `a[download]` (DOT) | Click | Downloads `buttress-graph.dot` | Streams valid Graphviz digraph syntax | `[x] Passed` |
| **Reports** | `a[download]` (Mermaid)| Click | Downloads `buttress-graph.mmd` | Streams valid Mermaid flowchart syntax | `[x] Passed` |
| **Remediation** | `#btn-apply-sync` | Click | Sends `POST /api/v1/sync/apply` | Updates module boundary configuration atomically | `[x] Passed` |

---

## 4. Responsive Viewport Matrix

| Device Class | Resolution | Layout Behavior | Overflow / Clipping | Usability Verification | Status |
|---|:---:|---|:---:|---|:---:|
| **Large Desktop** | 1920 × 1080 | Full 3-column (Sidebar, Workspace, Inspector) | None | Optimal high-density display | `[x] Passed` |
| **Standard Desktop**| 1440 × 900 | Full 3-column (Sidebar, Workspace, Inspector) | None | Standard developer workstation | `[x] Passed` |
| **Laptop** | 1366 × 768 | Full 3-column with auto scroll containers | None | Comfortable spacing, no horizontal scroll | `[x] Passed` |
| **Small Laptop** | 1280 × 720 | Full 3-column | None | Compact grid adaptation | `[x] Passed` |
| **Tablet Landscape**| 1024 × 768 | 2-column (Sidebar icons, Workspace) | None | Inspector collapses, sidebar compact | `[x] Passed` |
| **Tablet Portrait** | 768 × 1024 | 2-column (64px icon sidebar, Workspace) | None | Compact navigation, spacious canvas | `[x] Passed` |
| **Large Mobile** | 430 × 932 | 1-column with slide-over drawer | None | Hamburger menu, full view switching | `[x] Passed` |
| **Standard Mobile** | 390 × 844 | 1-column with slide-over drawer | None | Metric cards stack cleanly | `[x] Passed` |
| **Small Mobile** | 320 × 568 | 1-column with slide-over drawer | None | Tables scroll horizontally within panels | `[x] Passed` |

---

## 5. Visual Standards Compliance

- `[x]` **Strict Light Theme Only:** `#FFFFFF` canvas, `#FAFAFA` panels, `#09090B` primary text. No unwanted dark sections or neon accents.
- `[x]` **Strict Zero Badges Constraint:** Verified 100% absence of status badges, pills, or decorative badges across HTML, CSS, and JS controllers.
- `[x]` **Typographic Scale:** Strict Inter font hierarchy with JetBrains Mono for all module paths, package names, and technical identifiers.
- `[x]` **Spacing Grid:** Multiples of 4px (`--space-1` through `--space-6`) consistently applied across all panels and tables.

