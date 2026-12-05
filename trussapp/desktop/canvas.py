"""Canvas of the desktop app: CAD-like renderer of the shared `Scene`."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QGraphicsScene, QGraphicsView

from ..presentation.scene import Scene

INK = "#1c2230"
ROLE_COLORS = {
    "member": "#3b4252", "member_tension": "#d1431b", "member_compression": "#1d5fd1",
    "member_zero": "#8a93a3", "force_tension": "#d1431b", "force_compression": "#1d5fd1",
    "force_zero": "#8a93a3", "force_load": "#b4208a", "force_reaction": "#148a4a",
    "support": "#a26a00", "node": "#111827", "grid": "#e8ecf2", "grid_major": "#d2d9e4",
    "axis": "#98a2b3", "tick": "#667085", "label_member": "#667085",
    "label_tension": "#d1431b", "label_compression": "#1d5fd1", "label_zero": "#8a93a3",
    "label_load": "#b4208a", "label_reaction": "#148a4a",
}
SNAP_STEPS = [0.05, 0.1, 0.2, 0.25, 0.5, 1.0]
MAJOR_STEPS = [0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100, 200, 500, 1000]
CLICK_DOT = 14
CLICK_LINE = 9


def _color(role: str) -> QColor:
    return QColor(ROLE_COLORS.get(role, INK))


def _distance_to_segment(px, py, x1, y1, x2, y2) -> float:
    dx, dy = x2 - x1, y2 - y1
    length_sq = dx * dx + dy * dy
    t = 0.0 if length_sq == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / length_sq))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


def _snap_val(v: float, step: float) -> float:
    res = round(v / step) * step
    return 0.0 if abs(res) < 1e-9 else round(res, 6)


class SceneCanvas(QGraphicsView):
    selected = Signal(str, str)               # kind ("joint" | "member"), id
    pointer_moved = Signal(float, float)      # world x, y (snapped)
    zoom_changed = Signal(int)                # percentage
    context_requested = Signal(dict, object)  # hit dict, global QPoint
    connect_picked = Signal(str, float, float, object)  # from_id, wx, wy, snap_node_id

    def __init__(self, parent=None):
        super().__init__(parent)
        self._canvas = QGraphicsScene(self)
        self.setScene(self._canvas)
        self.setRenderHint(QPainter.Antialiasing)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setBackgroundBrush(QBrush(QColor("#ffffff")))
        self.setMouseTracking(True)
        self.setCursor(Qt.CrossCursor)

        self._scene: Scene | None = None
        self._dots: list = []   # (kind, id, sx, sy, r, wx, wy)
        self._lines: list = []  # (kind, id, x1, y1, x2, y2)

        # Camera state
        self._scale = 50.0
        self._base_scale = 50.0
        self._tx = 0.0
        self._ty = 0.0
        self._has_camera = False
        self._fixed_snap: float | None = None

        # Interaction state
        self._panning = False
        self._space_down = False
        self._pan_start = QPointF()
        self._pointer_world: tuple[float, float] | None = None
        self._snap_node_id: str | None = None
        self._connect_from: tuple[str, float, float] | None = None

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
            return self._fixed_snap
        for s in SNAP_STEPS:
            if s * self._scale >= 22:
                return s
        return 1.0

    def set_snap_step(self, step: float | None) -> None:
        self._fixed_snap = step
        self._redraw()

    def start_connect_mode(self, point_id: str, x: float, y: float) -> None:
        self._connect_from = (point_id, x, y)
        self._redraw()

    def cancel_connect_mode(self) -> None:
        if self._connect_from is not None:
            self._connect_from = None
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
        xmin, ymin, xmax, ymax = self._scene.bounds
        span_x = max(xmax - xmin, 1e-3)
        span_y = max(ymax - ymin, 1e-3)
        pad_x = 90 if self.is_overview() else 140
        pad_y = 70 if self.is_overview() else 80
        self._scale = max(1e-6, min((w - 2 * pad_x) / span_x, (h - 2 * pad_y) / span_y))
        self._base_scale = self._scale
        self._tx = w / 2 - (xmin + xmax) / 2 * self._scale
        self._ty = h / 2 + (ymin + ymax) / 2 * self._scale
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
        self._redraw()

    # ---- events ----------------------------------------------------------------
    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if not self._has_camera or not self.is_overview():
            self.fit_bounds()
        else:
            self._redraw()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key_Space and not event.isAutoRepeat():
            self._space_down = True
            self.setCursor(Qt.OpenHandCursor)
        super().keyPressEvent(event)

    def keyReleaseEvent(self, event) -> None:
        if event.key() == Qt.Key_Space:
            self._space_down = False
            if not self._panning:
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
        if event.button() == Qt.MiddleButton or (
            event.button() == Qt.LeftButton and (self._space_down or event.modifiers() & Qt.AltModifier)
        ):
            self._panning = True
            self._pan_start = pos
            self.setCursor(Qt.ClosedHandCursor)
            return

        if event.button() == Qt.RightButton:
            if self._connect_from is not None:
                self.cancel_connect_mode()
                return
            hit = self._hit_test(pos.x(), pos.y())
            self.context_requested.emit(hit, event.globalPosition().toPoint())
            return

        if event.button() == Qt.LeftButton:
            if self._connect_from is not None and self.is_overview():
                wx, wy, node_id = self._snap_pointer(pos.x(), pos.y())
                from_id = self._connect_from[0]
                self._connect_from = None
                self.connect_picked.emit(from_id, wx, wy, node_id)
                return
            hit = self._pick(pos.x(), pos.y())
            if hit:
                self.selected.emit(*hit)
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        pos = event.position()
        if self._panning:
            delta = pos - self._pan_start
            self._tx += delta.x()
            self._ty += delta.y()
            self._pan_start = pos
            self._redraw()
            return
        if self.is_overview():
            wx, wy, node_id = self._snap_pointer(pos.x(), pos.y())
            self._pointer_world = (wx, wy)
            self._snap_node_id = node_id
            self.pointer_moved.emit(wx, wy)
            self._redraw()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._panning:
            self._panning = False
            self.setCursor(Qt.OpenHandCursor if self._space_down else Qt.CrossCursor)
            return
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:
        if event.button() == Qt.LeftButton and not self._pick(event.position().x(), event.position().y()):
            self.fit_bounds()
            return
        super().mouseDoubleClickEvent(event)

    def leaveEvent(self, event) -> None:
        self._pointer_world = None
        self._snap_node_id = None
        self._redraw()
        super().leaveEvent(event)

    # ---- picking & snapping ----------------------------------------------------
    def _snap_pointer(self, mx: float, my: float) -> tuple[float, float, str | None]:
        for _, ref_id, cx, cy, _, wx, wy in self._dots:
            if math.hypot(mx - cx, my - cy) <= CLICK_DOT:
                return wx, wy, ref_id
        step = self.get_snap_step()
        return _snap_val(self.wx(mx), step), _snap_val(self.wy(my), step), None

    def _pick(self, x: float, y: float):
        best, best_d = None, CLICK_DOT
        for kind, ref_id, cx, cy, _, _, _ in self._dots:
            d = math.hypot(x - cx, y - cy)
            if d <= best_d:
                best, best_d = (kind, ref_id), d
        if best:
            return best
        best_d = CLICK_LINE
        for kind, ref_id, x1, y1, x2, y2 in self._lines:
            d = _distance_to_segment(x, y, x1, y1, x2, y2)
            if d <= best_d:
                best, best_d = (kind, ref_id), d
        return best

    def _hit_test(self, mx: float, my: float) -> dict:
        if not self.is_overview():
            return {"kind": "non_overview"}
        hit = self._pick(mx, my)
        if hit:
            return {"kind": hit[0], "id": hit[1]}
        wx, wy, _ = self._snap_pointer(mx, my)
        return {"kind": "empty", "x": wx, "y": wy}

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
            self._draw_overlay()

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
            while x <= xmax and n < 300:
                px = self.sx(x)
                self._canvas.addLine(px, 0, px, h, pen_minor)
                x += snap
                n += 1
            y = math.floor(ymin / snap) * snap
            n = 0
            while y <= ymax and n < 300:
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

        x = math.floor(xmin / major) * major
        n = 0
        while x <= xmax and n < 150:
            val = round(x, 6)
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
        while y <= ymax and n < 150:
            val = round(y, 6)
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

    def _draw_overlay(self) -> None:
        if not self._pointer_world:
            return
        px, py = self.sx(self._pointer_world[0]), self.sy(self._pointer_world[1])
        accent = QColor("#1d4ed8")

        if self._connect_from is not None:
            _, fx, fy = self._connect_from
            pen = QPen(accent, 2.5, Qt.DashLine)
            self._canvas.addLine(self.sx(fx), self.sy(fy), px, py, pen)

        if self._snap_node_id:
            self._canvas.addEllipse(px - 10, py - 10, 20, 20, QPen(accent, 2), QBrush(Qt.NoBrush))
        else:
            pen = QPen(accent, 1.2)
            self._canvas.addLine(px - 8, py, px + 8, py, pen)
            self._canvas.addLine(px, py - 8, px, py + 8, pen)
            self._canvas.addEllipse(px - 4, py - 4, 8, 8, QPen(accent, 1.5),
                                    QBrush(QColor(29, 78, 216, 40)))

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
        self._canvas.addPolygon(shape, QPen(color, polygon.width),
                                QBrush(color) if polygon.fill else QBrush(Qt.NoBrush))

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
        tip = QPolygonF([QPointF(x2, y2), QPointF(bx - uy * half, by + ux * half),
                         QPointF(bx + uy * half, by - ux * half)])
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
        text = self._canvas.addSimpleText(label.text, font)
        text.setBrush(QBrush(_color(label.role)))
        box = text.boundingRect()
        x, y = sx(label.x) + label.dx, sy(label.y) + label.dy
        x -= {"start": 0.0, "middle": box.width() / 2, "end": box.width()}[label.anchor]
        text.setPos(x, y - box.height() * 0.8)
