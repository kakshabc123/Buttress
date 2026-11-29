/**
 * Monochrome SVG Graph Renderer with Separated Container Boxes & Curved Bezier Edges.
 */
import { escapeHtml } from "../core/dom.js";

function curvedPath(x1, y1, x2, y2) {
  const dx = x2 - x1;
  const dy = y2 - y1;
  const dist = Math.hypot(dx, dy) || 1;
  const offset = Math.min(38, dist * 0.18);
  const nx = -dy / dist;
  const ny = dx / dist;
  const cx = (x1 + x2) / 2 + nx * offset;
  const cy = (y1 + y2) / 2 + ny * offset;
  return `M ${x1.toFixed(1)} ${y1.toFixed(1)} Q ${cx.toFixed(1)} ${cy.toFixed(1)} ${x2.toFixed(1)} ${y2.toFixed(1)}`;
}

export function renderGraphSvg(svgEl, layout, { selectedId = null, interactive = true, focusEdgesOnly = false } = {}) {
  const isDense = layout.edges.length > 45;

  const clustersHtml = layout.clusters
    .map(
      (c) => `
      <g class="cluster-group" data-cluster="${escapeHtml(c.id)}">
        <rect class="cluster-box" x="${c.x}" y="${c.y}" width="${c.width}" height="${c.height}" rx="10"></rect>
        <text class="cluster-label" x="${c.x + 14}" y="${c.y + 22}">${escapeHtml(c.label)} (${c.count})</text>
      </g>
    `
    )
    .join("");

  const edgesHtml = layout.edges
    .map((e) => {
      const cls = [
        "graph-edge",
        e.is_type_checking ? "type-only" : "",
        e.isCycle ? "cycle-edge" : "",
        isDense ? "dense-edge" : "",
        focusEdgesOnly && !e.isCycle ? "focused-hidden" : "",
      ]
        .filter(Boolean)
        .join(" ");
      return `<path class="${cls}" data-source="${escapeHtml(e.source)}" data-target="${escapeHtml(e.target)}" d="${curvedPath(e.x1, e.y1, e.x2, e.y2)}"></path>`;
    })
    .join("");

  const nodesHtml = layout.nodes
    .map((n) => {
      const cls = [
        "node-group",
        n.isCore ? "is-core" : "",
        n.in_cycle ? "is-cycle" : "",
        selectedId === n.id ? "selected" : "",
      ]
        .filter(Boolean)
        .join(" ");

      const shortLabel = n.label.length > 18 ? `${n.label.slice(0, 16)}…` : n.label;
      return `
        <g class="${cls}" data-module-id="${escapeHtml(n.id)}" transform="translate(${n.x.toFixed(1)}, ${n.y.toFixed(1)})" ${interactive ? 'tabindex="0" role="button"' : ""} aria-label="Module ${escapeHtml(n.id)}">
          <circle class="node-ring" r="${n.radius + 5}"></circle>
          <circle class="node-circle" r="${n.radius}"></circle>
          <text class="node-label" y="${n.radius + 14}" text-anchor="middle">${escapeHtml(shortLabel)}</text>
        </g>
      `;
    })
    .join("");

  svgEl.innerHTML = `
    <g id="graph-viewport-layer">
      <g class="layer-clusters">${clustersHtml}</g>
      <g class="layer-edges">${edgesHtml}</g>
      <g class="layer-nodes">${nodesHtml}</g>
    </g>
  `;
}
