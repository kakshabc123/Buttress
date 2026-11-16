/**
 * Reports & Exports View Controller
 */
import { API } from "../api.js";

export async function renderReports(container) {
  container.innerHTML = `
    <div class="page-header">
      <h1 class="page-title">Reports & Architecture Exports</h1>
      <p class="page-description">Generate standard machine-readable SARIF static analysis reports, JSON snapshots, DOT graphs, and Mermaid diagrams.</p>
    </div>

    <div class="metric-grid">
      <div class="panel" style="padding: var(--space-4); display: flex; flex-direction: column; justify-content: space-between; gap: var(--space-3);">
        <div>
          <div class="mono font-semibold text-sm text-[#09090B]">OASIS SARIF 2.1.0</div>
          <p class="text-xs text-[#52525B] mt-1">Standard static analysis results format for GitHub Code Scanning, SonarQube, and CI/CD security dashboards.</p>
        </div>
        <a href="${API.getReportExportUrl("sarif")}" download="buttress-report.sarif" class="btn btn-secondary w-full text-center">Export SARIF</a>
      </div>

      <div class="panel" style="padding: var(--space-4); display: flex; flex-direction: column; justify-content: space-between; gap: var(--space-3);">
        <div>
          <div class="mono font-semibold text-sm text-[#09090B]">Structured JSON</div>
          <p class="text-xs text-[#52525B] mt-1">Complete machine-readable JSON object containing findings, summaries, execution timestamps, and rule metrics.</p>
        </div>
        <a href="${API.getReportExportUrl("json")}" download="buttress-report.json" class="btn btn-secondary w-full text-center">Export JSON</a>
      </div>

      <div class="panel" style="padding: var(--space-4); display: flex; flex-direction: column; justify-content: space-between; gap: var(--space-3);">
        <div>
          <div class="mono font-semibold text-sm text-[#09090B]">Graphviz DOT</div>
          <p class="text-xs text-[#52525B] mt-1">Full dependency graph encoded as a Graphviz digraph with package subgraph clusters and edge weights.</p>
        </div>
        <a href="${API.getReportExportUrl("dot")}" download="buttress-graph.dot" class="btn btn-secondary w-full text-center">Export DOT</a>
      </div>

      <div class="panel" style="padding: var(--space-4); display: flex; flex-direction: column; justify-content: space-between; gap: var(--space-3);">
        <div>
          <div class="mono font-semibold text-sm text-[#09090B]">Mermaid Diagram</div>
          <p class="text-xs text-[#52525B] mt-1">GitHub Flavored Markdown compatible flowchart syntax for documentation and pull request visual diffs.</p>
        </div>
        <a href="${API.getReportExportUrl("mermaid")}" download="buttress-graph.mmd" class="btn btn-secondary w-full text-center">Export Mermaid</a>
      </div>
    </div>
  `;
}

