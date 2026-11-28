/**
 * Settings View — Vertical Sub-Navigation Showing Real Workspace Configuration, Audit, Rules & Sync.
 */
import { API } from "../core/api.js";
import { store } from "../core/state.js";
import { emptyStateHtml, escapeHtml, showToast } from "../core/dom.js";

export async function renderSettings(container, { isStale }) {
  container.innerHTML = `
    <div class="page-header-bar">
      <div>
        <h1 class="page-title">Settings</h1>
        <p class="page-subtitle">Workspace configuration telemetry, evaluation precedence, remediation safety rules, and plugins.</p>
      </div>
    </div>

    <div class="settings-layout">
      <nav class="settings-nav" aria-label="Settings sections">
        <button class="settings-tab-btn active" data-set-tab="project" type="button">Project</button>
        <button class="settings-tab-btn" data-set-tab="analysis" type="button">Analysis</button>
        <button class="settings-tab-btn" data-set-tab="contracts" type="button">Contracts</button>
        <button class="settings-tab-btn" data-set-tab="remediation" type="button">Remediation</button>
        <button class="settings-tab-btn" data-set-tab="plugins" type="button">Plugins &amp; External</button>
      </nav>

      <div id="settings-panel-host" class="panel panel-body">
        <div class="text-muted">Loading workspace configuration…</div>
      </div>
    </div>
  `;

  const host = document.getElementById("settings-panel-host");
  let activeTab = "project";

  const [project, health, audit, remRules, contractTypes, extDeps] = await Promise.all([
    store.ensureProject(),
    store.ensureHealth(),
    API.auditContracts().catch(() => null),
    API.getRemediationRules().catch(() => ({ rules: [] })),
    API.getContractTypes().catch(() => ({ types: [] })),
    API.getExternalDependencies().catch(() => null),
  ]);
  if (isStale()) return;

  function renderTab() {
    if (activeTab === "project") {
      host.innerHTML = `
        <h2 class="panel-title" style="margin-bottom:12px;">Workspace &amp; Discovery Roots</h2>
        <div class="kv-list">
          <div class="kv-row"><span class="kv-key">Project Name</span><span class="kv-val mono">${escapeHtml(project?.project_name || "—")}</span></div>
          <div class="kv-row"><span class="kv-key">Project Root</span><span class="kv-val mono">${escapeHtml(project?.project_root || "—")}</span></div>
          <div class="kv-row"><span class="kv-key">Source Roots</span><span class="kv-val mono">${escapeHtml((project?.source_roots || []).join(", ") || "—")}</span></div>
          <div class="kv-row"><span class="kv-key">Packages</span><span class="kv-val mono">${escapeHtml((project?.packages || []).join(", ") || "—")}</span></div>
          <div class="kv-row"><span class="kv-key">Persistent AST Cache</span><span class="kv-val">${project?.cache_enabled ? "Enabled" : "Disabled"}</span></div>
        </div>
        <div style="margin-top:16px; padding-top:14px; border-top:1px solid var(--border-subtle); display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:10px;">
          <span class="text-secondary" style="font-size:12px;">Configuration is sourced from <code>buttress.toml</code> and CLI flags.</span>
          <button id="set-force-scan" class="btn btn-primary btn-sm" type="button">Force Rescan Project</button>
        </div>
      `;
      document.getElementById("set-force-scan")?.addEventListener("click", async () => {
        try {
          const res = await API.scanProject(true);
          store.invalidateCache();
          showToast("Scan complete", `${res.total_modules} modules re-indexed.`, "pass");
        } catch (err) {
          showToast("Scan failed", err.message, "err");
        }
      });
    } else if (activeTab === "analysis") {
      const formulas = health?.formulas || {};
      host.innerHTML = `
        <h2 class="panel-title" style="margin-bottom:12px;">Analysis &amp; Configuration Precedence Hierarchy</h2>
        <p class="text-secondary" style="margin-bottom:14px;">Buttress resolves runtime options deterministically without hidden overrides:</p>
        <div class="kv-list" style="margin-bottom:16px;">
          <div class="kv-row"><span class="kv-key">1. CLI Option Override</span><span class="kv-val mono">buttress check --strict / --config</span></div>
          <div class="kv-row"><span class="kv-key">2. Workspace Configuration</span><span class="kv-val mono">buttress.toml / pyproject.toml [tool.buttress]</span></div>
          <div class="kv-row"><span class="kv-key">3. Default Engine Policy</span><span class="kv-val mono">Standard AST + Tarjan SCC</span></div>
        </div>
        <div class="panel-surface panel-body">
          <div style="font-size:11px; font-weight:600; text-transform:uppercase; color:var(--text-muted); margin-bottom:6px;">Metric Definitions</div>
          <div class="mono text-secondary" style="font-size:12px; display:flex; flex-direction:column; gap:4px;">
            <div>${escapeHtml(formulas.instability || "I = Ce / (Ca + Ce)")}</div>
            <div>${escapeHtml(formulas.cycle_density || "cycle_density = cyclic_modules / total_modules")}</div>
          </div>
        </div>
      `;
    } else if (activeTab === "contracts") {
      host.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h2 class="panel-title">Contract Policies &amp; Audit Summary</h2>
          <button id="set-open-contracts" class="btn btn-secondary btn-sm" type="button">Manage Contracts</button>
        </div>
        <div class="kv-list">
          <div class="kv-row"><span class="kv-key">Active Contracts</span><span class="kv-val mono">${audit?.total_contracts ?? project?.total_contracts ?? 0}</span></div>
          <div class="kv-row"><span class="kv-key">Consistency Status</span><span class="kv-val ${audit?.healthy ? "text-pass" : "text-warn"}">${audit ? (audit.healthy ? "Healthy" : "Warnings Present") : "Unknown"}</span></div>
          <div class="kv-row"><span class="kv-key">Rule Conflicts</span><span class="kv-val mono">${(audit?.conflicts || []).length}</span></div>
          <div class="kv-row"><span class="kv-key">Ineffective Declarations</span><span class="kv-val mono">${(audit?.ineffective || []).length}</span></div>
        </div>
      `;
      document.getElementById("set-open-contracts")?.addEventListener("click", () => store.navigate("contracts"));
    } else if (activeTab === "remediation") {
      const rules = remRules?.rules || [];
      host.innerHTML = `
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:12px;">
          <h2 class="panel-title">Registered Remediation Rules (${rules.length})</h2>
          <button id="set-open-rem" class="btn btn-secondary btn-sm" type="button">Open Remediation</button>
        </div>
        ${
          rules.length === 0
            ? emptyStateHtml("No Remediation Rules Reported", "Active remediation metadata could not be enumerated.")
            : `
          <div class="table-scroll">
            <table class="data-table">
              <thead><tr><th scope="col">Rule ID</th><th scope="col">Description</th><th scope="col">Safety</th></tr></thead>
              <tbody>
                ${rules
                  .map(
                    (r) => `
                  <tr>
                    <td class="mono text-strong">${escapeHtml(r.rule_id || r.name || "rule")}</td>
                    <td class="text-secondary">${escapeHtml(r.description || "")}</td>
                    <td class="mono text-secondary">${escapeHtml(r.safety || "safe")}</td>
                  </tr>
                `
                  )
                  .join("")}
              </tbody>
            </table>
          </div>
        `
        }
      `;
      document.getElementById("set-open-rem")?.addEventListener("click", () => store.navigate("remediation"));
    } else {
      const allTypes = contractTypes?.types || [];
      const customPlugins = allTypes.filter((t) => !t.is_builtin && t.contract_type !== "custom" && t.contract_type !== "declarative");
      host.innerHTML = `
        <h2 class="panel-title" style="margin-bottom:12px;">Plugins &amp; External Dependencies</h2>
        <div class="kv-list" style="margin-bottom:16px;">
          <div class="kv-row"><span class="kv-key">Registered Contract Types</span><span class="kv-val mono">${allTypes.length}</span></div>
          <div class="kv-row"><span class="kv-key">Custom Python Contract Plugins</span><span class="kv-val mono">${customPlugins.length}</span></div>
          <div class="kv-row"><span class="kv-key">Dependency Manifest</span><span class="kv-val">${extDeps?.manifest_found ? "Detected" : "Not Found"}</span></div>
        </div>
        ${
          customPlugins.length === 0
            ? emptyStateHtml("No External Contract Plugins Loaded", "Built-in and declarative custom rules handle current contracts. Custom plugins declared in buttress.toml will appear here.")
            : `<div class="mono text-secondary">${customPlugins.map((p) => `${escapeHtml(p.contract_type)} (${escapeHtml(p.class_name)})`).join("<br>")}</div>`
        }
      `;
    }
  }

  container.querySelectorAll("[data-set-tab]").forEach((btn) => {
    btn.addEventListener("click", () => {
      activeTab = btn.getAttribute("data-set-tab");
      container.querySelectorAll("[data-set-tab]").forEach((b) => b.classList.toggle("active", b === btn));
      renderTab();
    });
  });

  renderTab();
}
