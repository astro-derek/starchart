const ZOOM_STEP = 1.25;
const MAX_ZOOM = 4;

function boundedOffset(offset, frameSize, imageSize) {
  if (imageSize <= frameSize) return (frameSize - imageSize) / 2;
  return Math.max(frameSize - imageSize, Math.min(0, offset));
}

export class ChartViewport {
  constructor(frame, image) {
    this.frame = frame;
    this.image = image;
    this.zoomIn = document.getElementById("zoom-in");
    this.zoomOut = document.getElementById("zoom-out");
    this.readout = document.getElementById("zoom-level");
    this.pointers = new Map();
    this.clear();

    this.zoomIn.addEventListener("click", () => this.zoom(this.scale * ZOOM_STEP));
    this.zoomOut.addEventListener("click", () => this.zoom(this.scale / ZOOM_STEP));
    document.getElementById("fit").addEventListener("click", () => this.fit());
    document.getElementById("actual").addEventListener("click", () => this.zoom(1));
    frame.addEventListener("pointerdown", event => this.pointerDown(event));
    frame.addEventListener("pointermove", event => this.pointerMove(event));
    frame.addEventListener("lostpointercapture", event => {
      this.pointers.delete(event.pointerId);
      if (!this.pointers.size) frame.classList.remove("dragging");
    });
    frame.addEventListener("wheel", event => {
      if (!this.width) return;
      event.preventDefault();
      const { x, y } = this.point(event);
      const unit = event.deltaMode === 1 ? 16 : event.deltaMode === 2 ? frame.clientHeight : 1;
      this.zoom(this.scale * Math.exp(-event.deltaY * unit * 0.002), x, y);
    }, { passive: false });
    frame.addEventListener("keydown", event => this.keyDown(event));
    new ResizeObserver(() => {
      if (!this.width || !frame.clientWidth || !frame.clientHeight) return;
      if (this.fitted) this.fit();
      else this.zoom(this.scale);
    }).observe(frame);
  }

  clear() {
    this.width = 0;
    this.pointers.clear();
    this.frame.tabIndex = -1;
    this.frame.classList.remove("has-chart", "dragging");
  }

  show() {
    this.width = this.image.naturalWidth;
    this.height = this.image.naturalHeight;
    this.frame.tabIndex = 0;
    this.frame.classList.add("has-chart");
    this.fit();
  }

  get fitScale() {
    if (!this.frame.clientWidth || !this.frame.clientHeight) return 1;
    return Math.min(1, this.frame.clientWidth / this.width, this.frame.clientHeight / this.height);
  }

  get minScale() {
    return Math.min(0.25, this.fitScale);
  }

  fit() {
    this.fitted = true;
    this.scale = this.fitScale;
    this.x = 0;
    this.y = 0;
    this.draw();
  }

  zoom(
    scale,
    originX = this.frame.clientWidth / 2,
    originY = this.frame.clientHeight / 2,
    nextX = originX,
    nextY = originY,
  ) {
    this.fitted = false;
    const nextScale = Math.max(this.minScale, Math.min(MAX_ZOOM, scale));
    const ratio = nextScale / this.scale;
    this.x = nextX - (originX - this.x) * ratio;
    this.y = nextY - (originY - this.y) * ratio;
    this.scale = nextScale;
    this.draw();
  }

  pan(dx, dy) {
    this.x += dx;
    this.y += dy;
    this.draw();
  }

  draw() {
    this.x = boundedOffset(this.x, this.frame.clientWidth, this.width * this.scale);
    this.y = boundedOffset(this.y, this.frame.clientHeight, this.height * this.scale);
    this.image.style.transform = `translate(${this.x}px, ${this.y}px) scale(${this.scale})`;
    this.readout.value = `${Math.round(this.scale * 100)}%`;
    this.zoomIn.disabled = this.scale >= MAX_ZOOM;
    this.zoomOut.disabled = this.scale <= this.minScale;
  }

  point(event) {
    const bounds = this.frame.getBoundingClientRect();
    return {
      x: event.clientX - bounds.left - this.frame.clientLeft,
      y: event.clientY - bounds.top - this.frame.clientTop,
    };
  }

  pointerDown(event) {
    if (!this.width || event.button !== 0 || this.pointers.size >= 2) return;
    this.frame.focus({ preventScroll: true });
    this.frame.setPointerCapture(event.pointerId);
    this.pointers.set(event.pointerId, this.point(event));
    this.frame.classList.add("dragging");
  }

  pointerMove(event) {
    const previous = this.pointers.get(event.pointerId);
    if (!previous) return;
    const next = this.point(event);
    this.pointers.set(event.pointerId, next);
    if (this.pointers.size === 1) {
      this.pan(next.x - previous.x, next.y - previous.y);
    } else {
      const other = [...this.pointers].find(([id]) => id !== event.pointerId)[1];
      const before = Math.hypot(previous.x - other.x, previous.y - other.y);
      if (before === 0) return;
      const after = Math.hypot(next.x - other.x, next.y - other.y);
      this.zoom(
        this.scale * after / before,
        (previous.x + other.x) / 2,
        (previous.y + other.y) / 2,
        (next.x + other.x) / 2,
        (next.y + other.y) / 2,
      );
    }
  }

  keyDown(event) {
    if (!this.width || event.altKey || event.ctrlKey || event.metaKey) return;
    switch (event.key) {
      case "ArrowLeft": this.pan(80, 0); break;
      case "ArrowRight": this.pan(-80, 0); break;
      case "ArrowUp": this.pan(0, 80); break;
      case "ArrowDown": this.pan(0, -80); break;
      case "+":
      case "=": this.zoom(this.scale * ZOOM_STEP); break;
      case "-": this.zoom(this.scale / ZOOM_STEP); break;
      case "0": this.zoom(1); break;
      case "Home": this.fit(); break;
      default: return;
    }
    event.preventDefault();
  }
}
