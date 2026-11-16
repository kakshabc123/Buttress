/**
 * SVG Graph Canvas Viewport Manager (Pan, Zoom, Transform Matrix)
 */
export class GraphCanvas {
  constructor(svgElement, rootGroupElement) {
    this.svg = svgElement;
    this.root = rootGroupElement;
    this.scale = 1.0;
    this.tx = 40;
    this.ty = 40;
    this.isPanning = false;
    this.startX = 0;
    this.startY = 0;

    this.bindEvents();
    this.updateTransform();
  }

  bindEvents() {
    this.svg.addEventListener("mousedown", (e) => {
      if (e.target === this.svg || e.target.tagName === "svg") {
        this.isPanning = true;
        this.startX = e.clientX - this.tx;
        this.startY = e.clientY - this.ty;
      }
    });

    window.addEventListener("mousemove", (e) => {
      if (this.isPanning) {
        this.tx = e.clientX - this.startX;
        this.ty = e.clientY - this.startY;
        this.updateTransform();
      }
    });

    window.addEventListener("mouseup", () => {
      this.isPanning = false;
    });

    this.svg.addEventListener("wheel", (e) => {
      e.preventDefault();
      const zoomFactor = e.deltaY < 0 ? 1.1 : 0.9;
      const rect = this.svg.getBoundingClientRect();
      const mouseX = e.clientX - rect.left;
      const mouseY = e.clientY - rect.top;

      // Adjust scale bounded between 0.2 and 3.0
      const newScale = Math.min(Math.max(this.scale * zoomFactor, 0.2), 3.0);
      this.tx = mouseX - (mouseX - this.tx) * (newScale / this.scale);
      this.ty = mouseY - (mouseY - this.ty) * (newScale / this.scale);
      this.scale = newScale;
      this.updateTransform();
    }, { passive: false });
  }

  updateTransform() {
    this.root.setAttribute("transform", `translate(${this.tx}, ${this.ty}) scale(${this.scale})`);
  }

  fitView() {
    this.scale = 1.0;
    this.tx = 40;
    this.ty = 40;
    this.updateTransform();
  }
}

