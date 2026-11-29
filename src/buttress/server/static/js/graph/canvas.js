/**
 * Interactive Pan/Zoom/Fit Controller and Hover/Selection Neighbor Highlighting.
 */
import { escapeHtml } from "../core/dom.js";

export class GraphCanvasController {
  constructor(wrapEl, svgEl, layout, { onSelectNode } = {}) {
    this.wrapEl = wrapEl;
    this.svgEl = svgEl;
    this.layout = layout;
    this.onSelectNode = onSelectNode;
    this.scale = 1;
    this.tx = 0;
    this.ty = 0;
    this.isPanning = false;
    this.dragMoved = false;
    this.startX = 0;
    this.startY = 0;
    this.selectedId = null;
    this.tooltip = null;

    this._createTooltip();
    this._bindEvents();
    this.fitToView();
  }

  _createTooltip() {
    const existing = this.wrapEl.querySelector(".graph-tooltip");
    if (existing) existing.remove();
    const tip = document.createElement("div");
    tip.className = "graph-tooltip";
    tip.hidden = true;
    this.wrapEl.appendChild(tip);
    this.tooltip = tip;
  }

  _applyTransform() {
    const layer = this.svgEl.querySelector("#graph-viewport-layer");
    if (layer) {
      layer.setAttribute("transform", `translate(${this.tx.toFixed(1)}, ${this.ty.toFixed(1)}) scale(${this.scale.toFixed(3)})`);
    }
  }

  fitToView() {
    const rect = this.wrapEl.getBoundingClientRect();
    const viewW = rect.width || 800;
    const viewH = rect.height || 460;
    const bw = Math.max(100, this.layout.bounds.width);
    const bh = Math.max(100, this.layout.bounds.height);
    const padding = 24;
    const nextScale = Math.min(1.1, Math.max(0.18, Math.min((viewW - padding * 2) / bw, (viewH - padding * 2) / bh)));

    this.scale = nextScale;
    this.tx = (viewW - bw * nextScale) / 2;
    this.ty = (viewH - bh * nextScale) / 2;
    this._applyTransform();
  }

  zoomBy(factor) {
    const rect = this.wrapEl.getBoundingClientRect();
    const cx = (rect.width || 800) / 2;
    const cy = (rect.height || 460) / 2;
    const prev = this.scale;
    const next = Math.min(2.8, Math.max(0.18, prev * factor));
    this.tx = cx - ((cx - this.tx) / prev) * next;
    this.ty = cy - ((cy - this.ty) / prev) * next;
    this.scale = next;
    this._applyTransform();
  }

  highlightNeighborhood(moduleId, persistSelection = true) {
    if (persistSelection) this.selectedId = moduleId;

    const nodes = this.svgEl.querySelectorAll(".node-group");
    const edges = this.svgEl.querySelectorAll(".graph-edge");

    if (!moduleId) {
      nodes.forEach((n) => n.classList.remove("selected", "dimmed"));
      edges.forEach((e) => e.classList.remove("highlighted", "dimmed"));
      return;
    }

    const connected = new Set([moduleId]);
    edges.forEach((edge) => {
      const s = edge.getAttribute("data-source");
      const t = edge.getAttribute("data-target");
      const touches = s === moduleId || t === moduleId;
      edge.classList.toggle("highlighted", touches);
      edge.classList.toggle("dimmed", !touches);
      if (touches) {
        connected.add(s);
        connected.add(t);
      }
    });

    nodes.forEach((node) => {
      const id = node.getAttribute("data-module-id");
      node.classList.toggle("selected", id === moduleId);
      node.classList.toggle("dimmed", !connected.has(id));
    });
  }

  _bindEvents() {
    this.wrapEl.addEventListener("pointerdown", (e) => {
      if (e.target.closest(".node-group") || e.target.closest(".graph-controls-float")) return;
      this.isPanning = true;
      this.dragMoved = false;
      this.startX = e.clientX - this.tx;
      this.startY = e.clientY - this.ty;
      this.wrapEl.classList.add("is-panning");
    });

    this._onPointerMove = (e) => {
      if (!this.isPanning) return;
      this.dragMoved = true;
      this.tx = e.clientX - this.startX;
      this.ty = e.clientY - this.startY;
      this._applyTransform();
    };
    this._onPointerUp = () => {
      this.isPanning = false;
      this.wrapEl.classList.remove("is-panning");
    };
    window.addEventListener("pointermove", this._onPointerMove);
    window.addEventListener("pointerup", this._onPointerUp);

    this.wrapEl.addEventListener(
      "wheel",
      (e) => {
        e.preventDefault();
        const factor = e.deltaY < 0 ? 1.12 : 0.89;
        this.zoomBy(factor);
      },
      { passive: false }
    );

    this.svgEl.querySelectorAll(".node-group").forEach((nodeEl) => {
      const modId = nodeEl.getAttribute("data-module-id");
      const nodeMeta = this.layout.nodes.find((n) => n.id === modId);

      nodeEl.addEventListener("click", (e) => {
        e.stopPropagation();
        this.highlightNeighborhood(modId, true);
        if (this.onSelectNode) this.onSelectNode(modId);
      });

      nodeEl.addEventListener("keydown", (e) => {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          this.highlightNeighborhood(modId, true);
          if (this.onSelectNode) this.onSelectNode(modId);
        }
      });

      nodeEl.addEventListener("mouseenter", (e) => {
        if (!this.selectedId) {
          this.highlightNeighborhood(modId, false);
        }
        if (!nodeMeta || !this.tooltip) return;
        const rect = this.wrapEl.getBoundingClientRect();
        this.tooltip.innerHTML = `
          <div class="mono" style="font-weight:600;">${escapeHtml(nodeMeta.id)}</div>
          <div style="color:#D4D4D0; margin-top:2px;">Ca: ${nodeMeta.afferent_ca} &middot; Ce: ${nodeMeta.efferent_ce} &middot; I: ${nodeMeta.instability}${nodeMeta.in_cycle ? " &middot; In Cycle" : ""}</div>
        `;
        this.tooltip.hidden = false;
        this.tooltip.style.left = `${Math.min(rect.width - 240, Math.max(10, e.clientX - rect.left + 12))}px`;
        this.tooltip.style.top = `${Math.max(10, e.clientY - rect.top - 42)}px`;
      });

      nodeEl.addEventListener("mouseleave", () => {
        if (this.tooltip) this.tooltip.hidden = true;
        if (!this.selectedId) {
          this.highlightNeighborhood(null, false);
        }
      });
    });

    this.svgEl.addEventListener("click", () => {
      if (!this.dragMoved) {
        this.highlightNeighborhood(null, true);
      }
    });
  }

  destroy() {
    if (this._onPointerMove) window.removeEventListener("pointermove", this._onPointerMove);
    if (this._onPointerUp) window.removeEventListener("pointerup", this._onPointerUp);
  }
}
