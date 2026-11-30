import math
from typing import Optional
from PySide6.QtCore import Qt, QPointF, Signal
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene

class TrussCanvas(QGraphicsView):
    """Vùng vẽ hiển thị sơ đồ tổng thể hệ giàn hoặc sơ đồ tách nút/thanh."""
    object_selected = Signal(str, str)  # (type: 'joint'/'member', id)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)
        self.view_mode = "overview"
        self.selected_target = None
        
        self.points = {}
        self.members = {}
        self.loads = {}
        self.supports = {}
        self.results = None 

        self.scale_factor = 40.0
        self.offset_x = 100.0
        self.offset_y = 300.0

    def set_data(self, points, members, loads, supports, results=None):
        self.points = points
        self.members = members
        self.loads = loads
        self.supports = supports
        self.results = results
        self.redraw()

    def set_view_mode(self, mode: str, target: Optional[str] = None):
        self.view_mode = mode
        self.selected_target = target
        self.redraw()

    def redraw(self):
        self.scene.clear()
        if self.view_mode == "joint" and self.selected_target:
            self._draw_isolated_joint(self.selected_target)
            return

        self._draw_axes()

        for m_id, (m_name, p1_id, p2_id) in self.members.items():
            if p1_id in self.points and p2_id in self.points:
                _, x1, y1 = self.points[p1_id]
                _, x2, y2 = self.points[p2_id]
                sx1, sy1 = self.to_screen(x1, y1)
                sx2, sy2 = self.to_screen(x2, y2)
                
                pen = QPen(QColor(60, 60, 60), 3)
                if self.results and "members" in self.results:
                    N = self.results["members"].get(m_id, 0.0)
                    if N > 1e-3:
                        pen = QPen(QColor(220, 50, 50), 4)
                    elif N < -1e-3:
                        pen = QPen(QColor(30, 100, 220), 4)
                
                line = self.scene.addLine(sx1, sy1, sx2, sy2, pen)
                line.setToolTip(f"Thanh {m_name}")
                
                mx, my = (sx1 + sx2) / 2, (sy1 + sy2) / 2
                text = self.scene.addText(m_name, QFont("Arial", 9, QFont.Bold))
                text.setPos(mx - 10, my - 15)
                text.setDefaultTextColor(QColor(80, 80, 80))

        for s_id, (s_name, p_id, s_type) in self.supports.items():
            if p_id in self.points:
                _, px, py = self.points[p_id]
                sx, sy = self.to_screen(px, py)
                self._draw_support_icon(sx, sy, s_type)

        for l_id, (l_name, p_id, fx, fy) in self.loads.items():
            if p_id in self.points:
                _, px, py = self.points[p_id]
                sx, sy = self.to_screen(px, py)
                self._draw_arrow(sx, sy, fx, fy, QColor(200, 30, 30), f"{l_name} ({fx},{fy})N")

        if self.results and "reactions" in self.results:
            for p_id, (rx, ry) in self.results["reactions"].items():
                if p_id in self.points:
                    _, px, py = self.points[p_id]
                    sx, sy = self.to_screen(px, py)
                    if abs(rx) > 1e-3 or abs(ry) > 1e-3:
                        self._draw_arrow(sx, sy, -rx, -ry, QColor(0, 150, 0), f"R ({rx:.1f}, {ry:.1f})N")

        for p_id, (p_name, px, py) in self.points.items():
            sx, sy = self.to_screen(px, py)
            self.scene.addEllipse(sx - 6, sy - 6, 12, 12, QPen(Qt.black, 2), QBrush(QColor(255, 200, 0)))
            text = self.scene.addText(p_name, QFont("Arial", 10, QFont.Bold))
            text.setPos(sx + 8, sy - 12)

    def _draw_isolated_joint(self, joint_id: str):
        if joint_id not in self.points:
            return
        p_name, px, py = self.points[joint_id]
        cx, cy = 250.0, 200.0
        self.scene.addEllipse(cx - 10, cy - 10, 20, 20, QPen(Qt.black, 2), QBrush(QColor(255, 180, 0)))
        t = self.scene.addText(f"NÚT {p_name} (TÁCH NÚT)", QFont("Arial", 12, QFont.Bold))
        t.setPos(cx - 60, cy - 160)

        for m_id, (m_name, p1_id, p2_id) in self.members.items():
            other_id = p2_id if p1_id == joint_id else (p1_id if p2_id == joint_id else None)
            if other_id and other_id in self.points:
                _, ox, oy = self.points[other_id]
                angle = math.atan2(oy - py, ox - px)
                N = self.results["members"].get(m_id, 0.0) if self.results else 0.0
                length = 70.0
                ex = cx + length * math.cos(angle)
                ey = cy - length * math.sin(angle)
                pen = QPen(QColor(200, 0, 0) if N >= 0 else QColor(0, 80, 200), 3)
                self.scene.addLine(cx, cy, ex, ey, pen)
                lbl = self.scene.addText(f"N_{m_name} = {N:.1f} N", QFont("Arial", 9, QFont.Bold))
                lbl.setPos(ex + 5, ey - 10)

    def _draw_axes(self):
        pen = QPen(QColor(180, 180, 180), 1, Qt.DashLine)
        self.scene.addLine(0, self.offset_y, 600, self.offset_y, pen)
        self.scene.addLine(self.offset_x, 0, self.offset_x, 500, pen)

    def _draw_support_icon(self, sx, sy, s_type):
        pen = QPen(Qt.black, 2)
        if s_type == "pin":
            poly = QPolygonF([QPointF(sx, sy), QPointF(sx - 10, sy + 15), QPointF(sx + 10, sy + 15)])
            self.scene.addPolygon(poly, pen, QBrush(QColor(150, 150, 150)))
        elif s_type == "roller_y":
            poly = QPolygonF([QPointF(sx, sy), QPointF(sx - 10, sy + 12), QPointF(sx + 10, sy + 12)])
            self.scene.addPolygon(poly, pen, QBrush(QColor(200, 200, 200)))
            self.scene.addEllipse(sx - 8, sy + 13, 6, 6, pen)
            self.scene.addEllipse(sx + 2, sy + 13, 6, 6, pen)
        elif s_type == "roller_x":
            poly = QPolygonF([QPointF(sx, sy), QPointF(sx - 12, sy - 10), QPointF(sx - 12, sy + 10)])
            self.scene.addPolygon(poly, pen, QBrush(QColor(200, 200, 200)))

    def _draw_arrow(self, sx, sy, fx, fy, color, text):
        if abs(fx) < 1e-3 and abs(fy) < 1e-3:
            return
        angle = math.atan2(fy, fx)
        length = 50.0
        ex = sx + length * math.cos(angle)
        ey = sy - length * math.sin(angle)
        pen = QPen(color, 2.5)
        self.scene.addLine(sx, sy, ex, ey, pen)
        lbl = self.scene.addText(text, QFont("Arial", 8, QFont.Bold))
        lbl.setPos(ex, ey)

    def to_screen(self, x, y):
        return self.offset_x + x * self.scale_factor, self.offset_y - y * self.scale_factor
