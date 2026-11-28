/**
 * Dependencies Explorer View Controller
 */
import { API } from "../api.js";
import { escapeHtml, store } from "../state.js";

export async function renderDependencies(container, onSelectModule) {
  const project = store.get("project");
  if (!project) return;

  container.innerHTML = `
    <div class="page-header">
      <h1 class="page-title">Dependency Explorer</h1>
      <p class="page-description">Search modules, view direct imports, reverse dependents, and shortest dependency paths.</p>
    </div>

    <!-- Search & Path Controls -->
    <div style="display: flex; gap: var(--space-3); flex-wrap: wrap; max-width: 920px;">
      <input type="text" id="dep-search-input" list="module-datalist" class="input mono" style="flex: 1; min-width: 220px;" placeholder="Search or select source module...">
      <datalist id="module-datalist"></datalist>
      <button id="btn-inspect-dep" class="btn btn-primary">Inspect</button>
      <input type="text" id="dep-path-target" list="module-datalist" class="input mono" style="flex: 1; min-width: 220px;" placeholder="Target module for shortest path...">
      <button id="btn-find-path" class="btn btn-secondary">Shortest Path</button>
    </div>

    <!-- Shortest Path Output -->
    <div id="dep-path-panel" style="display: none;"></div>

    <!-- Module Details Panel -->
    <div id="dep-details-panel" class="space-y-4">
      <div style="color: var(--color-text-muted); font-size: 12px;">Loading module dependencies...</div>
    </div>

    <!-- External Dependencies Audit -->
    <div class="panel">
      <div class="panel-header">
        <span>Third-Party External Dependencies</span>
        <span class="mono text-[11px] font-normal">Manifest Alignment</span>
      </div>
      <div id="dep-external-panel" style="padding: var(--space-3); font-size: 12px; color: var(--color-text-muted);">
        Checking external imports against manifests...
      </div>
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
            <span class="mono text-[11px] font-normal">${escapeHtml(modId)}</span>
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
                  <td class="mono font-medium text-[#09090B]">${escapeHtml(i)}</td>
                  <td class="text-[#71717A]">Direct Static Import</td>
                  <td>
                    <button class="btn btn-secondary btn-sm btn-explore-mod" data-module="${escapeHtml(i)}">Inspect Target</button>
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
                  <td class="mono font-medium text-[#09090B]">${escapeHtml(d)}</td>
                  <td class="text-[#71717A]">Direct Dependent</td>
                  <td>
                    <button class="btn btn-secondary btn-sm btn-explore-mod" data-module="${escapeHtml(d)}">Inspect Importer</button>
                  </td>
                </tr>
              `).join("") : `<tr><td colspan="3" class="text-[#71717A]">No incoming dependents (Top-level entry point)</td></tr>`}
            </tbody>
          </table>
        </div>
      `;

      detailsContainer.querySelectorAll(".btn-explore-mod").forEach(btn => {
        btn.addEventListener("click", () => {
          const nextMod = btn.getAttribute("data-module");
          if (nextMod) window.exploreModule(nextMod);
        });
      });
    } catch (err) {
      detailsContainer.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">${escapeHtml(err.message)}</div>`;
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

  document.getElementById("btn-find-path").addEventListener("click", async () => {
    const src = document.getElementById("dep-search-input").value.trim();
    const tgt = document.getElementById("dep-path-target").value.trim();
    const pathPanel = document.getElementById("dep-path-panel");
    if (!src || !tgt) {
      pathPanel.style.display = "block";
      pathPanel.innerHTML = `<div class="panel" style="padding: var(--space-3); color: #D97706; font-size: 12px;">Enter both source and target modules to compute shortest import chain.</div>`;
      return;
    }
    try {
      const res = await API.getDependencyPath(src, tgt);
      pathPanel.style.display = "block";
      pathPanel.innerHTML = res.connected
        ? `<div class="panel" style="padding: var(--space-3);"><div style="font-size: 11px; font-weight: 600; color: var(--color-text-muted); margin-bottom: 4px;">SHORTEST PATH (${res.length} hop${res.length === 1 ? "" : "s"})</div><div class="mono text-xs text-[#09090B]">${res.chain.map(m => escapeHtml(m)).join(" &rarr; ")}</div></div>`
        : `<div class="panel" style="padding: var(--space-3); font-size: 12px; color: var(--color-text-muted);">No dependency path from <span class="mono">${escapeHtml(src)}</span> to <span class="mono">${escapeHtml(tgt)}</span>.</div>`;
    } catch (err) {
      pathPanel.style.display = "block";
      pathPanel.innerHTML = `<div class="panel" style="padding: var(--space-3); color: var(--color-err); font-size: 12px;">${escapeHtml(err.message)}</div>`;
    }
  });

  document.getElementById("dep-search-input").addEventListener("keydown", (e) => {
    if (e.key === "Enter") {
      const val = e.target.value.trim();
      if (val) loadDetails(val);
    }
  });

  // Load external dependency manifest check
  try {
    const ext = await API.checkExternalDependencies();
    const extPanel = document.getElementById("dep-external-panel");
    if (extPanel) {
      extPanel.innerHTML = `
        <div>Used third-party modules: <span class="mono text-[#09090B]">${ext.used_external_modules.length}</span> | Declared: <span class="mono text-[#09090B]">${ext.declared_dependencies.length}</span> | Undeclared: <span class="mono ${ext.undeclared_modules.length > 0 ? "text-[#DC2626]" : "text-[#16A34A]"}">${ext.undeclared_modules.length}</span></div>
        ${ext.undeclared_modules.length > 0 ? `<div class="mono text-xs text-[#DC2626] mt-1">Undeclared: ${ext.undeclared_modules.map(m => escapeHtml(m)).join(", ")}</div>` : ""}
      `;
    }
  } catch (err) {
    const extPanel = document.getElementById("dep-external-panel");
    if (extPanel) extPanel.textContent = `External dependency check unavailable: ${err.message}`;
  }

  // Populate datalist and pick default module
  try {
    const graphData = await API.getGraph();
    const datalist = document.getElementById("module-datalist");
    if (datalist && graphData.nodes) {
      datalist.innerHTML = graphData.nodes.map(n => `<option value="${escapeHtml(n.id)}">`).join("");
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
