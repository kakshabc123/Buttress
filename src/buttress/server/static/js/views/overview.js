/**
 * Overview Workspace View — Executive Architecture Summary, Health Metrics, Top Violations & Activity.
 */
import { API } from "../core/api.js";
import { store } from "../core/state.js";
import { emptyStateHtml, escapeHtml, severityDotHtml } from "../core/dom.js";
import { computeClusteredLayout } from "../graph/layout.js";
import { renderGraphSvg } from "../graph/renderer.js";
import { GraphCanvasController } from "../graph/canvas.js";

export async function renderOverview(container, { isStale }) {
  container.innerHTML = `
    <div class="page-header-bar">
      <div>
        <h1 class="page-title">Architecture Overview</h1>
        <p class="page-subtitle">Workspace health, package stability distribution, and active architectural violations.</p>
      </div>
      <div class="page-actions">
        <button id="ov-open-graph" class="btn btn-secondary btn-sm" type="button">Explore Graph</button>
        <button id="ov-open-remediation" class="btn btn-primary btn-sm" type="button">Open Remediation</button>
      </div>
    </div>

    <div class="kpi-grid" id="ov-kpi-grid">
      <div class="kpi-card"><span class="kpi-label">Modules</span><span class="kpi-value">—</span></div>
      <div class="kpi-card"><span class="kpi-label">Active Violations</span><span class="kpi-value">—</span></div>
      <div class="kpi-card"><span class="kpi-label">Circular Cycles</span><span class="kpi-value">—</span></div>
      <div class="kpi-card"><span class="kpi-label">Contracts</span><span class="kpi-value">—</span></div>
    </div>

    <div class="bento-grid-2">
      <div class="panel">
        <div class="panel-header">
          <span class="panel-title">Architecture Graph</span>
          <button id="ov-link-arch" class="btn btn-secondary btn-sm" type="button">Open Canvas</button>
        </div>
        <div class="graph-canvas-wrap" id="ov-graph-wrap" style="height: 300px; min-height: 280px;">
          <svg id="ov-graph-svg" class="graph-svg" aria-label="Architecture graph preview"></svg>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <span class="panel-title">Package Instability &amp; Health</span>
          <span class="panel-meta" id="ov-cycle-density">I = Ce / (Ca + Ce)</span>
        </div>
        <div class="panel-body" id="ov-health-body">
          <div class="text-muted">Loading stability metrics…</div>
        </div>
      </div>
    </div>

    <div class="bento-grid-2">
      <div class="panel">
        <div class="panel-header">
          <span class="panel-title">Top Active Violations</span>
          <button id="ov-link-violations" class="btn btn-secondary btn-sm" type="button">View All</button>
        </div>
        <div id="ov-violations-body">
          <div class="panel-body text-muted">Evaluating contracts…</div>
        </div>
      </div>

      <div class="panel">
        <div class="panel-header">
          <span class="panel-title">Baseline Drift &amp; Recent Fixes</span>
          <button id="ov-link-baselines" class="btn btn-secondary btn-sm" type="button">Compare Baselines</button>
        </div>
        <div id="ov-activity-body" class="panel-body">
          <div class="text-muted">Loading workspace activity…</div>
        </div>
      </div>
    </div>
  `;

  document.getElementById("ov-open-graph").addEventListener("click", () => store.navigate("architecture"));
  document.getElementById("ov-link-arch").addEventListener("click", () => store.navigate("architecture"));
  document.getElementById("ov-open-remediation").addEventListener("click", () => store.navigate("remediation"));
  document.getElementById("ov-link-violations").addEventListener("click", () => store.navigate("violations"));
  document.getElementById("ov-link-baselines").addEventListener("click", () => store.navigate("baselines"));

  const [project, graph, health, checkRes, diffRes, historyRes] = await Promise.all([
    store.ensureProject(),
    store.ensureGraph(),
    store.ensureHealth(),
    store.ensureCheck(),
    API.getBaselineDiff().catch(() => null),
    API.getRemediationHistory().catch(() => ({ transactions: [] })),
  ]);

  if (isStale()) return;

  // KPI strip
  const activeCount = checkRes?.active_count ?? 0;
  const suppressedCount = checkRes?.suppressed_count ?? 0;
  const kpiGrid = document.getElementById("ov-kpi-grid");
  kpiGrid.innerHTML = `
    <div class="kpi-card">
      <span class="kpi-label">Modules</span>
      <span class="kpi-value">${project?.total_modules ?? 0}</span>
      <span class="kpi-sub">${project?.total_edges ?? 0} import edge${(project?.total_edges ?? 0) === 1 ? "" : "s"} across ${(project?.packages || []).length} package${(project?.packages || []).length === 1 ? "" : "s"}</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Active Violations</span>
      <span class="kpi-value ${activeCount > 0 ? "text-err" : "text-pass"}">${activeCount}</span>
      <span class="kpi-sub">${suppressedCount} suppressed inline</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Circular Cycles</span>
      <span class="kpi-value ${(project?.cycles_count || 0) > 0 ? "text-warn" : "text-pass"}">${project?.cycles_count ?? 0}</span>
      <span class="kpi-sub">${health?.cyclic_nodes_count ?? 0} modules in strongly connected components</span>
    </div>
    <div class="kpi-card">
      <span class="kpi-label">Contracts</span>
      <span class="kpi-value">${project?.total_contracts ?? 0}</span>
      <span class="kpi-sub">${checkRes?.passed ? "All enforced rules pass" : "Policy violations require review"}</span>
    </div>
  `;

  // Miniature interactive graph
  const graphWrap = document.getElementById("ov-graph-wrap");
  const graphSvg = document.getElementById("ov-graph-svg");
  if ((graph?.nodes || []).length > 0) {
    const layout = computeClusteredLayout(graph, { groupBy: "auto" });
    renderGraphSvg(graphSvg, layout, {
      interactive: true,
      focusEdgesOnly: (graph.edges || []).length > 120,
    });
    new GraphCanvasController(graphWrap, graphSvg, layout, {
      onSelectNode: (moduleId) => store.navigate("inspector", { moduleId }),
    });
  } else {
    graphWrap.innerHTML = emptyStateHtml("No Modules Indexed", "No Python modules were discovered in configured source roots.");
  }

  // Package instability bars (handles numeric map from /api/v1/health + per-package Ca/Ce from graph.nodes)
  const cyclePct = ((health?.cycle_density || 0) * 100).toFixed(1);
  document.getElementById("ov-cycle-density").textContent = `Cycle density: ${cyclePct}%`;
  const pkgCoupling = new Map();
  for (const n of graph?.nodes || []) {
    const p = n.package || n.id.split(".")[0];
    const cur = pkgCoupling.get(p) || { ca: 0, ce: 0, count: 0 };
    cur.ca += n.afferent_ca || 0;
    cur.ce += n.efferent_ce || 0;
    cur.count += 1;
    pkgCoupling.set(p, cur);
  }

  const pkgStats = Object.entries(health?.package_instability || {}).sort((a, b) => a[0].localeCompare(b[0]));
  const healthBody = document.getElementById("ov-health-body");
  if (pkgStats.length === 0) {
    healthBody.innerHTML = emptyStateHtml("No Package Metrics", "Scan a multi-module project to compute instability distribution.");
  } else {
    healthBody.innerHTML = `
      <div style="display:flex; flex-direction:column; gap:12px;">
        ${pkgStats
          .slice(0, 8)
          .map(([pkg, rawMetric]) => {
            const inst = typeof rawMetric === "number" ? rawMetric : (rawMetric?.instability ?? 0);
            const coupling = pkgCoupling.get(pkg) || { ca: rawMetric?.ca ?? 0, ce: rawMetric?.ce ?? 0, count: 0 };
            const pct = Math.round(inst * 100);
            return `
            <div>
              <div style="display:flex; justify-content:space-between; font-size:12px; margin-bottom:4px; gap:8px;">
                <span class="mono text-strong truncate" style="font-weight:500;">${escapeHtml(pkg)}</span>
                <span class="mono text-secondary" style="flex-shrink:0;">I=${Number(inst).toFixed(2)} &middot; Ca ${coupling.ca} / Ce ${coupling.ce}</span>
              </div>
              <div class="bar-track" title="Instability ${pct}%">
                <div class="bar-fill" style="width:${pct}%;"></div>
              </div>
            </div>
          `;
          })
          .join("")}
      </div>
    `;
  }

  // Top violations
  const violationsBody = document.getElementById("ov-violations-body");
  const topViolations = (checkRes?.active_violations || []).slice(0, 5);
  if (topViolations.length === 0) {
    violationsBody.innerHTML = `<div class="panel-body">${emptyStateHtml("Zero Active Violations", "All configured contracts and module policies are satisfied.")}</div>`;
  } else {
    violationsBody.innerHTML = `
      <div class="table-scroll">
        <table class="data-table">
          <thead>
            <tr>
              <th scope="col">Severity</th>
              <th scope="col">Rule</th>
              <th scope="col">Dependency</th>
              <th scope="col" style="text-align:right;">Inspect</th>
            </tr>
          </thead>
          <tbody>
            ${topViolations
              .map(
                (v) => `
              <tr>
                <td>${severityDotHtml(v.severity)}</td>
                <td class="mono text-strong">${escapeHtml(v.rule_name)}</td>
                <td class="mono text-secondary" style="font-size:11.5px;">${escapeHtml(v.importer || "—")} &rarr; ${escapeHtml(v.imported || "—")}</td>
                <td style="text-align:right;">
                  <button class="btn btn-secondary btn-sm ov-inspect-v" data-vid="${escapeHtml(v.id)}" type="button">Inspect</button>
                </td>
              </tr>
            `
              )
              .join("")}
          </tbody>
        </table>
      </div>
    `;
    violationsBody.querySelectorAll(".ov-inspect-v").forEach((btn) => {
      btn.addEventListener("click", () => {
        store.navigate("violations", { findingId: btn.getAttribute("data-vid") });
      });
    });
  }

  // Recent Activity & Baseline Drift
  const activityBody = document.getElementById("ov-activity-body");
  const txs = (historyRes?.transactions || []).slice(0, 4);
  activityBody.innerHTML = `
    <div class="kv-list">
      <div class="kv-row">
        <span class="kv-key">Baseline Drift Status</span>
        <span class="kv-val ${diffRes?.has_drift ? "text-err" : "text-pass"}">
          ${diffRes ? (diffRes.has_drift ? `${diffRes.new_violations_count} New Drift` : "In Sync") : "Unavailable"}
        </span>
      </div>
      <div class="kv-row">
        <span class="kv-key">Resolved Since Baseline</span>
        <span class="kv-val mono">${diffRes?.resolved_violations_count ?? 0}</span>
      </div>
      <div class="kv-row">
        <span class="kv-key">Grandfathered Violations</span>
        <span class="kv-val mono">${diffRes?.unchanged_violations_count ?? 0}</span>
      </div>
      <div class="kv-row">
        <span class="kv-key">Recorded Remediation Transactions</span>
        <span class="kv-val mono">${(historyRes?.transactions || []).length}</span>
      </div>
    </div>
    ${
      txs.length > 0
        ? `
      <div style="margin-top:12px; padding-top:10px; border-top:1px solid var(--border-subtle);">
        <div style="font-size:11px; font-weight:600; text-transform:uppercase; color:var(--text-muted); margin-bottom:6px;">Latest Transactions</div>
        ${txs
          .map(
            (t) => `
          <div style="display:flex; justify-content:space-between; font-size:12px; padding:4px 0;">
            <span class="mono text-strong">${escapeHtml(t.tx_id)}</span>
            <span class="text-secondary">${escapeHtml((t.modified_files || []).length)} file(s) · ${t.rolled_back ? "Rolled back" : "Applied"}</span>
          </div>
        `
          )
          .join("")}
      </div>
    `
        : ""
    }
  `;
}
