/**
 * Violations & Diagnostics View Controller
 */
import { API } from "../api.js";
import { escapeHtml } from "../state.js";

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
          <div class="panel empty-state">
            <div class="empty-state-icon" style="background-color: var(--color-pass-bg); color: var(--color-pass);">
              <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M20 6L9 17l-5-5"/></svg>
            </div>
            <div class="empty-state-title">Zero Active Architectural Violations</div>
            <p class="empty-state-desc">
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
              <span class="mono font-semibold text-sm text-[#DC2626]">${escapeHtml(v.rule_name)}</span>
              <span class="status-indicator err"><span class="status-dot"></span> Violation</span>
            </div>
            <span class="mono text-[11px] text-[#71717A]">
              ${v.location && v.location.file ? `${escapeHtml(v.location.file)}:${v.location.line}:${v.location.column || 0}` : "Global Scope"}
            </span>
          </div>

          <div style="font-size: 12px; color: var(--color-text-primary); font-weight: 500;">${escapeHtml(v.message)}</div>

          ${v.dependency_chain && v.dependency_chain.length > 0 ? `
            <div style="background-color: var(--color-surface-panel); border: 1px solid var(--color-border-default); border-radius: 4px; padding: var(--space-3); font-size: 11px;">
              <div style="font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); margin-bottom: 4px;">Import Dependency Chain:</div>
              <div class="mono text-[#09090B]">${v.dependency_chain.map(m => escapeHtml(m)).join(" &rarr; ")}</div>
            </div>
          ` : ""}

          ${v.remediation_hint ? `
            <div style="background-color: var(--color-surface-subtle); border: 1px solid var(--color-border-subtle); border-radius: 4px; padding: var(--space-3); font-size: 11px;">
              <div style="font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); margin-bottom: 2px;">Remediation Suggestion:</div>
              <div class="text-[#52525B]">${escapeHtml(v.remediation_hint)}</div>
            </div>
          ` : ""}

          <div style="display: flex; align-items: center; justify-content: flex-end; gap: var(--space-2); margin-top: 4px;">
            <button class="btn btn-secondary btn-sm btn-violation-detail" data-finding-id="${escapeHtml(v.id)}">Details</button>
            <a href="#remediation" class="btn btn-secondary btn-sm" style="text-decoration: none;">
              Open in Remediation Workbench &rarr;
            </a>
          </div>
          <div class="violation-detail-drawer mono text-xs text-[#52525B]" style="display: none; padding-top: 6px; border-top: 1px solid var(--color-border-subtle);"></div>
        </div>
      `).join("");

      containerEl.querySelectorAll(".btn-violation-detail").forEach(btn => {
        btn.addEventListener("click", async () => {
          const fid = btn.getAttribute("data-finding-id");
          const card = btn.closest(".panel");
          const drawer = card ? card.querySelector(".violation-detail-drawer") : null;
          if (!drawer || !fid) return;
          try {
            const detail = await API.getViolationDetails(fid);
            drawer.style.display = "block";
            drawer.textContent = `ID: ${detail.id} | Importer: ${detail.importer || "-"} | Imported: ${detail.imported || "-"}`;
          } catch (e) {
            drawer.style.display = "block";
            drawer.textContent = e.message;
          }
        });
      });
    } catch (err) {
      containerEl.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">${escapeHtml(err.message)}</div>`;
    }
  }

  loadViolations();
}
