/**
 * Test Impact Analysis View Controller
 */
import { API } from "../api.js";

export async function renderTestImpact(container) {
  container.innerHTML = `
    <div class="page-header">
      <h1 class="page-title">Test Impact Analysis</h1>
      <p class="page-description">Identifies impacted Pytest suites via transitive dependent reachability on the dependency graph.</p>
    </div>

    <div id="impact-results" class="space-y-4">
      <div style="font-size: 12px; color: var(--color-text-muted);">Analyzing Git working tree diff...</div>
    </div>
  `;

  const resultsEl = document.getElementById("impact-results");
  try {
    const res = await API.getTestImpact();
    resultsEl.innerHTML = `
      <div class="panel">
        <div class="panel-header">
          <span>Git Revision Impact Scope</span>
          <span class="mono text-[11px] font-normal">${res.is_git ? "Git Active" : "Non-Git Fallback"}</span>
        </div>
        <div style="padding: var(--space-4); display: flex; flex-direction: column; gap: var(--space-3); font-size: 12px;">
          <div>
            <span style="font-weight: 500; color: var(--color-text-primary);">Execution Mode: </span>
            <span class="mono">${res.all_tests_triggered ? "Full Test Suite Triggered (Conservative Fallback)" : "Targeted Test Subset"}</span>
          </div>
          <div>
            <span style="font-weight: 500; color: var(--color-text-primary);">Reason: </span>
            <span class="text-[#52525B]">${res.reason}</span>
          </div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <span>Impacted Test Files (${res.impacted_tests.length})</span>
          <span class="mono text-[11px] font-normal">Affected Test Suites</span>
        </div>
        <table class="table">
          <thead>
            <tr>
              <th>Test File Path</th>
              <th>Status</th>
            </tr>
          </thead>
          <tbody>
            ${res.impacted_tests.length > 0 ? res.impacted_tests.map(t => `
              <tr>
                <td class="mono font-medium text-[#09090B]">${t}</td>
                <td>
                  <span class="status-indicator warn"><span class="status-dot"></span> Impacted</span>
                </td>
              </tr>
            `).join("") : `<tr><td colspan="2" class="text-[#71717A]">No test files affected by current working tree changes.</td></tr>`}
          </tbody>
        </table>
      </div>
    `;
  } catch (err) {
    resultsEl.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">${err.message}</div>`;
  }
}

