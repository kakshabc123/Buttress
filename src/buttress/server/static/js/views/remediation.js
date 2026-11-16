/**
 * Guided Remediation & Dependency Synchronization View Controller
 */
import { API } from "../api.js";

export async function renderRemediation(container) {
  container.innerHTML = `
    <div style="display: flex; align-items: center; justify-content: space-between;">
      <div class="page-header">
        <h1 class="page-title">Guided Remediation & Dependency Sync</h1>
        <p class="page-description">Review proposed dependency changes, synchronize actual imports with declared boundaries, and resolve violations safely.</p>
      </div>
      <button id="btn-apply-sync" class="btn btn-primary">Apply Sync Changes</button>
    </div>

    <div id="sync-proposals-panel" class="space-y-4">
      <div style="font-size: 12px; color: var(--color-text-muted);">Computing dependency synchronization proposals...</div>
    </div>
  `;

  document.getElementById("btn-apply-sync").addEventListener("click", async () => {
    if (!confirm("Are you sure you want to apply these dependency synchronization proposals to your project configuration?")) {
      return;
    }
    try {
      const res = await API.applySync();
      alert(`Dependency synchronization applied successfully. Configuration file updated: ${res.changed ? "Yes" : "No changes required"}.`);
      loadProposals();
    } catch (e) {
      alert(`Sync failed: ${e.message}`);
    }
  });

  async function loadProposals() {
    const panel = document.getElementById("sync-proposals-panel");
    try {
      const res = await API.getSyncPreview();
      const entries = Object.entries(res.proposals);

      if (entries.length === 0) {
        panel.innerHTML = `
          <div class="panel" style="padding: 40px; text-align: center;">
            <h3 style="font-size: 14px; font-weight: 600; color: var(--color-text-primary);">Dependencies Fully Synchronized</h3>
            <p style="font-size: 12px; color: var(--color-text-secondary); margin-top: 4px;">
              All declared module dependencies in buttress.toml match the actual static imports detected across project source files.
            </p>
          </div>
        `;
        return;
      }

      panel.innerHTML = `
        <div class="panel">
          <div class="panel-header">
            <span>Proposed Boundary Updates</span>
            <span class="mono text-[11px] font-normal">${entries.length} module(s) require update</span>
          </div>
          <table class="table">
            <thead>
              <tr>
                <th>Module</th>
                <th>Computed Actual Dependencies</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              ${entries.map(([mod, deps]) => `
                <tr>
                  <td class="mono font-semibold text-[#09090B]">${mod}</td>
                  <td class="mono text-xs text-[#52525B]">${deps.join(", ") || "(none)"}</td>
                  <td>
                    <span class="status-indicator warn"><span class="status-dot"></span> Pending Sync</span>
                  </td>
                </tr>
              `).join("")}
            </tbody>
          </table>
        </div>
      `;
    } catch (err) {
      panel.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">${err.message}</div>`;
    }
  }

  loadProposals();
}

