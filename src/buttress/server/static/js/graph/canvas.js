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
    try {
      const bbox = this.root.getBBox();
      const rect = this.svg.getBoundingClientRect();
      if (bbox && bbox.width > 0 && bbox.height > 0 && rect.width > 0 && rect.height > 0) {
        const padding = 48;
        const availW = Math.max(rect.width - padding * 2, 100);
        const availH = Math.max(rect.height - padding * 2, 100);
        const fitScale = Math.min(availW / bbox.width, availH / bbox.height, 1.5);
        this.scale = Math.max(fitScale, 0.2);
        this.tx = (rect.width - bbox.width * this.scale) / 2 - bbox.x * this.scale;
        this.ty = (rect.height - bbox.height * this.scale) / 2 - bbox.y * this.scale;
        this.updateTransform();
        return;
      }
    } catch (_err) {
      // Fallback when SVG is hidden or empty
    }
    this.scale = 1.0;
    this.tx = 40;
    this.ty = 40;
    this.updateTransform();
  }
}

