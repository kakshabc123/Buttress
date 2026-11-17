/**
 * Baselines & Drift View Controller
 * Tracks accepted technical debt, displays stored baseline records,
 * and monitors newly introduced architectural drift.
 */
import { API } from "../api.js";

export async function renderBaselines(container) {
  let allEntries = [];
  let filterQuery = "";
  let activeTab = "all"; // "all" | "retained" | "new" | "resolved"

  container.innerHTML = `
    <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: var(--space-3); margin-bottom: var(--space-4);">
      <div class="page-header">
        <h1 class="page-title">Baselines & Architectural Drift</h1>
        <p class="page-description">Track technical debt, baseline legacy violations, and inspect individual accepted boundary exceptions.</p>
      </div>
      <button id="btn-create-baseline" class="btn btn-primary">Update Baseline Snapshot</button>
    </div>

    <div id="baseline-status-panel" class="space-y-4">
      <div style="font-size: 12px; color: var(--color-text-muted);">Loading baseline status...</div>
    </div>

    <!-- Baseline Records Table Panel -->
    <div class="panel" style="margin-top: var(--space-4); border: 1px solid var(--color-border); background: var(--color-surface);">
      <div class="panel-header" style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: var(--space-2); padding: 12px 16px; border-bottom: 1px solid var(--color-border);">
        <div style="display: flex; align-items: center; gap: var(--space-3);">
          <span style="font-weight: 600; font-size: 13px;">Accepted Baseline Records</span>
          <span id="records-count-label" style="font-size: 11px; color: var(--color-text-muted); font-weight: 500;">0 records</span>
        </div>
        <div style="display: flex; align-items: center; gap: var(--space-2);">
          <input type="text" id="baseline-search" class="input" style="width: 220px; font-size: 12px; padding: 4px 8px;" placeholder="Filter by rule, module or file...">
        </div>
      </div>
      
      <div id="baseline-table-container" style="overflow-x: auto;">
        <table class="data-table" style="width: 100%; border-collapse: collapse; font-size: 12px;">
          <thead>
            <tr style="border-bottom: 1px solid var(--color-border); background: var(--color-bg-subtle, #FAFAFA); text-align: left; color: var(--color-text-muted); font-size: 11px; text-transform: uppercase;">
              <th style="padding: 10px 14px;">Status</th>
              <th style="padding: 10px 14px;">Rule / Contract</th>
              <th style="padding: 10px 14px;">Source &rarr; Target</th>
              <th style="padding: 10px 14px;">Location</th>
              <th style="padding: 10px 14px;">Fingerprint</th>
            </tr>
          </thead>
          <tbody id="baseline-table-body">
            <tr>
              <td colspan="5" style="padding: 24px; text-align: center; color: var(--color-text-muted);">Loading baseline records...</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  `;

  document.getElementById("btn-create-baseline").addEventListener("click", async () => {
    const btn = document.getElementById("btn-create-baseline");
    btn.textContent = "Updating...";
    try {
      const res = await API.createBaseline();
      alert(`Baseline snapshot updated successfully with ${res.count} accepted violation(s).`);
      await loadStatus();
    } catch (e) {
      alert(`Failed to update baseline: ${e.message}`);
    } finally {
      btn.textContent = "Update Baseline Snapshot";
    }
  });

  const searchInput = document.getElementById("baseline-search");
  searchInput.addEventListener("input", (e) => {
    filterQuery = e.target.value.toLowerCase().trim();
    renderTable();
  });

  function renderTable() {
    const tbody = document.getElementById("baseline-table-body");
    const countLabel = document.getElementById("records-count-label");

    const filtered = allEntries.filter(entry => {
      if (!filterQuery) return true;
      return (
        (entry.rule_name || "").toLowerCase().includes(filterQuery) ||
        (entry.source_module || "").toLowerCase().includes(filterQuery) ||
        (entry.target_module || "").toLowerCase().includes(filterQuery) ||
        (entry.relative_path || "").toLowerCase().includes(filterQuery) ||
        (entry.fingerprint || "").toLowerCase().includes(filterQuery) ||
        (entry.message || "").toLowerCase().includes(filterQuery)
      );
    });

    if (countLabel) {
      countLabel.textContent = `${filtered.length} record${filtered.length === 1 ? "" : "s"}`;
    }

    if (filtered.length === 0) {
      tbody.innerHTML = `
        <tr>
          <td colspan="5" style="padding: 32px 16px; text-align: center; color: var(--color-text-muted);">
            ${allEntries.length === 0 ? "No violations are currently recorded in the baseline. Click 'Update Baseline Snapshot' to establish a baseline." : "No baseline records match the filter query."}
          </td>
        </tr>
      `;
      return;
    }

    tbody.innerHTML = filtered.map(item => {
      const rule = item.rule_name || "general";
      const src = item.source_module || "<unknown>";
      const tgt = item.target_module ? `&rarr; ${item.target_module}` : "";
      const loc = item.relative_path || "[no file]";
      const fp = (item.fingerprint || "").substring(0, 10);

      return `
        <tr style="border-bottom: 1px solid var(--color-border-subtle, #F4F4F5);">
          <td style="padding: 10px 14px;">
            <span class="status-indicator pass" style="font-size: 11px;">
              <span class="status-dot"></span> Baselined
            </span>
          </td>
          <td style="padding: 10px 14px; font-weight: 500;">
            <div style="color: var(--color-text);">${rule}</div>
            <div style="font-size: 11px; color: var(--color-text-muted);">${item.contract_type || ""}</div>
          </td>
          <td style="padding: 10px 14px;">
            <div class="mono" style="font-size: 11px; color: var(--color-text);">
              <span style="color: #4F46E5;">${src}</span> ${tgt}
            </div>
            <div style="font-size: 11px; color: var(--color-text-muted); margin-top: 2px;">${item.message || ""}</div>
          </td>
          <td style="padding: 10px 14px; color: var(--color-text-secondary); font-family: monospace; font-size: 11px;">
            ${loc}
          </td>
          <td style="padding: 10px 14px; font-family: monospace; font-size: 11px; color: var(--color-text-muted);" title="${item.fingerprint || ""}">
            ${fp}&hellip;
          </td>
        </tr>
      `;
    }).join("");
  }

  async function loadStatus() {
    const panel = document.getElementById("baseline-status-panel");
    try {
      const [status, diff] = await Promise.all([API.getBaseline(), API.getBaselineDiff()]);
      allEntries = status.entries || [];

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
            <span class="metric-subtext">${diff.has_drift ? "Active architectural drift" : "Zero drift from baseline"}</span>
          </div>
          <div class="metric-card">
            <span class="metric-label">Resolved Violations</span>
            <span class="metric-value text-[#16A34A]">${diff.resolved_violations_count}</span>
            <span class="metric-subtext">Fixed since last baseline</span>
          </div>
        </div>

        <div class="panel" style="border: 1px solid var(--color-border); background: var(--color-surface);">
          <div class="panel-header" style="display: flex; align-items: center; justify-content: space-between; padding: 12px 16px; border-bottom: 1px solid var(--color-border);">
            <span style="font-weight: 600; font-size: 13px;">Baseline Drift Status</span>
            <span class="mono text-[11px]" style="padding: 2px 8px; border-radius: 4px; background: ${diff.has_drift ? '#FEE2E2; color: #DC2626' : '#DCFCE7; color: #16A34A'};">${diff.has_drift ? "Drift Active" : "In Sync"}</span>
          </div>
          <div style="padding: var(--space-4); font-size: 12px; color: var(--color-text-secondary); line-height: 1.6;">
            Baselines enable incremental architectural adoption in legacy codebases by snapshotting pre-existing violations. Any violation matching a stored fingerprint is grandfathered in until resolved, while newly introduced architectural boundary violations are flagged as active drift.
          </div>
        </div>
      `;

      renderTable();
    } catch (err) {
      panel.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">Failed to load baseline metrics: ${err.message}</div>`;
    }
  }

  await loadStatus();
}
