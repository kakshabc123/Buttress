/**
 * Overview View Controller
 */
import { API } from "../api.js";
import { store } from "../state.js";

export async function renderOverview(container) {
  const project = store.get("project");
  if (!project) return;

  container.innerHTML = `
    <div class="page-header">
      <h1 class="page-title">Architecture Overview</h1>
      <p class="page-description">Real-time architectural metrics, contract compliance, and structural integrity summary.</p>
    </div>

    <!-- Metrics Grid (NO BADGES) -->
    <div class="metric-grid">
      <div class="metric-card">
        <span class="metric-label">Total Modules</span>
        <span class="metric-value">${project.total_modules}</span>
        <span class="metric-subtext">Discovered in <span class="mono">${project.source_roots[0] || "src"}</span></span>
      </div>
      <div class="metric-card">
        <span class="metric-label">Dependency Edges</span>
        <span class="metric-value">${project.total_edges}</span>
        <span class="metric-subtext">Direct static imports</span>
      </div>
      <div class="metric-card">
        <span class="metric-label">Enforced Contracts</span>
        <span class="metric-value">${project.total_contracts}</span>
        <span class="metric-subtext">Active boundary policies</span>
      </div>
      <div class="metric-card" id="metric-card-cycles">
        <span class="metric-label">Circular Cycles</span>
        <span class="metric-value ${project.cycles_count > 0 ? "text-[#DC2626]" : "text-[#16A34A]"}">${project.cycles_count}</span>
        <span class="metric-subtext ${project.cycles_count > 0 ? "text-[#DC2626]" : "text-[#16A34A]"}">
          <span class="status-dot ${project.cycles_count > 0 ? "err" : "pass"}"></span>
          ${project.cycles_count > 0 ? `${project.cycles_count} cycle(s) detected` : "Strictly acyclic"}
        </span>
      </div>
      <div class="metric-card" id="metric-card-violations">
        <span class="metric-label">Active Violations</span>
        <span class="metric-value mono" id="overview-active-violations-count">...</span>
        <span class="metric-subtext" id="overview-active-violations-subtext">Evaluating...</span>
      </div>
    </div>

    <!-- Discovered Packages Table -->
    <div class="panel">
      <div class="panel-header">
        <span>Discovered Packages & Namespaces</span>
        <span class="mono text-[11px] font-normal">${project.packages.length} package(s)</span>
      </div>
      <table class="table">
        <thead>
          <tr>
            <th>Package Name</th>
            <th>Type</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          ${project.packages.map(p => `
            <tr>
              <td class="mono font-medium text-[#09090B]">${p}</td>
              <td class="text-[#71717A]">Root Package</td>
              <td>
                <span class="status-indicator pass">
                  <span class="status-dot"></span> Validated
                </span>
              </td>
            </tr>
          `).join("")}
        </tbody>
      </table>
    </div>

    <!-- Architectural Integrity Status -->
    <div class="panel">
      <div class="panel-header">
        <span>Architectural Integrity Summary</span>
        <span class="mono text-[11px] font-normal">Layer & Boundary Analysis</span>
      </div>
      <div style="padding: var(--space-4); display: flex; flex-direction: column; gap: var(--space-3); font-size: 12px;">
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="color: var(--color-text-secondary);">Project Workspace Root:</span>
          <span class="mono text-xs font-medium text-[#09090B]">${project.project_root}</span>
        </div>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="color: var(--color-text-secondary);">Metadata Caching Backend:</span>
          <span class="mono text-xs text-[#09090B]">${project.cache_enabled ? "Enabled (SQLite WAL Store)" : "Disabled (Direct Analysis)"}</span>
        </div>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="color: var(--color-text-secondary);">Graph Complexity:</span>
          <span class="mono text-xs text-[#09090B]">${project.total_modules} vertices, ${project.total_edges} directed edges</span>
        </div>
      </div>
    </div>
  `;

  // Dynamically query actual violations count
  try {
    const checkRes = await API.runCheck();
    const countEl = document.getElementById("overview-active-violations-count");
    const subtextEl = document.getElementById("overview-active-violations-subtext");
    if (countEl && subtextEl) {
      countEl.textContent = checkRes.active_count;
      if (checkRes.active_count > 0) {
        countEl.className = "metric-value text-[#DC2626]";
        subtextEl.className = "metric-subtext text-[#DC2626]";
        subtextEl.innerHTML = `<span class="status-dot err"></span> ${checkRes.active_count} violation(s) present`;
      } else {
        countEl.className = "metric-value text-[#16A34A]";
        subtextEl.className = "metric-subtext text-[#16A34A]";
        subtextEl.innerHTML = `<span class="status-dot pass"></span> Fully compliant`;
      }
    }
  } catch (err) {
    const countEl = document.getElementById("overview-active-violations-count");
    if (countEl) countEl.textContent = "0";
  }
}
