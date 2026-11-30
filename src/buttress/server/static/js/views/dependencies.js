/**
 * Dependency Explorer View — Module Incoming/Outgoing Graph Relations, Shortest Path & External Manifest Audit.
 */
import { API } from "../core/api.js";
import { store } from "../core/state.js";
import { emptyStateHtml, escapeHtml } from "../core/dom.js";

export async function renderDependencies(container, { isStale }) {
  container.innerHTML = `
    <div class="page-header-bar">
      <div>
        <h1 class="page-title">Dependency Explorer</h1>
        <p class="page-subtitle">Inspect incoming and outgoing module relationships, trace transitive paths, and audit third-party dependencies.</p>
      </div>
      <div class="tab-bar" role="tablist" aria-label="Dependency mode">
        <button class="tab-btn active" data-dep-mode="modules" type="button">Module Relations</button>
        <button class="tab-btn" data-dep-mode="path" type="button">Path Tracer</button>
        <button class="tab-btn" data-dep-mode="external" type="button">External Packages</button>
      </div>
    </div>

    <div id="dep-mode-modules" class="split-workbench-3">
      <div class="panel">
        <div class="filter-toolbar" style="flex-direction:column; align-items:stretch;">
          <input id="dep-search-input" class="input input-sm mono" type="search" placeholder="Find module…" aria-label="Search modules">
          <button id="btn-inspect-dep" class="btn btn-primary btn-sm" type="button">Inspect Selected</button>
        </div>
        <div id="dep-module-list" class="item-list"></div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <span class="panel-title" id="dep-center-title">Select a module</span>
          <div class="tab-bar">
            <button class="tab-btn active" id="tab-dep-outgoing" type="button">Outgoing</button>
            <button class="tab-btn" id="tab-dep-incoming" type="button">Incoming</button>
          </div>
        </div>
        <div id="dep-edges-table-wrap">
          ${emptyStateHtml("No Module Selected", "Choose a module from the left index or search bar to inspect imports and dependents.")}
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <span class="panel-title">Module Summary</span>
        </div>
        <div class="panel-body" id="dep-details-panel">
          <div class="text-muted">Select a module to inspect metadata.</div>
        </div>
      </div>
    </div>

    <div id="dep-mode-path" style="display:none;" class="panel panel-body">
      <div style="display:grid; grid-template-columns:1fr 1fr auto; gap:12px; align-items:end; margin-bottom:16px;">
        <div>
          <label for="path-source" style="display:block; font-size:11px; font-weight:600; color:var(--text-muted); margin-bottom:4px;">Source Module</label>
          <select id="path-source" class="select mono" style="width:100%;"></select>
        </div>
        <div>
          <label for="path-target" style="display:block; font-size:11px; font-weight:600; color:var(--text-muted); margin-bottom:4px;">Target Module</label>
          <select id="path-target" class="select mono" style="width:100%;"></select>
        </div>
        <button id="btn-trace-path" class="btn btn-primary" type="button">Trace Shortest Path</button>
      </div>
      <div id="path-result-body">${emptyStateHtml("Ready to Trace", "Select a source and target module to compute the shortest import chain.")}</div>
    </div>

    <div id="dep-mode-external" style="display:none;" class="panel">
      <div class="filter-toolbar">
        <div class="filter-group">
          <label style="display:flex; align-items:center; gap:6px; font-size:12px;"><input type="checkbox" id="ext-opt" checked> Include Optional</label>
          <label style="display:flex; align-items:center; gap:6px; font-size:12px;"><input type="checkbox" id="ext-dev"> Include Dev</label>
          <label style="display:flex; align-items:center; gap:6px; font-size:12px;"><input type="checkbox" id="ext-cond"> Strict Conditional</label>
        </div>
        <button id="btn-refresh-ext" class="btn btn-secondary btn-sm" type="button">Refresh External Check</button>
      </div>
      <div id="ext-deps-body" class="panel-body text-muted">Loading external dependency audit…</div>
    </div>
  `;

  const graph = await store.ensureGraph();
  if (isStale()) return;

  const nodes = (graph.nodes || []).slice().sort((a, b) => a.id.localeCompare(b.id));
  const edges = graph.edges || [];

  const listEl = document.getElementById("dep-module-list");
  const searchEl = document.getElementById("dep-search-input");
  const detailsEl = document.getElementById("dep-details-panel");
  const edgesWrap = document.getElementById("dep-edges-table-wrap");
  const centerTitle = document.getElementById("dep-center-title");
  const tabOut = document.getElementById("tab-dep-outgoing");
  const tabIn = document.getElementById("tab-dep-incoming");

  let selectedModId = store.get().selectedModule || (nodes[0]?.id || null);
  let activeDirection = "outgoing";
  let currentModuleDetail = null;
  let modSeq = 0;
  let pathSeq = 0;
  let extSeq = 0;

  function renderModuleList() {
    const q = searchEl.value.trim().toLowerCase();
    const filtered = q ? nodes.filter((n) => n.id.toLowerCase().includes(q)) : nodes;
    if (filtered.length === 0) {
      listEl.innerHTML = `<div class="panel-body text-muted">No matching modules.</div>`;
      return;
    }
    listEl.innerHTML = filtered
      .map(
        (n) => `
      <button class="item-list-btn ${n.id === selectedModId ? "active" : ""}" data-mod="${escapeHtml(n.id)}" type="button">
        <span class="mono text-strong truncate" style="font-size:12px; font-weight:500;">${escapeHtml(n.id)}</span>
        <span class="text-muted" style="font-size:11px;">Ce ${n.efferent_ce} · Ca ${n.afferent_ca}</span>
      </button>
    `
      )
      .join("");
    listEl.querySelectorAll(".item-list-btn").forEach((btn) => {
      btn.addEventListener("click", () => loadModuleRelations(btn.getAttribute("data-mod")));
    });
  }

  function renderDirectionTable() {
    if (!currentModuleDetail) return;
    const mod = currentModuleDetail;
    const rows = activeDirection === "outgoing" ? mod.direct_imports || [] : mod.direct_dependents || [];
    centerTitle.textContent = `${mod.module_id} (${rows.length} ${activeDirection})`;

    if (rows.length === 0) {
      edgesWrap.innerHTML = emptyStateHtml(`No ${activeDirection} dependencies`, `Module ${mod.module_id} has zero ${activeDirection} edges.`);
      return;
    }

    edgesWrap.innerHTML = `
      <div class="table-scroll">
        <table class="data-table">
          <thead>
            <tr>
              <th scope="col">${activeDirection === "outgoing" ? "Target Module" : "Importing Module"}</th>
              <th scope="col">Edge Kind</th>
              <th scope="col">Symbols</th>
              <th scope="col" style="text-align:right;">Pivot</th>
            </tr>
          </thead>
          <tbody>
            ${rows
        .map((peerId) => {
          const edgeMeta = activeDirection === "outgoing"
            ? edges.find((e) => e.source === mod.module_id && e.target === peerId)
            : edges.find((e) => e.source === peerId && e.target === mod.module_id);
          const syms = (edgeMeta?.symbols || []).slice(0, 4).join(", ") || "module import";
          const kind = edgeMeta?.is_type_checking ? "TYPE_CHECKING" : "Runtime";
          return `
                <tr>
                  <td class="mono text-strong">${escapeHtml(peerId)}</td>
                  <td class="text-secondary">${escapeHtml(kind)}</td>
                  <td class="mono text-muted" style="font-size:11.5px;">${escapeHtml(syms)}</td>
                  <td style="text-align:right;">
                    <button class="btn btn-secondary btn-sm btn-dep-pivot" data-mod="${escapeHtml(peerId)}" type="button">Explore</button>
                  </td>
                </tr>
              `;
        })
        .join("")}
          </tbody>
        </table>
      </div>
    `;
    edgesWrap.querySelectorAll(".btn-dep-pivot").forEach((btn) => {
      btn.addEventListener("click", () => loadModuleRelations(btn.getAttribute("data-mod")));
    });
  }

  async function loadModuleRelations(modId) {
    if (!modId) return;
    const seq = ++modSeq;
    selectedModId = modId;
    store.set({ selectedModule: modId });
    renderModuleList();
    detailsEl.innerHTML = `<div class="text-muted">Loading details…</div>`;

    try {
      const mod = await API.getModule(modId);
      if (isStale() || seq !== modSeq) return;
      currentModuleDetail = mod;
      renderDirectionTable();

      detailsEl.innerHTML = `
        <div class="kv-list">
          <div class="kv-row"><span class="kv-key">Module</span><span class="kv-val mono">${escapeHtml(mod.module_id)}</span></div>
          <div class="kv-row"><span class="kv-key">Package</span><span class="kv-val mono">${escapeHtml(mod.package)}</span></div>
          <div class="kv-row"><span class="kv-key">Incoming (Ca)</span><span class="kv-val mono">${mod.afferent_ca}</span></div>
          <div class="kv-row"><span class="kv-key">Outgoing (Ce)</span><span class="kv-val mono">${mod.efferent_ce}</span></div>
          <div class="kv-row"><span class="kv-key">Instability</span><span class="kv-val mono">${Number(mod.instability).toFixed(2)}</span></div>
          <div class="kv-row"><span class="kv-key">Cycle Status</span><span class="kv-val ${mod.in_cycle ? "text-err" : "text-pass"}">${mod.in_cycle ? "In Cycle" : "Clean"}</span></div>
        </div>
        <div style="margin-top:12px;">
          <button id="btn-dep-open-inspector" class="btn btn-primary btn-sm" style="width:100%;" type="button">Open Module Inspector</button>
        </div>
      `;
      document.getElementById("btn-dep-open-inspector")?.addEventListener("click", () => {
        store.navigate("inspector", { moduleId: mod.module_id });
      });
    } catch (err) {
      if (!isStale() && seq === modSeq) {
        detailsEl.innerHTML = `<div class="text-err">${escapeHtml(err.message)}</div>`;
      }
    }
  }

  tabOut.addEventListener("click", () => {
    activeDirection = "outgoing";
    tabOut.classList.add("active");
    tabIn.classList.remove("active");
    renderDirectionTable();
  });

  tabIn.addEventListener("click", () => {
    activeDirection = "incoming";
    tabIn.classList.add("active");
    tabOut.classList.remove("active");
    renderDirectionTable();
  });

  searchEl.addEventListener("input", renderModuleList);
  document.getElementById("btn-inspect-dep").addEventListener("click", () => {
    const typed = searchEl.value.trim();
    const match = nodes.find((n) => n.id === typed) || nodes.find((n) => n.id.includes(typed));
    if (match) loadModuleRelations(match.id);
    else if (selectedModId) loadModuleRelations(selectedModId);
  });

  // Path tracer setup
  const srcSelect = document.getElementById("path-source");
  const tgtSelect = document.getElementById("path-target");
  const optHtml = nodes.map((n) => `<option value="${escapeHtml(n.id)}">${escapeHtml(n.id)}</option>`).join("");
  srcSelect.innerHTML = optHtml;
  tgtSelect.innerHTML = optHtml;
  if (nodes.length > 1) tgtSelect.value = nodes[nodes.length - 1].id;

  document.getElementById("btn-trace-path").addEventListener("click", async () => {
    const seq = ++pathSeq;
    const out = document.getElementById("path-result-body");
    out.innerHTML = `<div class="text-muted">Computing shortest chain…</div>`;
    try {
      const res = await API.getDependencyPath(srcSelect.value, tgtSelect.value);
      if (isStale() || seq !== pathSeq) return;
      if (!res.connected) {
        out.innerHTML = emptyStateHtml("No Path Found", `No directed import path exists from ${res.source} to ${res.target}.`);
        return;
      }
      out.innerHTML = `
        <div style="margin-bottom:12px; font-weight:600;">Shortest Path (${res.length} hop${res.length === 1 ? "" : "s"}):</div>
        <div class="table-scroll">
          <table class="data-table">
            <thead>
              <tr><th scope="col">Step</th><th scope="col">Source</th><th scope="col">Target</th><th scope="col">Location</th></tr>
            </thead>
            <tbody>
              ${(res.edges || [])
          .map(
            (e, i) => `
                <tr>
                  <td class="mono">${i + 1}</td>
                  <td class="mono text-strong">${escapeHtml(e.source)}</td>
                  <td class="mono text-strong">${escapeHtml(e.target)}</td>
                  <td class="mono text-secondary">${escapeHtml(e.file || "—")}${e.line ? `:${e.line}` : ""}</td>
                </tr>
              `
          )
          .join("")}
            </tbody>
          </table>
        </div>
      `;
    } catch (err) {
      if (!isStale() && seq === pathSeq) {
        out.innerHTML = `<div class="text-err">${escapeHtml(err.message)}</div>`;
      }
    }
  });

  // External packages loader
  async function loadExternal() {
    const seq = ++extSeq;
    const out = document.getElementById("ext-deps-body");
    out.innerHTML = `<div class="text-muted">Auditing manifests and imports…</div>`;
    try {
      const res = await API.getExternalDependencies({
        include_optional: document.getElementById("ext-opt").checked,
        include_dev: document.getElementById("ext-dev").checked,
        strict_conditional: document.getElementById("ext-cond").checked,
      });
      if (isStale() || seq !== extSeq) return;
      const manifests = res.manifest_sources || [];
      const undeclared = res.undeclared_modules || [];
      const uninstalled = res.uninstalled_modules || [];
      const issues = [
        ...undeclared.map((m) => ({ kind: "Undeclared", module: m })),
        ...uninstalled.map((m) => ({ kind: "Uninstalled", module: m })),
      ];
      out.innerHTML = `
        <div class="kpi-grid cols-3" style="margin-bottom:16px;">
          <div class="kpi-card"><span class="kpi-label">Manifest Status</span><span class="kpi-value" style="font-size:18px;">${manifests.length > 0 ? `Detected (${manifests.length})` : "Missing"}</span></div>
          <div class="kpi-card"><span class="kpi-label">Undeclared Third-Party</span><span class="kpi-value ${undeclared.length ? "text-err" : "text-pass"}">${undeclared.length}</span></div>
          <div class="kpi-card"><span class="kpi-label">Uninstalled Modules</span><span class="kpi-value ${uninstalled.length ? "text-warn" : ""}">${uninstalled.length}</span></div>
        </div>
        ${issues.length === 0
          ? emptyStateHtml("External Dependencies Aligned", "Declared package manifests match third-party static imports.")
          : `<div class="mono text-secondary" style="font-size:12px;">${issues.map((item) => escapeHtml(`${item.kind}: ${item.module}`)).join("<br>")}</div>`
        }
      `;
    } catch (err) {
      if (!isStale() && seq === extSeq) {
        out.innerHTML = `<div class="text-err">${escapeHtml(err.message)}</div>`;
      }
    }
  }
  document.getElementById("btn-refresh-ext").addEventListener("click", loadExternal);

  // Mode switcher
  container.querySelectorAll("[data-dep-mode]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const mode = btn.getAttribute("data-dep-mode");
      container.querySelectorAll("[data-dep-mode]").forEach((b) => b.classList.toggle("active", b === btn));
      document.getElementById("dep-mode-modules").style.display = mode === "modules" ? "grid" : "none";
      document.getElementById("dep-mode-path").style.display = mode === "path" ? "block" : "none";
      document.getElementById("dep-mode-external").style.display = mode === "external" ? "block" : "none";
      if (mode === "external") loadExternal();
    });
  });

  renderModuleList();
  if (selectedModId) loadModuleRelations(selectedModId);
}
