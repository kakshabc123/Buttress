/**
 * Contracts & Policies View Controller
 */
import { API } from "../api.js";

export async function renderContracts(container) {
  container.innerHTML = `
    <div style="display: flex; align-items: center; justify-content: space-between;">
      <div class="page-header">
        <h1 class="page-title">Architectural Contracts & Policies</h1>
        <p class="page-description">Enforced layer hierarchies, prohibited dependencies, and encapsulation boundaries.</p>
      </div>
      <button id="btn-run-check" class="btn btn-primary">Run Architecture Check</button>
    </div>

    <div id="contracts-list" class="space-y-4">
      <div style="font-size: 12px; color: var(--color-text-muted);">Loading contracts...</div>
    </div>
  `;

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

  const listContainer = document.getElementById("contracts-list");
  try {
    const res = await API.getContracts();
    if (res.contracts.length === 0) {
      listContainer.innerHTML = `
        <div class="panel" style="padding: 24px; text-align: center; color: var(--color-text-muted); font-size: 12px;">
          No custom contracts configured in buttress.toml. Default hexagonal boundary enforcement active.
        </div>
      `;
      return;
    }

    listContainer.innerHTML = res.contracts.map(c => `
      <div class="panel" style="padding: var(--space-4); display: flex; flex-direction: column; gap: var(--space-2);">
        <div style="display: flex; align-items: center; justify-content: space-between;">
          <span class="mono font-semibold text-sm text-[#09090B]">${c.name}</span>
          <span class="status-indicator pass">
            <span class="status-dot"></span> Active
          </span>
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

