/**
 * Canlı vektörel SVG tuvali için zoom, pan ve 6 katman görünürlük denetleyicisi.
 */

export class SvgViewer {
  constructor(viewportEl, stageEl, zoomReadoutEl) {
    this.viewportEl = viewportEl;
    this.stageEl = stageEl;
    this.zoomReadoutEl = zoomReadoutEl;
    this.scale = 1.0;
    this.tx = 0;
    this.ty = 0;
    this.dragging = false;
    this.startX = 0;
    this.startY = 0;
    this.visibleLayers = new Set([
      "BETON",
      "DONATI_BOYUNA",
      "ETRIYE_CIROZ",
      "OLCU",
      "YAZI_ANTET",
      "AKS",
    ]);

    this._bindEvents();
  }

  _bindEvents() {
    this.viewportEl.addEventListener("wheel", (e) => {
      e.preventDefault();
      const factor = e.deltaY < 0 ? 1.15 : 1 / 1.15;
      this.zoomBy(factor, e.clientX, e.clientY);
    }, { passive: false });

    this.viewportEl.addEventListener("mousedown", (e) => {
      if (e.button !== 0) return;
      this.dragging = true;
      this.startX = e.clientX - this.tx;
      this.startY = e.clientY - this.ty;
      this.viewportEl.classList.add("panning");
    });

    window.addEventListener("mousemove", (e) => {
      if (!this.dragging) return;
      this.tx = e.clientX - this.startX;
      this.ty = e.clientY - this.startY;
      this._applyTransform();
    });

    window.addEventListener("mouseup", () => {
      if (!this.dragging) return;
      this.dragging = false;
      this.viewportEl.classList.remove("panning");
    });

    // Dokunmatik (Mobil) Pan & Pinch-to-Zoom
    let pinchDist = 0;
    let touchPanning = false;

    const getTouchDist = (t1, t2) => Math.hypot(t2.clientX - t1.clientX, t2.clientY - t1.clientY);

    this.viewportEl.addEventListener("touchstart", (e) => {
      if (e.touches.length === 1) {
        touchPanning = true;
        pinchDist = 0;
        this.startX = e.touches[0].clientX - this.tx;
        this.startY = e.touches[0].clientY - this.ty;
      } else if (e.touches.length === 2) {
        touchPanning = false;
        pinchDist = getTouchDist(e.touches[0], e.touches[1]);
      }
    }, { passive: true });

    this.viewportEl.addEventListener("touchmove", (e) => {
      if (e.touches.length === 1 && touchPanning) {
        e.preventDefault();
        this.tx = e.touches[0].clientX - this.startX;
        this.ty = e.touches[0].clientY - this.startY;
        this._applyTransform();
      } else if (e.touches.length === 2) {
        e.preventDefault();
        const nextDist = getTouchDist(e.touches[0], e.touches[1]);
        if (pinchDist > 0 && nextDist > 0) {
          const midX = (e.touches[0].clientX + e.touches[1].clientX) / 2;
          const midY = (e.touches[0].clientY + e.touches[1].clientY) / 2;
          this.zoomBy(nextDist / pinchDist, midX, midY);
        }
        pinchDist = nextDist;
      }
    }, { passive: false });

    this.viewportEl.addEventListener("touchend", () => {
      touchPanning = false;
      pinchDist = 0;
    });
  }

  setSvg(svgMarkup) {
    this.stageEl.innerHTML = svgMarkup;
    this.applyLayerVisibility();
  }

  setLayerVisible(layerName, visible) {
    if (visible) {
      this.visibleLayers.add(layerName);
    } else {
      this.visibleLayers.delete(layerName);
    }
    this.applyLayerVisibility();
  }

  applyLayerVisibility() {
    const groups = this.stageEl.querySelectorAll("g.cad-layer[data-layer]");
    groups.forEach((g) => {
      const name = g.getAttribute("data-layer");
      g.style.display = this.visibleLayers.has(name) ? "" : "none";
    });
  }

  zoomBy(factor, clientX = null, clientY = null) {
    const prev = this.scale;
    const next = Math.min(Math.max(prev * factor, 0.25), 8.0);
    if (clientX !== null && clientY !== null) {
      const rect = this.viewportEl.getBoundingClientRect();
      const cx = clientX - rect.left;
      const cy = clientY - rect.top;
      this.tx = cx - ((cx - this.tx) / prev) * next;
      this.ty = cy - ((cy - this.ty) / prev) * next;
    }
    this.scale = next;
    this._applyTransform();
  }

  reset() {
    this.scale = 1.0;
    this.tx = 0;
    this.ty = 0;
    this._applyTransform();
  }

  _applyTransform() {
    this.stageEl.style.transform = `translate(${this.tx}px, ${this.ty}px) scale(${this.scale})`;
    this.zoomReadoutEl.textContent = `${Math.round(this.scale * 100)}%`;
  }
}
