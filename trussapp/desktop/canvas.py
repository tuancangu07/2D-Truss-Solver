"""Canvas of the desktop app: CAD-like renderer matching the web SVG Renderer."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QGraphicsPathItem, QGraphicsScene, QGraphicsView

from ..presentation.scene import Scene

# Dark-mode palette matching style.css
CANVAS_BG = "#171c26"
INK = "#e6e9ef"
ACCENT = "#6ea0ff"
GUIDE_COLOR = "#fb7185"
CROSSING_COLOR = "#2dd4bf"
POLAR_COLOR = "#fbbf24"
POLAR_LOCKED_COLOR = "#34d399"
LOAD_COLOR = "#ff79d0"

ROLE_COLORS = {
    "member": "#cfd6e4",
    "member_tension": "#ff7a4d",
    "member_compression": "#6ea6ff",
    "member_zero": "#7c8597",
    "force_tension": "#ff7a4d",
    "force_compression": "#6ea6ff",
    "force_zero": "#7c8597",
    "force_load": "#ff79d0",
    "force_reaction": "#4ade80",
    "support": "#f5b942",
    "node": "#f3f4f6",
    "grid": "#1f2633",
    "grid_major": "#2d3648",
    "axis": "#4b556a",
    "tick": "#8c96a8",
    "label": "#e6e9ef",
    "label_node": "#e6e9ef",
    "label_member": "#98a2b3",
    "label_tension": "#ff7a4d",
    "label_compression": "#6ea6ff",
    "label_zero": "#7c8597",
    "label_load": "#ff79d0",
    "label_reaction": "#4ade80",
}

SNAP_STEPS = [0.05, 0.1, 0.2, 0.25, 0.5, 1.0]
MAJOR_STEPS = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000]
MAX_SNAP_STEP = 1.0
CLICK_DOT = 14.0
CLICK_LINE = 10.0


def _color(role: str) -> QColor:
    return QColor(ROLE_COLORS.get(role, INK))


def step_decimals(step: float) -> int:
    s = f"{step:g}"
    return 0 if "." not in s else len(s) - s.index(".") - 1


def round_coord(v: float) -> float:
    res = round(float(v), 6)
    return 0.0 if abs(res) < 1e-12 else res


def snap_val(v: float, step: float) -> float:
    dec = step_decimals(step)
    res = round(round(v / step) * step, dec)
    return 0.0 if abs(res) < 1e-12 else res


def fmt_num(v: float, decimals: int = 2) -> str:
    res = round(float(v), decimals)
    if abs(res) < 1e-12:
        res = 0.0
    return f"{res:g}"


def dist_to_segment(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    length_sq = dx * dx + dy * dy
    if length_sq < 1e-9:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / length_sq))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def _ccw(p1x: float, p1y: float, p2x: float, p2y: float, p3x: float, p3y: float) -> float:
    return (p3y - p1y) * (p2x - p1x) - (p2y - p1y) * (p3x - p1x)


def segments_intersect(ax: float, ay: float, bx: float, by: float,
                       cx: float, cy: float, dx: float, dy: float) -> bool:
    d1 = _ccw(ax, ay, bx, by, cx, cy)
    d2 = _ccw(ax, ay, bx, by, dx, dy)
    d3 = _ccw(cx, cy, dx, dy, ax, ay)
    d4 = _ccw(cx, cy, dx, dy, bx, by)
    if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
        return True

    def on_seg(px, py, qx, qy, rx, ry) -> bool:
        return (
            abs(_ccw(px, py, qx, qy, rx, ry)) < 1e-9
            and min(px, qx) - 1e-9 <= rx <= max(px, qx) + 1e-9
            and min(py, qy) - 1e-9 <= ry <= max(py, qy) + 1e-9
        )

    return (
        on_seg(ax, ay, bx, by, cx, cy)
        or on_seg(ax, ay, bx, by, dx, dy)
        or on_seg(cx, cy, dx, dy, ax, ay)
        or on_seg(cx, cy, dx, dy, bx, by)
    )


def segment_intersects_rect(x1: float, y1: float, x2: float, y2: float,
                            min_x: float, min_y: float, max_x: float, max_y: float) -> bool:
    if (min_x <= x1 <= max_x and min_y <= y1 <= max_y) or (min_x <= x2 <= max_x and min_y <= y2 <= max_y):
        return True
    if max(x1, x2) < min_x or min(x1, x2) > max_x or max(y1, y2) < min_y or min(y1, y2) > max_y:
        return False
    return (
        segments_intersect(x1, y1, x2, y2, min_x, min_y, max_x, min_y)
        or segments_intersect(x1, y1, x2, y2, max_x, min_y, max_x, max_y)
        or segments_intersect(x1, y1, x2, y2, max_x, max_y, min_x, max_y)
        or segments_intersect(x1, y1, x2, y2, min_x, max_y, min_x, min_y)
    )


def reflect_point(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> tuple[float, float]:
    dx, dy = x2 - x1, y2 - y1
    len_sq = dx * dx + dy * dy
    if len_sq < 1e-12:
        return round_coord(px), round_coord(py)
    t = ((px - x1) * dx + (py - y1) * dy) / len_sq
    fx, fy = x1 + t * dx, y1 + t * dy
    return round_coord(2 * fx - px), round_coord(2 * fy - py)


def reflect_vector(vx: float, vy: float, x1: float, y1: float, x2: float, y2: float) -> tuple[float, float]:
    dx, dy = x2 - x1, y2 - y1
    len_sq = dx * dx + dy * dy
    if len_sq < 1e-12:
        return round_coord(vx), round_coord(vy)
    proj = (vx * dx + vy * dy) / len_sq
    return round_coord(2 * proj * dx - vx), round_coord(2 * proj * dy - vy)


def normalize_deg(deg: float) -> float:
    return ((deg % 360.0) + 360.0) % 360.0


def angle_diff_deg(a: float, b: float) -> float:
    d = abs(normalize_deg(a) - normalize_deg(b)) % 360.0
    return 360.0 - d if d > 180.0 else d


def project_point_to_angle_ray(px: float, py: float, ox: float, oy: float, angle_rad: float) -> dict:
    ux, uy = math.cos(angle_rad), math.sin(angle_rad)
    dx, dy = px - ox, py - oy
    t = dx * ux + dy * uy
    x, y = ox + t * ux, oy + t * uy
    return {"x": x, "y": y, "t": t, "dist": math.hypot(px - x, py - y)}


def intersect_angle_ray_with_axis(ox: float, oy: float, angle_rad: float, axis: str, val: float) -> dict | None:
    ux, uy = math.cos(angle_rad), math.sin(angle_rad)
    if axis == "v":
        if abs(ux) < 1e-6:
            return None
        t = (val - ox) / ux
        return {"x": val, "y": oy + t * uy, "t": t}
    if axis == "h":
        if abs(uy) < 1e-6:
            return None
        t = (val - oy) / uy
        return {"x": ox + t * ux, "y": val, "t": t}
    return None


def create_point_by_angle(origin: tuple[float, float], angle_deg: float, length: float) -> tuple[float, float]:
    rad = math.radians(angle_deg)
    return round_coord(origin[0] + math.cos(rad) * length), round_coord(origin[1] + math.sin(rad) * length)


class SceneCanvas(QGraphicsView):
    selected = Signal(str, str)                     # kind ("joint" | "member"), id
    pointer_moved = Signal(float, float, float)     # world x, y (snapped), snap_step
    zoom_changed = Signal(int)                      # percentage
    context_requested = Signal(dict, object)        # hit dict, global QPoint
    nodes_moved = Signal(list)                      # list of (id, new_x, new_y)
    selection_changed = Signal(set, set)            # node_ids, member_ids
    tool_picked = Signal(dict, dict)                # tool_mode dict, pointer dict
    tool_cancelled = Signal()
    resized = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._canvas = QGraphicsScene(self)
        self.setScene(self._canvas)
        self.setRenderHint(QPainter.Antialiasing)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setBackgroundBrush(QBrush(QColor(CANVAS_BG)))
        self.setFrameShape(QGraphicsView.NoFrame)
        self.setMouseTracking(True)
        self.setCursor(Qt.CrossCursor)

        self._scene: Scene | None = None
        self._points: list[dict] = []   # {"id", "name", "x", "y"}
        self._members: list[dict] = []  # {"id", "start_point", "end_point", ...}
        self._dots: list[tuple] = []    # (kind, id, sx, sy, r, wx, wy)
        self._lines: list[tuple] = []   # (kind, id, x1, y1, x2, y2)

        # Camera state
        self._scale = 50.0
        self._base_scale = 50.0
        self._tx = 0.0
        self._ty = 0.0
        self._has_camera = False
        self._last_w = 0
        self._last_h = 0

        # CAD settings
        self._fixed_snap: float | None = None
        self.guides_enabled = True
        self.polar_step = 15.0
        self._smart_guides: list[dict] = []

        # Selection & tools
        self.selected_nodes: set[str] = set()
        self.selected_members: set[str] = set()
        self.tool_mode: dict | None = None

        # Pointer / gesture state
        self._pointer: dict | None = None
        self._space_down = False
        self._pan_state: dict | None = None
        self._box_select: dict | None = None
        self._drag_state: dict | None = None
        self._suppress_click = False

    # ---- coordinate transforms -------------------------------------------------
    def sx(self, x: float) -> float:
        return self._tx + x * self._scale

    def sy(self, y: float) -> float:
        return self._ty - y * self._scale

    def wx(self, px: float) -> float:
        return (px - self._tx) / self._scale

    def wy(self, py: float) -> float:
        return (self._ty - py) / self._scale

    def is_overview(self) -> bool:
        return self._scene is None or self._scene.mode == "overview"

    def get_snap_step(self) -> float:
        if self._fixed_snap is not None:
            return min(MAX_SNAP_STEP, self._fixed_snap)
        for s in SNAP_STEPS:
            if s * self._scale >= 22:
                return s
        return MAX_SNAP_STEP

    def set_snap_step(self, step: float | None) -> None:
        self._fixed_snap = None if step is None else min(MAX_SNAP_STEP, float(step))
        self._redraw()

    def set_guides_enabled(self, enabled: bool) -> None:
        self.guides_enabled = bool(enabled)
        if not self.guides_enabled:
            self._smart_guides = []
        self._redraw()

    def set_polar_step(self, deg: float) -> None:
        self.polar_step = max(0.0, float(deg))
        if self._pointer:
            self._update_pointer(self._pointer["mx"], self._pointer["my"])
        self._redraw()

    # ---- model & selection sync ------------------------------------------------
    def set_model_data(self, points: list[dict], members: list[dict]) -> None:
        self._points = [p for p in (points or []) if p.get("x") is not None and p.get("y") is not None]
        self._members = list(members or [])
        pt_ids = {p["id"] for p in self._points}
        mb_ids = {m["id"] for m in self._members}
        before = (len(self.selected_nodes), len(self.selected_members))
        self.selected_nodes.intersection_update(pt_ids)
        self.selected_members.intersection_update(mb_ids)
        if (len(self.selected_nodes), len(self.selected_members)) != before:
            self.selection_changed.emit(set(self.selected_nodes), set(self.selected_members))

    def set_selection(self, nodes: set[str], members: set[str]) -> None:
        self.selected_nodes = set(nodes)
        self.selected_members = set(members)
        self.selection_changed.emit(set(self.selected_nodes), set(self.selected_members))
        self._redraw()

    def clear_selection(self) -> None:
        if not self.selected_nodes and not self.selected_members:
            return
        self.selected_nodes.clear()
        self.selected_members.clear()
        self.selection_changed.emit(set(), set())
        self._redraw()

    def set_tool_mode(self, mode: dict | None) -> None:
        self.tool_mode = mode
        self._smart_guides = []
        if self._pointer:
            self._update_pointer(self._pointer["mx"], self._pointer["my"])
        self._redraw()

    # ---- public camera API -----------------------------------------------------
    def show_scene(self, scene: Scene, fit: bool = False) -> None:
        mode_changed = self._scene is None or self._scene.mode != scene.mode
        self._scene = scene
        if fit or not self._has_camera or mode_changed:
            self.fit_bounds()
        else:
            self._redraw()

    def fit_bounds(self) -> None:
        if self._scene is None:
            return
        w = max(self.viewport().width(), 1)
        h = max(self.viewport().height(), 1)
        self._last_w, self._last_h = w, h

        overview = self.is_overview()
        if overview and not self._points:
            xmin, ymin, xmax, ymax = -1.0, -1.0, 10.0, 6.0
        else:
            xmin, ymin, xmax, ymax = self._scene.bounds

        span_x = xmax - xmin
        span_y = ymax - ymin
        if span_x < 1e-3 and span_y < 1e-3:
            xmin -= 5.0
            xmax += 5.0
            ymin -= 3.0
            ymax += 3.0
            span_x, span_y = 10.0, 6.0
        elif span_x < 1e-3:
            half = max(2.0, span_y * 0.35)
            xmin -= half
            xmax += half
            span_x = xmax - xmin
        elif span_y < 1e-3:
            half = max(2.0, span_x * 0.35)
            ymin -= half
            ymax += half
            span_y = ymax - ymin

        pad_x = 95 if overview else 150
        pad_y = 70 if overview else 80
        self._scale = max(1e-6, min((w - 2 * pad_x) / span_x, (h - 2 * pad_y) / span_y))
        self._base_scale = self._scale
        self._tx = w / 2 - ((xmin + xmax) / 2) * self._scale
        self._ty = h / 2 + ((ymin + ymax) / 2) * self._scale
        self._has_camera = True
        self.zoom_changed.emit(100)
        self._redraw()

    def zoom_by(self, factor: float) -> None:
        self._zoom_at(self.viewport().width() / 2, self.viewport().height() / 2, factor)

    def _zoom_at(self, mx: float, my: float, factor: float) -> None:
        min_s = max(1e-4, self._base_scale * 0.08)
        max_s = max(2000.0, self._base_scale * 40.0)
        next_s = max(min_s, min(max_s, self._scale * factor))
        if next_s == self._scale:
            return
        wx, wy = self.wx(mx), self.wy(my)
        self._scale = next_s
        self._tx = mx - wx * self._scale
        self._ty = my + wy * self._scale
        self.zoom_changed.emit(round((self._scale / self._base_scale) * 100))
        if self._pointer:
            self._update_pointer(mx, my)
        self._redraw()

    # ---- events ----------------------------------------------------------------
    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        w = max(self.viewport().width(), 1)
        h = max(self.viewport().height(), 1)
        if not self._has_camera or not self.is_overview():
            self.fit_bounds()
        else:
            if self._last_w and self._last_h:
                self._tx += (w - self._last_w) / 2
                self._ty += (h - self._last_h) / 2
            self._last_w, self._last_h = w, h
            self._redraw()
        self.resized.emit()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Space and not event.isAutoRepeat():
            self._space_down = True
            if not self._pan_state:
                self.setCursor(Qt.OpenHandCursor)
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event) -> None:
        if event.key() == Qt.Key_Space:
            self._space_down = False
            if not self._pan_state:
                self.setCursor(Qt.CrossCursor)
        super().keyReleaseEvent(event)

    def wheelEvent(self, event) -> None:
        delta = event.angleDelta().y()
        if delta == 0:
            return
        factor = math.exp(delta * 0.0014)
        pos = event.position()
        self._zoom_at(pos.x(), pos.y(), factor)

    def mousePressEvent(self, event) -> None:
        pos = event.position()
        mx, my = pos.x(), pos.y()

        if event.button() == Qt.RightButton:
            if self.tool_mode is not None:
                self.tool_cancelled.emit()
                return
            hit = self._hit_test(mx, my)
            self.context_requested.emit(hit, event.globalPosition().toPoint())
            return

        if event.button() == Qt.MiddleButton or (
            event.button() == Qt.LeftButton and (self._space_down or event.modifiers() & Qt.AltModifier)
        ):
            self._pan_state = {"x": mx, "y": my, "moved": False}
            self.setCursor(Qt.ClosedHandCursor)
            return

        if event.button() != Qt.LeftButton:
            super().mousePressEvent(event)
            return

        if self.tool_mode is not None and self.is_overview():
            self._update_pointer(mx, my)
            self.tool_picked.emit(dict(self.tool_mode), dict(self._pointer))
            self._suppress_click = True
            return

        if not self.is_overview():
            super().mousePressEvent(event)
            return

        pt = self._find_point_at(mx, my, CLICK_DOT)
        if pt is not None:
            is_group = pt["id"] in self.selected_nodes and len(self.selected_nodes) > 1
            moving_ids = set(self.selected_nodes) if is_group else {pt["id"]}
            origins = {p["id"]: (p["x"], p["y"]) for p in self._points if p["id"] in moving_ids}
            self._drag_state = {
                "anchor_id": pt["id"],
                "anchor_orig": (pt["x"], pt["y"]),
                "moving_ids": moving_ids,
                "origins": origins,
                "start_mx": mx,
                "start_my": my,
                "dx": 0.0,
                "dy": 0.0,
                "moved": False,
            }
            return

        mb = self._find_member_at(mx, my, CLICK_LINE)
        if mb is not None:
            return

        self._box_select = {
            "x1": mx,
            "y1": my,
            "x2": mx,
            "y2": my,
            "additive": bool(event.modifiers() & Qt.ShiftModifier),
            "moved": False,
        }

    def mouseMoveEvent(self, event) -> None:
        pos = event.position()
        mx, my = pos.x(), pos.y()

        if self._pan_state is not None:
            dx = mx - self._pan_state["x"]
            dy = my - self._pan_state["y"]
            if not self._pan_state["moved"] and math.hypot(dx, dy) > 3:
                self._pan_state["moved"] = True
            if self._pan_state["moved"]:
                self._tx += dx
                self._ty += dy
                self._pan_state["x"] = mx
                self._pan_state["y"] = my
                self._redraw()
            return

        if self._box_select is not None:
            self._box_select["x2"] = mx
            self._box_select["y2"] = my
            if not self._box_select["moved"] and math.hypot(mx - self._box_select["x1"], my - self._box_select["y1"]) > 5:
                self._box_select["moved"] = True
            self._redraw()
            return

        if self._drag_state is not None:
            dist = math.hypot(mx - self._drag_state["start_mx"], my - self._drag_state["start_my"])
            if not self._drag_state["moved"] and dist > 5:
                self._drag_state["moved"] = True
                self.setCursor(Qt.SizeAllCursor)
            if self._drag_state["moved"]:
                ox, oy = self._drag_state["anchor_orig"]
                drag_origin = {"x": ox, "y": oy, "id": self._drag_state["anchor_id"], "locked_angle": None}
                wx, wy, _, guides = self._compute_snap_and_guides(
                    self.wx(mx), self.wy(my), mx, my, self._drag_state["moving_ids"], False, drag_origin
                )
                self._drag_state["dx"] = round_coord(wx - ox)
                self._drag_state["dy"] = round_coord(wy - oy)
                self._smart_guides = guides
                self._pointer = {"mx": mx, "my": my, "wx": wx, "wy": wy, "snap_node_id": None}
                self.pointer_moved.emit(wx, wy, self.get_snap_step())
                self._redraw()
            return

        if self.is_overview():
            self._update_pointer(mx, my)
            self._redraw()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._pan_state is not None:
            if self._pan_state["moved"]:
                self._suppress_click = True
            self._pan_state = None
            self.setCursor(Qt.OpenHandCursor if self._space_down else Qt.CrossCursor)
            return

        if self._box_select is not None:
            box = self._box_select
            self._box_select = None
            self._suppress_click = True
            if box["moved"]:
                self._finish_box_select(box)
            elif not box["additive"]:
                self.clear_selection()
            self._redraw()
            return

        if self._drag_state is not None:
            drag = self._drag_state
            self._drag_state = None
            self._smart_guides = []
            self.setCursor(Qt.OpenHandCursor if self._space_down else Qt.CrossCursor)
            if drag["moved"] and (abs(drag["dx"]) > 1e-9 or abs(drag["dy"]) > 1e-9):
                self._suppress_click = True
                updates = [
                    (nid, round_coord(ox + drag["dx"]), round_coord(oy + drag["dy"]))
                    for nid, (ox, oy) in drag["origins"].items()
                ]
                self.nodes_moved.emit(updates)
                self._redraw()
                return
            self._redraw()

        if event.button() == Qt.LeftButton:
            if self._suppress_click:
                self._suppress_click = False
                return
            pos = event.position()
            hit = self._pick(pos.x(), pos.y())
            if hit:
                kind, ref_id = hit
                if (event.modifiers() & Qt.ShiftModifier) and self.is_overview():
                    target_set = self.selected_nodes if kind == "joint" else self.selected_members
                    if ref_id in target_set:
                        target_set.remove(ref_id)
                    else:
                        target_set.add(ref_id)
                    self.selection_changed.emit(set(self.selected_nodes), set(self.selected_members))
                    self._redraw()
                    return
                self.selected.emit(kind, ref_id)
                return

        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and not self._pick(event.position().x(), event.position().y()) and self.tool_mode is None:
            self.fit_bounds()
            return
        super().mouseDoubleClickEvent(event)

    def leaveEvent(self, event) -> None:
        if self._drag_state is None and self._box_select is None:
            self._pointer = None
            self._smart_guides = []
            self._redraw()
        super().leaveEvent(event)

    # ---- picking, snapping & guides --------------------------------------------
    def _find_point_at(self, mx: float, my: float, radius: float = CLICK_DOT, exclude_ids: set[str] | None = None) -> dict | None:
        best, best_d = None, radius
        for p in self._points:
            if exclude_ids and p["id"] in exclude_ids:
                continue
            d = math.hypot(mx - self.sx(p["x"]), my - self.sy(p["y"]))
            if d <= best_d:
                best, best_d = p, d
        return best

    def _find_member_at(self, mx: float, my: float, tol: float = CLICK_LINE) -> dict | None:
        pt_map = {p["id"]: p for p in self._points}
        best, best_d = None, tol
        for m in self._members:
            a = pt_map.get(m.get("start_point"))
            b = pt_map.get(m.get("end_point"))
            if not a or not b:
                continue
            d = dist_to_segment(mx, my, self.sx(a["x"]), self.sy(a["y"]), self.sx(b["x"]), self.sy(b["y"]))
            if d <= best_d:
                best, best_d = m, d
        return best

    def _pick(self, x: float, y: float) -> tuple[str, str] | None:
        best, best_d = None, CLICK_DOT
        for kind, ref_id, cx, cy, _, _, _ in self._dots:
            d = math.hypot(x - cx, y - cy)
            if d <= best_d:
                best, best_d = (kind, ref_id), d
        if best:
            return best
        best_d = CLICK_LINE
        for kind, ref_id, x1, y1, x2, y2 in self._lines:
            d = dist_to_segment(x, y, x1, y1, x2, y2)
            if d <= best_d:
                best, best_d = (kind, ref_id), d
        return best

    def _hit_test(self, mx: float, my: float) -> dict:
        if not self.is_overview():
            return {"kind": "non_overview"}
        pt = self._find_point_at(mx, my, CLICK_DOT)
        if pt:
            return {"kind": "joint", "id": pt["id"], "point": pt}
        mb = self._find_member_at(mx, my, CLICK_LINE)
        if mb:
            return {"kind": "member", "id": mb["id"], "member": mb}
        hit = self._pick(mx, my)
        if hit:
            return {"kind": hit[0], "id": hit[1]}
        wx, wy, _, _ = self._compute_snap_and_guides(self.wx(mx), self.wy(my), mx, my, None, False, None)
        return {"kind": "empty", "x": wx, "y": wy}

    def _get_tool_origin(self) -> dict | None:
        if not self.tool_mode:
            return None
        ttype = self.tool_mode.get("type")
        if ttype in ("connect", "angle"):
            from_id = self.tool_mode.get("from_id")
            p = next((pt for pt in self._points if pt["id"] == from_id), None)
            if not p:
                return None
            return {
                "x": p["x"],
                "y": p["y"],
                "id": p["id"],
                "locked_angle": self.tool_mode.get("angle_deg") if ttype == "angle" else None,
            }
        if ttype == "mirror" and self.tool_mode.get("axis_mode") == "two_point" and self.tool_mode.get("p1"):
            p1 = self.tool_mode["p1"]
            return {"x": p1[0], "y": p1[1], "id": None, "locked_angle": None}
        return None

    def _collect_guides_at(self, wx: float, wy: float, exclude_ids: set[str] | None = None,
                           self_id: str | None = None, force_v: bool = True, force_h: bool = True) -> list[dict]:
        if not self.guides_enabled:
            return []
        pts = [p for p in self._points if (not exclude_ids or p["id"] not in exclude_ids) and p["id"] != self_id]
        guides: list[dict] = []
        eps = 1e-6
        if force_v:
            v_anchors = [p for p in pts if abs(p["x"] - wx) < eps]
            if v_anchors:
                guides.append({"axis": "v", "val": wx, "anchors": v_anchors, "target": (wx, wy)})
        if force_h:
            h_anchors = [p for p in pts if abs(p["y"] - wy) < eps]
            if h_anchors:
                guides.append({"axis": "h", "val": wy, "anchors": h_anchors, "target": (wx, wy)})
        return guides

    def _compute_snap_and_guides(self, raw_wx: float, raw_wy: float, mx: float, my: float,
                                 exclude_ids: set[str] | None = None, allow_node_snap: bool = True,
                                 origin: dict | None = None) -> tuple[float, float, str | None, list[dict]]:
        step = self.get_snap_step()
        is_locked_angle = origin is not None and origin.get("locked_angle") is not None

        near_pt = self._find_point_at(mx, my, CLICK_DOT, exclude_ids) if (allow_node_snap and self.is_overview()) else None
        if near_pt and is_locked_angle:
            dx = near_pt["x"] - origin["x"]
            dy = near_pt["y"] - origin["y"]
            dist = math.hypot(dx, dy)
            pt_deg = math.degrees(math.atan2(dy, dx))
            if dist < 1e-6 or angle_diff_deg(pt_deg, origin["locked_angle"]) > 0.35:
                near_pt = None

        if near_pt:
            guides = self._collect_guides_at(near_pt["x"], near_pt["y"], exclude_ids, near_pt["id"])
            if origin and (abs(near_pt["x"] - origin["x"]) > 1e-6 or abs(near_pt["y"] - origin["y"]) > 1e-6):
                ang = math.degrees(math.atan2(near_pt["y"] - origin["y"], near_pt["x"] - origin["x"]))
                norm_deg = normalize_deg(ang)
                show_angle = is_locked_angle or (
                    self.polar_step > 0
                    and angle_diff_deg(norm_deg, round(norm_deg / self.polar_step) * self.polar_step) < 0.25
                )
                if show_angle:
                    disp_deg = normalize_deg(origin["locked_angle"]) if is_locked_angle else norm_deg
                    guides.append({
                        "axis": "angle",
                        "origin": (origin["x"], origin["y"]),
                        "angle_rad": math.radians(disp_deg),
                        "angle_deg": disp_deg,
                        "target": (near_pt["x"], near_pt["y"]),
                        "length": math.hypot(near_pt["x"] - origin["x"], near_pt["y"] - origin["y"]),
                        "locked": bool(is_locked_angle),
                        "snapped_intersection": False,
                    })
            return near_pt["x"], near_pt["y"], near_pt["id"], guides

        wx = snap_val(raw_wx, step)
        wy = snap_val(raw_wy, step)
        guides: list[dict] = []

        if (self.guides_enabled or is_locked_angle) and self.is_overview():
            tol_world = 8.0 / self._scale
            best_dx, align_x = tol_world, None
            best_dy, align_y = tol_world, None

            for p in self._points:
                if exclude_ids and p["id"] in exclude_ids:
                    continue
                dx = abs(raw_wx - p["x"])
                if dx <= best_dx:
                    best_dx, align_x = dx, p["x"]
                dy = abs(raw_wy - p["y"])
                if dy <= best_dy:
                    best_dy, align_y = dy, p["y"]

            best_angle = None
            if is_locked_angle:
                angle_deg = normalize_deg(origin["locked_angle"])
                angle_rad = math.radians(angle_deg)
                proj = project_point_to_angle_ray(raw_wx, raw_wy, origin["x"], origin["y"], angle_rad)
                best_angle = {"angle_rad": angle_rad, "angle_deg": angle_deg, "proj": proj, "locked": True}
            elif origin and self.polar_step > 0 and math.hypot(raw_wx - origin["x"], raw_wy - origin["y"]) > 1e-4:
                raw_deg = math.degrees(math.atan2(raw_wy - origin["y"], raw_wx - origin["x"]))
                snapped_deg = round(raw_deg / self.polar_step) * self.polar_step
                angle_rad = math.radians(snapped_deg)
                proj = project_point_to_angle_ray(raw_wx, raw_wy, origin["x"], origin["y"], angle_rad)
                if proj["dist"] <= tol_world and proj["t"] > 0:
                    best_angle = {
                        "angle_rad": angle_rad,
                        "angle_deg": normalize_deg(snapped_deg),
                        "proj": proj,
                        "locked": False,
                    }

            if best_angle:
                best_inter = None
                best_inter_dist = tol_world * 1.5
                for p in self._points:
                    if (exclude_ids and p["id"] in exclude_ids) or p["id"] == origin.get("id"):
                        continue
                    ix = intersect_angle_ray_with_axis(origin["x"], origin["y"], best_angle["angle_rad"], "v", p["x"])
                    if ix and ix["t"] > 0:
                        d = math.hypot(raw_wx - ix["x"], raw_wy - ix["y"])
                        if d <= best_inter_dist:
                            best_inter_dist = d
                            best_inter = {"x": ix["x"], "y": ix["y"], "force_v": True, "force_h": False}
                    iy = intersect_angle_ray_with_axis(origin["x"], origin["y"], best_angle["angle_rad"], "h", p["y"])
                    if iy and iy["t"] > 0:
                        d = math.hypot(raw_wx - iy["x"], raw_wy - iy["y"])
                        if d <= best_inter_dist:
                            best_inter_dist = d
                            best_inter = {"x": iy["x"], "y": iy["y"], "force_v": False, "force_h": True}

                snapped_inter = False
                if best_inter:
                    wx = round_coord(best_inter["x"])
                    wy = round_coord(best_inter["y"])
                    snapped_inter = True
                    guides = self._collect_guides_at(wx, wy, exclude_ids, None, best_inter["force_v"], best_inter["force_h"])
                else:
                    raw_len = max(step, best_angle["proj"]["t"])
                    snapped_len = max(step, snap_val(raw_len, step))
                    wx = round_coord(origin["x"] + math.cos(best_angle["angle_rad"]) * snapped_len)
                    wy = round_coord(origin["y"] + math.sin(best_angle["angle_rad"]) * snapped_len)
                    guides = self._collect_guides_at(wx, wy, exclude_ids, None, False, False)

                guides.append({
                    "axis": "angle",
                    "origin": (origin["x"], origin["y"]),
                    "angle_rad": best_angle["angle_rad"],
                    "angle_deg": best_angle["angle_deg"],
                    "target": (wx, wy),
                    "length": math.hypot(wx - origin["x"], wy - origin["y"]),
                    "locked": best_angle["locked"],
                    "snapped_intersection": snapped_inter,
                })
            else:
                if align_x is not None:
                    wx = align_x
                if align_y is not None:
                    wy = align_y
                guides = self._collect_guides_at(wx, wy, exclude_ids, None, align_x is not None, align_y is not None)

        return wx, wy, None, guides

    def _update_pointer(self, mx: float, my: float) -> None:
        origin = self._get_tool_origin()
        wx, wy, snap_id, guides = self._compute_snap_and_guides(
            self.wx(mx), self.wy(my), mx, my, None, True, origin
        )
        self._pointer = {"mx": mx, "my": my, "wx": wx, "wy": wy, "snap_node_id": snap_id}
        self._smart_guides = guides
        self.pointer_moved.emit(wx, wy, self.get_snap_step())

    def _finish_box_select(self, box: dict) -> None:
        is_window = box["x2"] >= box["x1"]
        min_sx, max_sx = min(box["x1"], box["x2"]), max(box["x1"], box["x2"])
        min_sy, max_sy = min(box["y1"], box["y2"]), max(box["y1"], box["y2"])

        nodes = set(self.selected_nodes) if box["additive"] else set()
        members = set(self.selected_members) if box["additive"] else set()

        inside_node_ids: set[str] = set()
        pt_map: dict[str, dict] = {}
        for p in self._points:
            pt_map[p["id"]] = p
            px, py = self.sx(p["x"]), self.sy(p["y"])
            if min_sx <= px <= max_sx and min_sy <= py <= max_sy:
                inside_node_ids.add(p["id"])
                nodes.add(p["id"])

        for m in self._members:
            a = pt_map.get(m.get("start_point"))
            b = pt_map.get(m.get("end_point"))
            if not a or not b:
                continue
            if is_window:
                if a["id"] in inside_node_ids and b["id"] in inside_node_ids:
                    members.add(m["id"])
            else:
                if segment_intersects_rect(
                    self.sx(a["x"]), self.sy(a["y"]), self.sx(b["x"]), self.sy(b["y"]),
                    min_sx, min_sy, max_sx, max_sy
                ):
                    members.add(m["id"])

        self.set_selection(nodes, members)

    # ---- drawing ---------------------------------------------------------------
    def _redraw(self) -> None:
        self._canvas.clear()
        self._dots, self._lines = [], []
        width = max(self.viewport().width(), 1)
        height = max(self.viewport().height(), 1)
        self._canvas.setSceneRect(0, 0, width, height)
        if self._scene is None:
            return

        if self.is_overview():
            self._draw_dynamic_grid(width, height)

        for item in self._scene.items:
            if self.is_overview() and item.role in ("grid", "axis", "tick"):
                continue
            getattr(self, f"_draw_{item.type}")(item, self.sx, self.sy)

        if self.is_overview():
            self._draw_overlay(width, height)

    def _draw_dynamic_grid(self, w: int, h: int) -> None:
        xmin, xmax = self.wx(0), self.wx(w)
        ymin, ymax = self.wy(h), self.wy(0)
        snap = self.get_snap_step()
        major = MAJOR_STEPS[-1]
        for s in MAJOR_STEPS:
            if s >= snap and s * self._scale >= 60:
                major = s
                break

        # Minor grid
        if snap * self._scale >= 12 and snap < major:
            pen_minor = QPen(_color("grid"), 1)
            x = math.floor(xmin / snap) * snap
            n = 0
            while x <= xmax and n < 360:
                px = self.sx(x)
                self._canvas.addLine(px, 0, px, h, pen_minor)
                x += snap
                n += 1
            y = math.floor(ymin / snap) * snap
            n = 0
            while y <= ymax and n < 360:
                py = self.sy(y)
                self._canvas.addLine(0, py, w, py, pen_minor)
                y += snap
                n += 1

        # Major grid & ticks
        pen_major = QPen(_color("grid_major"), 1)
        tick_font = QFont()
        tick_font.setPixelSize(11)
        tick_brush = QBrush(_color("tick"))
        tick_y = max(16.0, min(h - 46.0, self.sy(0) + 4.0))
        tick_x = max(8.0, min(w - 36.0, self.sx(0) + 6.0))
        dec = step_decimals(major)

        x = math.floor(xmin / major) * major
        n = 0
        while x <= xmax and n < 200:
            val = round(x, dec) or 0.0
            px = self.sx(val)
            self._canvas.addLine(px, 0, px, h, pen_major)
            if abs(val) > 1e-9 and 24 < px < w - 16:
                txt = self._canvas.addSimpleText(f"{val:g}", tick_font)
                txt.setBrush(tick_brush)
                txt.setPos(px - txt.boundingRect().width() / 2, tick_y)
            x += major
            n += 1

        y = math.floor(ymin / major) * major
        n = 0
        while y <= ymax and n < 200:
            val = round(y, dec) or 0.0
            py = self.sy(val)
            self._canvas.addLine(0, py, w, py, pen_major)
            if abs(val) > 1e-9 and 14 < py < h - 46:
                txt = self._canvas.addSimpleText(f"{val:g}", tick_font)
                txt.setBrush(tick_brush)
                txt.setPos(tick_x, py - txt.boundingRect().height() / 2)
            y += major
            n += 1

        # Axes
        pen_axis = QPen(_color("axis"), 1.6)
        ax0, ay0 = self.sx(0), self.sy(0)
        if 0 <= ax0 <= w:
            self._canvas.addLine(ax0, 0, ax0, h, pen_axis)
        if 0 <= ay0 <= h:
            self._canvas.addLine(0, ay0, w, ay0, pen_axis)
        if 8 < ax0 < w - 16 and 14 < ay0 < h - 44:
            txt0 = self._canvas.addSimpleText("0", tick_font)
            txt0.setBrush(tick_brush)
            txt0.setPos(ax0 + 6, ay0 + 4)

    def _draw_overlay(self, w: int, h: int) -> None:
        pt_map = {p["id"]: p for p in self._points}
        accent = QColor(ACCENT)

        # Selection highlights
        if self.selected_members:
            sel_mb_color = QColor(accent)
            sel_mb_color.setAlphaF(0.34)
            pen_mb = QPen(sel_mb_color, 9.0)
            pen_mb.setCapStyle(Qt.RoundCap)
            for m in self._members:
                if m["id"] not in self.selected_members:
                    continue
                a = pt_map.get(m.get("start_point"))
                b = pt_map.get(m.get("end_point"))
                if a and b:
                    self._canvas.addLine(self.sx(a["x"]), self.sy(a["y"]), self.sx(b["x"]), self.sy(b["y"]), pen_mb)

        if self.selected_nodes:
            sel_fill = QColor(accent)
            sel_fill.setAlphaF(0.18)
            pen_nd = QPen(accent, 2.2)
            for nid in self.selected_nodes:
                p = pt_map.get(nid)
                if p:
                    cx, cy = self.sx(p["x"]), self.sy(p["y"])
                    self._canvas.addEllipse(cx - 10.5, cy - 10.5, 21.0, 21.0, pen_nd, QBrush(sel_fill))

        # Smart guides & polar angle rays
        if self._smart_guides:
            guide_col = QColor(GUIDE_COLOR)
            pen_guide = QPen(guide_col, 1.35, Qt.DashLine)
            pen_anchor = QPen(guide_col, 2.0)
            brush_panel = QBrush(QColor(CANVAS_BG))
            tag_font = QFont()
            tag_font.setPixelSize(11)
            tag_font.setBold(True)

            for g in self._smart_guides:
                if g["axis"] == "v":
                    x = self.sx(g["val"])
                    self._canvas.addLine(x, 0, x, h, pen_guide)
                    for a in g["anchors"]:
                        ax, ay = self.sx(a["x"]), self.sy(a["y"])
                        self._canvas.addEllipse(ax - 5.5, ay - 5.5, 11.0, 11.0, pen_anchor, brush_panel)
                    ty = max(24.0, min(h - 54.0, self.sy(g["target"][1]) - 14.0))
                    self._draw_tag(f"X = {fmt_num(g['val'], 3)}", x + 7.0, ty, guide_col, tag_font)
                elif g["axis"] == "h":
                    y = self.sy(g["val"])
                    self._canvas.addLine(0, y, w, y, pen_guide)
                    for a in g["anchors"]:
                        ax, ay = self.sx(a["x"]), self.sy(a["y"])
                        self._canvas.addEllipse(ax - 5.5, ay - 5.5, 11.0, 11.0, pen_anchor, brush_panel)
                    tx = max(14.0, min(w - 86.0, self.sx(g["target"][0]) + 12.0))
                    self._draw_tag(f"Y = {fmt_num(g['val'], 3)}", tx, y - 7.0, guide_col, tag_font)
                elif g["axis"] == "angle":
                    ox, oy = g["origin"]
                    p2 = (ox + math.cos(g["angle_rad"]), oy + math.sin(g["angle_rad"]))
                    p_col = QColor(POLAR_LOCKED_COLOR if g["locked"] else POLAR_COLOR)
                    pen_ang = QPen(p_col, 1.6 if g["locked"] else 1.3, Qt.DashLine)
                    self._draw_infinite_line((ox, oy), p2, w, h, pen_ang)
                    self._canvas.addEllipse(self.sx(ox) - 5.5, self.sy(oy) - 5.5, 11.0, 11.0, pen_anchor, brush_panel)
                    if g["snapped_intersection"]:
                        inter_fill = QColor(POLAR_LOCKED_COLOR)
                        inter_fill.setAlphaF(0.18)
                        tx, ty = self.sx(g["target"][0]), self.sy(g["target"][1])
                        self._canvas.addEllipse(tx - 7.5, ty - 7.5, 15.0, 15.0, QPen(QColor(POLAR_LOCKED_COLOR), 2.0), QBrush(inter_fill))
                    lx = max(14.0, min(w - 120.0, self.sx(g["target"][0]) + 12.0))
                    ly = max(24.0, min(h - 44.0, self.sy(g["target"][1]) - 14.0))
                    self._draw_tag(f"{fmt_num(g['angle_deg'], 1)}° · L={fmt_num(g['length'], 2)}", lx, ly, p_col, tag_font)

        # Drag preview
        if self._drag_state and self._drag_state["moved"]:
            moving_ids = self._drag_state["moving_ids"]
            origins = self._drag_state["origins"]
            dx, dy = self._drag_state["dx"], self._drag_state["dy"]

            def moved_pos(nid: str):
                if nid in origins:
                    return origins[nid][0] + dx, origins[nid][1] + dy
                p = pt_map.get(nid)
                return (p["x"], p["y"]) if p else None

            pen_prev = QPen(accent, 2.5, Qt.DashLine)
            pen_prev.setCapStyle(Qt.RoundCap)
            for m in self._members:
                if m.get("start_point") not in moving_ids and m.get("end_point") not in moving_ids:
                    continue
                a, b = moved_pos(m["start_point"]), moved_pos(m["end_point"])
                if a and b:
                    self._canvas.addLine(self.sx(a[0]), self.sy(a[1]), self.sx(b[0]), self.sy(b[1]), pen_prev)
            for nid in moving_ids:
                pos = moved_pos(nid)
                if pos:
                    cx, cy = self.sx(pos[0]), self.sy(pos[1])
                    self._canvas.addEllipse(cx - 6.5, cy - 6.5, 13.0, 13.0, QPen(QColor(CANVAS_BG), 2.0), QBrush(accent))
            return

        # Window / Crossing box selection
        if self._box_select and self._box_select["moved"]:
            x1, y1, x2, y2 = self._box_select["x1"], self._box_select["y1"], self._box_select["x2"], self._box_select["y2"]
            is_window = x2 >= x1
            col = QColor(ACCENT if is_window else CROSSING_COLOR)
            fill = QColor(col)
            fill.setAlphaF(0.13)
            pen = QPen(col, 1.5, Qt.SolidLine if is_window else Qt.DashLine)
            self._canvas.addRect(min(x1, x2), min(y1, y2), abs(x2 - x1), abs(y2 - y1), pen, QBrush(fill))
            return

        if not self._pointer:
            return

        px, py = self.sx(self._pointer["wx"]), self.sy(self._pointer["wy"])

        # Active tool overlays (connect, angle, copy ghost, mirror ghost)
        if self.tool_mode:
            ttype = self.tool_mode.get("type")
            if ttype == "connect":
                start_pt = pt_map.get(self.tool_mode.get("from_id"))
                if start_pt:
                    pen = QPen(accent, 2.5, Qt.DashLine)
                    pen.setCapStyle(Qt.RoundCap)
                    self._canvas.addLine(self.sx(start_pt["x"]), self.sy(start_pt["y"]), px, py, pen)
            elif ttype == "angle":
                from_pt = pt_map.get(self.tool_mode.get("from_id"))
                if from_pt:
                    pen = QPen(QColor(POLAR_LOCKED_COLOR), 2.6, Qt.SolidLine)
                    pen.setCapStyle(Qt.RoundCap)
                    self._canvas.addLine(self.sx(from_pt["x"]), self.sy(from_pt["y"]), px, py, pen)
                    self._canvas.addEllipse(px - 5.0, py - 5.0, 10.0, 10.0, QPen(QColor(GUIDE_COLOR), 2.0), QBrush(QColor(CANVAS_BG)))
            elif ttype == "copy":
                dx = self._pointer["wx"] - self.tool_mode["base_x"]
                dy = self._pointer["wy"] - self.tool_mode["base_y"]
                self._draw_subgraph_ghost(self.tool_mode["subgraph"], lambda x, y: (x + dx, y + dy))
            elif ttype == "mirror":
                axis = self.get_mirror_axis(self.tool_mode, self._pointer)
                if axis:
                    p1, p2 = axis
                    pen_ax = QPen(QColor(GUIDE_COLOR), 2.0, Qt.DashDotLine)
                    self._draw_infinite_line(p1, p2, w, h, pen_ax)
                    self._draw_subgraph_ghost(
                        self.tool_mode["subgraph"],
                        lambda x, y: reflect_point(x, y, p1[0], p1[1], p2[0], p2[1]),
                    )

        # Snap cursor reticle
        if self._pointer.get("snap_node_id"):
            self._canvas.addEllipse(px - 10.0, py - 10.0, 20.0, 20.0, QPen(accent, 2.0), QBrush(Qt.NoBrush))
        else:
            cross_col = QColor(accent)
            cross_col.setAlphaF(0.65)
            self._canvas.addLine(px - 8.0, py, px + 8.0, py, QPen(cross_col, 1.0))
            self._canvas.addLine(px, py - 8.0, px, py + 8.0, QPen(cross_col, 1.0))
            ring_fill = QColor(accent)
            ring_fill.setAlphaF(0.18)
            self._canvas.addEllipse(px - 4.0, py - 4.0, 8.0, 8.0, QPen(accent, 1.5), QBrush(ring_fill))

    def get_mirror_axis(self, mode: dict, ptr: dict) -> tuple[tuple[float, float], tuple[float, float]] | None:
        ax_mode = mode.get("axis_mode")
        if ax_mode == "vertical":
            return (ptr["wx"], 0.0), (ptr["wx"], 1.0)
        if ax_mode == "horizontal":
            return (0.0, ptr["wy"]), (1.0, ptr["wy"])
        if ax_mode == "two_point" and mode.get("p1"):
            p1 = mode["p1"]
            if math.hypot(ptr["wx"] - p1[0], ptr["wy"] - p1[1]) < 1e-6:
                return None
            return p1, (ptr["wx"], ptr["wy"])
        return None

    def _draw_infinite_line(self, p1: tuple[float, float], p2: tuple[float, float], w: int, h: int, pen: QPen) -> None:
        x1, y1 = self.sx(p1[0]), self.sy(p1[1])
        x2, y2 = self.sx(p2[0]), self.sy(p2[1])
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy)
        if length < 1e-6:
            return
        span = math.hypot(w, h) * 2.0
        ux, uy = dx / length, dy / length
        self._canvas.addLine(x1 - ux * span, y1 - uy * span, x1 + ux * span, y1 + uy * span, pen)

    def _draw_subgraph_ghost(self, subgraph: dict, map_fn) -> None:
        mapped = {p["id"]: map_fn(p["x"], p["y"]) for p in subgraph.get("points", [])}
        ghost_mb = QColor(ACCENT)
        ghost_mb.setAlphaF(0.85)
        pen_mb = QPen(ghost_mb, 2.5, Qt.DashLine)
        pen_mb.setCapStyle(Qt.RoundCap)
        for m in subgraph.get("members", []):
            a = mapped.get(m.get("start_point"))
            b = mapped.get(m.get("end_point"))
            if a and b:
                self._canvas.addLine(self.sx(a[0]), self.sy(a[1]), self.sx(b[0]), self.sy(b[1]), pen_mb)
        ghost_nd = QColor(ACCENT)
        ghost_nd.setAlphaF(0.9)
        pen_nd = QPen(QColor(CANVAS_BG), 2.0)
        for pos in mapped.values():
            cx, cy = self.sx(pos[0]), self.sy(pos[1])
            self._canvas.addEllipse(cx - 5.5, cy - 5.5, 11.0, 11.0, pen_nd, QBrush(ghost_nd))

    def _draw_tag(self, text: str, x: float, y: float, color: QColor, font: QFont) -> None:
        path = QPainterPath()
        path.addText(x, y, font, text)
        item = QGraphicsPathItem(path)
        halo = QPen(QColor(CANVAS_BG), 3.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        item.setPen(halo)
        item.setBrush(QBrush(color))
        self._canvas.addItem(item)

    # ---- primitive scene item renderers ----------------------------------------
    def _draw_line(self, line, sx, sy) -> None:
        x1, y1, x2, y2 = sx(line.x1), sy(line.y1), sx(line.x2), sy(line.y2)
        pen = QPen(_color(line.role), line.width)
        pen.setCapStyle(Qt.RoundCap)
        if line.dash:
            pen.setStyle(Qt.DashLine)
        self._canvas.addLine(x1, y1, x2, y2, pen)
        if line.ref:
            self._lines.append((line.ref.kind, line.ref.id, x1, y1, x2, y2))

    def _draw_polygon(self, polygon, sx, sy) -> None:
        shape = QPolygonF([QPointF(sx(x), sy(y)) for x, y in polygon.points])
        color = _color(polygon.role)
        pen = QPen(color, polygon.width)
        pen.setJoinStyle(Qt.RoundJoin)
        self._canvas.addPolygon(shape, pen, QBrush(color) if polygon.fill else QBrush(Qt.NoBrush))

    def _draw_arrow(self, arrow, sx, sy) -> None:
        x1, y1, x2, y2 = sx(arrow.x1), sy(arrow.y1), sx(arrow.x2), sy(arrow.y2)
        length = math.hypot(x2 - x1, y2 - y1) or 1.0
        ux, uy = (x2 - x1) / length, (y2 - y1) / length
        head = min(13.0, length * 0.5)
        half = head * 0.42
        bx, by = x2 - ux * head, y2 - uy * head
        color = _color(arrow.role)
        pen = QPen(color, arrow.width)
        pen.setCapStyle(Qt.RoundCap)
        self._canvas.addLine(x1, y1, bx, by, pen)
        tip = QPolygonF([
            QPointF(x2, y2),
            QPointF(bx - uy * half, by + ux * half),
            QPointF(bx + uy * half, by - ux * half),
        ])
        self._canvas.addPolygon(tip, QPen(Qt.NoPen), QBrush(color))

    def _draw_dot(self, dot, sx, sy) -> None:
        x, y, r = sx(dot.x), sy(dot.y), dot.radius
        self._canvas.addEllipse(x - r, y - r, 2 * r, 2 * r, QPen(Qt.NoPen), QBrush(_color(dot.role)))
        if dot.ref:
            self._dots.append((dot.ref.kind, dot.ref.id, x, y, r, dot.x, dot.y))

    def _draw_label(self, label, sx, sy) -> None:
        font = QFont()
        font.setPixelSize(label.size)
        font.setBold(label.bold)
        probe = self._canvas.addSimpleText(label.text, font)
        box = probe.boundingRect()
        self._canvas.removeItem(probe)

        x = sx(label.x) + label.dx
        y = sy(label.y) + label.dy
        x -= {"start": 0.0, "middle": box.width() / 2, "end": box.width()}[label.anchor]

        path = QPainterPath()
        path.addText(x, y, font, label.text)
        item = QGraphicsPathItem(path)
        halo = QPen(QColor(CANVAS_BG), 4.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
        item.setPen(halo)
        item.setBrush(QBrush(_color(label.role)))
        self._canvas.addItem(item)
