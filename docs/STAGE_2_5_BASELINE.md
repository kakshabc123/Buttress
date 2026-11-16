# Buttress Stage 2.5 — UI Consistency, Completeness & Verification Baseline

**Project:** Buttress — Python Architecture Analysis & Enforcement Platform  
**Target Release:** `v0.2.0a1` / `v0.2.0`  
**Starting Commit:** `0b53edcd6350ed0b91717f7285c22f029054a7ae`  
**Branch:** `main`  
**Date:** 2026-11-16  
**Auditor:** Independent Principal Architecture & Frontend Engineering Team  

---

## 1. Starting System Status & Verification

Prior to modifying any frontend code, the starting state of the repository was audited:
- **Git HEAD Commit:** `0b53edc` (`test(benchmark): adjust cold scan threshold for virtualized Windows runners`)
- **Remote Tracking:** `origin/main` in sync, working tree clean.
- **CI Matrix:** 8/8 matrix jobs green on GitHub Actions (Run `43917842349`).
- **Local Test Suite:** 290/290 tests passing green in 62.09s (`pytest`).
- **Initial Visual Screenshots:** 33 screenshots preserved in `docs/audit-evidence/stage-2-5/before/`.

---

## 2. Frontend Architecture & Component Inventory

### 2.1 Architecture
Buttress Stage 2 is built as a zero-dependency, desktop-first Single Page Application (SPA) served by Python's built-in `http.server` backend. The frontend architecture consists of:
- **Entry Point:** `src/buttress/server/static/index.html`
- **State Store:** `src/buttress/server/static/js/state.js` (lightweight reactive pub-sub store)
- **API Client:** `src/buttress/server/static/js/api.js` (REST client communicating with `/api/v1/*`)
- **App Coordinator:** `src/buttress/server/static/js/app.js` (hash-based routing, keyboard shortcuts, DOM lifecycle)
- **Graph Subsystem:** `src/buttress/server/static/js/graph/` (`canvas.js`, `layout.js`, `renderer.js`, `inspector.js`)
- **Views (11):** `src/buttress/server/static/js/views/*.js`

### 2.2 Component Inventory
- **Layout Shell:** Topbar (`.topbar`, 52px), collapsible left sidebar (`.sidebar`, 240px desktop / 64px tablet / drawer mobile), center workspace (`.workspace`), and right inspector panel (`.inspector`, 340px).
- **Page Headers:** `.page-header`, `.page-title` (20px, semi-bold), `.page-description` (13px, secondary).
- **Metric Cards:** `.metric-grid`, `.metric-card`, `.metric-label`, `.metric-value`, `.metric-subtext`.
- **Panels:** `.panel`, `.panel-header`.
- **Tables:** `.table`, `.table th`, `.table td`, hover rows.
- **Buttons:** `.btn`, `.btn-primary`, `.btn-secondary`, `.btn-danger`.
- **Form Controls:** `.input`, `.select`.
- **Status Indicators:** `.status-indicator`, `.status-dot` (pass, warn, err, neutral). **Strictly zero badge pills.**
- **Graph Canvas & Accessible Alternate:** Interactive SVG canvas with zoom/pan and accessible WCAG 2.2 AA table toggle.

---

## 3. Design Tokens & Spacing Scale (Current)

Currently defined in `src/buttress/server/static/css/tokens.css`:

```css
:root {
  /* Surfaces & Backgrounds */
  --color-surface-bg: #FFFFFF;
  --color-surface-panel: #FAFAFA;
  --color-surface-subtle: #F4F4F5;
  --color-surface-selected: #EFF6FF;

  /* Borders & Dividers */
  --color-border-subtle: #F4F4F5;
  --color-border-default: #E4E4E7;
  --color-border-hover: #D4D4D8;
  --color-border-focus: #18181B;

  /* Text & Typography */
  --color-text-primary: #09090B;
  --color-text-secondary: #52525B;
  --color-text-muted: #71717A;
  --color-text-tertiary: #A1A1AA;

  /* Semantic Colors (NO BADGES) */
  --color-pass: #16A34A;
  --color-pass-bg: #F0FDF4;
  --color-warn: #D97706;
  --color-warn-bg: #FFFBEB;
  --color-err: #DC2626;
  --color-err-bg: #FEF2F2;
  --color-accent: #2563EB;
  --color-accent-subtle: #EFF6FF;

  /* 4px Spacing Grid */
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-5: 20px;
  --space-6: 24px;
  --space-8: 32px;
}
```

---

## 4. Page Inventory (All 11 Views)

| View Index | View Name | Route Key | API Dependency | Primary Purpose |
| :--- | :--- | :--- | :--- | :--- |
| **View 1** | Overview | `overview` | `GET /api/v1/project`, `POST /api/v1/check` | Executive summary, discovery metrics, package inventory, structural integrity. |
| **View 2** | Architecture Graph | `architecture` | `GET /api/v1/graph`, `GET /api/v1/cycles` | Interactive dependency graph with clustering and accessible table toggle. |
| **View 3** | Dependency Explorer | `dependencies` | `GET /api/v1/modules/{id}` | In-depth module inspection, incoming dependents, outgoing imports. |
| **View 4** | Contracts Manager | `contracts` | `GET/POST/DELETE /api/v1/contracts`, `POST /api/v1/check` | CRUD management of layer, forbidden, independence, and protected policies. |
| **View 5** | Violations Diagnostics | `violations` | `POST /api/v1/check`, `GET /api/v1/violations/{id}` | Boundary breaches, import chains, severity, remediation guidance. |
| **View 6** | Baselines & Drift | `baselines` | `GET/POST /api/v1/baseline`, `GET /api/v1/baseline/diff` | Grandfathered architectural debt and newly introduced drift detection. |
| **View 7** | Test Impact Explorer | `impact` / `test_impact` | `GET /api/v1/test-impact` | Git diff analysis to identify impacted test suites via transitive dependencies. |
| **View 8** | Reports & Exports | `reports` | `GET /api/v1/reports/export` | Download OASIS SARIF 2.1.0, JSON, DOT, and Mermaid reports. |
| **View 9** | Architecture Health | `health` | `GET /api/v1/health` | Robert C. Martin instability index ($I$), Tarjan SCC cycle density, coupling metrics. |
| **View 10** | Guided Remediation | `remediation` | `GET /api/v1/sync/preview`, `POST /api/v1/sync/apply` | Automatic dependency synchronization with `buttress.toml`. |
| **View 11** | Project Settings | `settings` | `GET /api/v1/project` | 5-level configuration precedence hierarchy and active configuration parameters. |

---

## 5. Audit Findings & Refinement Targets

### 5.1 Spacing System Inconsistencies
- **Token Gaps:** Spacing scale stopped at `--space-8` (32px). Large section gaps and empty state paddings (40px, 48px) were written with hardcoded pixel values (`padding: 40px`).
- **Semantic Spacing Variables Missing:** Lack of semantic variables (`--space-page-p`, `--space-card-p`, `--space-section-gap`, `--space-table-cell-y`, `--space-table-cell-x`) caused disparate margin and padding patterns across views.

### 5.2 Missing Utility Styles & Broken Stacking
- **Missing Tailwind-like Utilities:** JavaScript view templates referenced utility classes that were never defined in CSS:
  - Vertical stacking: `.space-y-1`, `.space-y-2`, `.space-y-4`
  - Grid & flexbox: `.grid`, `.grid-cols-2`, `.gap-2`, `.flex`, `.items-center`, `.justify-between`
  - Sizing & overflow: `.w-full`, `.text-center`, `.break-all`, `.max-h-36`, `.overflow-y-auto`
  - Borders & padding: `.border`, `.border-t`, `.pt-1`, `.pt-3`, `.p-2`, `.mb-1`, `.mb-2`, `.mt-0.5`, `.mt-1`, `.mt-2`
  - Typography: `.text-xs`, `.text-sm`, `.text-lg`, `.text-[10px]`, `.text-[11px]`, `.font-medium`, `.font-semibold`, `.uppercase`
  - Colors: `.text-[#09090B]`, `.text-[#52525B]`, `.text-[#71717A]`, `.text-[#DC2626]`, `.text-[#16A34A]`, `.bg-[#FFFFFF]`
- **Visual Impact:** Without these CSS rules, multi-panel containers in views 4, 5, 6, 7, 9 lacked vertical margins between panels; the inspector's coupling metric grid collapsed into stacked full-width blocks; and export buttons in View 8 did not expand to full card width.

### 5.3 Page Layout & Component Standardization Needs
- **Toolbar & Page Header Layout:** View 2 (Architecture Graph) used custom negative margins (`margin: -24px -24px 0 -24px`) to stretch the toolbar, while other views kept content inside the standard container. Standardizing toolbar layout classes will eliminate magic negative margins.
- **Button Sizing Classes:** Small action buttons (e.g., in table rows or modal headers) used inline styles (`padding: 2px 8px; font-size: 11px;`) instead of standardized `.btn-sm` classes.
- **Form Controls:** Inputs and selects in Contracts form lacked standardized label wrappers and spacing classes.
- **Table Padding & Vertical Rhythm:** Table padding was 8px 12px; ensuring consistent line-heights, monospace styling for module names, and uniform status dot alignment.

---

## 6. Next Steps for Stage 2.5 Execution

1. **Standardize Design Tokens & CSS Utilities (`tokens.css`, `components.css`, `layout.css`):**
   - Add complete 4px-based spacing scale: `--space-1` (4px), `--space-2` (8px), `--space-3` (12px), `--space-4` (16px), `--space-5` (20px), `--space-6` (24px), `--space-8` (32px), `--space-10` (40px), `--space-12` (48px).
   - Implement semantic layout tokens and essential structural utilities (`.space-y-*`, `.grid-cols-2`, `.btn-sm`, `.w-full`, text size / color utilities).
2. **Refine All 11 Views for Layout & Component Consistency:**
   - Standardize page headers, metric cards, panels, forms, tables, and empty states.
   - Replace arbitrary inline styles with standardized classes.
3. **Conduct Comprehensive Feature Traceability Audit:**
   - Generate `docs/STAGE_2_5_FEATURE_TRACEABILITY.md` tracing Core, CLI, Backend, Frontend, and Distribution.
4. **Execute Real Browser Playwright Automation & Responsive Verification:**
   - Test all 11 views across 7 exact viewports (1920×1080 down to 320×568).
   - Capture 33 after-refinement screenshots in `docs/audit-evidence/stage-2-5/after/`.
   - Test every interactive element (buttons, filters, search, modal, drawer, exports).
5. **Full Regression Test Run & CI Verification:**
   - Execute all 290+ tests, verify 100% green build, commit cleanly, push, and watch GitHub Actions CI.

