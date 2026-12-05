"""Canvas of the desktop app: a thin renderer of the shared `Scene` (see presentation/scene.py).

The scene is in world coordinates (y up); sizes of lines, dots and labels are in pixels.
Items that carry a `ref` (joints and members of the overview) can be clicked.
"""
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
    "support": "#a26a00", "node": "#111827", "grid": "#e8ecf2", "axis": "#98a2b3",
    "tick": "#667085", "label_member": "#667085", "label_tension": "#d1431b",
    "label_compression": "#1d5fd1", "label_zero": "#8a93a3", "label_load": "#b4208a",
    "label_reaction": "#148a4a",
}
PADDING = 40  # px around the drawing
CLICK_DOT = 14  # px, pick radius of a joint
CLICK_LINE = 8  # px, pick distance of a member


def _color(role: str) -> QColor:
    return QColor(ROLE_COLORS.get(role, INK))


def _distance_to_segment(px, py, x1, y1, x2, y2) -> float:
    dx, dy = x2 - x1, y2 - y1
    length_sq = dx * dx + dy * dy
    t = 0.0 if length_sq == 0 else max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / length_sq))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


class SceneCanvas(QGraphicsView):
    selected = Signal(str, str)  # kind ("joint" | "member"), id

    def __init__(self, parent=None):
        super().__init__(parent)
        self._canvas = QGraphicsScene(self)
        self.setScene(self._canvas)
        self.setRenderHint(QPainter.Antialiasing)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setBackgroundBrush(QBrush(QColor("#ffffff")))
        self._scene: Scene | None = None
        self._dots: list = []  # (kind, id, x, y, radius) in pixels
        self._lines: list = []  # (kind, id, x1, y1, x2, y2) in pixels

    def show_scene(self, scene: Scene) -> None:
        self._scene = scene
        self._redraw()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._redraw()

    # ---- picking ---------------------------------------------------------------
    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            pos = self.mapToScene(event.position().toPoint())
            hit = self._pick(pos.x(), pos.y())
            if hit:
                self.selected.emit(*hit)
                return
        super().mousePressEvent(event)

    def _pick(self, x: float, y: float):
        best, best_d = None, CLICK_DOT
        for kind, ref_id, cx, cy, _ in self._dots:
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

    # ---- drawing -----------------------------------------------------------------
    def _redraw(self) -> None:
        self._canvas.clear()
        self._dots, self._lines = [], []
        width, height = max(self.viewport().width(), 1), max(self.viewport().height(), 1)
        self._canvas.setSceneRect(0, 0, width, height)
        if self._scene is None:
            return
        xmin, ymin, xmax, ymax = self._scene.bounds
        scale = max(1e-6, min((width - 2 * PADDING) / max(xmax - xmin, 1e-9),
                              (height - 2 * PADDING) / max(ymax - ymin, 1e-9)))
        ox = width / 2 - (xmin + xmax) / 2 * scale
        oy = height / 2 + (ymin + ymax) / 2 * scale

        def sx(x: float) -> float:
            return ox + x * scale

        def sy(y: float) -> float:
            return oy - y * scale

        for item in self._scene.items:
            getattr(self, f"_draw_{item.type}")(item, sx, sy)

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
            self._dots.append((dot.ref.kind, dot.ref.id, x, y, r))

    def _draw_label(self, label, sx, sy) -> None:
        font = QFont()
        font.setPixelSize(label.size)
        font.setBold(label.bold)
        text = self._canvas.addSimpleText(label.text, font)
        text.setBrush(QBrush(_color(label.role)))
        box = text.boundingRect()
        x, y = sx(label.x) + label.dx, sy(label.y) + label.dy
        x -= {"start": 0.0, "middle": box.width() / 2, "end": box.width()}[label.anchor]
        text.setPos(x, y - box.height() * 0.8)  # SVG y is the baseline
