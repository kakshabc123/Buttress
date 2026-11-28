/**
 * One-Click Architecture Auto-Remediation & Dependency Synchronization Workbench
 */
import { API } from "../api.js";
import { escapeHtml } from "../state.js";

export async function renderRemediation(container) {
  container.innerHTML = `
    <!-- Top Header -->
    <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: var(--space-3); margin-bottom: var(--space-4);">
      <div class="page-header">
        <h1 class="page-title">One-Click Architecture Auto-Remediation</h1>
        <p class="page-description">Inspect architectural violations, preview surgical AST-aware source diffs, apply safe repairs atomically, and verify post-fix results.</p>
      </div>
      <div style="display: flex; align-items: center; gap: var(--space-2);">
        <select id="sel-rem-scope" class="input" style="width: auto; padding: 6px 12px; font-size: 13px;">
          <option value="project">Scope: Entire Project</option>
          <option value="file">Scope: File</option>
          <option value="contract">Scope: Contract</option>
        </select>
        <button id="btn-fix-all" class="btn btn-primary" disabled>
          <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></svg>
          <span>Fix All Eligible (<span id="lbl-eligible-count">0</span>)</span>
        </button>
      </div>
    </div>

    <!-- Metric KPI Cards -->
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: var(--space-3); margin-bottom: var(--space-4);">
      <div class="panel" style="padding: var(--space-3);">
        <div style="font-size: 11px; text-transform: uppercase; color: var(--color-text-muted); font-weight: 600;">Active Violations</div>
        <div id="stat-total-violations" style="font-size: 22px; font-weight: 700; color: var(--color-text-primary); margin-top: 4px;">-</div>
      </div>
      <div class="panel" style="padding: var(--space-3);">
        <div style="font-size: 11px; text-transform: uppercase; color: var(--color-text-muted); font-weight: 600;">Auto-Fixable</div>
        <div id="stat-fixable-violations" style="font-size: 22px; font-weight: 700; color: #16A34A; margin-top: 4px;">-</div>
      </div>
      <div class="panel" style="padding: var(--space-3);">
        <div style="font-size: 11px; text-transform: uppercase; color: var(--color-text-muted); font-weight: 600;">Files Affected</div>
        <div id="stat-files-affected" style="font-size: 22px; font-weight: 700; color: #2563EB; margin-top: 4px;">-</div>
      </div>
      <div class="panel" style="padding: var(--space-3);">
        <div style="font-size: 11px; text-transform: uppercase; color: var(--color-text-muted); font-weight: 600;">Stored Transactions</div>
        <div id="stat-stored-tx" style="font-size: 22px; font-weight: 700; color: var(--color-text-primary); margin-top: 4px;">-</div>
      </div>
    </div>

    <!-- Active Remediation Proposals Section -->
    <div id="remediation-proposals-panel" class="space-y-4" style="margin-bottom: var(--space-5);">
      <div style="font-size: 12px; color: var(--color-text-muted);">Evaluating architectural repair proposals...</div>
    </div>

    <!-- Remediation History & Safe Rollback Section -->
    <div class="panel" style="margin-bottom: var(--space-5);">
      <div class="panel-header">
        <span>Remediation Transaction History & Safe Rollback</span>
        <button id="btn-refresh-history" class="btn btn-secondary btn-sm">Refresh History</button>
      </div>
      <div id="remediation-history-container" style="padding: var(--space-3);">
        <div style="font-size: 12px; color: var(--color-text-muted);">Loading transaction history...</div>
      </div>
    </div>

    <!-- Diff Preview Modal / Drawer Overlay -->
    <div id="diff-modal" style="display: none; position: fixed; inset: 0; background: rgba(0,0,0,0.6); z-index: 1000; align-items: center; justify-content: center; padding: 20px;">
      <div style="background: var(--color-surface); border: 1px solid var(--color-border-default); border-radius: 8px; width: 100%; max-width: 850px; max-height: 85vh; display: flex; flex-direction: column; overflow: hidden; box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.2);">
        <div style="padding: var(--space-3) var(--space-4); border-bottom: 1px solid var(--color-border-default); display: flex; align-items: center; justify-content: space-between; background: var(--color-surface-panel);">
          <div>
            <span id="diff-modal-title" style="font-weight: 600; font-size: 14px; color: var(--color-text-primary);">Diff Preview</span>
            <div id="diff-modal-subtitle" class="mono" style="font-size: 11px; color: var(--color-text-muted); margin-top: 2px;"></div>
          </div>
          <button id="btn-close-diff-modal" class="btn btn-secondary btn-sm">&times;</button>
        </div>
        <div style="padding: var(--space-3) var(--space-4); background: var(--color-surface-subtle); border-bottom: 1px solid var(--color-border-subtle); font-size: 12px;">
          <div id="diff-modal-explanation" style="font-weight: 500; color: var(--color-text-primary);"></div>
          <div style="margin-top: 4px; display: flex; gap: var(--space-3); font-size: 11px;">
            <span id="diff-modal-lines-add" style="color: #16A34A; font-weight: 600;">+0 lines</span>
            <span id="diff-modal-lines-del" style="color: #DC2626; font-weight: 600;">-0 lines</span>
            <span id="diff-modal-safety" style="color: var(--color-text-muted);">Safety: Safe</span>
          </div>
        </div>
        <div id="diff-modal-body" style="padding: var(--space-3); overflow-y: auto; flex: 1; background: #0F172A; color: #F8FAFC; font-family: monospace; font-size: 12px; line-height: 1.5; white-space: pre-wrap;">
        </div>
        <div style="padding: var(--space-3) var(--space-4); border-top: 1px solid var(--color-border-default); display: flex; align-items: center; justify-content: flex-end; gap: var(--space-2); background: var(--color-surface-panel);">
          <button id="btn-cancel-diff" class="btn btn-secondary">Close</button>
          <button id="btn-apply-single-fix" class="btn btn-primary">Apply Fix</button>
        </div>
      </div>
    </div>

    <!-- Legacy Dependency Synchronization Section (Preserved) -->
    <div class="panel">
      <div class="panel-header" style="display: flex; align-items: center; justify-content: space-between;">
        <span>Configuration Boundary Sync (buttress.toml)</span>
        <button id="btn-apply-sync" class="btn btn-secondary btn-sm">Apply Sync Changes</button>
      </div>
      <div id="sync-proposals-panel" style="padding: var(--space-3);">
        <div style="font-size: 12px; color: var(--color-text-muted);">Computing dependency synchronization proposals...</div>
      </div>
    </div>
  `;

  let currentPlan = null;
  let activeProposalForModal = null;

  // Event Listeners
  document.getElementById("sel-rem-scope").addEventListener("change", () => loadPlan());
  document.getElementById("btn-refresh-history").addEventListener("click", () => loadHistory());
  document.getElementById("btn-close-diff-modal").addEventListener("click", () => closeDiffModal());
  document.getElementById("btn-cancel-diff").addEventListener("click", () => closeDiffModal());

  document.getElementById("btn-fix-all").addEventListener("click", async () => {
    if (!currentPlan || currentPlan.eligible_proposals_count === 0) return;
    const count = currentPlan.eligible_proposals_count;
    const files = currentPlan.total_files;

    if (!confirm(`Are you sure you want to apply all ${count} automatically fixable architectural repair(s) across ${files} file(s)?\n\nAll changes are backed up and can be safely undone.`)) {
      return;
    }

    try {
      const res = await API.applyRemediation({ scope: document.getElementById("sel-rem-scope").value });
      alert(`Remediation applied successfully!\nTransaction ID: ${res.transaction.tx_id}\n\nVerification: ${res.verification.message}`);
      loadPlan();
      loadHistory();
    } catch (e) {
      alert(`Remediation failed: ${e.message}`);
    }
  });

  document.getElementById("btn-apply-single-fix").addEventListener("click", async () => {
    if (!activeProposalForModal) return;
    const prop = activeProposalForModal;

    if (!confirm(`Apply architectural repair for '${prop.rule_name}' in '${prop.file_path}'?`)) {
      return;
    }

    try {
      const res = await API.applyRemediation({ finding_id: prop.finding_id });
      alert(`Fix applied successfully!\nTransaction ID: ${res.transaction.tx_id}\n\nVerification: ${res.verification.message}`);
      closeDiffModal();
      loadPlan();
      loadHistory();
    } catch (e) {
      alert(`Failed to apply fix: ${e.message}`);
    }
  });

  document.getElementById("btn-apply-sync").addEventListener("click", async () => {
    if (!confirm("Are you sure you want to apply these dependency synchronization proposals to buttress.toml?")) {
      return;
    }
    try {
      const res = await API.applySync();
      alert(`Dependency synchronization applied successfully. Configuration file updated: ${res.changed ? "Yes" : "No changes required"}.`);
      loadSyncProposals();
    } catch (e) {
      alert(`Sync failed: ${e.message}`);
    }
  });

  // Data Loaders
  async function loadPlan() {
    const scope = document.getElementById("sel-rem-scope").value;
    const panel = document.getElementById("remediation-proposals-panel");
    panel.innerHTML = `<div style="font-size: 12px; color: var(--color-text-muted);">Evaluating architectural repair proposals...</div>`;

    try {
      currentPlan = await API.getRemediationPlan({ scope });
      const proposals = currentPlan.proposals || [];
      const eligibleCount = currentPlan.eligible_proposals_count || 0;

      // Update KPI
      document.getElementById("stat-total-violations").textContent = currentPlan.total_proposals;
      document.getElementById("stat-fixable-violations").textContent = eligibleCount;
      document.getElementById("stat-files-affected").textContent = currentPlan.total_files;
      document.getElementById("lbl-eligible-count").textContent = eligibleCount;
      document.getElementById("btn-fix-all").disabled = eligibleCount === 0;

      if (proposals.length === 0) {
        panel.innerHTML = `
          <div class="panel empty-state">
            <div class="empty-state-title">Zero Active Violations</div>
            <p class="empty-state-desc">All architectural contracts and boundary rules are cleanly satisfied. No repairs required.</p>
          </div>
        `;
        return;
      }

      panel.innerHTML = `
        <div class="panel">
          <div class="panel-header">
            <span>Proposed Architectural Repairs</span>
            <span class="mono text-[11px] font-normal">${proposals.length} evaluated, ${eligibleCount} auto-fixable</span>
          </div>
          <table class="table">
            <thead>
              <tr>
                <th>Contract & Rule</th>
                <th>Target File</th>
                <th>Classification</th>
                <th>Proposed Explanation</th>
                <th style="text-align: right;">Action</th>
              </tr>
            </thead>
            <tbody>
              ${proposals.map(p => {
                let badgeClass = "pass";
                let badgeText = "Auto-Fixable";
                if (p.fixability === "requires_input") { badgeClass = "warn"; badgeText = "Needs Input"; }
                else if (p.fixability === "blocked") { badgeClass = "err"; badgeText = "Blocked"; }
                else if (p.fixability === "manual") { badgeClass = "muted"; badgeText = "Manual Fix"; }

                return `
                  <tr>
                    <td>
                      <div class="mono font-semibold text-xs text-[#09090B]">${p.rule_name}</div>
                      <div class="mono text-[10px] text-[#71717A]">${p.rule_id}</div>
                    </td>
                    <td class="mono text-xs text-[#2563EB]">${p.file_path || "(none)"}</td>
                    <td>
                      <span class="status-indicator ${badgeClass}"><span class="status-dot"></span> ${badgeText}</span>
                    </td>
                    <td style="font-size: 12px; color: var(--color-text-primary); max-width: 320px;">
                      ${p.explanation}
                      ${p.blocked_reason ? `<div style="color: #DC2626; font-size: 11px; margin-top: 2px;">Reason: ${p.blocked_reason}</div>` : ""}
                    </td>
                    <td style="text-align: right; white-space: nowrap;">
                      ${p.diff ? `
                        <button class="btn btn-secondary btn-sm btn-inspect-diff" data-finding-id="${p.finding_id}">Inspect Diff</button>
                      ` : ""}
                      ${p.fixability === "automatic" ? `
                        <button class="btn btn-primary btn-sm btn-quick-fix" data-finding-id="${p.finding_id}" style="margin-left: 4px;">Quick Fix</button>
                      ` : ""}
                    </td>
                  </tr>
                `;
              }).join("")}
            </tbody>
          </table>
        </div>
      `;

      // Attach button events
      panel.querySelectorAll(".btn-inspect-diff").forEach(btn => {
        btn.addEventListener("click", async () => {
          const fid = btn.getAttribute("data-finding-id");
          let prop = null;
          try {
            prop = await API.getRemediationPreview(fid);
          } catch (_err) {
            prop = currentPlan.proposals.find(p => p.finding_id === fid);
          }
          if (prop) openDiffModal(prop);
        });
      });

      panel.querySelectorAll(".btn-quick-fix").forEach(btn => {
        btn.addEventListener("click", async () => {
          const fid = btn.getAttribute("data-finding-id");
          const prop = currentPlan.proposals.find(p => p.finding_id === fid);
          if (!prop) return;
          if (!confirm(`Apply architectural repair for '${prop.rule_name}' in '${prop.file_path}'?`)) return;

          try {
            const res = await API.applyRemediation({ finding_id: fid });
            alert(`Fix applied successfully!\nTransaction ID: ${res.transaction.tx_id}\n\nVerification: ${res.verification.message}`);
            loadPlan();
            loadHistory();
          } catch (e) {
            alert(`Failed to apply fix: ${e.message}`);
          }
        });
      });

    } catch (err) {
      panel.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">Failed to load remediation plan: ${err.message}</div>`;
    }
  }

  async function loadHistory() {
    const containerEl = document.getElementById("remediation-history-container");
    try {
      const res = await API.getRemediationHistory();
      const txs = res.transactions || [];
      document.getElementById("stat-stored-tx").textContent = txs.length;

      if (txs.length === 0) {
        containerEl.innerHTML = `<div style="font-size: 12px; color: var(--color-text-muted);">No remediation transactions recorded yet.</div>`;
        return;
      }

      containerEl.innerHTML = `
        <table class="table" style="font-size: 12px;">
          <thead>
            <tr>
              <th>Transaction ID</th>
              <th>Date & Time</th>
              <th>Scope</th>
              <th>Files Modified</th>
              <th>Status</th>
              <th style="text-align: right;">Action</th>
            </tr>
          </thead>
          <tbody>
            ${txs.map(t => {
              const dt = new Date(t.timestamp * 1000).toLocaleString();
              const isRolledBack = t.rolled_back;
              return `
                <tr>
                  <td class="mono font-semibold">${t.tx_id}</td>
                  <td class="mono text-xs text-[#52525B]">${dt}</td>
                  <td>${t.scope}</td>
                  <td class="mono text-xs">${t.modified_files.join(", ")}</td>
                  <td>
                    ${isRolledBack
                      ? `<span class="status-indicator err"><span class="status-dot"></span> Rolled Back</span>`
                      : `<span class="status-indicator pass"><span class="status-dot"></span> Active</span>`}
                  </td>
                  <td style="text-align: right;">
                    ${!isRolledBack ? `
                      <button class="btn btn-secondary btn-sm btn-undo-tx" data-tx-id="${t.tx_id}">Undo</button>
                    ` : `<span class="mono text-[11px] text-[#71717A]">Restored</span>`}
                  </td>
                </tr>
              `;
            }).join("")}
          </tbody>
        </table>
      `;

      containerEl.querySelectorAll(".btn-undo-tx").forEach(btn => {
        btn.addEventListener("click", async () => {
          const txId = btn.getAttribute("data-tx-id");
          if (!confirm(`Are you sure you want to rollback transaction '${txId}'?\n\nThis will safely restore all modified files to their exact pre-remediation state.`)) {
            return;
          }
          try {
            const res = await API.undoRemediation(txId);
            alert(`Rollback successful for ${txId}!\n${res.verification.message}`);
            loadPlan();
            loadHistory();
          } catch (e) {
            alert(`Rollback failed: ${e.message}`);
          }
        });
      });

    } catch (err) {
      containerEl.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">Failed to load history: ${err.message}</div>`;
    }
  }

  function openDiffModal(proposal) {
    activeProposalForModal = proposal;
    const modal = document.getElementById("diff-modal");
    document.getElementById("diff-modal-title").textContent = proposal.rule_name;
    document.getElementById("diff-modal-subtitle").textContent = proposal.file_path || "";
    document.getElementById("diff-modal-explanation").textContent = proposal.explanation;

    const diff = proposal.diff;
    if (diff) {
      document.getElementById("diff-modal-lines-add").textContent = `+${diff.added_lines} lines`;
      document.getElementById("diff-modal-lines-del").textContent = `-${diff.removed_lines} lines`;
      document.getElementById("diff-modal-safety").textContent = `Safety: ${proposal.safety}`;

      // Format diff lines nicely
      const rawDiff = diff.unified_diff || "";
      const formatted = rawDiff.split("\n").map(l => {
        if (l.startsWith("+") && !l.startsWith("+++")) {
          return `<span style="color: #4ADE80; background: rgba(74, 222, 128, 0.1); display: block;">${escapeHtml(l)}</span>`;
        } else if (l.startsWith("-") && !l.startsWith("---")) {
          return `<span style="color: #F87171; background: rgba(248, 113, 113, 0.1); display: block;">${escapeHtml(l)}</span>`;
        } else if (l.startsWith("@@")) {
          return `<span style="color: #60A5FA; display: block; margin: 4px 0;">${escapeHtml(l)}</span>`;
        }
        return `<span>${escapeHtml(l)}</span>\n`;
      }).join("");

      document.getElementById("diff-modal-body").innerHTML = formatted || "<em>(Empty diff)</em>";
    } else {
      document.getElementById("diff-modal-body").innerHTML = "<em>No diff generated for this proposal.</em>";
    }

    document.getElementById("btn-apply-single-fix").style.display = proposal.fixability === "automatic" ? "inline-block" : "none";
    modal.style.display = "flex";
  }

  function closeDiffModal() {
    document.getElementById("diff-modal").style.display = "none";
    activeProposalForModal = null;
  }

  async function loadRulesCount() {
    try {
      await API.getRemediationRules();
    } catch (_err) {
      // Optional metadata preload
    }
  }

  async function loadSyncProposals() {
    const panel = document.getElementById("sync-proposals-panel");
    try {
      const res = await API.getSyncPreview();
      const entries = Object.entries(res.proposals || {});

      if (entries.length === 0) {
        panel.innerHTML = `
          <div style="font-size: 12px; color: var(--color-text-muted);">
            All declared module dependencies in buttress.toml match the actual static imports detected across project source files.
          </div>
        `;
        return;
      }

      panel.innerHTML = `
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
      `;
    } catch (err) {
      panel.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">${err.message}</div>`;
    }
  }

  // Initial loads
  loadRulesCount();
  loadPlan();
  loadHistory();
  loadSyncProposals();
}
