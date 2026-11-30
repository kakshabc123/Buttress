/**
 * Test Impact Analysis View — Git Diff Impact Ratio, Transitive Modules & Affected Test Suites.
 */
import { API } from "../core/api.js";
import { store } from "../core/state.js";
import { copyToClipboard, emptyStateHtml, escapeHtml, mountProgressLoader } from "../core/dom.js";

export async function renderTestImpact(container, { isStale, onCleanup }) {
  container.innerHTML = `
    <div class="page-header-bar">
      <div>
        <h1 class="page-title">Test Impact Analysis</h1>
        <p class="page-subtitle">Determine affected downstream modules and minimal pytest targets from working-tree Git changes.</p>
      </div>
      <div class="page-actions">
        <button id="btn-copy-pytest" class="btn btn-secondary btn-sm" type="button" disabled>Copy pytest Command</button>
        <button id="btn-refresh-impact" class="btn btn-primary btn-sm" type="button">Refresh Diff Impact</button>
      </div>
    </div>

    <div id="impact-body">
      <div class="panel panel-body text-muted">Analyzing Git working tree and dependency graph…</div>
    </div>
  `;

  let lastTests = [];
  let impactSeq = 0;

  async function loadImpact() {
    const seq = ++impactSeq;
    const body = document.getElementById("impact-body");
    const copyBtn = document.getElementById("btn-copy-pytest");
    const loader = mountProgressLoader(body, "Computing transitive blast radius…");
    onCleanup?.(() => loader.stop());

    try {
      const [impact, project] = await Promise.all([API.getTestImpact(), store.ensureProject()]);
      loader.done();
      if (isStale() || seq !== impactSeq) return;

      lastTests = impact.impacted_tests || [];
      copyBtn.disabled = lastTests.length === 0 && !impact.all_tests_triggered;

      const totalMods = Math.max(1, project?.total_modules || 1);
      const changed = impact.changed_modules || [];
      const impacted = impact.impacted_modules || [];
      const impactRatio = impact.all_tests_triggered ? 100 : Math.min(100, Math.round((impacted.length / totalMods) * 100));

      body.innerHTML = `
        <div class="kpi-grid" style="margin-bottom:16px;">
          <div class="kpi-card">
            <span class="kpi-label">Changed Modules</span>
            <span class="kpi-value">${changed.length}</span>
            <span class="kpi-sub">${impact.is_git ? "Detected via Git diff" : "Non-Git workspace"}</span>
          </div>
          <div class="kpi-card">
            <span class="kpi-label">Impacted Modules</span>
            <span class="kpi-value">${impacted.length}</span>
            <span class="kpi-sub">${impactRatio}% of ${project?.total_modules ?? 0} total modules</span>
          </div>
          <div class="kpi-card">
            <span class="kpi-label">Affected Test Files</span>
            <span class="kpi-value">${lastTests.length}</span>
            <span class="kpi-sub">${impact.all_tests_triggered ? "Full suite required" : "Selective execution"}</span>
          </div>
          <div class="kpi-card">
            <span class="kpi-label">Execution Scope</span>
            <span class="kpi-value" style="font-size:18px;">${impact.all_tests_triggered ? "Full Suite" : lastTests.length ? "Targeted" : "No Tests Affected"}</span>
            <span class="kpi-sub truncate">${escapeHtml(impact.reason || "Clean working tree")}</span>
          </div>
        </div>

        <div class="panel panel-body" style="margin-bottom:16px;">
          <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:6px;">
            <span style="font-weight:600; color:var(--text-strong);">Workspace Module Impact Ratio</span>
            <span class="mono text-secondary">${impacted.length} / ${project?.total_modules ?? 0} modules (${impactRatio}%)</span>
          </div>
          <div class="bar-track" style="height:8px;">
            <div class="bar-fill ${impactRatio > 50 ? "warn" : ""}" style="width:${impactRatio}%;"></div>
          </div>
        </div>

        <div class="bento-grid-2">
          <div class="panel">
            <div class="panel-header">
              <span class="panel-title">Impacted Modules (${impacted.length})</span>
            </div>
            <div id="impacted-mods-list">
              ${
                impacted.length === 0
                  ? emptyStateHtml("No Modules Impacted", impact.reason || "No source modifications detected in working tree.")
                  : `
                <div class="item-list" style="max-height:320px;">
                  ${impacted
                    .map(
                      (m) => `
                    <button class="item-list-btn btn-imp-mod" data-mod="${escapeHtml(m)}" type="button">
                      <span class="mono text-strong" style="font-size:12px;">${escapeHtml(m)}</span>
                      <span class="text-muted" style="font-size:11px;">${changed.includes(m) ? "Modified directly" : "Transitively affected"}</span>
                    </button>
                  `
                    )
                    .join("")}
                </div>
              `
              }
            </div>
          </div>

          <div class="panel">
            <div class="panel-header">
              <span class="panel-title">Affected Test Suites (${lastTests.length})</span>
            </div>
            ${
              lastTests.length === 0
                ? emptyStateHtml(
                    impact.all_tests_triggered ? "Full Test Suite Recommended" : "No Affected Tests",
                    impact.all_tests_triggered
                      ? impact.reason || "Configuration or core manifest changes require running the full suite."
                      : "Working tree changes do not impact indexed test files."
                  )
                : `
              <div class="table-scroll">
                <table class="data-table">
                  <thead><tr><th scope="col">Test File Path</th></tr></thead>
                  <tbody>
                    ${lastTests.map((t) => `<tr><td class="mono text-strong">${escapeHtml(t)}</td></tr>`).join("")}
                  </tbody>
                </table>
              </div>
            `
            }
          </div>
        </div>
      `;

      body.querySelectorAll(".btn-imp-mod").forEach((btn) => {
        btn.addEventListener("click", () => store.navigate("inspector", { moduleId: btn.getAttribute("data-mod") }));
      });
    } catch (err) {
      if (!isStale() && seq === impactSeq && body) {
        body.innerHTML = `<div class="panel panel-body text-err">${escapeHtml(err.message)}</div>`;
      }
    } finally {
      loader.stop();
    }
  }

  document.getElementById("btn-refresh-impact").addEventListener("click", loadImpact);
  document.getElementById("btn-copy-pytest").addEventListener("click", () => {
    const cmd = lastTests.length ? `pytest ${lastTests.join(" ")}` : "pytest";
    copyToClipboard(cmd, "pytest command copied");
  });

  await loadImpact();
}
