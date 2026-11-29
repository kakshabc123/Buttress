/**
 * Reports & Exports View — JSON, SARIF, Graphviz DOT, Mermaid & Plain Export Preview + Download.
 */
import { API } from "../core/api.js";
import { store } from "../core/state.js";
import { copyToClipboard, escapeHtml } from "../core/dom.js";

const FORMATS = [
  { id: "json", label: "JSON", ext: "json", desc: "Structured evaluation, modules, contracts, and violations payload." },
  { id: "sarif", label: "SARIF 2.1", ext: "sarif.json", desc: "Static Analysis Results Interchange Format for GitHub / IDE ingestion." },
  { id: "dot", label: "Graphviz DOT", ext: "dot", desc: "Directed graph source for dot/graphviz diagram rendering." },
  { id: "mermaid", label: "Mermaid", ext: "mmd", desc: "Markdown-embeddable flowchart graph representation." },
  { id: "plain", label: "Plain Text", ext: "txt", desc: "Concise terminal diagnostic report." },
];

export async function renderReports(container, { isStale }) {
  container.innerHTML = `
    <div class="page-header-bar">
      <div>
        <h1 class="page-title">Reports &amp; Exports</h1>
        <p class="page-subtitle">Generate machine-readable CI artifacts and architecture graph exports from real workspace telemetry.</p>
      </div>
    </div>

    <div class="panel">
      <div class="panel-header">
        <span class="panel-title">Available Formats</span>
        <span class="panel-meta" id="rep-summary-meta">Loading…</span>
      </div>
      <div class="table-scroll">
        <table class="data-table">
          <thead>
            <tr>
              <th scope="col">Format</th>
              <th scope="col">Purpose</th>
              <th scope="col" style="text-align:right;">Actions</th>
            </tr>
          </thead>
          <tbody>
            ${FORMATS.map(
              (f) => `
              <tr data-fmt-row="${f.id}">
                <td class="mono text-strong" style="font-weight:600;">${escapeHtml(f.label)}</td>
                <td class="text-secondary">${escapeHtml(f.desc)}</td>
                <td style="text-align:right; white-space:nowrap;">
                  <button class="btn btn-secondary btn-sm btn-preview-report" data-fmt="${f.id}" type="button">Preview</button>
                  <a class="btn btn-primary btn-sm" href="/api/v1/reports/export?format=${f.id}" download="buttress-report.${f.ext}" style="margin-left:6px;">Download</a>
                </td>
              </tr>
            `
            ).join("")}
          </tbody>
        </table>
      </div>
    </div>

    <div class="panel">
      <div class="panel-header">
        <span class="panel-title" id="rep-preview-title">Live Output Preview (JSON)</span>
        <button id="btn-copy-report" class="btn btn-secondary btn-sm" type="button">Copy Output</button>
      </div>
      <div class="panel-body">
        <pre id="report-preview-code" class="code-preview-box">Loading export output…</pre>
      </div>
    </div>
  `;

  let currentOutput = "";
  let requestSeq = 0;

  async function loadPreview(fmt) {
    const mySeq = ++requestSeq;
    const pre = document.getElementById("report-preview-code");
    const title = document.getElementById("rep-preview-title");
    const meta = FORMATS.find((f) => f.id === fmt) || FORMATS[0];
    if (title) title.textContent = `Live Output Preview (${meta.label})`;
    if (pre) pre.textContent = "Generating report output…";

    container.querySelectorAll("tr[data-fmt-row]").forEach((row) => {
      row.classList.toggle("row-selected", row.getAttribute("data-fmt-row") === fmt);
    });

    try {
      const payload = await API.exportReport(fmt);
      if (isStale() || mySeq !== requestSeq) return;
      currentOutput = typeof payload === "string" ? payload : JSON.stringify(payload, null, 2);
      if (pre) pre.textContent = currentOutput;
    } catch (err) {
      if (isStale() || mySeq !== requestSeq) return;
      if (pre) pre.textContent = `Error exporting ${fmt}: ${err.message}`;
    }
  }

  // Attach interactive listeners before awaiting async fetches so fast clicks never drop
  container.querySelectorAll(".btn-preview-report").forEach((btn) => {
    btn.addEventListener("click", () => loadPreview(btn.getAttribute("data-fmt")));
  });

  document.getElementById("btn-copy-report").addEventListener("click", () => {
    if (currentOutput) copyToClipboard(currentOutput, "Report output copied");
  });

  const [project] = await Promise.all([
    store.ensureProject(),
    loadPreview("json"),
  ]);
  if (!isStale() && project) {
    const metaEl = document.getElementById("rep-summary-meta");
    if (metaEl) {
      metaEl.textContent = `${project.total_modules} modules · ${project.total_edges} edges · ${project.total_contracts} contracts`;
    }
  }
}
