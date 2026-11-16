/**
 * Contracts & Policies View Controller
 * Supports viewing, creating, deleting, and testing architectural contracts.
 */
import { API } from "../api.js";

export async function renderContracts(container) {
  container.innerHTML = `
    <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: var(--space-3);">
      <div class="page-header">
        <h1 class="page-title">Architectural Contracts & Policies</h1>
        <p class="page-description">Enforced layer hierarchies, prohibited dependencies, and encapsulation boundaries.</p>
      </div>
      <div style="display: flex; gap: var(--space-2);">
        <button id="btn-toggle-new-contract" class="btn btn-secondary">New Contract</button>
        <button id="btn-run-check" class="btn btn-primary">Run Architecture Check</button>
      </div>
    </div>

    <!-- New Contract Form (Collapsible) -->
    <div id="new-contract-panel" class="panel" style="display: none; padding: var(--space-4); margin-top: var(--space-4);">
      <div class="panel-header" style="margin: -16px -16px 16px -16px;">
        <span>Create Architectural Contract</span>
        <button id="btn-cancel-new-contract" class="btn btn-secondary btn-sm">Cancel</button>
      </div>
      <form id="create-contract-form" style="display: flex; flex-direction: column; gap: var(--space-3);">
        <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: var(--space-3);">
          <div>
            <label style="font-size: 11px; font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); display: block; margin-bottom: 4px;">Contract Name</label>
            <input type="text" id="contract-name" class="input mono" style="width: 100%;" placeholder="e.g. DomainIsolation" required>
          </div>
          <div>
            <label style="font-size: 11px; font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); display: block; margin-bottom: 4px;">Contract Type</label>
            <select id="contract-type" class="select" style="width: 100%;">
              <option value="forbidden">Forbidden (Prohibit dependencies between modules)</option>
              <option value="layers">Layers (Strict top-to-bottom hierarchy)</option>
              <option value="independence">Independence (Mutual isolation between modules)</option>
              <option value="protected">Protected (Restrict internal package access)</option>
            </select>
          </div>
          <div>
            <label style="font-size: 11px; font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); display: block; margin-bottom: 4px;">Severity</label>
            <select id="contract-severity" class="select" style="width: 100%;">
              <option value="error">Error (Fails build / CI)</option>
              <option value="warning">Warning (Reports drift)</option>
            </select>
          </div>
        </div>

        <div>
          <label style="font-size: 11px; font-weight: 600; text-transform: uppercase; color: var(--color-text-muted); display: block; margin-bottom: 4px;">Description</label>
          <input type="text" id="contract-desc" class="input" style="width: 100%;" placeholder="Purpose and rationale of this architectural rule...">
        </div>

        <div style="display: flex; justify-content: flex-end; gap: var(--space-2); margin-top: var(--space-2);">
          <button type="submit" class="btn btn-primary">Save Contract</button>
        </div>
      </form>
    </div>

    <!-- Contracts List -->
    <div id="contracts-list" class="space-y-4" style="margin-top: var(--space-4);">
      <div style="font-size: 12px; color: var(--color-text-muted);">Loading contracts...</div>
    </div>
  `;

  const newContractPanel = document.getElementById("new-contract-panel");
  const toggleBtn = document.getElementById("btn-toggle-new-contract");
  const cancelBtn = document.getElementById("btn-cancel-new-contract");

  toggleBtn.addEventListener("click", () => {
    newContractPanel.style.display = newContractPanel.style.display === "none" ? "block" : "none";
  });
  cancelBtn.addEventListener("click", () => {
    newContractPanel.style.display = "none";
  });

  window.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && newContractPanel.style.display !== "none") {
      newContractPanel.style.display = "none";
    }
  });

  document.getElementById("create-contract-form").addEventListener("submit", async (e) => {
    e.preventDefault();
    const name = document.getElementById("contract-name").value.trim();
    const type = document.getElementById("contract-type").value;
    const severity = document.getElementById("contract-severity").value;
    const description = document.getElementById("contract-desc").value.trim();

    try {
      await API.createContract({ name, type, severity, description });
      newContractPanel.style.display = "none";
      document.getElementById("create-contract-form").reset();
      loadContracts();
    } catch (err) {
      alert(`Failed to create contract: ${err.message}`);
    }
  });

  document.getElementById("btn-run-check").addEventListener("click", async () => {
    const btn = document.getElementById("btn-run-check");
    btn.textContent = "Checking...";
    try {
      const res = await API.runCheck();
      alert(`Architecture Check Result: ${res.passed ? "PASSED (0 violations)" : "FAILED (" + res.active_count + " violations)"}`);
    } catch (e) {
      alert(`Check failed: ${e.message}`);
    } finally {
      btn.textContent = "Run Architecture Check";
    }
  });

  window.deleteContractItem = async (contractName) => {
    if (!confirm(`Are you sure you want to delete contract '${contractName}'?`)) {
      return;
    }
    try {
      await API.deleteContract(contractName);
      loadContracts();
    } catch (err) {
      alert(`Failed to delete contract: ${err.message}`);
    }
  };

  async function loadContracts() {
    const listContainer = document.getElementById("contracts-list");
    try {
      const res = await API.getContracts();
      if (!res.contracts || res.contracts.length === 0) {
        listContainer.innerHTML = `
          <div class="panel empty-state">
            <div class="empty-state-title">No Architectural Contracts Configured</div>
            <p class="empty-state-desc">No boundary rules are currently defined in buttress.toml. Click 'New Contract' above to enforce layer hierarchies, forbidden dependencies, or module independence.</p>
          </div>
        `;
        return;
      }

      listContainer.innerHTML = res.contracts.map(c => `
        <div class="panel" style="padding: var(--space-4); display: flex; flex-direction: column; gap: var(--space-2);">
          <div style="display: flex; align-items: center; justify-content: space-between;">
            <div style="display: flex; align-items: center; gap: var(--space-2);">
              <span class="mono font-semibold text-sm text-[#09090B]">${c.name}</span>
              <span class="status-indicator pass">
                <span class="status-dot"></span> Active
              </span>
            </div>
            <button class="btn btn-secondary btn-sm" onclick="window.deleteContractItem('${c.name}')" style="color: var(--color-err);">Delete</button>
          </div>
          <div style="font-size: 12px; color: var(--color-text-secondary);">${c.description || "Enforcing architectural isolation rules."}</div>
          <div class="mono text-[11px] text-[#71717A] pt-1 border-t border-[#F4F4F5]">
            Contract Engine: ${c.type} • Severity: ${c.severity}
          </div>
        </div>
      `).join("");
    } catch (err) {
      listContainer.innerHTML = `<div style="color: var(--color-err); font-size: 12px;">${err.message}</div>`;
    }
  }

  loadContracts();
}
