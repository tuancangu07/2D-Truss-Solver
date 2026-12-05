"use strict";
/* Truss analysis web client.
 *
 * Modules:
 *   Api         - fetch wrapper for the gateway
 *   Renderer    - layered SVG renderer with wheel zoom, pan, grid snap,
 *                 window/crossing box selection, smart & polar angle guides,
 *                 and copy/mirror ghost previews
 *   Editor      - the five input tables
 *   ContextMenu - floating right-click menu
 *   MiniModal   - compact dialog for editing coordinates, loads & numeric offsets
 *   App         - state, subgraph copy/mirror, CRUD mutations, i18n & wiring
 */

const SVG_NS = "http://www.w3.org/2000/svg";
const SUPPORT_KINDS = ["pin", "roller_y", "roller_x"];
const SNAP_STEPS = [0.05, 0.1, 0.2, 0.25, 0.5, 1];
const MAJOR_STEPS = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000];
const MAX_SNAP_STEP = 1;
const BLANK_TEMPLATE_KEY = "__blank__";

const LOCAL_I18N = {
  vi: {
    "cad.snap": "Lưới",
    "cad.auto": "Tự động (≤ 1)",
    "cad.guides": "Gióng",
    "cad.polar": "Góc",
    "cad.off": "Tắt",
    "cad.fit": "Vừa khung",
    "cad.blank_space": "Mặt phẳng trống (Blank space)",
    "cad.blank_hint": "Chuột phải lên lưới để thêm nút, lực và liên kết",
    "cad.empty_title": "Mặt phẳng ({x}, {y})",
    "cad.add_point": "＋ Thêm nút tại ({x}, {y})",
    "cad.select_all": "⬚ Chọn tất cả (Ctrl+A)",
    "cad.reset_view": "⌖ Đặt lại góc nhìn",
    "cad.back_overview": "← Quay lại toàn cảnh",
    "cad.node_title": "Nút {id} ({x}, {y})",
    "cad.connect_member": "╱ Nối thanh từ nút này...",
    "cad.connect_hint": "Chọn nút hoặc điểm lưới để nối từ {id} (ESC / Chuột phải để hủy)",
    "cad.create_angle": "∠ Tạo thanh theo góc...",
    "cad.angle_hint": "Di chuột dọc tia {deg}° để bắt giao điểm hoặc lưới từ {id} (ESC / Chuột phải để hủy)",
    "cad.add_load": "↓ Thêm lực tại nút này...",
    "cad.edit_load": "✎ Sửa lực {id}",
    "cad.del_load": "✕ Xóa lực {id}",
    "cad.support_label": "Liên kết tại nút",
    "cad.del_support": "✕ Xóa liên kết ({id})",
    "cad.edit_point": "✎ Sửa tọa độ nút...",
    "cad.inspect_node": "🔍 Xem phân tích nút",
    "cad.del_node": "🗑 Xóa nút {id}",
    "cad.member_title": "Thanh {id} ({a} – {b})",
    "cad.inspect_member": "🔍 Xem phân tích thanh",
    "cad.material_label": "Vật liệu",
    "cad.del_member": "🗑 Xóa thanh {id}",
    "cad.sel_summary": "Đã chọn: {n} nút, {m} thanh",
    "cad.sel_title": "Cụm đang chọn ({n} nút, {m} thanh)",
    "cad.copy_interactive": "⧉ Sao chép đặt trên lưới (Ctrl+D)",
    "cad.copy_offset": "⧉ Sao chép theo khoảng cách (Δx, Δy)...",
    "cad.copy_hint": "Click điểm đặt bản sao (có thể đặt nhiều lần — ESC / Chuột phải để xong)",
    "cad.mirror_v": "⇋ Đối xứng trục đứng (X)",
    "cad.mirror_h": "⇕ Đối xứng trục ngang (Y)",
    "cad.mirror_2pt": "⟋ Đối xứng qua 2 điểm...",
    "cad.mirror_v_hint": "Click vị trí trục đứng X để đối xứng (ESC / Chuột phải để hủy)",
    "cad.mirror_h_hint": "Click vị trí trục ngang Y để đối xứng (ESC / Chuột phải để hủy)",
    "cad.mirror_2pt_1": "Click điểm thứ 1 của trục đối xứng",
    "cad.mirror_2pt_2": "Click điểm thứ 2 của trục đối xứng",
    "cad.del_selected": "🗑 Xóa cụm đang chọn",
    "cad.clear_sel": "Bỏ chọn",
    "cad.modal_add_load": "Thêm lực tại nút {id}",
    "cad.modal_edit_load": "Sửa lực {id} (nút {point})",
    "cad.modal_edit_point": "Sửa nút {id}",
    "cad.modal_copy_offset": "Sao chép cụm giàn theo (Δx, Δy)",
    "cad.modal_create_angle": "Tạo thanh theo góc từ nút {id}",
    "cad.angle_deg": "Góc θ (độ, ngược chiều kim đồng hồ từ +X)",
    "cad.angle_len": "Chiều dài L (để trống = kéo chuột trên tia góc)",
    "cad.angle_len_placeholder": "Để trống để kéo & snap...",
    "cad.cancel": "Hủy",
    "cad.save": "Lưu",
  },
  en: {
    "cad.snap": "Snap",
    "cad.auto": "Auto (≤ 1)",
    "cad.guides": "Guides",
    "cad.polar": "Polar",
    "cad.off": "Off",
    "cad.fit": "Fit",
    "cad.blank_space": "Blank space",
    "cad.blank_hint": "Right-click on the grid to add nodes, loads, and supports",
    "cad.empty_title": "Canvas ({x}, {y})",
    "cad.add_point": "＋ Add node at ({x}, {y})",
    "cad.select_all": "⬚ Select all (Ctrl+A)",
    "cad.reset_view": "⌖ Reset view",
    "cad.back_overview": "← Back to overview",
    "cad.node_title": "Node {id} ({x}, {y})",
    "cad.connect_member": "╱ Connect member from here...",
    "cad.connect_hint": "Click a node or grid point to connect from {id} (ESC / Right-click to cancel)",
    "cad.create_angle": "∠ Create member by angle...",
    "cad.angle_hint": "Move along {deg}° ray to snap to intersections or grid from {id} (ESC / Right-click to cancel)",
    "cad.add_load": "↓ Add load at node...",
    "cad.edit_load": "✎ Edit load {id}",
    "cad.del_load": "✕ Delete load {id}",
    "cad.support_label": "Support",
    "cad.del_support": "✕ Remove support ({id})",
    "cad.edit_point": "✎ Edit coordinates...",
    "cad.inspect_node": "🔍 Inspect joint",
    "cad.del_node": "🗑 Delete node {id}",
    "cad.member_title": "Member {id} ({a} – {b})",
    "cad.inspect_member": "🔍 Inspect member",
    "cad.material_label": "Material",
    "cad.del_member": "🗑 Delete member {id}",
    "cad.sel_summary": "Selected: {n} nodes, {m} members",
    "cad.sel_title": "Selection ({n} nodes, {m} members)",
    "cad.copy_interactive": "⧉ Copy & place on grid (Ctrl+D)",
    "cad.copy_offset": "⧉ Copy by offset (Δx, Δy)...",
    "cad.copy_hint": "Click to stamp copy on grid (repeat as needed — ESC / Right-click to finish)",
    "cad.mirror_v": "⇋ Mirror vertical axis (X)",
    "cad.mirror_h": "⇕ Mirror horizontal axis (Y)",
    "cad.mirror_2pt": "⟋ Mirror across 2-point line...",
    "cad.mirror_v_hint": "Click vertical mirror axis X (ESC / Right-click to cancel)",
    "cad.mirror_h_hint": "Click horizontal mirror axis Y (ESC / Right-click to cancel)",
    "cad.mirror_2pt_1": "Click 1st point of mirror axis",
    "cad.mirror_2pt_2": "Click 2nd point of mirror axis",
    "cad.del_selected": "🗑 Delete selected",
    "cad.clear_sel": "Clear selection",
    "cad.modal_add_load": "Add load at {id}",
    "cad.modal_edit_load": "Edit load {id} ({point})",
    "cad.modal_edit_point": "Edit node {id}",
    "cad.modal_copy_offset": "Copy selection by offset (Δx, Δy)",
    "cad.modal_create_angle": "Create member by angle from {id}",
    "cad.angle_deg": "Angle θ (deg, CCW from +X axis)",
    "cad.angle_len": "Length L (blank = pick along ray)",
    "cad.angle_len_placeholder": "Leave blank to pick & snap...",
    "cad.cancel": "Cancel",
    "cad.save": "Save",
  },
};


function stepDecimals(step) {
  const s = String(step);
  const idx = s.indexOf(".");
  return idx === -1 ? 0 : s.length - idx - 1;
}

function cleanZero(v) {
  return Object.is(v, -0) ? 0 : v;
}

function snapValue(v, step) {
  return cleanZero(Number((Math.round(v / step) * step).toFixed(stepDecimals(step))));
}

function roundCoord(v) {
  return cleanZero(Number(v.toFixed(6)));
}

function fmtNum(v, decimals = 2) {
  return String(cleanZero(Number(v.toFixed(decimals))));
}

function distToSegment(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1, dy = y2 - y1;
  const lenSq = dx * dx + dy * dy;
  if (lenSq < 1e-9) return Math.hypot(px - x1, py - y1);
  const t = Math.max(0, Math.min(1, ((px - x1) * dx + (py - y1) * dy) / lenSq));
  return Math.hypot(px - (x1 + t * dx), py - (y1 + t * dy));
}

function segmentsIntersect(ax, ay, bx, by, cx, cy, dx, dy) {
  const ccw = (p1x, p1y, p2x, p2y, p3x, p3y) =>
    (p3y - p1y) * (p2x - p1x) - (p2y - p1y) * (p3x - p1x);
  const d1 = ccw(ax, ay, bx, by, cx, cy);
  const d2 = ccw(ax, ay, bx, by, dx, dy);
  const d3 = ccw(cx, cy, dx, dy, ax, ay);
  const d4 = ccw(cx, cy, dx, dy, bx, by);
  if (((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) &&
      ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0))) return true;
  const onSeg = (px, py, qx, qy, rx, ry) =>
    Math.abs(ccw(px, py, qx, qy, rx, ry)) < 1e-9 &&
    rx >= Math.min(px, qx) - 1e-9 && rx <= Math.max(px, qx) + 1e-9 &&
    ry >= Math.min(py, qy) - 1e-9 && ry <= Math.max(py, qy) + 1e-9;
  return onSeg(ax, ay, bx, by, cx, cy) || onSeg(ax, ay, bx, by, dx, dy) ||
         onSeg(cx, cy, dx, dy, ax, ay) || onSeg(cx, cy, dx, dy, bx, by);
}

function segmentIntersectsRect(x1, y1, x2, y2, minX, minY, maxX, maxY) {
  const inside = (x, y) => x >= minX && x <= maxX && y >= minY && y <= maxY;
  if (inside(x1, y1) || inside(x2, y2)) return true;
  if (Math.max(x1, x2) < minX || Math.min(x1, x2) > maxX ||
      Math.max(y1, y2) < minY || Math.min(y1, y2) > maxY) return false;
  return segmentsIntersect(x1, y1, x2, y2, minX, minY, maxX, minY) ||
         segmentsIntersect(x1, y1, x2, y2, maxX, minY, maxX, maxY) ||
         segmentsIntersect(x1, y1, x2, y2, maxX, maxY, minX, maxY) ||
         segmentsIntersect(x1, y1, x2, y2, minX, maxY, minX, minY);
}

function reflectPoint(px, py, x1, y1, x2, y2) {
  const dx = x2 - x1, dy = y2 - y1;
  const lenSq = dx * dx + dy * dy;
  if (lenSq < 1e-12) return { x: roundCoord(px), y: roundCoord(py) };
  const t = ((px - x1) * dx + (py - y1) * dy) / lenSq;
  const fx = x1 + t * dx, fy = y1 + t * dy;
  return { x: roundCoord(2 * fx - px), y: roundCoord(2 * fy - py) };
}

function reflectVector(vx, vy, x1, y1, x2, y2) {
  const dx = x2 - x1, dy = y2 - y1;
  const lenSq = dx * dx + dy * dy;
  if (lenSq < 1e-12) return { x: roundCoord(vx), y: roundCoord(vy) };
  const proj = (vx * dx + vy * dy) / lenSq;
  return { x: roundCoord(2 * proj * dx - vx), y: roundCoord(2 * proj * dy - vy) };
}

function normalizeDeg(deg) {
  return ((deg % 360) + 360) % 360;
}

function angleDiffDeg(a, b) {
  const d = Math.abs(normalizeDeg(a) - normalizeDeg(b)) % 360;
  return d > 180 ? 360 - d : d;
}

function projectPointToAngleRay(px, py, ox, oy, angleRad) {
  const ux = Math.cos(angleRad);
  const uy = Math.sin(angleRad);
  const dx = px - ox;
  const dy = py - oy;
  const t = dx * ux + dy * uy;
  const x = ox + t * ux;
  const y = oy + t * uy;
  const dist = Math.hypot(px - x, py - y);
  return { x, y, t, dist };
}

function intersectAngleRayWithAxis(ox, oy, angleRad, axis, val) {
  const ux = Math.cos(angleRad);
  const uy = Math.sin(angleRad);
  if (axis === "v") {
    if (Math.abs(ux) < 1e-6) return null;
    const t = (val - ox) / ux;
    return { x: val, y: oy + t * uy, t };
  }
  if (axis === "h") {
    if (Math.abs(uy) < 1e-6) return null;
    const t = (val - oy) / uy;
    return { x: ox + t * ux, y: val, t };
  }
  return null;
}

function createPointByAngle(origin, angleDeg, length) {
  const rad = (angleDeg * Math.PI) / 180;
  return {
    x: roundCoord(origin.x + Math.cos(rad) * length),
    y: roundCoord(origin.y + Math.sin(rad) * length),
  };
}

function svgEl(name, attrs = {}, parent = null) {
  const node = document.createElementNS(SVG_NS, name);
  for (const [k, v] of Object.entries(attrs)) node.setAttribute(k, v);
  if (parent) parent.appendChild(node);
  return node;
}


const Api = {
  async request(method, url, body) {
    const res = await fetch(url, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.detail || res.statusText);
      err.status = res.status;
      throw err;
    }
    return data;
  },
  get: (url) => Api.request("GET", url),
  post: (url, body) => Api.request("POST", url, body),
  put: (url, body) => Api.request("PUT", url, body),
};


class Renderer {
  constructor(svg, callbacks) {
    this.svg = svg;
    this.cb = callbacks;
    this.scene = null;
    this.truss = null;

    this.scale = 50;
    this.baseScale = 50;
    this.tx = 0;
    this.ty = 0;
    this.hasCamera = false;
    this.lastW = 0;
    this.lastH = 0;

    this.fixedSnap = null;
    this.guidesEnabled = true;
    this.polarStep = 15;
    this.smartGuides = [];
    this.pointer = null;
    this.selection = { nodes: new Set(), members: new Set() };

    this.toolMode = null;
    this.spaceDown = false;
    this.panState = null;
    this.boxSelect = null;
    this.dragState = null;
    this.suppressClick = false;

    this.dirtyMain = false;
    this.dirtyOverlay = false;
    this.rafId = 0;

    this.gridLayer = svgEl("g", { class: "layer-grid" }, svg);
    this.sceneLayer = svgEl("g", { class: "layer-scene" }, svg);
    this.overlayLayer = svgEl("g", { class: "layer-overlay" }, svg);

    this.bindEvents();
    new ResizeObserver(() => this.handleResize()).observe(svg);
  }

  sx(x) { return this.tx + x * this.scale; }
  sy(y) { return this.ty - y * this.scale; }
  wx(px) { return (px - this.tx) / this.scale; }
  wy(py) { return (this.ty - py) / this.scale; }
  isOverview() { return !this.scene || this.scene.mode === "overview"; }

  getSnapStep() {
    if (this.fixedSnap !== null) return Math.min(MAX_SNAP_STEP, this.fixedSnap);
    for (const s of SNAP_STEPS) {
      if (s * this.scale >= 22) return s;
    }
    return MAX_SNAP_STEP;
  }

  setSnapStep(val) {
    this.fixedSnap = val === "auto" ? null : Math.min(MAX_SNAP_STEP, Number(val));
    this.scheduleDraw(true, true);
  }

  setGuidesEnabled(enabled) {
    this.guidesEnabled = enabled;
    if (!enabled) this.smartGuides = [];
    this.scheduleDraw(false, true);
  }

  setPolarStep(val) {
    this.polarStep = Math.max(0, Number(val) || 0);
    if (this.pointer) this.updatePointer(this.pointer.mx, this.pointer.my);
    this.scheduleDraw(false, true);
  }

  setTruss(truss) {
    this.truss = truss;
    const ptIds = new Set((truss?.points || []).map((p) => p.id));
    const mbIds = new Set((truss?.members || []).map((m) => m.id));
    let changed = false;
    for (const id of [...this.selection.nodes]) {
      if (!ptIds.has(id)) { this.selection.nodes.delete(id); changed = true; }
    }
    for (const id of [...this.selection.members]) {
      if (!mbIds.has(id)) { this.selection.members.delete(id); changed = true; }
    }
    if (changed) this.cb.onSelectionChange?.(this.selection);
  }

  setSelection(nodes, members) {
    this.selection.nodes = new Set(nodes);
    this.selection.members = new Set(members);
    this.cb.onSelectionChange?.(this.selection);
    this.scheduleDraw(false, true);
  }

  clearSelection() {
    if (!this.selection.nodes.size && !this.selection.members.size) return;
    this.selection.nodes.clear();
    this.selection.members.clear();
    this.cb.onSelectionChange?.(this.selection);
    this.scheduleDraw(false, true);
  }

  setToolMode(mode) {
    this.toolMode = mode;
    this.smartGuides = [];
    if (this.pointer) this.updatePointer(this.pointer.mx, this.pointer.my);
    this.scheduleDraw(false, true);
  }

  show(scene, { fit = false } = {}) {
    const modeChanged = !this.scene || this.scene.mode !== scene.mode;
    this.scene = scene;
    if (fit || !this.hasCamera || modeChanged) {
      this.fitBounds();
    } else {
      this.scheduleDraw(true, true);
    }
  }

  fitBounds() {
    if (!this.scene) return;
    const W = this.svg.clientWidth || 800;
    const H = this.svg.clientHeight || 500;
    this.lastW = W;
    this.lastH = H;

    const overview = this.scene.mode === "overview";
    const hasPoints = (this.truss?.points?.length || 0) > 0;
    let [xmin, ymin, xmax, ymax] =
      overview && !hasPoints ? [-1, -1, 10, 6] : (this.scene.bounds || [-1, -1, 10, 6]);

    let spanX = xmax - xmin;
    let spanY = ymax - ymin;
    if (spanX < 1e-3 && spanY < 1e-3) {
      xmin -= 5; xmax += 5;
      ymin -= 3; ymax += 3;
      spanX = 10; spanY = 6;
    } else if (spanX < 1e-3) {
      const half = Math.max(2, spanY * 0.35);
      xmin -= half; xmax += half;
      spanX = xmax - xmin;
    } else if (spanY < 1e-3) {
      const half = Math.max(2, spanX * 0.35);
      ymin -= half; ymax += half;
      spanY = ymax - ymin;
    }

    const padX = overview ? 95 : 150;
    const padY = overview ? 70 : 80;
    this.scale = Math.max(1e-6, Math.min((W - 2 * padX) / spanX, (H - 2 * padY) / spanY));
    this.baseScale = this.scale;
    this.tx = W / 2 - ((xmin + xmax) / 2) * this.scale;
    this.ty = H / 2 + ((ymin + ymax) / 2) * this.scale;
    this.hasCamera = true;
    this.notifyZoom();
    this.scheduleDraw(true, true);
  }

  zoomAt(mx, my, factor) {
    const minScale = Math.max(1e-4, this.baseScale * 0.08);
    const maxScale = Math.max(2000, this.baseScale * 40);
    const nextScale = Math.max(minScale, Math.min(maxScale, this.scale * factor));
    if (nextScale === this.scale) return;
    const worldX = this.wx(mx);
    const worldY = this.wy(my);
    this.scale = nextScale;
    this.tx = mx - worldX * this.scale;
    this.ty = my + worldY * this.scale;
    this.notifyZoom();
    if (this.pointer) this.updatePointer(mx, my);
    this.scheduleDraw(true, true);
  }

  zoomBy(factor) {
    const W = this.svg.clientWidth || 800;
    const H = this.svg.clientHeight || 500;
    this.zoomAt(W / 2, H / 2, factor);
  }

  notifyZoom() {
    this.cb.onZoomChange?.(Math.round((this.scale / this.baseScale) * 100));
  }

  handleResize() {
    if (!this.scene) return;
    const W = this.svg.clientWidth || 800;
    const H = this.svg.clientHeight || 500;
    if (!this.hasCamera || !this.isOverview()) {
      this.fitBounds();
      return;
    }
    if (this.lastW && this.lastH) {
      this.tx += (W - this.lastW) / 2;
      this.ty += (H - this.lastH) / 2;
    }
    this.lastW = W;
    this.lastH = H;
    this.scheduleDraw(true, true);
  }

  localCoords(e) {
    const r = this.svg.getBoundingClientRect();
    return { mx: e.clientX - r.left, my: e.clientY - r.top };
  }

  findPointAt(mx, my, radius = 14, excludeIds = null) {
    const pts = this.truss?.points || [];
    let best = null, bestD = radius;
    for (const p of pts) {
      if (p.x == null || p.y == null || excludeIds?.has(p.id)) continue;
      const d = Math.hypot(mx - this.sx(p.x), my - this.sy(p.y));
      if (d <= bestD) { bestD = d; best = p; }
    }
    return best;
  }

  findMemberAt(mx, my, tol = 10) {
    const pts = new Map((this.truss?.points || []).map((p) => [p.id, p]));
    let best = null, bestD = tol;
    for (const m of this.truss?.members || []) {
      const a = pts.get(m.start_point), b = pts.get(m.end_point);
      if (!a || !b) continue;
      const d = distToSegment(mx, my, this.sx(a.x), this.sy(a.y), this.sx(b.x), this.sy(b.y));
      if (d <= bestD) { bestD = d; best = m; }
    }
    return best;
  }

  hitTest(mx, my, domTarget) {
    if (!this.isOverview()) return { kind: "non_overview" };

    const domHit = domTarget?.closest?.("[data-kind]");
    if (domHit?.dataset.kind === "joint") {
      const p = (this.truss?.points || []).find((pt) => pt.id === domHit.dataset.id);
      if (p) return { kind: "joint", id: p.id, point: p };
    }
    const nearPt = this.findPointAt(mx, my, 14);
    if (nearPt) return { kind: "joint", id: nearPt.id, point: nearPt };

    if (domHit?.dataset.kind === "member") {
      const m = (this.truss?.members || []).find((mb) => mb.id === domHit.dataset.id);
      if (m) return { kind: "member", id: m.id, member: m };
    }
    const nearMb = this.findMemberAt(mx, my, 10);
    if (nearMb) return { kind: "member", id: nearMb.id, member: nearMb };

    const { wx, wy } = this.computeSnapAndGuides(this.wx(mx), this.wy(my), mx, my, null, false);
    return { kind: "empty", x: wx, y: wy };
  }

  getToolOrigin() {
    if (!this.toolMode) return null;
    if (this.toolMode.type === "connect" || this.toolMode.type === "angle") {
      const p = (this.truss?.points || []).find((pt) => pt.id === this.toolMode.fromId);
      if (!p) return null;
      return {
        x: p.x,
        y: p.y,
        id: p.id,
        lockedAngleDeg: this.toolMode.type === "angle" ? this.toolMode.angleDeg : null,
      };
    }
    if (this.toolMode.type === "mirror" && this.toolMode.axisMode === "two_point" && this.toolMode.p1) {
      return { x: this.toolMode.p1.x, y: this.toolMode.p1.y, id: null, lockedAngleDeg: null };
    }
    return null;
  }

  computeSnapAndGuides(rawWx, rawWy, mx, my, excludeIds = null, allowNodeSnap = true, origin = null) {
    const step = this.getSnapStep();
    const isLockedAngle = origin && Number.isFinite(origin.lockedAngleDeg);

    // 1. Direct node snap (always allowed when unlocked; when angle-locked, only if the node lies on the locked ray)
    let nearPt = allowNodeSnap && this.isOverview()
      ? this.findPointAt(mx, my, 14, excludeIds)
      : null;

    if (nearPt && isLockedAngle) {
      const dx = nearPt.x - origin.x;
      const dy = nearPt.y - origin.y;
      const dist = Math.hypot(dx, dy);
      const ptDeg = (Math.atan2(dy, dx) * 180) / Math.PI;
      if (dist < 1e-6 || angleDiffDeg(ptDeg, origin.lockedAngleDeg) > 0.35) {
        nearPt = null;
      }
    }

    if (nearPt) {
      const guides = this.collectGuidesAt(nearPt.x, nearPt.y, excludeIds, nearPt.id);
      if (origin && (Math.abs(nearPt.x - origin.x) > 1e-6 || Math.abs(nearPt.y - origin.y) > 1e-6)) {
        const ang = (Math.atan2(nearPt.y - origin.y, nearPt.x - origin.x) * 180) / Math.PI;
        const normDeg = normalizeDeg(ang);
        const showAngle = isLockedAngle ||
          (this.polarStep > 0 && angleDiffDeg(normDeg, Math.round(normDeg / this.polarStep) * this.polarStep) < 0.25);
        if (showAngle) {
          const dispDeg = isLockedAngle ? normalizeDeg(origin.lockedAngleDeg) : normDeg;
          guides.push({
            axis: "angle",
            origin,
            angleRad: (dispDeg * Math.PI) / 180,
            angleDeg: dispDeg,
            target: { x: nearPt.x, y: nearPt.y },
            length: Math.hypot(nearPt.x - origin.x, nearPt.y - origin.y),
            locked: Boolean(isLockedAngle),
            snappedToIntersection: false,
          });
        }
      }
      return { wx: nearPt.x, wy: nearPt.y, snapNodeId: nearPt.id, guides };
    }

    let wx = snapValue(rawWx, step);
    let wy = snapValue(rawWy, step);
    let guides = [];

    if ((this.guidesEnabled || isLockedAngle) && this.isOverview()) {
      const tolWorld = 8 / this.scale;
      let bestDx = tolWorld, alignX = null;
      let bestDy = tolWorld, alignY = null;

      for (const p of this.truss?.points || []) {
        if (excludeIds?.has(p.id)) continue;
        const dx = Math.abs(rawWx - p.x);
        if (dx <= bestDx) { bestDx = dx; alignX = p.x; }
        const dy = Math.abs(rawWy - p.y);
        if (dy <= bestDy) { bestDy = dy; alignY = p.y; }
      }

      // 2. Angle ray detection (locked angle takes priority; otherwise Polar Tracking when enabled)
      let bestAngle = null;
      if (isLockedAngle) {
        const angleDeg = normalizeDeg(origin.lockedAngleDeg);
        const angleRad = (angleDeg * Math.PI) / 180;
        const proj = projectPointToAngleRay(rawWx, rawWy, origin.x, origin.y, angleRad);
        bestAngle = { angleRad, angleDeg, proj, locked: true };
      } else if (origin && this.polarStep > 0 && Math.hypot(rawWx - origin.x, rawWy - origin.y) > 1e-4) {
        const rawAngleDeg = (Math.atan2(rawWy - origin.y, rawWx - origin.x) * 180) / Math.PI;
        const snappedDeg = Math.round(rawAngleDeg / this.polarStep) * this.polarStep;
        const angleRad = (snappedDeg * Math.PI) / 180;
        const proj = projectPointToAngleRay(rawWx, rawWy, origin.x, origin.y, angleRad);
        if (proj.dist <= tolWorld && proj.t > 0) {
          bestAngle = {
            angleRad,
            angleDeg: normalizeDeg(snappedDeg),
            proj,
            locked: false,
          };
        }
      }

      if (bestAngle) {
        // 3. Snap intersection between the extended angle ray and existing nodes' X / Y alignment lines
        let bestInter = null;
        let bestInterDist = tolWorld * 1.5;

        for (const p of this.truss?.points || []) {
          if (excludeIds?.has(p.id) || p.id === origin.id) continue;

          const ix = intersectAngleRayWithAxis(origin.x, origin.y, bestAngle.angleRad, "v", p.x);
          if (ix && ix.t > 0) {
            const d = Math.hypot(rawWx - ix.x, rawWy - ix.y);
            if (d <= bestInterDist) {
              bestInterDist = d;
              bestInter = { x: ix.x, y: ix.y, forceV: true, forceH: false };
            }
          }

          const iy = intersectAngleRayWithAxis(origin.x, origin.y, bestAngle.angleRad, "h", p.y);
          if (iy && iy.t > 0) {
            const d = Math.hypot(rawWx - iy.x, rawWy - iy.y);
            if (d <= bestInterDist) {
              bestInterDist = d;
              bestInter = { x: iy.x, y: iy.y, forceV: false, forceH: true };
            }
          }
        }

        let snappedToIntersection = false;
        if (bestInter) {
          wx = roundCoord(bestInter.x);
          wy = roundCoord(bestInter.y);
          snappedToIntersection = true;
          guides = this.collectGuidesAt(wx, wy, excludeIds, null, bestInter.forceV, bestInter.forceH);
        } else {
          // Otherwise snap ray length to grid step
          const rawLen = Math.max(step, bestAngle.proj.t);
          const snappedLen = Math.max(step, snapValue(rawLen, step));
          wx = roundCoord(origin.x + Math.cos(bestAngle.angleRad) * snappedLen);
          wy = roundCoord(origin.y + Math.sin(bestAngle.angleRad) * snappedLen);
          guides = this.collectGuidesAt(wx, wy, excludeIds, null, false, false);
        }

        guides.push({
          axis: "angle",
          origin,
          angleRad: bestAngle.angleRad,
          angleDeg: bestAngle.angleDeg,
          target: { x: wx, y: wy },
          length: Math.hypot(wx - origin.x, wy - origin.y),
          locked: bestAngle.locked,
          snappedToIntersection,
        });
      } else {
        if (alignX !== null) wx = alignX;
        if (alignY !== null) wy = alignY;
        guides = this.collectGuidesAt(wx, wy, excludeIds, null, alignX !== null, alignY !== null);
      }
    }

    return { wx, wy, snapNodeId: null, guides };
  }

  collectGuidesAt(wx, wy, excludeIds = null, selfId = null, forceV = true, forceH = true) {
    if (!this.guidesEnabled) return [];
    const pts = (this.truss?.points || []).filter(
      (p) => !excludeIds?.has(p.id) && p.id !== selfId
    );
    const guides = [];
    const eps = 1e-6;

    if (forceV) {
      const vAnchors = pts.filter((p) => Math.abs(p.x - wx) < eps);
      if (vAnchors.length) {
        guides.push({
          axis: "v",
          val: wx,
          anchors: vAnchors.map((p) => ({ x: p.x, y: p.y, id: p.id })),
          target: { x: wx, y: wy },
        });
      }
    }
    if (forceH) {
      const hAnchors = pts.filter((p) => Math.abs(p.y - wy) < eps);
      if (hAnchors.length) {
        guides.push({
          axis: "h",
          val: wy,
          anchors: hAnchors.map((p) => ({ x: p.x, y: p.y, id: p.id })),
          target: { x: wx, y: wy },
        });
      }
    }
    return guides;
  }

  updatePointer(mx, my) {
    const origin = this.getToolOrigin();
    const res = this.computeSnapAndGuides(this.wx(mx), this.wy(my), mx, my, null, true, origin);
    this.pointer = { mx, my, wx: res.wx, wy: res.wy, snapNodeId: res.snapNodeId };
    this.smartGuides = res.guides;
    this.cb.onPointerMove?.(res.wx, res.wy, this.getSnapStep());
  }

  bindEvents() {
    const svg = this.svg;

    window.addEventListener("keydown", (e) => {
      if (e.code === "Space" && !e.repeat && !["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement?.tagName)) {
        this.spaceDown = true;
        if (!this.panState) svg.classList.add("pan-ready");
      }
    });
    window.addEventListener("keyup", (e) => {
      if (e.code === "Space") {
        this.spaceDown = false;
        svg.classList.remove("pan-ready");
      }
    });

    svg.addEventListener("wheel", (e) => {
      e.preventDefault();
      this.cb.onInteractStart?.();
      const { mx, my } = this.localCoords(e);
      const factor = Math.exp(-e.deltaY * 0.0014);
      this.zoomAt(mx, my, factor);
    }, { passive: false });

    svg.addEventListener("mousedown", (e) => {
      if (e.button === 2) return;
      this.cb.onInteractStart?.();
      const { mx, my } = this.localCoords(e);

      if (e.button === 1 || (e.button === 0 && (this.spaceDown || e.altKey))) {
        e.preventDefault();
        this.panState = { x: mx, y: my, moved: false };
        svg.classList.add("panning");
        return;
      }

      if (e.button !== 0) return;

      if (this.toolMode && this.isOverview()) {
        this.updatePointer(mx, my);
        this.cb.onToolPick?.(this.toolMode, this.pointer);
        this.suppressClick = true;
        return;
      }

      if (!this.isOverview()) return;

      const pt = this.findPointAt(mx, my, 14);
      if (pt) {
        const isGroup = this.selection.nodes.has(pt.id) && this.selection.nodes.size > 1;
        const movingIds = isGroup ? new Set(this.selection.nodes) : new Set([pt.id]);
        const origins = new Map();
        for (const p of this.truss?.points || []) {
          if (movingIds.has(p.id)) origins.set(p.id, { x: p.x, y: p.y });
        }
        this.dragState = {
          anchorId: pt.id,
          anchorOrigX: pt.x,
          anchorOrigY: pt.y,
          movingIds,
          origins,
          startMx: mx,
          startMy: my,
          dx: 0,
          dy: 0,
          moved: false,
        };
        return;
      }

      const mb = this.findMemberAt(mx, my, 10);
      if (mb) return;

      this.boxSelect = {
        x1: mx, y1: my, x2: mx, y2: my,
        additive: e.shiftKey,
        moved: false,
      };
    });

    window.addEventListener("mousemove", (e) => {
      const { mx, my } = this.localCoords(e);

      if (this.panState) {
        const dx = mx - this.panState.x;
        const dy = my - this.panState.y;
        if (!this.panState.moved && Math.hypot(dx, dy) > 3) {
          this.panState.moved = true;
          svg.classList.add("panning");
        }
        if (this.panState.moved) {
          this.tx += dx;
          this.ty += dy;
          this.panState.x = mx;
          this.panState.y = my;
          this.scheduleDraw(true, true);
        }
        return;
      }

      if (this.boxSelect) {
        this.boxSelect.x2 = mx;
        this.boxSelect.y2 = my;
        if (!this.boxSelect.moved && Math.hypot(mx - this.boxSelect.x1, my - this.boxSelect.y1) > 5) {
          this.boxSelect.moved = true;
        }
        this.scheduleDraw(false, true);
        return;
      }

      if (this.dragState) {
        const dist = Math.hypot(mx - this.dragState.startMx, my - this.dragState.startMy);
        if (!this.dragState.moved && dist > 5) {
          this.dragState.moved = true;
          svg.classList.add("dragging-node");
        }
        if (this.dragState.moved) {
          const dragOrigin = {
            x: this.dragState.anchorOrigX,
            y: this.dragState.anchorOrigY,
            id: this.dragState.anchorId,
            lockedAngleDeg: null,
          };
          const res = this.computeSnapAndGuides(
            this.wx(mx), this.wy(my), mx, my, this.dragState.movingIds, false, dragOrigin
          );
          this.dragState.dx = roundCoord(res.wx - this.dragState.anchorOrigX);
          this.dragState.dy = roundCoord(res.wy - this.dragState.anchorOrigY);
          this.smartGuides = res.guides;
          this.pointer = { mx, my, wx: res.wx, wy: res.wy, snapNodeId: null };
          this.cb.onPointerMove?.(res.wx, res.wy, this.getSnapStep());
          this.scheduleDraw(false, true);
        }
        return;
      }

      const r = svg.getBoundingClientRect();
      if (e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom) {
        this.updatePointer(mx, my);
        if (this.isOverview()) this.scheduleDraw(false, true);
      }
    });

    window.addEventListener("mouseup", () => {
      if (this.panState) {
        if (this.panState.moved) this.suppressClick = true;
        this.panState = null;
        svg.classList.remove("panning");
      }

      if (this.boxSelect) {
        const box = this.boxSelect;
        this.boxSelect = null;
        this.suppressClick = true;
        if (box.moved) {
          this.finishBoxSelect(box);
        } else if (!box.additive) {
          this.clearSelection();
        }
        this.scheduleDraw(false, true);
      }

      if (this.dragState) {
        const drag = this.dragState;
        this.dragState = null;
        this.smartGuides = [];
        svg.classList.remove("dragging-node");
        if (drag.moved && (Math.abs(drag.dx) > 1e-9 || Math.abs(drag.dy) > 1e-9)) {
          this.suppressClick = true;
          const updates = [];
          for (const [id, orig] of drag.origins.entries()) {
            updates.push({
              id,
              x: roundCoord(orig.x + drag.dx),
              y: roundCoord(orig.y + drag.dy),
            });
          }
          this.cb.onNodesMoved?.(updates);
        }
        this.scheduleDraw(false, true);
      }
    });

    svg.addEventListener("mouseleave", () => {
      if (!this.dragState && !this.boxSelect) {
        this.pointer = null;
        this.smartGuides = [];
        this.scheduleDraw(false, true);
      }
    });

    svg.addEventListener("click", (e) => {
      if (this.suppressClick) { this.suppressClick = false; return; }
      const target = e.target.closest("[data-kind]");
      if (!target) return;

      if (e.shiftKey && this.isOverview()) {
        const kind = target.dataset.kind;
        const id = target.dataset.id;
        if (kind === "joint") {
          if (this.selection.nodes.has(id)) this.selection.nodes.delete(id);
          else this.selection.nodes.add(id);
        } else if (kind === "member") {
          if (this.selection.members.has(id)) this.selection.members.delete(id);
          else this.selection.members.add(id);
        }
        this.cb.onSelectionChange?.(this.selection);
        this.scheduleDraw(false, true);
        return;
      }

      this.cb.onSelect?.(target.dataset.kind, target.dataset.id);
    });

    svg.addEventListener("dblclick", (e) => {
      if (!e.target.closest("[data-kind]") && !this.toolMode) this.fitBounds();
    });

    svg.addEventListener("contextmenu", (e) => {
      e.preventDefault();
      if (this.toolMode) {
        this.cb.onCancelTool?.();
        return;
      }
      const { mx, my } = this.localCoords(e);
      const hit = this.hitTest(mx, my, e.target);
      this.cb.onContextMenu?.(hit, e.clientX, e.clientY);
    });
  }

  finishBoxSelect(box) {
    const isWindow = box.x2 >= box.x1;
    const minSx = Math.min(box.x1, box.x2);
    const maxSx = Math.max(box.x1, box.x2);
    const minSy = Math.min(box.y1, box.y2);
    const maxSy = Math.max(box.y1, box.y2);

    const nodes = box.additive ? new Set(this.selection.nodes) : new Set();
    const members = box.additive ? new Set(this.selection.members) : new Set();

    const insideNodeIds = new Set();
    const ptMap = new Map();
    for (const p of this.truss?.points || []) {
      ptMap.set(p.id, p);
      const px = this.sx(p.x), py = this.sy(p.y);
      if (px >= minSx && px <= maxSx && py >= minSy && py <= maxSy) {
        insideNodeIds.add(p.id);
        nodes.add(p.id);
      }
    }

    for (const m of this.truss?.members || []) {
      const a = ptMap.get(m.start_point), b = ptMap.get(m.end_point);
      if (!a || !b) continue;
      if (isWindow) {
        if (insideNodeIds.has(a.id) && insideNodeIds.has(b.id)) members.add(m.id);
      } else {
        if (segmentIntersectsRect(
          this.sx(a.x), this.sy(a.y), this.sx(b.x), this.sy(b.y),
          minSx, minSy, maxSx, maxSy
        )) {
          members.add(m.id);
        }
      }
    }

    this.setSelection(nodes, members);
  }

  scheduleDraw(main = false, overlay = false) {
    if (main) this.dirtyMain = true;
    if (overlay) this.dirtyOverlay = true;
    if (this.rafId) return;
    this.rafId = requestAnimationFrame(() => {
      this.rafId = 0;
      if (this.dirtyMain) {
        this.dirtyMain = false;
        this.drawMain();
      }
      if (this.dirtyOverlay) {
        this.dirtyOverlay = false;
        this.drawOverlay();
      }
    });
  }

  drawMain() {
    const svg = this.svg;
    const W = svg.clientWidth || 800;
    const H = svg.clientHeight || 500;
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);

    this.gridLayer.replaceChildren();
    this.sceneLayer.replaceChildren();
    if (!this.scene) return;

    const overview = this.isOverview();
    if (overview) this.drawGrid(W, H);

    const frag = document.createDocumentFragment();
    for (const item of this.scene.items) {
      if (overview && (item.role === "grid" || item.role === "axis" || item.role === "tick")) continue;
      this["draw_" + item.type]?.(item, frag);
    }
    this.sceneLayer.appendChild(frag);
  }

  drawGrid(W, H) {
    const frag = document.createDocumentFragment();
    const xMin = this.wx(0), xMax = this.wx(W);
    const yMin = this.wy(H), yMax = this.wy(0);
    const snapStep = this.getSnapStep();

    let majorStep = MAJOR_STEPS[MAJOR_STEPS.length - 1];
    for (const s of MAJOR_STEPS) {
      if (s >= snapStep && s * this.scale >= 60) { majorStep = s; break; }
    }

    if (snapStep * this.scale >= 12 && snapStep < majorStep) {
      const d = [];
      const maxLines = 360;
      const sx0 = Math.floor(xMin / snapStep) * snapStep;
      const sy0 = Math.floor(yMin / snapStep) * snapStep;
      for (let x = sx0, n = 0; x <= xMax && n < maxLines; x += snapStep, n++) {
        d.push(`M${this.sx(x).toFixed(1)},0V${H}`);
      }
      for (let y = sy0, n = 0; y <= yMax && n < maxLines; y += snapStep, n++) {
        d.push(`M0,${this.sy(y).toFixed(1)}H${W}`);
      }
      if (d.length) svgEl("path", { d: d.join(""), class: "r-grid-minor", "stroke-width": 1 }, frag);
    }

    const dMajor = [];
    const mx0 = Math.floor(xMin / majorStep) * majorStep;
    const my0 = Math.floor(yMin / majorStep) * majorStep;
    const dec = stepDecimals(majorStep);
    const tickY = Math.max(16, Math.min(H - 42, this.sy(0) + 14));
    const tickX = Math.max(8, Math.min(W - 36, this.sx(0) + 6));

    for (let x = mx0, n = 0; x <= xMax && n < 200; x += majorStep, n++) {
      const val = Number(x.toFixed(dec)) || 0;
      const px = this.sx(val);
      dMajor.push(`M${px.toFixed(1)},0V${H}`);
      if (val !== 0 && px > 24 && px < W - 16) {
        const lbl = svgEl("text", { x: px, y: tickY, "text-anchor": "middle", class: "t-tick" }, frag);
        lbl.textContent = String(val);
      }
    }
    for (let y = my0, n = 0; y <= yMax && n < 200; y += majorStep, n++) {
      const val = Number(y.toFixed(dec)) || 0;
      const py = this.sy(val);
      dMajor.push(`M0,${py.toFixed(1)}H${W}`);
      if (val !== 0 && py > 14 && py < H - 46) {
        const lbl = svgEl("text", { x: tickX, y: py + 4, "text-anchor": "start", class: "t-tick" }, frag);
        lbl.textContent = String(val);
      }
    }
    if (dMajor.length) svgEl("path", { d: dMajor.join(""), class: "r-grid-major", "stroke-width": 1 }, frag);

    const ax0 = this.sx(0), ay0 = this.sy(0);
    if (ax0 >= 0 && ax0 <= W) svgEl("line", { x1: ax0, y1: 0, x2: ax0, y2: H, class: "r-axis", "stroke-width": 1.6 }, frag);
    if (ay0 >= 0 && ay0 <= H) svgEl("line", { x1: 0, y1: ay0, x2: W, y2: ay0, class: "r-axis", "stroke-width": 1.6 }, frag);
    if (ax0 > 8 && ax0 < W - 16 && ay0 > 14 && ay0 < H - 44) {
      const o = svgEl("text", { x: ax0 + 6, y: ay0 + 14, class: "t-tick" }, frag);
      o.textContent = "0";
    }

    this.gridLayer.appendChild(frag);
  }

  drawOverlay() {
    this.overlayLayer.replaceChildren();
    if (!this.isOverview()) return;

    const W = this.svg.clientWidth || 800;
    const H = this.svg.clientHeight || 500;
    const frag = document.createDocumentFragment();
    const pts = this.truss?.points || [];
    const ptMap = new Map(pts.map((p) => [p.id, p]));

    if (this.selection.members.size) {
      for (const m of this.truss?.members || []) {
        if (!this.selection.members.has(m.id)) continue;
        const a = ptMap.get(m.start_point), b = ptMap.get(m.end_point);
        if (!a || !b) continue;
        svgEl("line", {
          x1: this.sx(a.x), y1: this.sy(a.y), x2: this.sx(b.x), y2: this.sy(b.y),
          class: "r-selected-member",
        }, frag);
      }
    }
    if (this.selection.nodes.size) {
      for (const id of this.selection.nodes) {
        const p = ptMap.get(id);
        if (!p) continue;
        svgEl("circle", {
          cx: this.sx(p.x), cy: this.sy(p.y), r: 10.5, class: "r-selected-node",
        }, frag);
      }
    }

    if (this.smartGuides.length) {
      for (const g of this.smartGuides) {
        if (g.axis === "v") {
          const x = this.sx(g.val);
          svgEl("line", { x1: x, y1: 0, x2: x, y2: H, class: "r-smart-guide" }, frag);
          for (const a of g.anchors) {
            svgEl("circle", { cx: this.sx(a.x), cy: this.sy(a.y), r: 5.5, class: "r-smart-anchor" }, frag);
          }
          const ty = Math.max(24, Math.min(H - 54, this.sy(g.target.y) - 14));
          const lbl = svgEl("text", { x: x + 7, y: ty, class: "t-smart-tag" }, frag);
          lbl.textContent = `X = ${fmtNum(g.val, 3)}`;
        } else if (g.axis === "h") {
          const y = this.sy(g.val);
          svgEl("line", { x1: 0, y1: y, x2: W, y2: y, class: "r-smart-guide" }, frag);
          for (const a of g.anchors) {
            svgEl("circle", { cx: this.sx(a.x), cy: this.sy(a.y), r: 5.5, class: "r-smart-anchor" }, frag);
          }
          const tx = Math.max(14, Math.min(W - 86, this.sx(g.target.x) + 12));
          const lbl = svgEl("text", { x: tx, y: y - 7, class: "t-smart-tag" }, frag);
          lbl.textContent = `Y = ${fmtNum(g.val, 3)}`;
        } else if (g.axis === "angle") {
          const p2 = {
            x: g.origin.x + Math.cos(g.angleRad),
            y: g.origin.y + Math.sin(g.angleRad),
          };
          this.drawInfiniteLine(
            g.origin,
            p2,
            W,
            H,
            g.locked ? "r-angle-guide locked" : "r-angle-guide",
            frag
          );
          svgEl("circle", {
            cx: this.sx(g.origin.x),
            cy: this.sy(g.origin.y),
            r: 5.5,
            class: "r-smart-anchor",
          }, frag);
          if (g.snappedToIntersection) {
            svgEl("circle", {
              cx: this.sx(g.target.x),
              cy: this.sy(g.target.y),
              r: 7.5,
              class: "r-intersect-ring",
            }, frag);
          }
          const lx = Math.max(14, Math.min(W - 120, this.sx(g.target.x) + 12));
          const ly = Math.max(24, Math.min(H - 44, this.sy(g.target.y) - 14));
          const lbl = svgEl("text", { x: lx, y: ly, class: "t-angle-tag" }, frag);
          lbl.textContent = `${fmtNum(g.angleDeg, 1)}° · L=${fmtNum(g.length, 2)}`;
        }
      }
    }

    if (this.dragState?.moved) {
      const { movingIds, origins, dx, dy } = this.dragState;
      const movedPos = (id) => {
        const orig = origins.get(id);
        if (orig) return { x: orig.x + dx, y: orig.y + dy };
        const p = ptMap.get(id);
        return p ? { x: p.x, y: p.y } : null;
      };
      for (const m of this.truss?.members || []) {
        if (!movingIds.has(m.start_point) && !movingIds.has(m.end_point)) continue;
        const a = movedPos(m.start_point), b = movedPos(m.end_point);
        if (!a || !b) continue;
        svgEl("line", {
          x1: this.sx(a.x), y1: this.sy(a.y), x2: this.sx(b.x), y2: this.sy(b.y),
          class: "r-preview-line",
        }, frag);
      }
      for (const id of movingIds) {
        const pos = movedPos(id);
        if (!pos) continue;
        svgEl("circle", {
          cx: this.sx(pos.x), cy: this.sy(pos.y), r: 6.5, class: "r-ghost-node",
        }, frag);
      }
      this.overlayLayer.appendChild(frag);
      return;
    }

    if (this.boxSelect?.moved) {
      const { x1, y1, x2, y2 } = this.boxSelect;
      const isWindow = x2 >= x1;
      svgEl("rect", {
        x: Math.min(x1, x2),
        y: Math.min(y1, y2),
        width: Math.abs(x2 - x1),
        height: Math.abs(y2 - y1),
        class: isWindow ? "r-sel-window" : "r-sel-crossing",
      }, frag);
      this.overlayLayer.appendChild(frag);
      return;
    }

    if (!this.pointer) {
      this.overlayLayer.appendChild(frag);
      return;
    }

    const px = this.sx(this.pointer.wx), py = this.sy(this.pointer.wy);

    if (this.toolMode) {
      if (this.toolMode.type === "connect") {
        const startPt = ptMap.get(this.toolMode.fromId);
        if (startPt) {
          svgEl("line", {
            x1: this.sx(startPt.x), y1: this.sy(startPt.y), x2: px, y2: py,
            class: "r-preview-line",
          }, frag);
        }
      } else if (this.toolMode.type === "angle") {
        const fromPt = ptMap.get(this.toolMode.fromId);
        if (fromPt) {
          svgEl("line", {
            x1: this.sx(fromPt.x), y1: this.sy(fromPt.y), x2: px, y2: py,
            class: "r-angle-preview",
          }, frag);
          svgEl("circle", {
            cx: px, cy: py, r: 5, class: "r-smart-anchor",
          }, frag);
        }
      } else if (this.toolMode.type === "copy") {
        const dx = this.pointer.wx - this.toolMode.baseX;
        const dy = this.pointer.wy - this.toolMode.baseY;
        this.drawSubgraphGhost(
          this.toolMode.subgraph,
          (x, y) => ({ x: x + dx, y: y + dy }),
          frag
        );
      } else if (this.toolMode.type === "mirror") {
        const axis = this.getMirrorAxis(this.toolMode, this.pointer);
        if (axis) {
          this.drawInfiniteLine(axis.p1, axis.p2, W, H, "r-mirror-axis", frag);
          this.drawSubgraphGhost(
            this.toolMode.subgraph,
            (x, y) => reflectPoint(x, y, axis.p1.x, axis.p1.y, axis.p2.x, axis.p2.y),
            frag
          );
        }
      }
    }

    if (this.pointer.snapNodeId) {
      svgEl("circle", { cx: px, cy: py, r: 10, class: "r-snap-node" }, frag);
    } else {
      svgEl("line", { x1: px - 8, y1: py, x2: px + 8, y2: py, class: "r-snap-cross" }, frag);
      svgEl("line", { x1: px, y1: py - 8, x2: px, y2: py + 8, class: "r-snap-cross" }, frag);
      svgEl("circle", { cx: px, cy: py, r: 4, class: "r-snap-ring" }, frag);
    }

    this.overlayLayer.appendChild(frag);
  }

  getMirrorAxis(mode, ptr) {
    if (mode.axisMode === "vertical") {
      return { p1: { x: ptr.wx, y: 0 }, p2: { x: ptr.wx, y: 1 } };
    }
    if (mode.axisMode === "horizontal") {
      return { p1: { x: 0, y: ptr.wy }, p2: { x: 1, y: ptr.wy } };
    }
    if (mode.axisMode === "two_point" && mode.p1) {
      if (Math.hypot(ptr.wx - mode.p1.x, ptr.wy - mode.p1.y) < 1e-6) return null;
      return { p1: mode.p1, p2: { x: ptr.wx, y: ptr.wy } };
    }
    return null;
  }

  drawInfiniteLine(p1, p2, W, H, cls, parent) {
    const x1 = this.sx(p1.x), y1 = this.sy(p1.y);
    const x2 = this.sx(p2.x), y2 = this.sy(p2.y);
    const dx = x2 - x1, dy = y2 - y1;
    const len = Math.hypot(dx, dy);
    if (len < 1e-6) return;
    const span = Math.hypot(W, H) * 2;
    const ux = dx / len, uy = dy / len;
    svgEl("line", {
      x1: x1 - ux * span, y1: y1 - uy * span,
      x2: x1 + ux * span, y2: y1 + uy * span,
      class: cls,
    }, parent);
  }

  drawSubgraphGhost(subgraph, mapFn, parent) {
    const mapped = new Map();
    for (const p of subgraph.points) {
      mapped.set(p.id, mapFn(p.x, p.y));
    }
    for (const m of subgraph.members) {
      const a = mapped.get(m.start_point), b = mapped.get(m.end_point);
      if (!a || !b) continue;
      svgEl("line", {
        x1: this.sx(a.x), y1: this.sy(a.y), x2: this.sx(b.x), y2: this.sy(b.y),
        class: "r-ghost-member",
      }, parent);
    }
    for (const pos of mapped.values()) {
      svgEl("circle", {
        cx: this.sx(pos.x), cy: this.sy(pos.y), r: 5.5, class: "r-ghost-node",
      }, parent);
    }
  }

  mark(node, ref) {
    if (!ref) return node;
    node.dataset.kind = ref.kind;
    node.dataset.id = ref.id;
    return node;
  }

  draw_line(l, parent) {
    const attrs = {
      x1: this.sx(l.x1), y1: this.sy(l.y1), x2: this.sx(l.x2), y2: this.sy(l.y2),
      "stroke-width": l.width, "stroke-linecap": "round", class: "r-" + l.role,
    };
    if (l.dash) attrs["stroke-dasharray"] = "6 5";
    svgEl("line", attrs, parent);
    if (l.ref) {
      this.mark(svgEl("line", { ...attrs, class: "hit", "stroke-width": l.width + 14 }, parent), l.ref);
    }
  }

  draw_polygon(p, parent) {
    const points = p.points.map(([x, y]) => `${this.sx(x)},${this.sy(y)}`).join(" ");
    svgEl("polygon", {
      points, "stroke-width": p.width,
      class: "r-" + p.role + (p.fill ? " filled" : ""),
      fill: p.fill ? "" : "none", "stroke-linejoin": "round",
    }, parent);
  }

  draw_arrow(a, parent) {
    const x1 = this.sx(a.x1), y1 = this.sy(a.y1), x2 = this.sx(a.x2), y2 = this.sy(a.y2);
    const len = Math.hypot(x2 - x1, y2 - y1) || 1;
    const ux = (x2 - x1) / len, uy = (y2 - y1) / len;
    const head = Math.min(13, len * 0.5), half = head * 0.42;
    const bx = x2 - ux * head, by = y2 - uy * head;
    svgEl("line", {
      x1, y1, x2: bx, y2: by, "stroke-width": a.width,
      "stroke-linecap": "round", class: "r-" + a.role,
    }, parent);
    const role = a.role.replace("force_", "");
    svgEl("polygon", {
      points: `${x2},${y2} ${bx - uy * half},${by + ux * half} ${bx + uy * half},${by - ux * half}`,
      class: "head-" + role, stroke: "none",
    }, parent);
  }

  draw_dot(d, parent) {
    const node = svgEl("circle", {
      cx: this.sx(d.x), cy: this.sy(d.y), r: d.radius,
      class: "r-" + d.role + (d.ref ? " clickable" : ""),
    }, parent);
    this.mark(node, d.ref);
  }

  draw_label(l, parent) {
    const node = svgEl("text", {
      x: this.sx(l.x) + l.dx, y: this.sy(l.y) + l.dy,
      "text-anchor": l.anchor, "font-size": l.size,
      "font-weight": l.bold ? 700 : 400, class: "t-" + l.role,
    }, parent);
    node.textContent = l.text;
  }
}


const TABLES = {
  points: { prefix: "P", cols: [["id", "text"], ["name", "text"], ["x", "number"], ["y", "number"]] },
  members: { prefix: "T", cols: [["id", "text"], ["name", "text"], ["start_point", "points"], ["end_point", "points"], ["material", "materials"]] },
  materials: { prefix: "M", cols: [["id", "text"], ["name", "text"], ["A", "number"], ["E", "number"], ["density", "number"]] },
  loads: { prefix: "L", cols: [["id", "text"], ["name", "text"], ["point", "points"], ["Fx", "number"], ["Fy", "number"]] },
  supports: { prefix: "S", cols: [["id", "text"], ["name", "text"], ["point", "points"], ["type", "kinds"]] },
};

class Editor {
  constructor(root, tabs, app) {
    this.root = root;
    this.tabs = tabs;
    this.app = app;
    this.active = "points";
  }

  render() {
    const { app } = this;
    const t = (key, params) => app.t(key, params);

    const tabFrag = document.createDocumentFragment();
    for (const name of Object.keys(TABLES)) {
      const b = document.createElement("button");
      b.type = "button";
      b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", String(name === this.active));
      b.textContent = t("tab." + name);
      b.onclick = () => { this.active = name; this.render(); };
      tabFrag.appendChild(b);
    }
    this.tabs.replaceChildren(tabFrag);

    const spec = TABLES[this.active];
    const rows = app.truss[this.active] || (app.truss[this.active] = []);
    const table = document.createElement("table");

    const headRow = table.createTHead().insertRow();
    for (const [key] of spec.cols) {
      const th = document.createElement("th");
      th.textContent = t("col." + key);
      headRow.appendChild(th);
    }
    headRow.appendChild(document.createElement("th"));

    const body = table.createTBody();
    const rowFrag = document.createDocumentFragment();
    rows.forEach((row, index) => {
      const tr = document.createElement("tr");
      for (const [key, type] of spec.cols) {
        const td = document.createElement("td");
        td.appendChild(this.input(row, key, type, index));
        tr.appendChild(td);
      }
      const del = document.createElement("button");
      del.type = "button";
      del.textContent = "✕";
      del.title = t("ui.delete");
      del.onclick = () => {
        if (this.active === "points") app.deletePoint(row.id);
        else { rows.splice(index, 1); this.render(); app.modelChanged(); }
      };
      const tdDel = document.createElement("td");
      tdDel.appendChild(del);
      tr.appendChild(tdDel);
      rowFrag.appendChild(tr);
    });
    body.appendChild(rowFrag);

    const add = document.createElement("button");
    add.type = "button";
    add.className = "add";
    add.textContent = t("ui.add_row");
    add.onclick = () => {
      rows.push(app.blankRow(this.active));
      this.render();
      app.modelChanged();
    };
    this.root.replaceChildren(table, add);
  }

  options(type) {
    const truss = this.app.truss;
    if (type === "points") return (truss.points || []).map((p) => [p.id, p.id]);
    if (type === "materials") return (truss.materials || []).map((m) => [m.id, m.id]);
    return SUPPORT_KINDS.map((k) => [k, this.app.t("support." + k)]);
  }

  input(row, key, type, index) {
    let node;
    if (type === "text" || type === "number") {
      node = document.createElement("input");
      node.type = type === "number" ? "number" : "text";
      if (type === "number") node.step = "any";
      node.value = row[key] ?? "";
    } else {
      node = document.createElement("select");
      const opts = this.options(type);
      if (!opts.some(([v]) => v === row[key])) opts.unshift([row[key] ?? "", row[key] || "—"]);
      for (const [value, label] of opts) node.add(new Option(label, value, false, value === row[key]));
    }
    node.setAttribute("aria-label", key + " " + (index + 1));
    node.onchange = () => {
      row[key] = type === "number" ? (node.value === "" ? null : Number(node.value)) : node.value;
      if (key === "id") this.render();
      this.app.modelChanged();
    };
    return node;
  }
}


const ContextMenu = {
  el: null,
  init(el) {
    this.el = el;
    document.addEventListener("mousedown", (e) => {
      if (!el.hidden && !el.contains(e.target)) this.hide();
    });
    window.addEventListener("resize", () => this.hide());
  },

  hide() { if (this.el) this.el.hidden = true; },

  show(x, y, entries) {
    const frag = document.createDocumentFragment();
    for (const item of entries) {
      if (item.sep) {
        const d = document.createElement("div");
        d.className = "ctx-sep";
        frag.appendChild(d);
      } else if (item.title) {
        const d = document.createElement("div");
        d.className = "ctx-title";
        d.textContent = item.title;
        frag.appendChild(d);
      } else if (item.pills) {
        const row = document.createElement("div");
        row.className = "ctx-row";
        for (const p of item.pills) {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "ctx-pill" + (p.active ? " active" : "");
          btn.textContent = p.label;
          btn.onclick = () => { this.hide(); p.action(); };
          row.appendChild(btn);
        }
        frag.appendChild(row);
      } else {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "ctx-item" + (item.danger ? " danger" : "");
        const span = document.createElement("span");
        span.textContent = item.label;
        btn.appendChild(span);
        if (item.meta) {
          const meta = document.createElement("span");
          meta.className = "ctx-meta";
          meta.textContent = item.meta;
          btn.appendChild(meta);
        }
        btn.onclick = () => { this.hide(); item.action(); };
        frag.appendChild(btn);
      }
    }

    this.el.replaceChildren(frag);
    this.el.hidden = false;

    const pad = 8;
    const w = this.el.offsetWidth;
    const h = this.el.offsetHeight;
    this.el.style.left = `${Math.max(pad, Math.min(x, window.innerWidth - w - pad))}px`;
    this.el.style.top = `${Math.max(pad, Math.min(y, window.innerHeight - h - pad))}px`;
  },
};


const MiniModal = {
  open({ title, fields, okLabel, cancelLabel, onSubmit }) {
    const backdrop = document.getElementById("modal-backdrop");
    const form = document.getElementById("mini-modal");
    const titleEl = document.getElementById("modal-title");
    const fieldsEl = document.getElementById("modal-fields");
    const btnOk = document.getElementById("modal-ok");
    const btnCancel = document.getElementById("modal-cancel");

    titleEl.textContent = title;
    btnOk.textContent = okLabel;
    btnCancel.textContent = cancelLabel;

    const inputs = {};
    const frag = document.createDocumentFragment();
    for (const f of fields) {
      const lbl = document.createElement("label");
      lbl.textContent = f.label;
      const inp = document.createElement("input");
      inp.type = f.type || "number";
      if (inp.type === "number") inp.step = "any";
      if (f.placeholder) inp.placeholder = f.placeholder;
      inp.value = f.value ?? "";
      inp.required = f.required !== false;
      lbl.appendChild(inp);
      frag.appendChild(lbl);
      inputs[f.name] = inp;
    }
    fieldsEl.replaceChildren(frag);
    backdrop.hidden = false;

    const close = () => { backdrop.hidden = true; };
    btnCancel.onclick = close;
    backdrop.onclick = (e) => { if (e.target === backdrop) close(); };
    form.onsubmit = (e) => {
      e.preventDefault();
      const out = {};
      for (const f of fields) {
        const raw = inputs[f.name].value;
        if ((f.type || "number") === "number") {
          out[f.name] = raw === "" && f.required === false ? null : Number(raw || 0);
        } else {
          out[f.name] = raw;
        }
      }
      close();
      onSubmit(out);
    };

    const firstInput = Object.values(inputs)[0];
    if (firstInput) { firstInput.focus(); firstInput.select(); }
  },
};


const App = {
  id: null,
  truss: {},
  lang: localStorage.getItem("lang") || "en",
  i18n: {},
  mode: "overview",
  target: null,
  view: null,
  timer: null,
  seq: 0,
  dom: {},

  $(id) { return this.dom[id] || (this.dom[id] = document.getElementById(id)); },

  t(key, params = {}) {
    const fallback = LOCAL_I18N[this.lang.startsWith("vi") ? "vi" : "en"] || LOCAL_I18N.en;
    let text = this.i18n[key] ?? fallback[key] ?? key;
    for (const [k, v] of Object.entries(params)) text = text.replaceAll(`{${k}}`, v);
    return text;
  },

  async init() {
    ContextMenu.init(this.$("ctx-menu"));
    this.renderer = new Renderer(this.$("canvas"), {
      onSelect: (kind, id) => this.select(kind, id),
      onContextMenu: (hit, cx, cy) => this.openContextMenu(hit, cx, cy),
      onInteractStart: () => ContextMenu.hide(),
      onZoomChange: (pct) => { this.$("hud-zoom").textContent = `${pct}%`; },
      onPointerMove: (wx, wy, step) => {
        const d = Math.max(2, stepDecimals(step));
        this.$("hud-coords").textContent = `X: ${wx.toFixed(d)}  Y: ${wy.toFixed(d)}`;
      },
      onNodesMoved: (updates) => this.updateMultiplePoints(updates),
      onSelectionChange: (sel) => this.updateSelectionBar(sel),
      onToolPick: (tool, ptr) => this.handleToolPick(tool, ptr),
      onCancelTool: () => this.cancelTool(),
    });
    this.editor = new Editor(this.$("editor-body"), this.$("tabs"), this);

    const languages = await Api.get("/api/languages");
    const select = this.$("language");
    for (const [code, name] of Object.entries(languages)) {
      select.add(new Option(name, code, false, code === this.lang));
    }
    select.onchange = async () => {
      this.lang = select.value;
      localStorage.setItem("lang", this.lang);
      await this.loadI18n();
      this.refreshAll();
    };

    this.$("btn-back").onclick = () => this.back();
    this.$("btn-load-template").onclick = () => this.loadTemplate(this.$("template").value);
    this.$("btn-save").onclick = () => this.saveFile();
    this.$("btn-open").onclick = () => this.$("file-input").click();
    this.$("file-input").onchange = (e) => this.openFile(e.target.files[0]);

    this.$("btn-zoom-in").onclick = () => this.renderer.zoomBy(1.25);
    this.$("btn-zoom-out").onclick = () => this.renderer.zoomBy(0.8);
    this.$("btn-zoom-fit").onclick = () => this.renderer.fitBounds();
    this.$("snap-step").onchange = (e) => this.renderer.setSnapStep(e.target.value);

    const polarSel = this.$("polar-step");
    if (polarSel) {
      polarSel.onchange = (e) => this.renderer.setPolarStep(e.target.value);
    }

    const btnGuides = this.$("btn-guides");
    btnGuides.onclick = () => {
      const next = !this.renderer.guidesEnabled;
      this.renderer.setGuidesEnabled(next);
      btnGuides.classList.toggle("active", next);
    };

    this.$("btn-sel-copy").onclick = () => this.startCopyInteractive();
    this.$("btn-sel-mirror-v").onclick = () => this.startMirror("vertical");
    this.$("btn-sel-mirror-h").onclick = () => this.startMirror("horizontal");
    this.$("btn-sel-delete").onclick = () => this.deleteSelection();
    this.$("btn-sel-clear").onclick = () => this.renderer.clearSelection();

    document.addEventListener("keydown", (e) => {
      const inInput = ["INPUT", "SELECT", "TEXTAREA"].includes(document.activeElement?.tagName);
      if (e.key === "Escape") {
        if (!this.$("modal-backdrop").hidden) { this.$("modal-backdrop").hidden = true; return; }
        if (!this.$("ctx-menu").hidden) { ContextMenu.hide(); return; }
        if (this.renderer.toolMode) { this.cancelTool(); return; }
        if (this.renderer.selection.nodes.size || this.renderer.selection.members.size) {
          this.renderer.clearSelection();
          return;
        }
        if (this.mode !== "overview") this.back();
        return;
      }

      if (inInput || this.mode !== "overview") return;

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "a") {
        e.preventDefault();
        this.selectAll();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "d") {
        if (this.hasSelection()) {
          e.preventDefault();
          this.startCopyInteractive();
        }
      } else if (e.key === "Delete" || e.key === "Backspace") {
        if (this.hasSelection()) {
          e.preventDefault();
          this.deleteSelection();
        }
      }
    });

    await this.loadI18n();
    this.templates = await Api.get("/api/templates");
    this.fillTemplates();
    await this.loadTemplate(this.templates[0].key);
  },

  async loadI18n() {
    this.i18n = await Api.get(`/api/i18n/${this.lang}`);
    document.documentElement.lang = this.lang;
    this.fillStaticTexts();
  },

  fillStaticTexts() {
    const set = (id, key) => { const el = this.$(id); if (el) el.textContent = this.t(key); };
    set("app-title", "app.title");
    set("app-caption", "app.caption");
    set("lbl-language", "ui.language");
    set("lbl-template", "ui.template");
    set("btn-load-template", "ui.load_template");
    set("btn-open", "ui.open");
    set("btn-save", "ui.save");
    set("btn-back", "ui.back");
    set("lbl-snap", "cad.snap");
    set("lbl-polar", "cad.polar");
    set("btn-guides", "cad.guides");
    set("btn-zoom-fit", "cad.fit");
    set("btn-sel-copy", "cad.copy_interactive");
    set("btn-sel-mirror-v", "cad.mirror_v");
    set("btn-sel-mirror-h", "cad.mirror_h");
    set("btn-sel-delete", "cad.del_selected");
    this.$("snap-step").options[0].textContent = this.t("cad.auto");
    const polarSel = this.$("polar-step");
    if (polarSel && polarSel.options.length >= 4) {
      polarSel.options[3].textContent = this.t("cad.off");
    }
    document.title = this.t("app.title");

    if (this.templates) {
      const keep = this.$("template").value;
      this.fillTemplates();
      this.$("template").value = keep;
    }
    this.$("legend").innerHTML = ["tension", "compression", "zero"]
      .map((s) => `<li><i style="background:var(--${s})"></i>${this.t("ui.legend_" + s)}</li>`)
      .join("");
    this.updateSelectionBar(this.renderer?.selection);
  },

  fillTemplates() {
    const select = this.$("template");
    select.replaceChildren();
    for (const tpl of this.templates) {
      const label = this.i18n["template." + tpl.key] || tpl.name;
      select.add(new Option(label, tpl.key));
    }
    select.add(new Option(this.t("cad.blank_space"), BLANK_TEMPLATE_KEY));
  },

  createBlankTruss() {
    return {
      points: [],
      members: [],
      materials: [{ id: "M1", name: "M1", A: 0.001, E: 200, density: 7850 }],
      loads: [],
      supports: [],
    };
  },

  async loadTemplate(key) {
    this.cancelTool();
    this.renderer.clearSelection();
    this.mode = "overview";
    this.target = null;

    if (key === BLANK_TEMPLATE_KEY) {
      const blank = this.createBlankTruss();
      try {
        const created = await Api.post("/api/trusses", { truss: blank });
        this.id = created.id;
        this.truss = created.truss;
        this.renderer.setTruss(this.truss);
        this.editor.render();
        await this.fetchView({ fit: true });
      } catch {
        this.id = null;
        this.truss = blank;
        this.renderer.setTruss(this.truss);
        this.editor.render();
        this.renderLocalFallback({ fit: true });
      }
      return;
    }

    const created = await Api.post("/api/trusses", { template: key });
    this.id = created.id;
    this.truss = created.truss;
    this.renderer.setTruss(this.truss);
    this.editor.render();
    await this.fetchView({ fit: true });
  },

  nextId(collection, usedSet = null) {
    const rows = this.truss[collection] || [];
    const prefix = TABLES[collection].prefix;
    let n = rows.length + 1;
    while (rows.some((r) => r.id === prefix + n) || usedSet?.has(prefix + n)) n++;
    const id = prefix + n;
    usedSet?.add(id);
    return id;
  },

  blankRow(name) {
    const id = this.nextId(name);
    const points = this.truss.points || [];
    const first = points.length ? points[0].id : "";
    const mats = this.truss.materials || [];
    switch (name) {
      case "points": return { id, name: id, x: 0, y: 0 };
      case "members": return { id, name: id, start_point: first, end_point: first, material: mats.length ? mats[0].id : "" };
      case "materials": return { id, name: id, A: 0.001, E: 200, density: 7850 };
      case "loads": return { id, name: id, point: first, Fx: 0, Fy: 0 };
      default: return { id, name: id, point: first, type: "pin" };
    }
  },

  ensureMaterial() {
    const mats = this.truss.materials || (this.truss.materials = []);
    if (!mats.length) mats.push(this.blankRow("materials"));
    return mats[0].id;
  },

  hasSelection() {
    return (this.renderer.selection.nodes.size + this.renderer.selection.members.size) > 0;
  },

  selectAll() {
    this.renderer.setSelection(
      (this.truss.points || []).map((p) => p.id),
      (this.truss.members || []).map((m) => m.id)
    );
  },

  updateSelectionBar(sel) {
    const bar = this.$("selection-bar");
    if (!bar) return;
    const n = sel?.nodes?.size || 0;
    const m = sel?.members?.size || 0;
    if ((n === 0 && m === 0) || this.renderer?.toolMode) {
      bar.hidden = true;
      return;
    }
    this.$("sel-summary").textContent = this.t("cad.sel_summary", { n, m });
    bar.hidden = false;
  },

  extractSubgraph(seedNodes = this.renderer.selection.nodes, seedMembers = this.renderer.selection.members) {
    const nodeIds = new Set(seedNodes);
    const memberSet = new Set(seedMembers);
    const members = [];

    for (const m of this.truss.members || []) {
      if (memberSet.has(m.id) || (nodeIds.has(m.start_point) && nodeIds.has(m.end_point))) {
        members.push({ ...m });
        nodeIds.add(m.start_point);
        nodeIds.add(m.end_point);
      }
    }

    const points = (this.truss.points || [])
      .filter((p) => nodeIds.has(p.id))
      .map((p) => ({ ...p }));
    const loads = (this.truss.loads || [])
      .filter((l) => nodeIds.has(l.point))
      .map((l) => ({ ...l }));
    const supports = (this.truss.supports || [])
      .filter((s) => nodeIds.has(s.point))
      .map((s) => ({ ...s }));

    return { points, members, loads, supports };
  },

  deleteSelection() {
    const delNodes = new Set(this.renderer.selection.nodes);
    const delMembers = new Set(this.renderer.selection.members);
    if (!delNodes.size && !delMembers.size) return;

    this.truss.points = (this.truss.points || []).filter((p) => !delNodes.has(p.id));
    this.truss.members = (this.truss.members || []).filter(
      (m) => !delMembers.has(m.id) && !delNodes.has(m.start_point) && !delNodes.has(m.end_point)
    );
    this.truss.loads = (this.truss.loads || []).filter((l) => !delNodes.has(l.point));
    this.truss.supports = (this.truss.supports || []).filter((s) => !delNodes.has(s.point));
    this.renderer.clearSelection();
    this.commitEdit(true);
  },

  findCoincidentPoint(x, y, tol = 1e-5) {
    return (this.truss.points || []).find((p) => Math.hypot(p.x - x, p.y - y) <= tol) || null;
  },

  memberExists(a, b) {
    return (this.truss.members || []).some(
      (m) => (m.start_point === a && m.end_point === b) || (m.start_point === b && m.end_point === a)
    );
  },

  applyCopy(subgraph, dx, dy) {
    if (!subgraph.points.length) return;
    const usedPtIds = new Set();
    const usedMbIds = new Set();
    const usedLdIds = new Set();
    const idMap = new Map();
    const newNodeIds = [];
    const newMemberIds = [];

    for (const p of subgraph.points) {
      const nx = roundCoord(p.x + dx);
      const ny = roundCoord(p.y + dy);
      const existing = this.findCoincidentPoint(nx, ny);
      if (existing) {
        idMap.set(p.id, existing.id);
        newNodeIds.push(existing.id);
      } else {
        const id = this.nextId("points", usedPtIds);
        (this.truss.points ||= []).push({ id, name: id, x: nx, y: ny });
        idMap.set(p.id, id);
        newNodeIds.push(id);
      }
    }

    for (const m of subgraph.members) {
      const a = idMap.get(m.start_point);
      const b = idMap.get(m.end_point);
      if (!a || !b || a === b || this.memberExists(a, b)) continue;
      const id = this.nextId("members", usedMbIds);
      (this.truss.members ||= []).push({
        id, name: id, start_point: a, end_point: b, material: m.material || this.ensureMaterial(),
      });
      newMemberIds.push(id);
    }

    for (const l of subgraph.loads) {
      const targetPt = idMap.get(l.point);
      if (!targetPt) continue;
      const id = this.nextId("loads", usedLdIds);
      (this.truss.loads ||= []).push({ id, name: id, point: targetPt, Fx: l.Fx, Fy: l.Fy });
    }

    this.renderer.setSelection(newNodeIds, newMemberIds);
    this.commitEdit(true);
  },

  applyMirror(subgraph, p1, p2) {
    if (!subgraph.points.length) return;
    const usedPtIds = new Set();
    const usedMbIds = new Set();
    const usedLdIds = new Set();
    const usedSpIds = new Set();
    const idMap = new Map();
    const weldedIds = new Set();
    const newNodeIds = [];
    const newMemberIds = [];

    for (const p of subgraph.points) {
      const refl = reflectPoint(p.x, p.y, p1.x, p1.y, p2.x, p2.y);
      const existing = this.findCoincidentPoint(refl.x, refl.y);
      if (existing) {
        idMap.set(p.id, existing.id);
        weldedIds.add(existing.id);
        newNodeIds.push(existing.id);
      } else {
        const id = this.nextId("points", usedPtIds);
        (this.truss.points ||= []).push({ id, name: id, x: refl.x, y: refl.y });
        idMap.set(p.id, id);
        newNodeIds.push(id);
      }
    }

    for (const m of subgraph.members) {
      const a = idMap.get(m.start_point);
      const b = idMap.get(m.end_point);
      if (!a || !b || a === b || this.memberExists(a, b)) continue;
      const id = this.nextId("members", usedMbIds);
      (this.truss.members ||= []).push({
        id, name: id, start_point: a, end_point: b, material: m.material || this.ensureMaterial(),
      });
      newMemberIds.push(id);
    }

    for (const l of subgraph.loads) {
      const targetPt = idMap.get(l.point);
      if (!targetPt || weldedIds.has(targetPt)) continue;
      const fRefl = reflectVector(l.Fx, l.Fy, p1.x, p1.y, p2.x, p2.y);
      const id = this.nextId("loads", usedLdIds);
      (this.truss.loads ||= []).push({ id, name: id, point: targetPt, Fx: fRefl.x, Fy: fRefl.y });
    }

    for (const s of subgraph.supports) {
      const targetPt = idMap.get(s.point);
      if (!targetPt || weldedIds.has(targetPt)) continue;
      if ((this.truss.supports || []).some((ex) => ex.point === targetPt)) continue;
      const id = this.nextId("supports", usedSpIds);
      (this.truss.supports ||= []).push({ id, name: id, point: targetPt, type: s.type });
    }

    this.renderer.setSelection(newNodeIds, newMemberIds);
    this.commitEdit(true);
  },

  setBanner(text) {
    const banner = this.$("connect-banner");
    if (!text) {
      banner.hidden = true;
    } else {
      banner.textContent = text;
      banner.hidden = false;
    }
    this.updateSelectionBar(this.renderer.selection);
  },

  cancelTool() {
    this.renderer.setToolMode(null);
    this.setBanner(null);
  },

  startConnect(pointId) {
    this.renderer.setToolMode({ type: "connect", fromId: pointId });
    this.setBanner(this.t("cad.connect_hint", { id: pointId }));
  },

  startAngleTool(pointId, angleDeg = 45) {
    const deg = Number(angleDeg) || 0;
    this.renderer.setToolMode({
      type: "angle",
      fromId: pointId,
      angleDeg: deg,
    });
    this.setBanner(this.t("cad.angle_hint", { id: pointId, deg: fmtNum(normalizeDeg(deg), 1) }));
  },

  createMemberByAngle(fromId, angleDeg, length) {
    const origin = (this.truss.points || []).find((p) => p.id === fromId);
    if (!origin) return;
    const deg = Number(angleDeg);
    const len = Number(length);
    if (!Number.isFinite(deg) || !Number.isFinite(len) || len <= 0) return;

    const pos = createPointByAngle(origin, deg, len);
    this.connectToPosition(fromId, pos.x, pos.y);
  },

  connectToPosition(fromId, x, y, snapNodeId = null) {
    let targetId = snapNodeId;
    if (!targetId) {
      const existing = this.findCoincidentPoint(x, y);
      if (existing) {
        targetId = existing.id;
      } else {
        const id = this.nextId("points");
        (this.truss.points ||= []).push({ id, name: id, x, y });
        targetId = id;
      }
    }
    if (targetId && targetId !== fromId && !this.memberExists(fromId, targetId)) {
      const mId = this.nextId("members");
      (this.truss.members ||= []).push({
        id: mId,
        name: mId,
        start_point: fromId,
        end_point: targetId,
        material: this.ensureMaterial(),
      });
    }
    this.commitEdit(true);
  },

  startCopyInteractive(seedNodes = null, seedMembers = null) {
    const subgraph = seedNodes || seedMembers
      ? this.extractSubgraph(seedNodes, seedMembers)
      : this.extractSubgraph();
    if (!subgraph.points.length) return;
    const base = [...subgraph.points].sort((a, b) => (a.x - b.x) || (a.y - b.y))[0];
    this.renderer.setToolMode({
      type: "copy",
      baseX: base.x,
      baseY: base.y,
      subgraph,
    });
    this.setBanner(this.t("cad.copy_hint"));
  },

  promptCopyOffset(seedNodes = null, seedMembers = null) {
    const subgraph = seedNodes || seedMembers
      ? this.extractSubgraph(seedNodes, seedMembers)
      : this.extractSubgraph();
    if (!subgraph.points.length) return;
    MiniModal.open({
      title: this.t("cad.modal_copy_offset"),
      fields: [
        { name: "dx", label: "Δx", type: "number", value: 4 },
        { name: "dy", label: "Δy", type: "number", value: 0 },
      ],
      okLabel: this.t("cad.save"),
      cancelLabel: this.t("cad.cancel"),
      onSubmit: ({ dx, dy }) => this.applyCopy(subgraph, dx, dy),
    });
  },

  startMirror(axisMode, seedNodes = null, seedMembers = null) {
    const subgraph = seedNodes || seedMembers
      ? this.extractSubgraph(seedNodes, seedMembers)
      : this.extractSubgraph();
    if (!subgraph.points.length) return;
    this.renderer.setToolMode({
      type: "mirror",
      axisMode,
      p1: null,
      subgraph,
    });
    const key = axisMode === "vertical"
      ? "cad.mirror_v_hint"
      : axisMode === "horizontal"
        ? "cad.mirror_h_hint"
        : "cad.mirror_2pt_1";
    this.setBanner(this.t(key));
  },

  handleToolPick(tool, ptr) {
    if (tool.type === "connect" || tool.type === "angle") {
      this.cancelTool();
      this.connectToPosition(tool.fromId, ptr.wx, ptr.wy, ptr.snapNodeId);
      return;
    }

    if (tool.type === "copy") {
      const dx = roundCoord(ptr.wx - tool.baseX);
      const dy = roundCoord(ptr.wy - tool.baseY);
      if (Math.abs(dx) > 1e-9 || Math.abs(dy) > 1e-9) {
        this.applyCopy(tool.subgraph, dx, dy);
      }
      return;
    }

    if (tool.type === "mirror") {
      if (tool.axisMode === "two_point" && !tool.p1) {
        tool.p1 = { x: ptr.wx, y: ptr.wy };
        this.setBanner(this.t("cad.mirror_2pt_2"));
        this.renderer.scheduleDraw(false, true);
        return;
      }
      const axis = this.renderer.getMirrorAxis(tool, ptr);
      if (!axis) return;
      this.cancelTool();
      this.applyMirror(tool.subgraph, axis.p1, axis.p2);
    }
  },

  commitEdit(immediate = true) {
    this.renderer.setTruss(this.truss);
    this.editor.render();
    this.modelChanged(immediate);
  },

  addPoint(x, y) {
    const id = this.nextId("points");
    const pt = { id, name: id, x, y };
    (this.truss.points ||= []).push(pt);
    this.commitEdit(true);
    return pt;
  },

  updatePoint(id, patch) {
    const pt = (this.truss.points || []).find((p) => p.id === id);
    if (!pt) return;
    Object.assign(pt, patch);
    this.commitEdit(true);
  },

  updateMultiplePoints(updates) {
    const byId = new Map(updates.map((u) => [u.id, u]));
    for (const p of this.truss.points || []) {
      const u = byId.get(p.id);
      if (u) { p.x = u.x; p.y = u.y; }
    }
    this.commitEdit(true);
  },

  deletePoint(id) {
    this.truss.points = (this.truss.points || []).filter((p) => p.id !== id);
    this.truss.members = (this.truss.members || []).filter((m) => m.start_point !== id && m.end_point !== id);
    this.truss.loads = (this.truss.loads || []).filter((l) => l.point !== id);
    this.truss.supports = (this.truss.supports || []).filter((s) => s.point !== id);
    this.commitEdit(true);
  },

  addMember(startId, endId) {
    if (!startId || !endId || startId === endId || this.memberExists(startId, endId)) return;
    const id = this.nextId("members");
    (this.truss.members ||= []).push({
      id, name: id, start_point: startId, end_point: endId, material: this.ensureMaterial(),
    });
    this.commitEdit(true);
  },

  setMemberMaterial(memberId, matId) {
    const m = (this.truss.members || []).find((x) => x.id === memberId);
    if (!m) return;
    m.material = matId;
    this.commitEdit(true);
  },

  deleteMember(memberId) {
    this.truss.members = (this.truss.members || []).filter((m) => m.id !== memberId);
    this.commitEdit(true);
  },

  addLoad(pointId, Fx, Fy) {
    const id = this.nextId("loads");
    (this.truss.loads ||= []).push({ id, name: id, point: pointId, Fx, Fy });
    this.commitEdit(true);
  },

  updateLoad(loadId, patch) {
    const l = (this.truss.loads || []).find((x) => x.id === loadId);
    if (!l) return;
    Object.assign(l, patch);
    this.commitEdit(true);
  },

  deleteLoad(loadId) {
    this.truss.loads = (this.truss.loads || []).filter((l) => l.id !== loadId);
    this.commitEdit(true);
  },

  setSupport(pointId, type) {
    const supports = (this.truss.supports ||= []);
    const existing = supports.find((s) => s.point === pointId);
    if (existing) existing.type = type;
    else {
      const id = this.nextId("supports");
      supports.push({ id, name: id, point: pointId, type });
    }
    this.commitEdit(true);
  },

  deleteSupportByPoint(pointId) {
    this.truss.supports = (this.truss.supports || []).filter((s) => s.point !== pointId);
    this.commitEdit(true);
  },

  appendSelectionMenuEntries(items, seedNodes = null, seedMembers = null) {
    const sub = seedNodes || seedMembers
      ? this.extractSubgraph(seedNodes, seedMembers)
      : this.extractSubgraph();
    if (!sub.points.length) return;
    items.push(
      { sep: true },
      { title: this.t("cad.sel_title", { n: sub.points.length, m: sub.members.length }) },
      { label: this.t("cad.copy_interactive"), action: () => this.startCopyInteractive(seedNodes, seedMembers) },
      { label: this.t("cad.copy_offset"), action: () => this.promptCopyOffset(seedNodes, seedMembers) },
      { label: this.t("cad.mirror_v"), action: () => this.startMirror("vertical", seedNodes, seedMembers) },
      { label: this.t("cad.mirror_h"), action: () => this.startMirror("horizontal", seedNodes, seedMembers) },
      { label: this.t("cad.mirror_2pt"), action: () => this.startMirror("two_point", seedNodes, seedMembers) }
    );
  },

  openContextMenu(hit, cx, cy) {
    if (hit.kind === "non_overview") {
      ContextMenu.show(cx, cy, [
        { label: this.t("cad.back_overview"), action: () => this.back() },
        { label: this.t("cad.reset_view"), action: () => this.renderer.fitBounds() },
      ]);
      return;
    }

    if (hit.kind === "empty") {
      const sx = fmtNum(hit.x, 3), sy = fmtNum(hit.y, 3);
      const items = [
        { title: this.t("cad.empty_title", { x: sx, y: sy }) },
        { label: this.t("cad.add_point", { x: sx, y: sy }), action: () => this.addPoint(hit.x, hit.y) },
      ];
      if ((this.truss.points || []).length) {
        items.push({ label: this.t("cad.select_all"), action: () => this.selectAll() });
      }
      if (this.hasSelection()) {
        this.appendSelectionMenuEntries(items);
        items.push(
          { label: this.t("cad.del_selected"), danger: true, action: () => this.deleteSelection() },
          { label: this.t("cad.clear_sel"), action: () => this.renderer.clearSelection() }
        );
      }
      items.push(
        { sep: true },
        { label: this.t("cad.reset_view"), action: () => this.renderer.fitBounds() }
      );
      ContextMenu.show(cx, cy, items);
      return;
    }

    if (hit.kind === "joint") {
      const p = hit.point;
      const inMultiSel = this.renderer.selection.nodes.has(p.id) &&
        (this.renderer.selection.nodes.size + this.renderer.selection.members.size) > 1;
      const loads = (this.truss.loads || []).filter((l) => l.point === p.id);
      const support = (this.truss.supports || []).find((s) => s.point === p.id);

      const items = [
        { title: this.t("cad.node_title", { id: p.id, x: fmtNum(p.x, 3), y: fmtNum(p.y, 3) }) },
        { label: this.t("cad.connect_member"), action: () => this.startConnect(p.id) },
        { label: this.t("cad.create_angle"), action: () => this.promptCreateAngle(p.id) },
        { label: this.t("cad.add_load"), action: () => this.promptLoad(p.id) },
      ];

      if (loads.length) {
        items.push({ sep: true });
        for (const l of loads) {
          const vec = `(${fmtNum(l.Fx, 2)}, ${fmtNum(l.Fy, 2)})`;
          items.push({ label: this.t("cad.edit_load", { id: l.id }), meta: vec, action: () => this.promptLoad(p.id, l) });
          items.push({ label: this.t("cad.del_load", { id: l.id }), danger: true, action: () => this.deleteLoad(l.id) });
        }
      }

      items.push(
        { sep: true },
        { title: this.t("cad.support_label") },
        {
          pills: SUPPORT_KINDS.map((k) => ({
            label: this.t("support." + k),
            active: support?.type === k,
            action: () => this.setSupport(p.id, k),
          })),
        }
      );
      if (support) {
        items.push({ label: this.t("cad.del_support", { id: support.id }), danger: true, action: () => this.deleteSupportByPoint(p.id) });
      }

      if (inMultiSel) {
        this.appendSelectionMenuEntries(items);
      } else {
        this.appendSelectionMenuEntries(items, new Set([p.id]), new Set());
      }

      items.push(
        { sep: true },
        { label: this.t("cad.edit_point"), action: () => this.promptPoint(p) },
        { label: this.t("cad.inspect_node"), action: () => this.select("joint", p.id) },
        {
          label: inMultiSel ? this.t("cad.del_selected") : this.t("cad.del_node", { id: p.id }),
          danger: true,
          action: () => (inMultiSel ? this.deleteSelection() : this.deletePoint(p.id)),
        }
      );

      ContextMenu.show(cx, cy, items);
      return;
    }

    if (hit.kind === "member") {
      const m = hit.member;
      const inMultiSel = this.renderer.selection.members.has(m.id) &&
        (this.renderer.selection.nodes.size + this.renderer.selection.members.size) > 1;
      const mats = this.truss.materials || [];
      const items = [
        { title: this.t("cad.member_title", { id: m.id, a: m.start_point, b: m.end_point }) },
        { label: this.t("cad.inspect_member"), action: () => this.select("member", m.id) },
      ];
      if (mats.length > 1) {
        items.push(
          { sep: true },
          { title: this.t("cad.material_label") },
          {
            pills: mats.map((mat) => ({
              label: mat.id,
              active: m.material === mat.id,
              action: () => this.setMemberMaterial(m.id, mat.id),
            })),
          }
        );
      }
      if (inMultiSel) {
        this.appendSelectionMenuEntries(items);
      } else {
        this.appendSelectionMenuEntries(items, new Set(), new Set([m.id]));
      }
      items.push(
        { sep: true },
        {
          label: inMultiSel ? this.t("cad.del_selected") : this.t("cad.del_member", { id: m.id }),
          danger: true,
          action: () => (inMultiSel ? this.deleteSelection() : this.deleteMember(m.id)),
        }
      );
      ContextMenu.show(cx, cy, items);
    }
  },

  promptCreateAngle(pointId) {
    MiniModal.open({
      title: this.t("cad.modal_create_angle", { id: pointId }),
      fields: [
        { name: "angle", label: this.t("cad.angle_deg"), type: "number", value: 45 },
        {
          name: "length",
          label: this.t("cad.angle_len"),
          type: "number",
          value: "",
          placeholder: this.t("cad.angle_len_placeholder"),
          required: false,
        },
      ],
      okLabel: this.t("cad.save"),
      cancelLabel: this.t("cad.cancel"),
      onSubmit: ({ angle, length }) => {
        if (length !== null && Number.isFinite(length) && length > 0) {
          this.createMemberByAngle(pointId, angle, length);
        } else {
          this.startAngleTool(pointId, angle);
        }
      },
    });
  },

  promptLoad(pointId, existing = null) {
    MiniModal.open({
      title: existing
        ? this.t("cad.modal_edit_load", { id: existing.id, point: pointId })
        : this.t("cad.modal_add_load", { id: pointId }),
      fields: [
        { name: "Fx", label: "Fx", type: "number", value: existing ? existing.Fx : 0 },
        { name: "Fy", label: "Fy", type: "number", value: existing ? existing.Fy : -10 },
      ],
      okLabel: this.t("cad.save"),
      cancelLabel: this.t("cad.cancel"),
      onSubmit: ({ Fx, Fy }) => {
        if (existing) this.updateLoad(existing.id, { Fx, Fy });
        else this.addLoad(pointId, Fx, Fy);
      },
    });
  },

  promptPoint(p) {
    MiniModal.open({
      title: this.t("cad.modal_edit_point", { id: p.id }),
      fields: [
        { name: "name", label: this.t("col.name"), type: "text", value: p.name ?? p.id },
        { name: "x", label: "X", type: "number", value: p.x },
        { name: "y", label: "Y", type: "number", value: p.y },
      ],
      okLabel: this.t("cad.save"),
      cancelLabel: this.t("cad.cancel"),
      onSubmit: ({ name, x, y }) => this.updatePoint(p.id, { name: name || p.id, x, y }),
    });
  },

  select(kind, id) {
    if (this.mode !== "overview") return;
    this.cancelTool();
    this.mode = kind;
    this.target = id;
    this.fetchView({ fit: true });
  },

  back() {
    this.mode = "overview";
    this.target = null;
    this.fetchView({ fit: true });
  },

  modelChanged(immediate = false) {
    clearTimeout(this.timer);
    const run = async () => {
      try {
        if (!this.id) {
          const created = await Api.post("/api/trusses", { truss: this.truss });
          this.id = created.id;
        } else {
          await Api.put(`/api/trusses/${this.id}`, this.truss);
        }
      } catch (e) {
        if (!this.id) {
          this.renderLocalFallback({ fit: false });
          return;
        }
        this.showError(e);
        return;
      }
      const wasSubView = this.mode !== "overview";
      this.mode = "overview";
      this.target = null;
      await this.fetchView({ fit: wasSubView });
    };
    if (immediate) run();
    else this.timer = setTimeout(run, 350);
  },

  async fetchView({ fit = false } = {}) {
    const ticket = ++this.seq;
    const qs = new URLSearchParams({ mode: this.mode, lang: this.lang });
    if (this.target) qs.set("target", this.target);
    try {
      const view = await Api.get(`/api/trusses/${this.id}/view?${qs}`);
      if (ticket !== this.seq) return;
      this.view = view;
      this.renderView({ fit });
    } catch (e) {
      if (e.status === 409 || e.status === 404) {
        this.mode = "overview";
        this.target = null;
        return this.fetchView({ fit: true });
      }
      this.showError(e);
    }
  },

  renderView({ fit = false } = {}) {
    const v = this.view;
    this.renderer.setTruss(this.truss);
    this.renderer.show(v.scene, { fit });

    this.$("stage-title").textContent = v.scene.title;
    const name = v.scene.title.replace(/^[^ ]+ /, "");
    this.$("stage-hint").textContent = v.mode === "overview"
      ? this.t("ui.hint_overview")
      : this.t(v.mode === "joint" ? "ui.hint_joint" : "ui.hint_member", { name });

    this.$("btn-back").hidden = v.mode === "overview";
    this.$("legend").hidden = v.status !== "solved";

    const status = this.$("status");
    status.className = "status " + v.status;
    status.textContent = v.status_text;

    const issuesFrag = document.createDocumentFragment();
    for (const text of v.issues) {
      const li = document.createElement("li");
      li.textContent = text;
      issuesFrag.appendChild(li);
    }
    this.$("issues").replaceChildren(issuesFrag);

    this.renderTables(v.panels);
  },

  renderLocalFallback({ fit = false } = {}) {
    const pts = this.truss.points || [];
    const ptMap = new Map(pts.map((p) => [p.id, p]));
    const items = [];
    for (const m of this.truss.members || []) {
      const a = ptMap.get(m.start_point), b = ptMap.get(m.end_point);
      if (!a || !b) continue;
      items.push({
        type: "line", x1: a.x, y1: a.y, x2: b.x, y2: b.y,
        width: 3, role: "member", ref: { kind: "member", id: m.id },
      });
    }
    for (const p of pts) {
      items.push({
        type: "dot", x: p.x, y: p.y, radius: 6,
        role: "node", ref: { kind: "joint", id: p.id },
      });
      items.push({
        type: "label", x: p.x, y: p.y, dx: 8, dy: -8, anchor: "start",
        size: 12, bold: true, role: "label_node", text: p.name || p.id,
      });
    }
    this.renderer.show(
      { mode: "overview", title: this.t("cad.blank_space"), bounds: [-1, -1, 10, 6], items },
      { fit }
    );
    this.$("stage-title").textContent = this.t("cad.blank_space");
    this.$("stage-hint").textContent = this.t("cad.blank_hint");
    this.$("btn-back").hidden = true;
    this.$("legend").hidden = true;
    const status = this.$("status");
    status.className = "status";
    status.textContent = this.t("cad.blank_hint");
    this.$("issues").replaceChildren();
    this.$("tables").replaceChildren();
  },

  renderTables(panels) {
    const frag = document.createDocumentFragment();
    for (const p of panels) {
      const h = document.createElement("h3");
      h.textContent = p.title;
      const table = document.createElement("table");

      if (p.columns.some((c) => c !== "")) {
        const tr = table.createTHead().insertRow();
        for (const c of p.columns) {
          const th = document.createElement("th");
          th.textContent = c;
          tr.appendChild(th);
        }
      }
      const body = table.createTBody();
      for (const row of p.rows) {
        const tr = body.insertRow();
        for (const cell of row) tr.insertCell().textContent = cell;
      }
      frag.append(h, table);

      if (p.note) {
        const note = document.createElement("div");
        note.className = "note " + (p.note_ok ? "ok" : "bad");
        note.textContent = p.note;
        frag.appendChild(note);
      }
    }
    this.$("tables").replaceChildren(frag);
  },

  showError(e) {
    const status = this.$("status");
    status.className = "status invalid_input";
    status.textContent = `${this.t("ui.error")}: ${e.message}`;
  },

  refreshAll() {
    this.editor.render();
    this.fetchView({ fit: false });
  },

  saveFile() {
    const blob = new Blob([JSON.stringify(this.truss, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = Object.assign(document.createElement("a"), { href: url, download: "truss.json" });
    link.click();
    URL.revokeObjectURL(url);
  },

  async openFile(file) {
    if (!file) return;
    try {
      this.cancelTool();
      this.renderer.clearSelection();
      const created = await Api.post("/api/trusses", { truss: JSON.parse(await file.text()) });
      this.id = created.id;
      this.truss = created.truss;
      this.renderer.setTruss(this.truss);
      this.mode = "overview";
      this.target = null;
      this.editor.render();
      await this.fetchView({ fit: true });
    } catch (e) {
      this.showError(e);
    }
    this.$("file-input").value = "";
  },
};

App.init().catch((e) => App.showError(e));"use strict";
/* Truss analysis web client.
 *
 * Modules (plain objects, no build step):
 *   Api       - fetch wrapper for the gateway
 *   Renderer  - draws a scene description (SVG); reports clicks on clickable items
 *   Editor    - the five input tables
 *   App       - state + wiring; enforces "one joint/member at a time"
 */

const SVG_NS = "http://www.w3.org/2000/svg";
const SUPPORT_KINDS = ["pin", "roller_y", "roller_x"];

const Api = {
  async request(method, url, body) {
    const res = await fetch(url, {
      method,
      headers: body ? { "Content-Type": "application/json" } : undefined,
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const err = new Error(data.detail || res.statusText);
      err.status = res.status;
      throw err;
    }
    return data;
  },
  get: (url) => Api.request("GET", url),
  post: (url, body) => Api.request("POST", url, body),
  put: (url, body) => Api.request("PUT", url, body),
};

/* ---------------------------------------------------------------- Renderer */
class Renderer {
  constructor(svg, onSelect) {
    this.svg = svg;
    this.onSelect = onSelect;
    this.scene = null;
    svg.addEventListener("click", (event) => {
      const target = event.target.closest("[data-kind]");
      if (target && this.onSelect) this.onSelect(target.dataset.kind, target.dataset.id);
    });
    new ResizeObserver(() => this.draw()).observe(svg);
  }

  show(scene) { this.scene = scene; this.draw(); }

  el(name, attrs = {}, parent = this.svg) {
    const node = document.createElementNS(SVG_NS, name);
    for (const [key, value] of Object.entries(attrs)) node.setAttribute(key, value);
    parent.appendChild(node);
    return node;
  }

  draw() {
    const svg = this.svg;
    svg.replaceChildren();
    if (!this.scene) return;
    const W = svg.clientWidth || 800, H = svg.clientHeight || 500;
    const [xmin, ymin, xmax, ymax] = this.scene.bounds;
    const overview = this.scene.mode === "overview";
    const padX = overview ? 95 : 150, padY = overview ? 70 : 80;  // room for the labels
    const scale = Math.max(1e-9, Math.min((W - 2 * padX) / (xmax - xmin), (H - 2 * padY) / (ymax - ymin)));
    const ox = (W - (xmax - xmin) * scale) / 2, oy = (H - (ymax - ymin) * scale) / 2;
    const sx = (x) => ox + (x - xmin) * scale;
    const sy = (y) => H - (oy + (y - ymin) * scale);
    svg.setAttribute("viewBox", `0 0 ${W} ${H}`);
    for (const item of this.scene.items) this["draw_" + item.type](item, sx, sy);
  }

  mark(node, ref) {
    if (!ref) return node;
    node.dataset.kind = ref.kind;
    node.dataset.id = ref.id;
    return node;
  }

  draw_line(l, sx, sy) {
    const attrs = { x1: sx(l.x1), y1: sy(l.y1), x2: sx(l.x2), y2: sy(l.y2),
      "stroke-width": l.width, "stroke-linecap": "round", class: "r-" + l.role };
    if (l.dash) attrs["stroke-dasharray"] = "6 5";
    this.el("line", attrs);
    if (l.ref) {  // wide invisible line: easy to click on a thin member
      this.mark(this.el("line", { ...attrs, class: "hit", "stroke-width": l.width + 14 }), l.ref);
    }
  }

  draw_polygon(p, sx, sy) {
    const points = p.points.map(([x, y]) => `${sx(x)},${sy(y)}`).join(" ");
    this.el("polygon", { points, "stroke-width": p.width, class: "r-" + p.role + (p.fill ? " filled" : ""),
      fill: p.fill ? "" : "none", "stroke-linejoin": "round" });
  }

  draw_arrow(a, sx, sy) {
    const x1 = sx(a.x1), y1 = sy(a.y1), x2 = sx(a.x2), y2 = sy(a.y2);
    const len = Math.hypot(x2 - x1, y2 - y1) || 1;
    const ux = (x2 - x1) / len, uy = (y2 - y1) / len;
    const head = Math.min(13, len * 0.5), half = head * 0.42;
    const bx = x2 - ux * head, by = y2 - uy * head;
    this.el("line", { x1, y1, x2: bx, y2: by, "stroke-width": a.width, "stroke-linecap": "round",
      class: "r-" + a.role });
    const role = a.role.replace("force_", "");
    this.el("polygon", { points: `${x2},${y2} ${bx - uy * half},${by + ux * half} ${bx + uy * half},${by - ux * half}`,
      class: "head-" + role, stroke: "none" });
  }

  draw_dot(d, sx, sy) {
    const node = this.el("circle", { cx: sx(d.x), cy: sy(d.y), r: d.radius, class: "r-" + d.role + (d.ref ? " clickable" : "") });
    this.mark(node, d.ref);
  }

  draw_label(l, sx, sy) {
    const node = this.el("text", { x: sx(l.x) + l.dx, y: sy(l.y) + l.dy, "text-anchor": l.anchor,
      "font-size": l.size, "font-weight": l.bold ? 700 : 400, class: "t-" + l.role });
    node.textContent = l.text;
  }
}

/* ------------------------------------------------------------------ Editor */
const TABLES = {
  points: { prefix: "P", cols: [["id", "text"], ["name", "text"], ["x", "number"], ["y", "number"]] },
  members: { prefix: "T", cols: [["id", "text"], ["name", "text"], ["start_point", "points"],
    ["end_point", "points"], ["material", "materials"]] },
  materials: { prefix: "M", cols: [["id", "text"], ["name", "text"], ["A", "number"], ["E", "number"],
    ["density", "number"]] },
  loads: { prefix: "L", cols: [["id", "text"], ["name", "text"], ["point", "points"], ["Fx", "number"],
    ["Fy", "number"]] },
  supports: { prefix: "S", cols: [["id", "text"], ["name", "text"], ["point", "points"], ["type", "kinds"]] },
};

class Editor {
  constructor(root, tabs, app) {
    this.root = root; this.tabs = tabs; this.app = app; this.active = "points";
  }

  render() {
    const { app } = this, t = (key, params) => app.t(key, params);
    this.tabs.replaceChildren();
    for (const name of Object.keys(TABLES)) {
      const b = document.createElement("button");
      b.type = "button"; b.setAttribute("role", "tab");
      b.setAttribute("aria-selected", String(name === this.active));
      b.textContent = t("tab." + name);
      b.onclick = () => { this.active = name; this.render(); };
      this.tabs.appendChild(b);
    }
    const spec = TABLES[this.active], rows = app.truss[this.active] || [];
    const table = document.createElement("table");
    const head = table.createTHead().insertRow();
    for (const [key] of spec.cols) head.insertCell().outerHTML = `<th>${t("col." + key)}</th>`;
    head.insertCell();
    const body = table.createTBody();
    rows.forEach((row, index) => {
      const tr = body.insertRow();
      for (const [key, type] of spec.cols) tr.insertCell().appendChild(this.input(row, key, type, index));
      const del = document.createElement("button");
      del.type = "button"; del.textContent = "✕"; del.title = t("ui.delete");
      del.onclick = () => { rows.splice(index, 1); this.render(); app.modelChanged(); };
      tr.insertCell().appendChild(del);
    });
    const add = document.createElement("button");
    add.type = "button"; add.className = "add"; add.textContent = t("ui.add_row");
    add.onclick = () => { rows.push(this.blankRow(this.active)); app.truss[this.active] = rows; this.render(); app.modelChanged(); };
    this.root.replaceChildren(table, add);
  }

  options(type) {
    const truss = this.app.truss;
    if (type === "points") return (truss.points || []).map((p) => [p.id, p.id]);
    if (type === "materials") return (truss.materials || []).map((m) => [m.id, m.id]);
    return SUPPORT_KINDS.map((k) => [k, this.app.t("support." + k)]);
  }

  input(row, key, type, index) {
    let node;
    if (type === "text" || type === "number") {
      node = document.createElement("input");
      node.type = type === "number" ? "number" : "text";
      if (type === "number") node.step = "any";
      node.value = row[key] ?? "";
    } else {
      node = document.createElement("select");
      const opts = this.options(type);
      if (!opts.some(([v]) => v === row[key])) opts.unshift([row[key] ?? "", row[key] || "—"]);
      for (const [value, label] of opts) node.add(new Option(label, value, false, value === row[key]));
    }
    node.setAttribute("aria-label", key + " " + (index + 1));
    node.onchange = () => {
      row[key] = type === "number" ? (node.value === "" ? null : Number(node.value)) : node.value;
      if (key === "id") this.render();
      this.app.modelChanged();
    };
    return node;
  }

  blankRow(name) {
    const rows = this.app.truss[name], prefix = TABLES[name].prefix;
    let n = rows.length + 1;
    while (rows.some((r) => r.id === prefix + n)) n++;
    const id = prefix + n;
    const points = this.app.truss.points || [];
    const first = points.length ? points[0].id : "";
    const mats = this.app.truss.materials || [];
    switch (name) {
      case "points": return { id, name: id, x: 0, y: 0 };
      case "members": return { id, name: id, start_point: first, end_point: first, material: mats.length ? mats[0].id : "" };
      case "materials": return { id, name: id, A: 0.001, E: 200, density: 7850 };
      case "loads": return { id, name: id, point: first, Fx: 0, Fy: 0 };
      default: return { id, name: id, point: first, type: "pin" };
    }
  }
}

/* --------------------------------------------------------------------- App */
const App = {
  id: null, truss: {}, lang: localStorage.getItem("lang") || "en", i18n: {}, mode: "overview",
  target: null, view: null, timer: null, seq: 0,

  t(key, params = {}) {
    let text = this.i18n[key] ?? key;
    for (const [k, v] of Object.entries(params)) text = text.replaceAll(`{${k}}`, v);
    return text;
  },

  $(id) { return document.getElementById(id); },

  async init() {
    this.renderer = new Renderer(this.$("canvas"), (kind, id) => this.select(kind, id));
    this.editor = new Editor(this.$("editor-body"), this.$("tabs"), this);
    const languages = await Api.get("/api/languages");
    const select = this.$("language");
    for (const [code, name] of Object.entries(languages)) select.add(new Option(name, code, false, code === this.lang));
    select.onchange = async () => { this.lang = select.value; localStorage.setItem("lang", this.lang); await this.loadI18n(); this.refreshAll(); };
    this.$("btn-back").onclick = () => this.back();
    this.$("btn-load-template").onclick = () => this.loadTemplate(this.$("template").value);
    this.$("btn-save").onclick = () => this.saveFile();
    this.$("btn-open").onclick = () => this.$("file-input").click();
    this.$("file-input").onchange = (e) => this.openFile(e.target.files[0]);
    document.addEventListener("keydown", (e) => { if (e.key === "Escape" && this.mode !== "overview") this.back(); });
    await this.loadI18n();
    this.templates = await Api.get("/api/templates");
    this.fillTemplates();
    await this.loadTemplate(this.templates[0].key);
  },

  async loadI18n() {
    this.i18n = await Api.get(`/api/i18n/${this.lang}`);
    document.documentElement.lang = this.lang;
    this.fillStaticTexts();
  },

  fillStaticTexts() {
    const set = (id, key) => { this.$(id).textContent = this.t(key); };
    set("app-title", "app.title"); set("app-caption", "app.caption"); set("lbl-language", "ui.language");
    set("lbl-template", "ui.template"); set("btn-load-template", "ui.load_template");
    set("btn-open", "ui.open"); set("btn-save", "ui.save"); set("btn-back", "ui.back");
    document.title = this.t("app.title");
    if (this.templates) { const keep = this.$("template").value; this.fillTemplates(); this.$("template").value = keep; }
    this.$("legend").innerHTML = ["tension", "compression", "zero"].map(
      (s) => `<li><i style="background:var(--${s})"></i>${this.t("ui.legend_" + s)}</li>`).join("");
  },

  fillTemplates() {
    const select = this.$("template");
    select.replaceChildren();
    for (const tpl of this.templates) {
      const label = this.i18n["template." + tpl.key] || tpl.name;
      select.add(new Option(label, tpl.key));
    }
  },

  async loadTemplate(key) {
    const created = await Api.post("/api/trusses", { template: key });
    this.id = created.id; this.truss = created.truss;
    this.mode = "overview"; this.target = null;
    this.editor.render();
    await this.fetchView();
  },

  /* ---- selection: one joint OR one member at a time ---- */
  select(kind, id) {
    if (this.mode !== "overview") return;  // go back first
    this.mode = kind; this.target = id;
    this.fetchView();
  },

  back() { this.mode = "overview"; this.target = null; this.fetchView(); },

  /* ---- model edits: debounce, save, redraw ---- */
  modelChanged() {
    clearTimeout(this.timer);
    this.timer = setTimeout(async () => {
      try { await Api.put(`/api/trusses/${this.id}`, this.truss); }
      catch (e) { this.showError(e); return; }
      this.mode = "overview"; this.target = null;
      await this.fetchView();
    }, 350);
  },

  async fetchView() {
    const ticket = ++this.seq;
    const qs = new URLSearchParams({ mode: this.mode, target: this.target || "", lang: this.lang });
    if (!this.target) qs.delete("target");
    try {
      const view = await Api.get(`/api/trusses/${this.id}/view?${qs}`);
      if (ticket !== this.seq) return;  // a newer request superseded this one
      this.view = view;
      this.renderView();
    } catch (e) {
      if (e.status === 409 || e.status === 404) { this.mode = "overview"; this.target = null; return this.fetchView(); }
      this.showError(e);
    }
  },

  renderView() {
    const v = this.view;
    this.renderer.show(v.scene);
    this.$("stage-title").textContent = v.scene.title;
    const name = v.scene.title.replace(/^[^ ]+ /, "");
    this.$("stage-hint").textContent = v.mode === "overview" ? this.t("ui.hint_overview")
      : this.t(v.mode === "joint" ? "ui.hint_joint" : "ui.hint_member", { name });
    this.$("btn-back").hidden = v.mode === "overview";
    this.$("legend").hidden = !(v.status === "solved");
    const status = this.$("status");
    status.className = "status " + v.status;
    status.textContent = v.status_text;
    this.$("issues").replaceChildren(...v.issues.map((text) => Object.assign(document.createElement("li"), { textContent: text })));
    this.renderTables(v.panels);
  },

  renderTables(panels) {
    const root = this.$("tables");
    root.replaceChildren();
    for (const p of panels) {
      const h = document.createElement("h3"); h.textContent = p.title;
      const table = document.createElement("table");
      const hasHead = p.columns.some((c) => c !== "");
      if (hasHead) {
        const tr = table.createTHead().insertRow();
        for (const c of p.columns) tr.insertCell().outerHTML = `<th>${c}</th>`;
      }
      const body = table.createTBody();
      for (const row of p.rows) {
        const tr = body.insertRow();
        for (const cell of row) tr.insertCell().textContent = cell;
      }
      root.append(h, table);
      if (p.note) {
        const note = document.createElement("div");
        note.className = "note " + (p.note_ok ? "ok" : "bad");
        note.textContent = p.note;
        root.append(note);
      }
    }
  },

  showError(e) {
    const status = this.$("status");
    status.className = "status invalid_input";
    status.textContent = `${this.t("ui.error")}: ${e.message}`;
  },

  refreshAll() { this.editor.render(); this.fetchView(); },

  saveFile() {
    const blob = new Blob([JSON.stringify(this.truss, null, 2)], { type: "application/json" });
    const link = Object.assign(document.createElement("a"), { href: URL.createObjectURL(blob), download: "truss.json" });
    link.click();
    URL.revokeObjectURL(link.href);
  },

  async openFile(file) {
    if (!file) return;
    try {
      const created = await Api.post("/api/trusses", { truss: JSON.parse(await file.text()) });
      this.id = created.id; this.truss = created.truss; this.mode = "overview"; this.target = null;
      this.editor.render(); await this.fetchView();
    } catch (e) { this.showError(e); }
    this.$("file-input").value = "";
  },
};

App.init().catch((e) => App.showError(e));
