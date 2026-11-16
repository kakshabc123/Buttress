/**
 * Dependencies Explorer View Controller
 */
import { API } from "../api.js";
import { store } from "../state.js";

export async function renderDependencies(container, onSelectModule) {
  const project = store.get("project");
  if (!project) return;

  container.innerHTML = `
    <div class="page-header">
      <h1 class="page-title">Dependency Explorer</h1>
      <p class="page-description">Search modules, view direct imports, reverse dependents, and shortest dependency paths.</p>
    </div>

    <!-- Search Controls -->
    <div style="display: flex; gap: var(--space-3); max-width: 680px;">
      <input type="text" id="dep-search-input" list="module-datalist" class="input mono" style="flex: 1;" placeholder="Search or select module name...">
      <datalist id="module-datalist"></datalist>
      <button id="btn-inspect-dep" class="btn btn-primary">Inspect</button>
    </div>

    <!-- Module Details Panel -->
    <div id="dep-details-panel" class="space-y-4">
      <div style="color: var(--color-text-muted); font-size: 12px;">Loading module dependencies...</div>
    </div>
  `;

  async function loadDetails(modId) {
    const detailsContainer = document.getElementById("dep-details-panel");
    if (!modId) {
      detailsContainer.innerHTML = `
        <div class="panel empty-state">
          <div class="empty-state-title">Select a Module to Inspect</div>
          <p class="empty-state-desc">Enter or choose a Python module identifier from the search input above to examine incoming dependents and outgoing imports.</p>
        </div>
      `;
      return;
    }
    try {
      const details = await API.getModuleDetails(modId);
      if (typeof onSelectModule === "function") {
        onSelectModule(modId);
      }

      detailsContainer.innerHTML = `
        <div class="panel">
          <div class="panel-header">
            <span>Direct Outgoing Imports (${details.direct_imports.length})</span>
            <span class="mono text-[11px] font-normal">${modId}</span>
          </div>
          <table class="table">
            <thead>
              <tr>
                <th>Target Imported Module</th>
                <th>Relationship</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              ${details.direct_imports.length > 0 ? details.direct_imports.map(i => `
                <tr>
                  <td class="mono font-medium text-[#09090B]">${i}</td>
                  <td class="text-[#71717A]">Direct Static Import</td>
                  <td>
                    <button class="btn btn-secondary btn-sm" onclick="window.exploreModule('${i}')">Inspect Target</button>
                  </td>
                </tr>
              `).join("") : `<tr><td colspan="3" class="text-[#71717A]">No outgoing imports (Leaf module)</td></tr>`}
            </tbody>
          </table>
        </div>

        <div class="panel">
          <div class="panel-header">
            <span>Incoming Dependents (${details.direct_dependents.length})</span>
            <span class="mono text-[11px] font-normal">Modules that import this</span>
          </div>
          <table class="table">
            <thead>
              <tr>
                <th>Consumer Importer Module</th>
                <th>Relationship</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              ${details.direct_dependents.length > 0 ? details.direct_dependents.map(d => `
                <tr>
                  <td class="mono font-medium text-[#09090B]">${d}</td>
                  <td class="text-[#71717A]">Direct Dependent</td>
                  <td>
                    <button class="btn btn-secondary btn-sm" onclick="window.exploreModule('${d}')">Inspect Importer</button>
                  </td>
                </tr>
              `).join("") : `<tr><td colspan="3" class="text-[#71717A]">No incoming dependents (Top-level entry point)</td></tr>`}
            </tbody>
          </table>
        </div>
      `;
    } catch (err) {
      detailsContainer.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">${err.message}</div>`;
    }
  }

  window.exploreModule = (modId) => {
    document.getElementById("dep-search-input").value = modId;
    loadDetails(modId);
  };

  document.getElementById("btn-inspect-dep").addEventListener("click", () => {
    const val = document.getElementById("dep-search-input").value.trim();
    if (val) loadDetails(val);
  });

  document.getElementById("dep-search-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      const val = e.target.value.trim();
      if (val) loadDetails(val);
    }
  });

  // Populate datalist and pick default module
  try {
    const graphData = await API.getGraph();
    const datalist = document.getElementById("module-datalist");
    if (datalist && graphData.nodes) {
      datalist.innerHTML = graphData.nodes.map(n => `<option value="${n.id}">`).join("");
      const defaultMod = graphData.nodes.length > 0 ? graphData.nodes[0].id : "";
      if (defaultMod) {
        document.getElementById("dep-search-input").value = defaultMod;
        loadDetails(defaultMod);
      }
    }
  } catch (err) {
    loadDetails("");
  }
}
