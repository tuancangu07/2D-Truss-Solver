"""Qt renderer of the renderer-independent `Scene` (line, polygon, arrow, dot, label).

The canvas knows nothing about trusses: it fits the scene bounds into the widget,
draws the primitives and reports clicks on primitives that carry a `ref`.
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QFontMetricsF, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from ..presentation.scene import Scene

COLORS = {
    "member": "#3a3a3a", "node": "#222222", "support": "#555555",
    "tension": "#d62828", "compression": "#1d5fd1", "zero": "#8a8a8a",
    "load": "#e07a00", "reaction": "#168a3c",
    "grid": "#e6e6e6", "axis": "#9a9a9a", "tick": "#8a8a8a",
}
_PREFIXES = ("member_", "force_", "label_")
CLICK_TOLERANCE = 7.0  # pixels


def role_color(role: str) -> QColor:
    for prefix in _PREFIXES:
        if role.startswith(prefix):
            role = role[len(prefix):]
            break
    return QColor(COLORS.get(role, COLORS["member"]))


def distance_to_segment(p: QPointF, a: QPointF, b: QPointF) -> float:
    dx, dy = b.x() - a.x(), b.y() - a.y()
    length2 = dx * dx + dy * dy
    t = 0.0 if length2 == 0 else max(0.0, min(1.0, ((p.x() - a.x()) * dx + (p.y() - a.y()) * dy) / length2))
    return math.hypot(p.x() - (a.x() + t * dx), p.y() - (a.y() + t * dy))


class SceneCanvas(QWidget):
    clicked = Signal(str, str)  # (kind: "joint" | "member", id)
    MARGIN = 36

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scene: Scene | None = None
        self.setMouseTracking(True)
        self.setMinimumSize(420, 320)

    def set_scene(self, scene: Scene) -> None:
        self._scene = scene
        self.update()

    # ---- geometry ---------------------------------------------------------
    def _projector(self):
        xmin, ymin, xmax, ymax = self._scene.bounds
        w = max(self.width() - 2 * self.MARGIN, 1)
        h = max(self.height() - 2 * self.MARGIN, 1)
        bw, bh = max(xmax - xmin, 1e-9), max(ymax - ymin, 1e-9)
        s = min(w / bw, h / bh)
        ox = self.MARGIN + (w - bw * s) / 2
        oy = self.MARGIN + (h + bh * s) / 2  # screen y of ymin
        return lambda x, y: QPointF(ox + (x - xmin) * s, oy - (y - ymin) * s)

    # ---- painting ---------------------------------------------------------
    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.fillRect(self.rect(), QColor("white"))
        if self._scene is not None:
            project = self._projector()
            draw = {"line": self._line, "polygon": self._polygon, "arrow": self._arrow,
                    "dot": self._dot, "label": self._label}
            for item in self._scene.items:
                draw[item.type](painter, project, item)
        painter.end()

    @staticmethod
    def _pen(role: str, width: float, dash: bool = False) -> QPen:
        pen = QPen(role_color(role), width)
        pen.setCapStyle(Qt.RoundCap)
        if dash:
            pen.setStyle(Qt.DashLine)
        return pen

    def _line(self, painter, project, item):
        painter.setPen(self._pen(item.role, item.width, item.dash))
        painter.drawLine(project(item.x1, item.y1), project(item.x2, item.y2))

    def _polygon(self, painter, project, item):
        color = role_color(item.role)
        painter.setPen(self._pen(item.role, item.width))
        painter.setBrush(QBrush(color) if item.fill else Qt.NoBrush)
        painter.drawPolygon(QPolygonF([project(x, y) for x, y in item.points]))

    def _arrow(self, painter, project, item):
        tail, head = project(item.x1, item.y1), project(item.x2, item.y2)
        painter.setPen(self._pen(item.role, item.width))
        painter.drawLine(tail, head)
        angle = math.atan2(head.y() - tail.y(), head.x() - tail.x())
        size = 9 + item.width * 1.5
        wing = [QPointF(head.x() - size * math.cos(angle + s * 0.45),
                        head.y() - size * math.sin(angle + s * 0.45)) for s in (1, -1)]
        painter.setBrush(QBrush(role_color(item.role)))
        painter.drawPolygon(QPolygonF([head, *wing]))

    def _dot(self, painter, project, item):
        painter.setPen(QPen(QColor("black"), 1.5))
        painter.setBrush(QBrush(QColor("#ffc300") if item.role == "node" else role_color(item.role)))
        painter.drawEllipse(project(item.x, item.y), item.radius, item.radius)

    def _label(self, painter, project, item):
        font = QFont()
        font.setPixelSize(item.size)
        font.setBold(item.bold)
        painter.setFont(font)
        painter.setPen(role_color(item.role))
        width = QFontMetricsF(font).horizontalAdvance(item.text)
        p = project(item.x, item.y) + QPointF(item.dx, item.dy)
        left = {"start": p.x(), "middle": p.x() - width / 2, "end": p.x() - width}[item.anchor]
        painter.drawText(QPointF(left, p.y()), item.text)

    # ---- picking ----------------------------------------------------------
    def _hit(self, pos: QPointF):
        """Joints win over members; only primitives with a `ref` are clickable."""
        if self._scene is None:
            return None
        project = self._projector()
        for item in self._scene.items:
            if item.type == "dot" and item.ref is not None:
                c = project(item.x, item.y)
                if math.hypot(pos.x() - c.x(), pos.y() - c.y()) <= item.radius + CLICK_TOLERANCE:
                    return item.ref
        for item in self._scene.items:
            if item.type == "line" and item.ref is not None:
                a, b = project(item.x1, item.y1), project(item.x2, item.y2)
                if distance_to_segment(pos, a, b) <= max(item.width, CLICK_TOLERANCE):
                    return item.ref
        return None

    def mouseMoveEvent(self, event):
        self.setCursor(Qt.PointingHandCursor if self._hit(event.position()) else Qt.ArrowCursor)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            ref = self._hit(event.position())
            if ref is not None:
                self.clicked.emit(ref.kind, ref.id)
