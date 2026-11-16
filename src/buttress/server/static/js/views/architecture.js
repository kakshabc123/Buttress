/**
 * Architecture Graph View Controller
 * Features an interactive SVG canvas and a WCAG 2.2 AA compliant accessible table alternative.
 */
import { API } from "../api.js";
import { store } from "../state.js";
import { GraphCanvas } from "../graph/canvas.js";
import { computeGraphLayout } from "../graph/layout.js";
import { renderGraphToSvg } from "../graph/renderer.js";

let graphCanvasInstance = null;
let currentLayout = null;
let currentGraphData = null;
let isTableView = false;

export async function renderArchitecture(container, onSelectModule) {
  const project = store.get("project");
  if (!project) return;

  container.innerHTML = `
    <!-- Graph View Toolbar -->
    <div style="height: 44px; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid var(--color-border-default); background-color: var(--color-surface-panel); padding: 0 var(--space-4); margin: calc(-1 * var(--space-page-p)) calc(-1 * var(--space-page-p)) 0 calc(-1 * var(--space-page-p)); font-size: 12px; flex-wrap: wrap; gap: var(--space-2);">
      <div style="display: flex; align-items: center; gap: var(--space-3);">
        <label for="pkg-filter-select" style="color: var(--color-text-muted); font-weight: 500;">Filter Package:</label>
        <select id="pkg-filter-select" class="select" aria-label="Filter graph by package namespace">
          <option value="all">All Packages (${project.total_modules} modules)</option>
          ${project.packages.map(p => `<option value="${p}">${p}</option>`).join("")}
        </select>
      </div>
      <div style="display: flex; align-items: center; gap: var(--space-2);">
        <button id="btn-toggle-view-mode" class="btn btn-secondary" aria-label="Toggle between visual graph and accessible table view">Accessible Table</button>
        <button id="btn-fit-view" class="btn btn-secondary" aria-label="Fit graph to canvas view">Fit to View</button>
        <button id="btn-toggle-cycles" class="btn btn-secondary" aria-label="Highlight circular dependencies">Highlight Cycles</button>
      </div>
    </div>

    <!-- Visual Graph Viewport -->
    <div class="graph-viewport" id="graph-viewport" style="flex: 1; min-height: 540px; margin: 0 calc(-1 * var(--space-page-p)) calc(-1 * var(--space-page-p)) calc(-1 * var(--space-page-p));">
      <svg id="main-graph-svg" class="graph-svg" xmlns="http://www.w3.org/2000/svg" role="img" aria-label="Interactive architecture dependency graph">
        <defs>
          <marker id="arrow" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#71717A" />
          </marker>
          <marker id="arrow-selected" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
            <path d="M 0 1.5 L 8 5 L 0 8.5 z" fill="#2563EB" />
          </marker>
        </defs>
        <g id="svg-graph-root" transform="translate(40, 40) scale(1)"></g>
      </svg>

      <!-- Graph Legend (NO BADGES) -->
      <div class="graph-legend" aria-label="Graph conventions legend">
        <div style="font-size: 10px; font-weight: 600; text-transform: uppercase; color: var(--color-text-muted);">Legend</div>
        <div style="display: flex; align-items: center; gap: 8px;">
          <span style="width: 12px; height: 2px; background-color: var(--color-accent);"></span>
          <span>Selected Dependency</span>
        </div>
        <div style="display: flex; align-items: center; gap: 8px;">
          <span style="width: 12px; height: 2px; background-color: #A1A1AA;"></span>
          <span style="color: var(--color-text-secondary);">Direct Static Import</span>
        </div>
        <div style="display: flex; align-items: center; gap: 8px;">
          <span style="width: 12px; height: 2px; border-bottom: 2px dashed var(--color-err);"></span>
          <span style="color: var(--color-err);">Contract Violation</span>
        </div>
        <div style="display: flex; align-items: center; gap: 8px;">
          <span style="width: 12px; height: 2px; background-color: var(--color-warn);"></span>
          <span style="color: var(--color-warn);">Circular Cycle (Tarjan SCC)</span>
        </div>
      </div>
    </div>

    <!-- Accessible Structured Table View (Hidden by default) -->
    <div id="accessible-table-view" class="panel" style="display: none; margin: 16px 0;">
      <div class="panel-header">
        <span>Architectural Structure Table (Accessible Representation)</span>
        <span class="mono text-[11px] font-normal" id="accessible-table-count">...</span>
      </div>
      <table class="table" aria-label="Module dependency and instability metrics table">
        <thead>
          <tr>
            <th scope="col">Module Identifier</th>
            <th scope="col">Package</th>
            <th scope="col">Afferent (Ca)</th>
            <th scope="col">Efferent (Ce)</th>
            <th scope="col">Instability (I)</th>
            <th scope="col">Cycle Status</th>
            <th scope="col">Action</th>
          </tr>
        </thead>
        <tbody id="accessible-table-body">
        </tbody>
      </table>
    </div>
  `;

  const svg = document.getElementById("main-graph-svg");
  const root = document.getElementById("svg-graph-root");
  const graphViewport = document.getElementById("graph-viewport");
  const tableView = document.getElementById("accessible-table-view");
  const btnToggleView = document.getElementById("btn-toggle-view-mode");

  graphCanvasInstance = new GraphCanvas(svg, root);

  document.getElementById("btn-fit-view").addEventListener("click", () => {
    if (graphCanvasInstance) graphCanvasInstance.fitView();
  });

  btnToggleView.addEventListener("click", () => {
    isTableView = !isTableView;
    if (isTableView) {
      graphViewport.style.display = "none";
      tableView.style.display = "flex";
      btnToggleView.textContent = "Visual Canvas View";
      renderAccessibleTable(onSelectModule);
    } else {
      graphViewport.style.display = "flex";
      tableView.style.display = "none";
      btnToggleView.textContent = "Accessible Table";
    }
  });

  document.getElementById("btn-toggle-cycles").addEventListener("click", async () => {
    const cycleData = await API.getCycles();
    if (cycleData.count === 0) {
      alert("Tarjan SCC Cycle Detection: Zero circular dependencies exist in the project.");
    } else {
      alert(`Tarjan SCC Cycle Detection: Detected ${cycleData.count} circular dependency chain(s). Check highlighted cycles in the graph.`);
    }
  });

  const selectPkg = document.getElementById("pkg-filter-select");
  selectPkg.addEventListener("change", async (e) => {
    await loadAndRenderGraph(root, e.target.value, onSelectModule);
    if (isTableView) renderAccessibleTable(onSelectModule);
  });

  await loadAndRenderGraph(root, "all", onSelectModule);
}

async function loadAndRenderGraph(root, pkgFilter, onSelectModule) {
  currentGraphData = await API.getGraph(pkgFilter !== "all" ? { package: pkgFilter } : {});
  currentLayout = computeGraphLayout(currentGraphData.nodes, currentGraphData.edges);

  renderGraphToSvg(root, currentLayout, (moduleId) => {
    onSelectModule(moduleId);
    renderGraphToSvg(root, currentLayout, onSelectModule, moduleId);
  });
}

function renderAccessibleTable(onSelectModule) {
  if (!currentGraphData || !currentGraphData.nodes) return;
  const tbody = document.getElementById("accessible-table-body");
  const countEl = document.getElementById("accessible-table-count");
  if (!tbody) return;

  countEl.textContent = `${currentGraphData.nodes.length} module(s)`;
  tbody.innerHTML = currentGraphData.nodes.map(n => `
    <tr>
      <td class="mono font-semibold text-[#09090B]">${n.id}</td>
      <td class="mono text-xs text-[#52525B]">${n.package}</td>
      <td class="mono">${n.afferent_ca}</td>
      <td class="mono">${n.efferent_ce}</td>
      <td class="mono font-medium">${n.instability}</td>
      <td>
        ${n.in_cycle ? `
          <span class="status-indicator err"><span class="status-dot"></span> In Cycle</span>
        ` : `
          <span class="status-indicator pass"><span class="status-dot"></span> Acyclic</span>
        `}
      </td>
      <td>
        <button class="btn btn-secondary btn-sm" onclick="window.inspectGraphModule('${n.id}')">Inspect</button>
      </td>
    </tr>
  `).join("");

  window.inspectGraphModule = (modId) => {
    onSelectModule(modId);
  };
}
