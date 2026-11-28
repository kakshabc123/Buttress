/**
 * Architecture Health View Controller
 */
import { API } from "../api.js";

export async function renderHealth(container) {
  container.innerHTML = `
    <div class="page-header">
      <h1 class="page-title">Architecture Health & Structural Indexes</h1>
      <p class="page-description">Documented, mathematically sound architectural metrics measuring package instability, coupling, and cycle density.</p>
    </div>

    <div id="health-metrics-panel" class="space-y-4">
      <div style="font-size: 12px; color: var(--color-text-muted);">Computing structural health metrics...</div>
    </div>
  `;

  const panel = document.getElementById("health-metrics-panel");
  try {
    const health = await API.getHealth();
    panel.innerHTML = `
      <div class="metric-grid">
        <div class="metric-card">
          <span class="metric-label">Circular Cycles (SCC)</span>
          <span class="metric-value ${health.circular_cycles > 0 ? "text-[#DC2626]" : "text-[#16A34A]"}">${health.circular_cycles}</span>
          <span class="metric-subtext">Tarjan strongly connected components</span>
        </div>
        <div class="metric-card">
          <span class="metric-label">Cycle Density</span>
          <span class="metric-value mono">${health.cycle_density}</span>
          <span class="metric-subtext">Cyclic modules / total modules</span>
        </div>
        <div class="metric-card">
          <span class="metric-label">Total Dependencies</span>
          <span class="metric-value mono">${health.total_edges}</span>
          <span class="metric-subtext">Across ${health.total_modules} modules</span>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <span>Package Instability Index (Martin's Metric)</span>
          <span class="mono text-[11px] font-normal">I = Ce / (Ca + Ce)</span>
        </div>
        <table class="table">
          <thead>
            <tr>
              <th>Package Namespace</th>
              <th>Instability (I)</th>
              <th>Interpretation</th>
            </tr>
          </thead>
          <tbody>
            ${Object.entries(health.package_instability).map(([pkg, inst]) => {
              const interpretation = inst === 0 ? "Maximally Stable (Independent core)" :
                inst === 1 ? "Maximally Instable (Pure consumer)" : "Balanced";
              return `
                <tr>
                  <td class="mono font-medium text-[#09090B]">${pkg}</td>
                  <td class="mono font-semibold">${inst}</td>
                  <td class="text-[#52525B]">${interpretation}</td>
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
      </div>

      <div class="panel">
        <div class="panel-header">
          <span>Mathematical Formulations</span>
        </div>
        <div class="p-4 text-xs text-secondary space-y-2" style="line-height: 1.6;">
          <div>
            <strong class="text-primary">Package Instability (<i>I</i>):</strong> Defined by Robert C. Martin as <span class="mono">I = Ce / (Ca + Ce)</span>, where <span class="mono">Ce</span> represents efferent coupling (outgoing dependencies) and <span class="mono">Ca</span> represents afferent coupling (incoming dependencies). <span class="mono">I = 0</span> indicates a stable core module that others depend on, while <span class="mono">I = 1</span> indicates a consumer-only module.
          </div>
          <div>
            <strong class="text-primary">Cycle Density:</strong> The ratio of modules involved in non-trivial strongly connected components (<span class="mono">|V_SCC| / |V|</span>). Zero indicates a strictly acyclic directed architecture.
          </div>
        </div>
      </div>
    `;
  } catch (err) {
    panel.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">${err.message}</div>`;
  }
}

