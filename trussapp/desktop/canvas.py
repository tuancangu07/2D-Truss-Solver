"""
Màn hình đồ họa Canvas hiển thị sơ đồ kết cấu hệ giàn 2D.
Tương tác trực tiếp với đối tượng TrussModel của core/domain.py.
"""

import math
from typing import Dict, Optional, Any
from PySide6.QtCore import Qt, QPointF, Signal
from PySide6.QtGui import QPainter, QPen, QBrush, QColor, QFont, QPolygonF
from PySide6.QtWidgets import QGraphicsView, QGraphicsScene

from trussapp.core.domain import TrussModel

class TrussCanvas(QGraphicsView):
    """Vùng vẽ đồ họa hỗ trợ 3 chế độ: Overview, Joint, Member."""
    object_selected = Signal(str, str) # (type: 'joint'/'member', id)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setViewportUpdateMode(QGraphicsView.FullViewportUpdate)

        self.view_mode = "overview"
        self.selected_target_id = None

        self.model = TrussModel()
        self.results = None

        self.scale_factor = 45.0
        self.offset_x = 120.0
        self.offset_y = 320.0

    def set_model_and_results(self, model: TrussModel, results: Optional[Dict[str, Any]] = None):
        """Nhận TrussModel từ core và kết quả giải để vẽ sơ đồ."""
        self.model = model
        self.results = results
        self.redraw()

    def set_view_mode(self, mode: str, target_id: Optional[str] = None):
        """Thay đổi chế độ hiển thị (overview / joint / member)."""
        self.view_mode = mode
        self.selected_target_id = target_id
        self.redraw()

    def redraw(self):
        """Vẽ lại toàn bộ khung cảnh đồ họa."""
        self.scene.clear()

        if self.view_mode == "joint" and self.selected_target_id:
            self._draw_isolated_joint(self.selected_target_id)
            return
        elif self.view_mode == "member" and self.selected_target_id:
            self._draw_isolated_member(self.selected_target_id)
            return

        self._draw_axes()

        # 1. Vẽ các thanh (Members)
        for m_id, mem in self.model.members.items():
            if mem.start_point in self.model.points and mem.end_point in self.model.points:
                p1 = self.model.points[mem.start_point]
                p2 = self.model.points[mem.end_point]

                sx1, sy1 = self.to_screen(p1.x, p1.y)
                sx2, sy2 = self.to_screen(p2.x, p2.y)

                pen = QPen(QColor(70, 70, 70), 3)
                if self.results and "members" in self.results:
                    N = self.results["members"].get(m_id, 0.0)
                    if N > 1e-3:
                        pen = QPen(QColor(220, 40, 40), 4) # Kéo (Đỏ)
                    elif N < -1e-3:
                        pen = QPen(QColor(30, 110, 230), 4) # Nén (Xanh)

                line = self.scene.addLine(sx1, sy1, sx2, sy2, pen)
                line.setToolTip(f"Thanh {mem.name} (Click để xem chi tiết)")

                mx, my = (sx1 + sx2) / 2, (sy1 + sy2) / 2
                t_m = self.scene.addText(mem.name, QFont("Arial", 9, QFont.Bold))
                t_m.setPos(mx - 10, my - 15)
                t_m.setDefaultTextColor(QColor(80, 80, 80))

        # 2. Vẽ gối tựa (Supports)
        for supp in self.model.supports.values():
            if supp.point in self.model.points:
                p = self.model.points[supp.point]
                sx, sy = self.to_screen(p.x, p.y)
                self._draw_support_icon(sx, sy, supp.type)

        # 3. Vẽ tải trọng ngoài (Loads)
        for load in self.model.loads.values():
            if load.point in self.model.points:
                p = self.model.points[load.point]
                sx, sy = self.to_screen(p.x, p.y)
                self._draw_arrow(sx, sy, load.Fx, load.Fy, QColor(220, 20, 20), f"{load.name} ({load.Fx:g},{load.Fy:g})N")

        # 4. Vẽ phản lực liên kết (Reactions)
        if self.results and "reactions" in self.results:
            for p_id, (rx, ry) in self.results["reactions"].items():
                if p_id in self.model.points:
                    p = self.model.points[p_id]
                    sx, sy = self.to_screen(p.x, p.y)
                    if abs(rx) > 1e-3 or abs(ry) > 1e-3:
                        self._draw_arrow(sx, sy, -rx, -ry, QColor(0, 150, 40), f"R ({rx:.1f}, {ry:.1f})N")

        # 5. Vẽ các nút (Points)
        for p_id, p in self.model.points.items():
            sx, sy = self.to_screen(p.x, p.y)
            node_item = self.scene.addEllipse(sx - 7, sy - 7, 14, 14, QPen(Qt.black, 2), QBrush(QColor(255, 195, 0)))
            node_item.setToolTip(f"Nút {p.name} (Click để tách nút)")

            t_p = self.scene.addText(p.name, QFont("Arial", 10, QFont.Bold))
            t_p.setPos(sx + 9, sy - 14)

    def mousePressEvent(self, event):
        """Bắt sự kiện click chọn đối tượng Nút hoặc Thanh trên Canvas."""
        pos = self.mapToScene(event.pos())
        for p_id, p in self.model.points.items():
            sx, sy = self.to_screen(p.x, p.y)
            if math.hypot(pos.x() - sx, pos.y() - sy) <= 12:
                self.object_selected.emit("joint", p_id)
                return

        for m_id, mem in self.model.members.items():
            if mem.start_point in self.model.points and mem.end_point in self.model.points:
                p1 = self.model.points[mem.start_point]
                p2 = self.model.points[mem.end_point]
                sx1, sy1 = self.to_screen(p1.x, p1.y)
                sx2, sy2 = self.to_screen(p2.x, p2.y)

                dist = self._dist_point_to_segment(pos.x(), pos.y(), sx1, sy1, sx2, sy2)
                if dist <= 6.0:
                    self.object_selected.emit("member", m_id)
                    return

        super().mousePressEvent(event)

    def _dist_point_to_segment(self, px, py, x1, y1, x2, y2):
        l2 = (x2 - x1)**2 + (y2 - y1)**2
        if l2 == 0:
            return math.hypot(px - x1, py - y1)
        t = max(0, min(1, ((px - x1)*(x2 - x1) + (py - y1)*(y2 - y1)) / l2))
        proj_x = x1 + t * (x2 - x1)
        proj_y = y1 + t * (y2 - y1)
        return math.hypot(px - proj_x, py - proj_y)

    def _draw_isolated_joint(self, joint_id: str):
        if joint_id not in self.model.points:
            return

        p = self.model.points[joint_id]
        cx, cy = 300.0, 220.0

        title = self.scene.addText(f"SƠ ĐỒ TÁCH NÚT: {p.name}", QFont("Arial", 13, QFont.Bold))
        title.setPos(cx - 90, cy - 170)

        self.scene.addEllipse(cx - 12, cy - 12, 24, 24, QPen(Qt.black, 2), QBrush(QColor(255, 195, 0)))

        sum_fx, sum_fy = 0.0, 0.0

        for m_id, mem in self.model.members.items():
            other_id = None
            if mem.start_point == joint_id:
                other_id = mem.end_point
            elif mem.end_point == joint_id:
                other_id = mem.start_point

            if other_id and other_id in self.model.points:
                op = self.model.points[other_id]
                dx, dy = op.x - p.x, op.y - p.y
                angle = math.atan2(dy, dx)

                N = self.results["members"].get(m_id, 0.0) if self.results else 0.0
                sum_fx += N * math.cos(angle)
                sum_fy += N * math.sin(angle)

                length = 90.0
                ex = cx + length * math.cos(angle)
                ey = cy - length * math.sin(angle)

                pen = QPen(QColor(220, 30, 30) if N >= 0 else QColor(30, 110, 230), 3)
                self.scene.addLine(cx, cy, ex, ey, pen)

                state_lbl = f"(Kéo)" if N > 0 else (f"(Nén)" if N < 0 else "")
                lbl = self.scene.addText(f"N_{mem.name} = {N:.1f} N {state_lbl}", QFont("Arial", 9, QFont.Bold))
                lbl.setPos(ex + (10 if math.cos(angle)>=0 else -120), ey - 10)

        for load in self.model.loads.values():
            if load.point == joint_id:
                sum_fx += load.Fx
                sum_fy += load.Fy
                self._draw_arrow(cx, cy, load.Fx, load.Fy, QColor(220, 20, 20), f"{load.name} ({load.Fx:g},{load.Fy:g})N")

        if self.results and "reactions" in self.results and joint_id in self.results["reactions"]:
            rx, ry = self.results["reactions"][joint_id]
            sum_fx += rx
            sum_fy += ry
            if abs(rx) > 1e-3 or abs(ry) > 1e-3:
                self._draw_arrow(cx, cy, -rx, -ry, QColor(0, 150, 40), f"Phản lực R ({rx:.1f}, {ry:.1f})N")

        eq_text = self.scene.addText(f"Kiểm tra Cân bằng: ∑Fx = {sum_fx:.2f} N | ∑Fy = {sum_fy:.2f} N", QFont("Arial", 10, QFont.Bold))
        eq_text.setPos(cx - 150, cy + 140)
        eq_text.setDefaultTextColor(QColor(0, 120, 0) if abs(sum_fx)<1.0 and abs(sum_fy)<1.0 else QColor(200, 0, 0))

    def _draw_isolated_member(self, member_id: str):
        if member_id not in self.model.members:
            return

        mem = self.model.members[member_id]
        if mem.start_point not in self.model.points or mem.end_point not in self.model.points:
            return

        p1 = self.model.points[mem.start_point]
        p2 = self.model.points[mem.end_point]

        L = math.hypot(p2.x - p1.x, p2.y - p1.y)
        angle_deg = math.degrees(math.atan2(p2.y - p1.y, p2.x - p1.x))

        N = self.results["members"].get(member_id, 0.0) if self.results else 0.0

        mat_name, A, E, density = "Mặc định", 0.001, 210.0, 7850.0
        if mem.material in self.model.materials:
            mat = self.model.materials[mem.material]
            mat_name, A, E, density = mat.name, mat.A, mat.E, mat.density

        sigma = (N / A) / 1e6 if A > 0 else 0.0

        cx, cy = 300.0, 200.0
        title = self.scene.addText(f"CHI TIẾT THANH: {mem.name} (Nối {p1.name} - {p2.name})", QFont("Arial", 13, QFont.Bold))
        title.setPos(cx - 140, cy - 140)

        pen_color = QColor(220, 30, 30) if N >= 0 else QColor(30, 110, 230)
        self.scene.addLine(cx - 120, cy, cx + 120, cy, QPen(pen_color, 8))
        self.scene.addEllipse(cx - 128, cy - 8, 16, 16, QPen(Qt.black, 2), QBrush(QColor(255, 195, 0)))
        self.scene.addEllipse(cx + 112, cy - 8, 16, 16, QPen(Qt.black, 2), QBrush(QColor(255, 195, 0)))

        t1 = self.scene.addText(f"Nút {p1.name}", QFont("Arial", 9, QFont.Bold))
        t1.setPos(cx - 140, cy + 15)
        t2 = self.scene.addText(f"Nút {p2.name}", QFont("Arial", 9, QFont.Bold))
        t2.setPos(cx + 100, cy + 15)

        info_text = (
            f"• Chiều dài L: {L:.3f} m\n"
            f"• Góc nghiêng θ: {angle_deg:.2f}°\n"
            f"• Vật liệu: {mat_name} (A = {A*1e4:.2f} cm², E = {E:g} GPa)\n"
            f"• Ứng lực dọc N: {N:.2f} N ({'Kéo (+)' if N>0 else ('Nén (-)' if N<0 else 'Thanh 0')})\n"
            f"• Ứng suất pháp σ: {sigma:.2f} MPa"
        )
        t_info = self.scene.addText(info_text, QFont("Arial", 10))
        t_info.setPos(cx - 130, cy + 55)

    def _draw_axes(self):
        pen = QPen(QColor(210, 210, 210), 1, Qt.DashLine)
        self.scene.addLine(-50, self.offset_y, 700, self.offset_y, pen)
        self.scene.addLine(self.offset_x, -50, self.offset_x, 600, pen)

    def _draw_support_icon(self, sx, sy, s_type):
        pen = QPen(Qt.black, 2)
        if s_type == "pin":
            poly = QPolygonF([QPointF(sx, sy), QPointF(sx - 10, sy + 15), QPointF(sx + 10, sy + 15)])
            self.scene.addPolygon(poly, pen, QBrush(QColor(160, 160, 160)))
        elif s_type == "roller_y":
            poly = QPolygonF([QPointF(sx, sy), QPointF(sx - 10, sy + 12), QPointF(sx + 10, sy + 12)])
            self.scene.addPolygon(poly, pen, QBrush(QColor(200, 200, 200)))
            self.scene.addEllipse(sx - 8, sy + 13, 6, 6, pen)
            self.scene.addEllipse(sx + 2, sy + 13, 6, 6, pen)
        elif s_type == "roller_x":
            poly = QPolygonF([QPointF(sx, sy), QPointF(sx - 12, sy - 10), QPointF(sx - 12, sy + 10)])
            self.scene.addPolygon(poly, pen, QBrush(QColor(200, 200, 200)))
            self.scene.addEllipse(sx - 18, sy - 8, 6, 6, pen)
            self.scene.addEllipse(sx - 18, sy + 2, 6, 6, pen)

    def _draw_arrow(self, sx, sy, fx, fy, color, text):
        if abs(fx) < 1e-3 and abs(fy) < 1e-3:
            return
        angle = math.atan2(fy, fx)
        length = 55.0
        ex = sx + length * math.cos(angle)
        ey = sy - length * math.sin(angle)

        pen = QPen(color, 2.5)
        self.scene.addLine(sx, sy, ex, ey, pen)
        lbl = self.scene.addText(text, QFont("Arial", 8, QFont.Bold))
        lbl.setPos(ex + (5 if math.cos(angle)>=0 else -80), ey - 5)

    def to_screen(self, x, y):
        return self.offset_x + x * self.scale_factor, self.offset_y - y * self.scale_factor
