/**
 * Baselines & Drift View Controller
 */
import { API } from "../api.js";

export async function renderBaselines(container) {
  container.innerHTML = `
    <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: var(--space-3);">
      <div class="page-header">
        <h1 class="page-title">Baselines & Architectural Drift</h1>
        <p class="page-description">Track technical debt, baseline legacy violations, and detect newly introduced architectural drift.</p>
      </div>
      <button id="btn-create-baseline" class="btn btn-primary">Create / Update Baseline</button>
    </div>

    <div id="baseline-status-panel" class="space-y-4">
      <div style="font-size: 12px; color: var(--color-text-muted);">Loading baseline status...</div>
    </div>
  `;

  document.getElementById("btn-create-baseline").addEventListener("click", async () => {
    try {
      const res = await API.createBaseline();
      alert(`Baseline updated successfully with ${res.count} accepted violation(s).`);
      loadStatus();
    } catch (e) {
      alert(`Failed to update baseline: ${e.message}`);
    }
  });

  async function loadStatus() {
    const panel = document.getElementById("baseline-status-panel");
    try {
      const [status, diff] = await Promise.all([API.getBaseline(), API.getBaselineDiff()]);
      panel.innerHTML = `
        <div class="metric-grid">
          <div class="metric-card">
            <span class="metric-label">Stored Baseline Entries</span>
            <span class="metric-value">${status.count}</span>
            <span class="metric-subtext">${status.exists ? "buttress.baseline.json active" : "No baseline file established"}</span>
          </div>
          <div class="metric-card">
            <span class="metric-label">Newly Introduced Drift</span>
            <span class="metric-value ${diff.new_violations_count > 0 ? "text-[#DC2626]" : "text-[#16A34A]"}">${diff.new_violations_count}</span>
            <span class="metric-subtext">${diff.has_drift ? "Drift detected" : "Zero drift from baseline"}</span>
          </div>
          <div class="metric-card">
            <span class="metric-label">Resolved Violations</span>
            <span class="metric-value text-[#16A34A]">${diff.resolved_violations_count}</span>
            <span class="metric-subtext">Fixed since last baseline</span>
          </div>
        </div>

        <div class="panel">
          <div class="panel-header">
            <span>Baseline Drift Summary</span>
            <span class="mono text-[11px] font-normal">${diff.has_drift ? "Drift Active" : "In Sync"}</span>
          </div>
          <div style="padding: var(--space-4); font-size: 12px; color: var(--color-text-secondary); line-height: 1.6;">
            Baselines enable incremental architectural adoption in legacy codebases by snapshotting pre-existing violations. Any violation matching a stored fingerprint is grandfathered in until resolved, while newly introduced architectural boundary violations are flagged as active drift.
          </div>
        </div>
      `;
    } catch (err) {
      panel.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">${err.message}</div>`;
    }
  }

  loadStatus();
}

