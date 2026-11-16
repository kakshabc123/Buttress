/**
 * Architecture Graph View Controller
 */
import { API } from "../api.js";
import { store } from "../state.js";
import { GraphCanvas } from "../graph/canvas.js";
import { computeGraphLayout } from "../graph/layout.js";
import { renderGraphToSvg } from "../graph/renderer.js";

let graphCanvasInstance = null;
let currentLayout = null;

export async function renderArchitecture(container, onSelectModule) {
  const project = store.get("project");
  if (!project) return;

  container.innerHTML = `
    <!-- Graph View Toolbar -->
    <div style="height: 44px; display: flex; align-items: center; justify-content: space-between; border-bottom: 1px solid var(--color-border-default); background-color: var(--color-surface-panel); padding: 0 var(--space-4); margin: -24px -24px 0 -24px; font-size: 12px;">
      <div style="display: flex; align-items: center; gap: var(--space-3);">
        <span style="color: var(--color-text-muted); font-weight: 500;">Filter Package:</span>
        <select id="pkg-filter-select" class="select">
          <option value="all">All Packages (${project.total_modules} modules)</option>
          ${project.packages.map(p => `<option value="${p}">${p}</option>`).join("")}
        </select>
      </div>
      <div style="display: flex; align-items: center; gap: var(--space-2);">
        <button id="btn-fit-view" class="btn btn-secondary">Fit to View</button>
        <button id="btn-toggle-cycles" class="btn btn-secondary">Highlight Cycles</button>
      </div>
    </div>

    <!-- Graph Viewport -->
    <div class="graph-viewport" id="graph-viewport" style="flex: 1; min-height: 540px; margin: 0 -24px -24px -24px;">
      <svg id="main-graph-svg" class="graph-svg" xmlns="http://www.w3.org/2000/svg">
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
      <div class="graph-legend">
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
  `;

  const svg = document.getElementById("main-graph-svg");
  const root = document.getElementById("svg-graph-root");
  graphCanvasInstance = new GraphCanvas(svg, root);

  document.getElementById("btn-fit-view").addEventListener("click", () => {
    graphCanvasInstance.fitView();
  });

  document.getElementById("btn-toggle-cycles").addEventListener("click", async () => {
    const cycleData = await API.getCycles();
    if (cycleData.count === 0) {
      alert("Tarjan SCC Cycle Detection: Zero circular dependencies exist in the project.");
    } else {
      alert(`Detected ${cycleData.count} circular dependency chain(s).`);
    }
  });

  const selectPkg = document.getElementById("pkg-filter-select");
  selectPkg.addEventListener("change", async (e) => {
    await loadAndRenderGraph(root, e.target.value, onSelectModule);
  });

  await loadAndRenderGraph(root, "all", onSelectModule);
}

async function loadAndRenderGraph(root, pkgFilter, onSelectModule) {
  const data = await API.getGraph(pkgFilter !== "all" ? { package: pkgFilter } : {});
  currentLayout = computeGraphLayout(data.nodes, data.edges);

  renderGraphToSvg(root, currentLayout, (moduleId) => {
    onSelectModule(moduleId);
    renderGraphToSvg(root, currentLayout, onSelectModule, moduleId);
  });
}

