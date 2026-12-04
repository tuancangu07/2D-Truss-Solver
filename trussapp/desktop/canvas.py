"""Qt renderer of a presentation Scene.

The web page and this widget draw the same primitives (line, polygon, arrow, dot,
label), so both front ends show the same drawing. World coordinates have +y up;
sizes in pixels (line width, dot radius, label offset) do not depend on zoom.
Primitives with a `ref` are clickable (only present in the overview scene).
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QColor, QFont, QFontMetricsF, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from ..presentation.scene import Scene

# Same palette as the web page (style.css). A role such as "member_tension",
# "force_tension" or "label_tension" is looked up by its last part.
COLORS = {
    "member": "#3b4252", "tension": "#d1431b", "compression": "#1d5fd1", "zero": "#8a93a3",
    "load": "#b4208a", "reaction": "#148a4a", "support": "#a26a00", "node": "#111827",
    "grid": "#e8ecf2", "axis": "#98a2b3", "tick": "#667085",
}
INK = "#1c2230"
BACKGROUND = "#ffffff"
PADDING = {"overview": (95, 70)}  # (x, y) pixels kept free around the drawing
DEFAULT_PADDING = (150, 80)
HIT_JOINT = 14.0
HIT_MEMBER = 9.0
ARROW_HEAD = 13.0


def role_color(role: str) -> QColor:
    return QColor(COLORS.get(role.split("_", 1)[-1], INK))


def distance_to_segment(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    length_sq = dx * dx + dy * dy
    if length_sq < 1e-9:
        return math.hypot(px - x1, py - y1)
    t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / length_sq))
    return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))


class SceneCanvas(QWidget):
    selected = Signal(str, str)  # (kind: "joint" | "member", id)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(320, 320)
        self.setMouseTracking(True)
        self._scene: Scene | None = None
        self._scale, self._tx, self._ty = 1.0, 0.0, 0.0

    # ---- scene & camera ------------------------------------------------------------
    def set_scene(self, scene: Scene) -> None:
        self._scene = scene
        self._fit()
        self.update()

    def resizeEvent(self, event) -> None:
        self._fit()
        super().resizeEvent(event)

    def _fit(self) -> None:
        """Scale and centre the scene bounds inside the widget."""
        if self._scene is None:
            return
        xmin, ymin, xmax, ymax = self._scene.bounds
        span_x, span_y = max(xmax - xmin, 1e-3), max(ymax - ymin, 1e-3)
        pad_x, pad_y = PADDING.get(self._scene.mode, DEFAULT_PADDING)
        self._scale = max(1e-6, min((self.width() - 2 * pad_x) / span_x,
                                    (self.height() - 2 * pad_y) / span_y))
        self._tx = self.width() / 2 - (xmin + xmax) / 2 * self._scale
        self._ty = self.height() / 2 + (ymin + ymax) / 2 * self._scale

    def to_screen(self, x: float, y: float) -> QPointF:
        return QPointF(self._tx + x * self._scale, self._ty - y * self._scale)

    # ---- picking -------------------------------------------------------------------
    def target_at(self, pos: QPointF):
        """The clickable Ref under `pos` (joints win over members), or None."""
        if self._scene is None:
            return None
        joints, members = [], []
        for item in self._scene.items:
            ref = getattr(item, "ref", None)
            if ref is None:
                continue
            if item.type == "dot":
                c = self.to_screen(item.x, item.y)
                distance = math.hypot(pos.x() - c.x(), pos.y() - c.y())
                if distance <= HIT_JOINT:
                    joints.append((distance, ref))
            elif item.type == "line":
                a, b = self.to_screen(item.x1, item.y1), self.to_screen(item.x2, item.y2)
                distance = distance_to_segment(pos.x(), pos.y(), a.x(), a.y(), b.x(), b.y())
                if distance <= HIT_MEMBER:
                    members.append((distance, ref))
        pool = joints or members
        return min(pool, key=lambda candidate: candidate[0])[1] if pool else None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.LeftButton:
            ref = self.target_at(event.position())
            if ref is not None:
                self.selected.emit(ref.kind, ref.id)

    def mouseMoveEvent(self, event) -> None:
        clickable = self.target_at(event.position()) is not None
        self.setCursor(Qt.PointingHandCursor if clickable else Qt.ArrowCursor)

    # ---- painting ------------------------------------------------------------------
    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor(BACKGROUND))
        if self._scene is not None:
            for item in self._scene.items:
                getattr(self, f"_draw_{item.type}")(painter, item)

    @staticmethod
    def _pen(color: QColor, width: float, dash: bool = False) -> QPen:
        return QPen(color, width, Qt.DashLine if dash else Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)

    def _draw_line(self, p: QPainter, item) -> None:
        p.setPen(self._pen(role_color(item.role), item.width, item.dash))
        p.drawLine(self.to_screen(item.x1, item.y1), self.to_screen(item.x2, item.y2))

    def _draw_polygon(self, p: QPainter, item) -> None:
        color = role_color(item.role)
        p.setPen(self._pen(color, item.width))
        p.setBrush(color if item.fill else Qt.NoBrush)
        p.drawPolygon(QPolygonF([self.to_screen(x, y) for x, y in item.points]))

    def _draw_arrow(self, p: QPainter, item) -> None:
        tail, head = self.to_screen(item.x1, item.y1), self.to_screen(item.x2, item.y2)
        length = math.hypot(head.x() - tail.x(), head.y() - tail.y()) or 1.0
        ux, uy = (head.x() - tail.x()) / length, (head.y() - tail.y()) / length
        size = min(ARROW_HEAD, length * 0.5)
        half = size * 0.42
        base = QPointF(head.x() - ux * size, head.y() - uy * size)
        color = role_color(item.role)
        p.setPen(self._pen(color, item.width))
        p.drawLine(tail, base)
        p.setPen(Qt.NoPen)
        p.setBrush(color)
        p.drawPolygon(QPolygonF([head,
                                 QPointF(base.x() - uy * half, base.y() + ux * half),
                                 QPointF(base.x() + uy * half, base.y() - ux * half)]))

    def _draw_dot(self, p: QPainter, item) -> None:
        p.setPen(Qt.NoPen)
        p.setBrush(role_color(item.role))
        p.drawEllipse(self.to_screen(item.x, item.y), item.radius, item.radius)

    def _draw_label(self, p: QPainter, item) -> None:
        font = QFont(self.font())
        font.setPixelSize(item.size)
        font.setBold(item.bold)
        width = QFontMetricsF(font).horizontalAdvance(item.text)
        anchor = {"start": 0.0, "middle": width / 2, "end": width}[item.anchor]
        origin = self.to_screen(item.x, item.y)
        path = QPainterPath()
        path.addText(origin.x() + item.dx - anchor, origin.y() + item.dy, font, item.text)
        p.setBrush(Qt.NoBrush)
        p.setPen(self._pen(QColor(BACKGROUND), 4))  # halo keeps text readable over lines
        p.drawPath(path)
        p.setPen(Qt.NoPen)
        p.setBrush(role_color(item.role))
        p.drawPath(path)
