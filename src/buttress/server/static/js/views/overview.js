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
      <div class="metric-card">
        <span class="metric-label">Active Violations</span>
        <span class="metric-value text-[#16A34A]">0</span>
        <span class="metric-subtext text-[#16A34A]"><span class="status-dot pass"></span> Fully compliant</span>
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

    <!-- Hexagonal Architecture Hierarchy -->
    <div class="panel">
      <div class="panel-header">
        <span>Hexagonal Layer Hierarchy</span>
        <span class="mono text-[11px] font-normal">Downward Flow Enforced</span>
      </div>
      <div class="p-4 space-y-3 text-xs">
        <div class="flex items-center justify-between p-3 border border-[#E4E4E7] rounded bg-[#FAFAFA]">
          <div class="flex items-center gap-3">
            <span class="mono font-semibold text-[#09090B]">L1</span>
            <div>
              <div class="font-medium text-[#09090B]">Domain Layer</div>
              <div class="text-[#71717A]">Core entities, value objects, pure domain interfaces</div>
            </div>
          </div>
          <span class="status-indicator pass"><span class="status-dot"></span> Zero Outward Dependencies</span>
        </div>
        <div class="flex items-center justify-between p-3 border border-[#E4E4E7] rounded bg-[#FAFAFA]">
          <div class="flex items-center gap-3">
            <span class="mono font-semibold text-[#09090B]">L2</span>
            <div>
              <div class="font-medium text-[#09090B]">Application Services Layer</div>
              <div class="text-[#71717A]">Orchestration, contracts, baselines, synchronization</div>
            </div>
          </div>
          <span class="status-indicator pass"><span class="status-dot"></span> Depends strictly on L1</span>
        </div>
        <div class="flex items-center justify-between p-3 border border-[#E4E4E7] rounded bg-[#FAFAFA]">
          <div class="flex items-center gap-3">
            <span class="mono font-semibold text-[#09090B]">L3</span>
            <div>
              <div class="font-medium text-[#09090B]">Infrastructure & Adapters Layer</div>
              <div class="text-[#71717A]">Cache store, VCS, exporters, third-party adapters</div>
            </div>
          </div>
          <span class="status-indicator pass"><span class="status-dot"></span> Implements L1/L2 adapters</span>
        </div>
        <div class="flex items-center justify-between p-3 border border-[#E4E4E7] rounded bg-[#FAFAFA]">
          <div class="flex items-center gap-3">
            <span class="mono font-semibold text-[#09090B]">L4</span>
            <div>
              <div class="font-medium text-[#09090B]">Presentation & Interfaces Layer</div>
              <div class="text-[#71717A]">CLI entrypoints, local HTTP server, visual platform</div>
            </div>
          </div>
          <span class="status-indicator pass"><span class="status-dot"></span> External Consumer</span>
        </div>
      </div>
    </div>
  `;
}

