/**
 * WCAG Accessible Tabular Graph Representation (#accessible-table-view).
 */
import { escapeHtml } from "../core/dom.js";

export function renderAccessibleGraphTable(container, nodes, onSelectModule) {
  if (!nodes || nodes.length === 0) {
    container.innerHTML = `
      <div class="empty-state">
        <div class="empty-state-title">No Matching Modules</div>
        <p class="empty-state-desc">Adjust your package, cycle, or search filters to display modules.</p>
      </div>
    `;
    return;
  }

  container.innerHTML = `
    <div class="table-scroll">
      <table class="data-table">
        <thead>
          <tr>
            <th scope="col">Module</th>
            <th scope="col">Package</th>
            <th scope="col">Afferent (Ca)</th>
            <th scope="col">Efferent (Ce)</th>
            <th scope="col">Instability</th>
            <th scope="col">Cycle Status</th>
            <th scope="col" style="text-align:right;">Action</th>
          </tr>
        </thead>
        <tbody>
          ${nodes
            .map(
              (n) => `
            <tr>
              <td class="mono" style="font-weight:600; color:var(--text-strong);">${escapeHtml(n.id)}</td>
              <td class="mono text-secondary">${escapeHtml(n.package)}</td>
              <td class="mono">${n.afferent_ca}</td>
              <td class="mono">${n.efferent_ce}</td>
              <td class="mono">${Number(n.instability).toFixed(2)}</td>
              <td>
                ${
                  n.in_cycle
                    ? `<span class="status-indicator err"><span class="status-dot"></span>In Cycle</span>`
                    : `<span class="status-indicator pass"><span class="status-dot"></span>Acyclic</span>`
                }
              </td>
              <td style="text-align:right;">
                <button class="btn btn-secondary btn-sm btn-table-inspect" data-mod="${escapeHtml(n.id)}" type="button">Inspect</button>
              </td>
            </tr>
          `
            )
            .join("")}
        </tbody>
      </table>
    </div>
  `;

  container.querySelectorAll(".btn-table-inspect").forEach((btn) => {
    btn.addEventListener("click", () => {
      if (onSelectModule) onSelectModule(btn.getAttribute("data-mod"));
    });
  });
}
