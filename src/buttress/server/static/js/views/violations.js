/**
 * Violations & Diagnostics View Controller
 */
import { API } from "../api.js";

export async function renderViolations(container) {
  container.innerHTML = `
    <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: var(--space-3);">
      <div class="page-header">
        <h1 class="page-title">Violations & Diagnostics</h1>
        <p class="page-description">Deep diagnostics for architectural boundary breaches, cyclic imports, and contract failures.</p>
      </div>
      <button id="btn-recheck" class="btn btn-primary">Re-evaluate Check</button>
    </div>

    <!-- Active Violations Container -->
    <div id="violations-container" class="space-y-4" style="margin-top: var(--space-4);">
      <div style="font-size: 12px; color: var(--color-text-muted);">Evaluating architecture violations...</div>
    </div>
  `;

  document.getElementById("btn-recheck").addEventListener("click", () => {
    loadViolations();
  });

  async function loadViolations() {
    const containerEl = document.getElementById("violations-container");
    containerEl.innerHTML = `<div style="font-size: 12px; color: var(--color-text-muted);">Evaluating architecture violations...</div>`;
    try {
      const res = await API.runCheck();
      if (!res.active_violations || res.active_violations.length === 0) {
        containerEl.innerHTML = `
          <div class="panel" style="padding: 40px; text-align: center; display: flex; flex-direction: column; align-items: center; gap: var(--space-2);">
            <div style="width: 36px; height: 36px; border-radius: 9999px; background-color: var(--color-pass-bg); color: var(--color-pass); display: flex; align-items: center; justify-content: center; margin-bottom: 4px;">
              <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M20 6L9 17l-5-5"/></svg>
            </div>
            <h3 style="font-size: 14px; font-weight: 600; color: var(--color-text-primary);">Zero Active Architectural Violations</h3>
            <p style="font-size: 12px; color: var(--color-text-secondary); max-width: 480px; margin: 0 auto;">
              The analyzed project cleanly adheres to all configured layers, independence constraints, and visibility contracts.
            </p>
          </div>
        `;
        return;
      }

      containerEl.innerHTML = res.active_violations.map(v => `
        <div class="panel" style="padding: var(--space-4); display: flex; flex-direction: column; gap: var(--space-2); border-left: 3px solid var(--color-err);">
          <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: var(--space-2);">
            <div style="display: flex; align-items: center; gap: var(--space-2);">
              <span class="mono font-semibold text-sm text-[#DC2626]">${v.rule_name}</span>
              <span class="status-indicator err"><span class="status-dot"></span> Violation</span>
            </div>
            <span class="mono text-[11px] text-[#71717A]">
              ${v.location && v.location.file ? `${v.location.file}:${v.location.line}:${v.location.column || 0}` : "Global Scope"}
            </span>
          </div>

          <div style="font-size: 12px; color: var(--color-text-primary); font-weight: 500;">${v.message}</div>

          ${v.dependency_chain && v.dependency_chain.length > 0 ? `
            <div style="background-color: var(--color-surface-panel); border: 1px solid var(--color-border-default); border-radius: 4px; padding: var(--space-3); font-size: 11px;">
              <div style="font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); margin-bottom: 4px;">Import Dependency Chain:</div>
              <div class="mono text-[#09090B]">${v.dependency_chain.join(" &rarr; ")}</div>
            </div>
          ` : ""}

          ${v.remediation_hint ? `
            <div style="background-color: var(--color-surface-subtle); border: 1px solid var(--color-border-subtle); border-radius: 4px; padding: var(--space-3); font-size: 11px;">
              <div style="font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); margin-bottom: 2px;">Remediation Suggestion:</div>
              <div class="text-[#52525B]">${v.remediation_hint}</div>
            </div>
          ` : ""}
        </div>
      `).join("");
    } catch (err) {
      containerEl.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">${err.message}</div>`;
    }
  }

  loadViolations();
}
