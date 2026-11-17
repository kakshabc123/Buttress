# Buttress — Stage 2 Design System Specification

**Product:** Buttress  
**Scope:** Visual Identity, Design Tokens, Components, Graph Conventions & Responsive Standards  
**Theme:** Light Theme Only (Strict)  
**Status:** Canonical Design Standard  

---

## 1. Visual Identity & Design Principles

The Buttress visual identity is **minimalist, technical, and deliberate**. It merges the clarity of modern developer platforms (Linear, GitHub, Raycast) with the analytical rigor of enterprise architecture tools.

### Core Principles
1. **Light Theme Exclusively:**  
   Clean white and warm-white surfaces provide optimal legibility for intricate dependency graphs, dense tables, and architectural diagrams.
2. **Strict Prohibition of Badges:**  
   **No badges anywhere.** Status, severity, and states are communicated using typography (weight, casing), subtle dot indicators, Lucide icons, and clean border accents.
3. **Information Density with Generous Spacing:**  
   High signal-to-noise ratio. Avoid ornamental cards and unnecessary nested containers.
4. **Typographic Hierarchy & Monospace Precision:**  
   Technical identifiers, paths, module IDs, and metrics are always formatted in tabular monospace.
5. **Restrained Semantic Color:**  
   Color is reserved for meaning (error, warning, pass, selected) rather than decoration.

---

## 2. Color Palette & Semantic Tokens

All colors are defined as CSS custom properties (`tokens.css`).

### 2.1 Surfaces & Backgrounds
| Token | Hex Value | Semantic Usage |
|---|---|---|
| `--color-surface-bg` | `#FFFFFF` | Primary viewport and canvas background |
| `--color-surface-panel` | `#FAFAFA` | Secondary sidebars, top bars, and table headers |
| `--color-surface-subtle` | `#F4F4F5` | Hover backgrounds, input backgrounds, active rows |
| `--color-surface-selected`| `#EFF6FF` | Selected module or active item highlight |

### 2.2 Borders & Dividers
| Token | Hex Value | Semantic Usage |
|---|---|---|
| `--color-border-subtle` | `#F4F4F5` | Internal row dividers, faint separators |
| `--color-border-default`| `#E4E4E7` | Primary panel borders, input borders, table borders |
| `--color-border-hover` | `#D4D4D8` | Interactive hover states |
| `--color-border-focus` | `#18181B` | Keyboard focus ring |

### 2.3 Text & Typography
| Token | Hex Value | Semantic Usage |
|---|---|---|
| `--color-text-primary` | `#09090B` | Headings, primary labels, values, module names |
| `--color-text-secondary`| `#52525B` | Descriptions, supporting body copy, table cells |
| `--color-text-muted` | `#71717A` | Metadata, timestamps, shortcuts, subtle counts |
| `--color-text-tertiary` | `#A1A1AA` | Placeholder text, disabled labels |

### 2.4 Semantic & Status Indicators (No Badges)
| State | Text Color | Dot / Accent Color | Soft Tint Background |
|---|---|---|---|
| **Pass / Success** | `#16A34A` | `#22C55E` | `#F0FDF4` |
| **Warning / Drift** | `#D97706` | `#F59E0B` | `#FFFBEB` |
| **Violation / Error**| `#DC2626` | `#EF4444` | `#FEF2F2` |
| **Active / Focus** | `#2563EB` | `#3B82F6` | `#EFF6FF` |
| **Neutral / Info** | `#52525B` | `#71717A` | `#F4F4F5` |

---

## 3. Typography Scale & Fonts

### 3.1 Font Families
- **Primary UI Font:**  
  `Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif`
- **Monospaced Technical Font:**  
  `"JetBrains Mono", "SFMono-Regular", "Cascadia Code", Menlo, Consolas, monospace`

### 3.2 Type Scale
| Role | Size | Line Height | Weight | Font Family |
|---|---|---|---|---|
| **Display Title** | 20px (`1.25rem`) | 28px | 600 (Semibold) | UI Font |
| **Section Heading** | 16px (`1.0rem`) | 24px | 600 (Semibold) | UI Font |
| **Subheading** | 14px (`0.875rem`) | 20px | 500 (Medium) | UI Font |
| **Body Text** | 13px (`0.8125rem`) | 20px | 400 (Regular) | UI Font |
| **Small / Metadata**| 12px (`0.75rem`) | 16px | 400 (Regular) | UI Font |
| **Micro / Subtext** | 11px (`0.6875rem`) | 14px | 400 (Regular) | UI Font |
| **Technical Code** | 12px (`0.75rem`) | 18px | 400 / 500 | Monospace, Tabular |
| **Large Metric** | 24px (`1.5rem`) | 32px | 600 (Semibold) | Monospace, Tabular |

---

## 4. Spacing, Layout & Grid System

All spacing is based on a strict 4px grid.

| Token | Pixels | Usage |
|---|---|---|
| `--space-1` | 4px | Tight inner spacing, icon-to-text gap |
| `--space-2` | 8px | Button padding, list item vertical padding |
| `--space-3` | 12px | Compact gaps, input padding |
| `--space-4` | 16px | Standard component padding, card padding |
| `--space-5` | 20px | Panel padding, section spacing |
| `--space-6` | 24px | Major page margins, header height offsets |
| `--space-8` | 32px | Major section breaks |
| `--space-10` | 40px | Empty state vertical padding, hero spacing |
| `--space-12` | 48px | Broad layout separation |

### 4.1 Semantic Spacing Tokens
- `--space-page-p`: Page padding (`24px` desktop, `20px` tablet, `12px` mobile).
- `--space-page-gap`: Primary vertical section gap (`24px` desktop, `20px` tablet, `16px` mobile).
- `--space-card-p`: Metric and card internal padding (`16px`).
- `--space-card-gap`: Grid gap between cards (`16px`).
- `--space-panel-header-py` / `px`: Panel header padding (`12px` vertical, `16px` horizontal).
- `--space-table-cell-py` / `px`: Table cell padding (`8px` vertical, `12px` horizontal).
- `--space-form-gap`: Gap between form rows and controls (`12px`).
- `--space-toolbar-gap`: Gap between toolbar items (`8px`).
- `--space-empty-py`: Vertical padding for empty states (`40px`).

### Layout Dimensions
- **Sidebar Width:** 240px (Desktop), Collapsible to 56px (Compact/Tablet), Off-canvas drawer (Mobile).
- **Topbar Height:** 52px.
- **Inspector Panel Width:** 340px (Desktop right pane), full width overlay on mobile.
- **Content Area:** Flexible, scrollable, max-width 1600px with centered fluid distribution.

---

## 5. UI Components

### 5.1 Buttons
- **Primary:** Dark solid (`#09090B`), white text, subtle hover (`#27272A`), active click compression.
- **Secondary / Outline:** White surface, border `#E4E4E7`, text `#09090B`, hover `#F4F4F5`.
- **Ghost:** Transparent background, text `#52525B`, hover `#F4F4F5`, text hover `#09090B`.
- **Destructive:** White surface, border `#FECACA`, text `#DC2626`, hover `#FEF2F2`.

### 5.2 Inputs & Selects
- Clean 1px border `#E4E4E7`, rounded 4px, background `#FFFFFF`. Focus ring: 1.5px solid `#18181B` with 0 offset. No floating labels.

### 5.3 Tables
- Table header: `#FAFAFA`, text `#52525B`, 12px uppercase semibold, subtle bottom border `#E4E4E7`.
- Rows: 1px border-bottom `#F4F4F5`, padding 8px 12px, hover background `#FAFAFA`.

### 5.4 Status Representation (No Badges)
```html
<!-- Example: Allowed Status Display -->
<span class="status-indicator pass">
  <span class="status-dot"></span>
  <span class="status-label">Clean</span>
</span>

<span class="status-indicator error">
  <span class="status-dot"></span>
  <span class="status-label">Violation</span>
</span>
```

---

## 6. Graph Visualization Conventions

### 6.1 Nodes
- **Package Group / Cluster:** Light gray dashed boundary (`#E4E4E7`), background `rgba(244, 244, 245, 0.4)`, bold package header label.
- **Module Node:**
  - Standard Module: Rectangle with subtle 4px radius, white background, 1px border `#D4D4D8`, text `#09090B` in monospace.
  - Selected Module: 2px solid `#2563EB`, background `#EFF6FF`, prominent drop elevation.
  - Involved in Violation: 1.5px solid `#DC2626`, text `#DC2626`.
  - Involved in Cycle: 1.5px solid `#D97706`, text `#D97706`.

### 6.2 Edges & Arrows
- **Direct Import Edge:** Solid line, stroke `#A1A1AA`, arrow marker `#71717A`.
- **Highlighted / Active Edge:** Solid line 2px, stroke `#2563EB`, arrow `#2563EB`.
- **Violating Edge:** Dashed red line 2px, stroke `#DC2626`, arrow `#DC2626`.
- **Cyclic Edge:** Amber line 2px, stroke `#D97706`.

---

## 7. Responsive Breakpoints

1. **Desktop (`>= 1024px`):**  
   Full three-column view: Sidebar (240px) + Main Interactive Workspace + Contextual Inspector (340px).
2. **Tablet (`640px – 1023px`):**  
   Sidebar collapses to icon-only rail (56px). Inspector panel becomes an expandable bottom or slide-over sheet.
3. **Mobile (`< 640px`):**  
   Header with mobile menu hamburger. Full-width single-column layout. Graph canvas with touch pan-and-pinch-zoom controls. Alternative accessible list view readily accessible via tab toggle.

