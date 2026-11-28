/**
 * Architecture View — Interactive Clustered SVG Dependency Graph, Filters, Accessible Table Toggle & Module Details.
 */
import { API } from "../core/api.js";
import { store } from "../core/state.js";
import { emptyStateHtml, escapeHtml } from "../core/dom.js";
import { computeClusteredLayout } from "../graph/layout.js";
import { renderGraphSvg } from "../graph/renderer.js";
import { GraphCanvasController } from "../graph/canvas.js";
import { renderAccessibleGraphTable } from "../graph/table_fallback.js";

export async function renderArchitecture(container, { isStale }) {
  container.innerHTML = `
    <div class="page-header-bar">
      <div>
        <h1 class="page-title">Architecture Graph</h1>
        <p class="page-subtitle">Package-clustered dependency topology, hubs, and circular dependency rings.</p>
      </div>
      <div class="page-actions">
        <select id="pkg-filter-select" class="select select-sm" aria-label="Filter by package">
          <option value="all">All Packages</option>
        </select>
        <input id="arch-search-input" class="input input-sm mono" type="search" placeholder="Highlight module…" aria-label="Filter graph nodes" style="width: 170px;">
        <button id="btn-toggle-cycles" class="btn btn-secondary btn-sm" type="button" aria-pressed="false">Cycles Only</button>
        <button id="btn-toggle-view-mode" class="btn btn-secondary btn-sm" type="button">Table View</button>
      </div>
    </div>

    <div class="arch-workbench" id="arch-workbench">
      <div class="graph-stage">
        <div class="graph-toolbar">
          <span class="panel-meta mono" id="arch-graph-summary">Loading graph…</span>
          <div style="display:flex; gap:6px;">
            <button id="btn-zoom-out" class="btn btn-secondary btn-sm" type="button" aria-label="Zoom out">-</button>
            <button id="btn-fit-view" class="btn btn-secondary btn-sm" type="button">Fit View</button>
            <button id="btn-zoom-in" class="btn btn-secondary btn-sm" type="button" aria-label="Zoom in">+</button>
          </div>
        </div>

        <div id="graph-canvas-wrap" class="graph-canvas-wrap">
          <svg id="main-graph-svg" class="graph-svg" aria-label="Module dependency graph"></svg>
          <div class="graph-legend-float" aria-hidden="true">
            <span class="legend-item"><span class="legend-swatch" style="background:#171717;"></span>Hub</span>
            <span class="legend-item"><span class="legend-swatch" style="background:#FFFFFF; border:1.5px solid #888884;"></span>Module</span>
            <span class="legend-item"><span class="legend-swatch" style="background:#FFFFFF; border:2px solid #DC2626;"></span>Cycle</span>
          </div>
        </div>

        <div id="accessible-table-view" style="display:none; flex:1; overflow:auto;"></div>
      </div>

      <aside class="arch-details-drawer" id="arch-node-details" aria-label="Selected module details">
        <div class="panel-header">
          <span class="panel-title">Module Details</span>
          <span class="panel-meta">Inspector</span>
        </div>
        <div class="panel-body" id="arch-details-body">
          ${emptyStateHtml("No Module Selected", "Click any node in the graph or table to inspect its coupling metrics, imports, and dependents.")}
        </div>
      </aside>
    </div>
  `;

  let rawGraph = await store.ensureGraph();
  if (isStale()) return;

  const pkgSelect = document.getElementById("pkg-filter-select");
  const searchInput = document.getElementById("arch-search-input");
  const cyclesBtn = document.getElementById("btn-toggle-cycles");
  const viewModeBtn = document.getElementById("btn-toggle-view-mode");
  const canvasWrap = document.getElementById("graph-canvas-wrap");
  const svgEl = document.getElementById("main-graph-svg");
  const tableViewEl = document.getElementById("accessible-table-view");
  const detailsBody = document.getElementById("arch-details-body");
  const summaryEl = document.getElementById("arch-graph-summary");

  const packages = Array.from(new Set((rawGraph.nodes || []).map((n) => n.package))).sort();
  pkgSelect.innerHTML = `<option value="all">All Packages (${packages.length})</option>` +
    packages.map((p) => `<option value="${escapeHtml(p)}">${escapeHtml(p)}</option>`).join("");

  let cyclesOnly = false;
  let tableMode = false;
  let controller = null;
  let selectedId = store.get().selectedModule;

  async function selectNode(modId) {
    selectedId = modId;
    store.set({ selectedModule: modId });
    if (controller) controller.highlightNeighborhood(modId);
    detailsBody.innerHTML = `<div class="text-muted">Loading module telemetry…</div>`;

    try {
      const mod = await API.getModule(modId);
      if (isStale()) return;
      detailsBody.innerHTML = `
        <div style="display:flex; flex-direction:column; gap:12px;">
          <div>
            <div class="mono text-strong" style="font-size:13px; font-weight:600; word-break:break-all;">${escapeHtml(mod.module_id)}</div>
            <div class="mono text-muted" style="font-size:11px; margin-top:2px; word-break:break-all;">${escapeHtml(mod.file_path || "Virtual module")}</div>
          </div>

          <div class="kv-list">
            <div class="kv-row"><span class="kv-key">Package</span><span class="kv-val mono">${escapeHtml(mod.package)}</span></div>
            <div class="kv-row"><span class="kv-key">Afferent (Ca)</span><span class="kv-val mono">${mod.afferent_ca}</span></div>
            <div class="kv-row"><span class="kv-key">Efferent (Ce)</span><span class="kv-val mono">${mod.efferent_ce}</span></div>
            <div class="kv-row"><span class="kv-key">Instability (I)</span><span class="kv-val mono">${Number(mod.instability).toFixed(2)}</span></div>
            <div class="kv-row">
              <span class="kv-key">Cycle Status</span>
              <span class="kv-val">${mod.in_cycle ? `<span class="text-err">In Cycle</span>` : `<span class="text-pass">Acyclic</span>`}</span>
            </div>
          </div>

          <div>
            <div style="font-size:11px; font-weight:600; text-transform:uppercase; color:var(--text-muted); margin-bottom:4px;">Direct Imports (${mod.direct_imports.length})</div>
            <div style="max-height:110px; overflow-y:auto; font-size:11.5px;" class="mono text-secondary">
              ${mod.direct_imports.length ? mod.direct_imports.map((d) => `<div class="truncate">${escapeHtml(d)}</div>`).join("") : "(none)"}
            </div>
          </div>

          <div>
            <div style="font-size:11px; font-weight:600; text-transform:uppercase; color:var(--text-muted); margin-bottom:4px;">Direct Dependents (${mod.direct_dependents.length})</div>
            <div style="max-height:110px; overflow-y:auto; font-size:11.5px;" class="mono text-secondary">
              ${mod.direct_dependents.length ? mod.direct_dependents.map((d) => `<div class="truncate">${escapeHtml(d)}</div>`).join("") : "(none)"}
            </div>
          </div>

          <div style="display:flex; flex-direction:column; gap:6px; padding-top:6px;">
            <button id="btn-drawer-open-inspector" class="btn btn-primary btn-sm" type="button">Open in Module Inspector</button>
            <button id="btn-drawer-open-deps" class="btn btn-secondary btn-sm" type="button">Trace Dependencies</button>
          </div>
        </div>
      `;
      document.getElementById("btn-drawer-open-inspector")?.addEventListener("click", () => {
        store.navigate("inspector", { moduleId: mod.module_id });
      });
      document.getElementById("btn-drawer-open-deps")?.addEventListener("click", () => {
        store.navigate("dependencies", { moduleId: mod.module_id });
      });
    } catch (err) {
      detailsBody.innerHTML = `<div class="text-err">${escapeHtml(err.message)}</div>`;
    }
  }

  function applyFilterAndRender() {
    const pkg = pkgSelect.value;
    const query = searchInput.value.trim().toLowerCase();

    let filteredNodes = rawGraph.nodes || [];
    if (pkg !== "all") filteredNodes = filteredNodes.filter((n) => n.package === pkg);
    if (cyclesOnly) filteredNodes = filteredNodes.filter((n) => n.in_cycle);
    if (query) filteredNodes = filteredNodes.filter((n) => n.id.toLowerCase().includes(query));

    const allowedIds = new Set(filteredNodes.map((n) => n.id));
    const filteredEdges = (rawGraph.edges || []).filter((e) => allowedIds.has(e.source) && allowedIds.has(e.target));

    summaryEl.textContent = `${filteredNodes.length} modules · ${filteredEdges.length} edges · ${(rawGraph.cycles || []).length} cycles`;

    const filteredGraph = { nodes: filteredNodes, edges: filteredEdges, cycles: rawGraph.cycles || [] };
    const layout = computeClusteredLayout(filteredGraph);
    renderGraphSvg(svgEl, layout, { selectedId, interactive: true });
    controller = new GraphCanvasController(canvasWrap, svgEl, layout, { onSelectNode: selectNode });
    if (selectedId && allowedIds.has(selectedId)) {
      controller.highlightNeighborhood(selectedId);
    }

    renderAccessibleGraphTable(tableViewEl, filteredNodes, selectNode);
  }

  pkgSelect.addEventListener("change", applyFilterAndRender);
  searchInput.addEventListener("input", applyFilterAndRender);

  cyclesBtn.addEventListener("click", () => {
    cyclesOnly = !cyclesOnly;
    cyclesBtn.setAttribute("aria-pressed", String(cyclesOnly));
    cyclesBtn.className = cyclesOnly ? "btn btn-primary btn-sm" : "btn btn-secondary btn-sm";
    applyFilterAndRender();
  });

  viewModeBtn.addEventListener("click", () => {
    tableMode = !tableMode;
    canvasWrap.style.display = tableMode ? "none" : "block";
    tableViewEl.style.display = tableMode ? "block" : "none";
    viewModeBtn.textContent = tableMode ? "Graph View" : "Table View";
  });

  document.getElementById("btn-zoom-in").addEventListener("click", () => controller?.zoomBy(1.2));
  document.getElementById("btn-zoom-out").addEventListener("click", () => controller?.zoomBy(0.82));
  document.getElementById("btn-fit-view").addEventListener("click", () => controller?.fitToView());

  applyFilterAndRender();
  if (selectedId && (rawGraph.nodes || []).some((n) => n.id === selectedId)) {
    selectNode(selectedId);
  }
}
