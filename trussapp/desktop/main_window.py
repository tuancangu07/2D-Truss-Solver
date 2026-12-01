from typing import Optional

from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QAction
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QSplitter,
    QLabel,
    QComboBox,
    QPushButton,
    QMessageBox,
    QStatusBar,
    QToolBar,
    QTableWidgetItem,
)

# Chỉnh sửa đường dẫn import theo đúng cấu trúc dự án của bạn:
from trussapp.desktop.canvas import TrussCanvas
from trussapp.desktop.editors import InputEditorsWidget
from trussapp.presentation.panels import ResultsPanelWidget
from trussapp.presentation.i18n import TRANSLATIONS
from trussapp.core.statics import solve_truss_statics


class TrussMainWindow(QMainWindow):
    """Cửa sổ điều khiển chính của ứng dụng 2D Truss Solver."""

    def __init__(self):
        super().__init__()
        self.current_lang = "vi"
        self.setWindowTitle(TRANSLATIONS["vi"]["app_title"])
        self.resize(1180, 740)

        # 1. Khởi tạo Thanh công cụ (Toolbar)
        self._create_toolbar()

        # 2. Bố cục trung tâm dạng Splitter (Chia đôi Trái - Phải)
        splitter = QSplitter(Qt.Horizontal)
        self.setCentralWidget(splitter)

        # ----- BÊN TRÁI: Vùng vẽ Canvas & Nhãn chế độ xem -----
        canvas_container = QWidget()
        cc_layout = QVBoxLayout(canvas_container)

        self.lbl_view_mode = QLabel(TRANSLATIONS["vi"]["mode_overview"])
        self.lbl_view_mode.setStyleSheet(
            "font-weight: bold; color: #1a73e8; font-size: 13px; padding: 4px;"
        )

        self.canvas = TrussCanvas()
        self.canvas.object_selected.connect(self._on_object_selected_on_canvas)

        self.btn_back = QPushButton(TRANSLATIONS["vi"]["btn_back_overview"])
        self.btn_back.setStyleSheet("font-weight: bold; padding: 6px;")
        self.btn_back.clicked.connect(self._back_to_overview)
        self.btn_back.hide()

        cc_layout.addWidget(self.lbl_view_mode)
        cc_layout.addWidget(self.canvas)
        cc_layout.addWidget(self.btn_back)
        splitter.addWidget(canvas_container)

        # ----- BÊN PHẢI: Bảng nhập dữ liệu & Bảng kết quả -----
        right_panel = QWidget()
        rp_layout = QVBoxLayout(right_panel)

        self.editors = InputEditorsWidget()
        self.editors.data_changed.connect(self.update_canvas_from_tables)

        self.results_panel = ResultsPanelWidget()

        self.btn_solve = QPushButton(TRANSLATIONS["vi"]["btn_solve"])
        self.btn_solve.setStyleSheet(
            "font-weight: bold; font-size: 14px; background-color: #2b78e4; "
            "color: white; height: 38px; border-radius: 4px;"
        )
        self.btn_solve.clicked.connect(self.solve_truss)

        rp_layout.addWidget(self.editors)
        rp_layout.addWidget(self.btn_solve)
        rp_layout.addWidget(self.results_panel)
        splitter.addWidget(right_panel)

        # Đặt kích thước phân chia ban đầu (Trái: 650px, Phải: 500px)
        splitter.setSizes([650, 500])

        # 3. Thanh trạng thái (StatusBar)
        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage(TRANSLATIONS["vi"]["status_ready"])

        # 4. Phím tắt Esc (Quay lại sơ đồ tổng thể)
        shortcut_esc = QAction(self)
        shortcut_esc.setShortcut(QKeySequence(Qt.Key_Escape))
        shortcut_esc.triggered.connect(self._back_to_overview)
        self.addAction(shortcut_esc)

        # 5. Nạp dữ liệu mẫu khi khởi chạy
        self._load_default_sample()

    def _create_toolbar(self):
        """Khởi tạo thanh công cụ phía trên ứng dụng."""
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        btn_sample = QAction("📂 " + TRANSLATIONS["vi"]["sample_btn"], self)
        btn_sample.triggered.connect(self._load_default_sample)
        toolbar.addAction(btn_sample)

        btn_clear = QAction("🗑️ " + TRANSLATIONS["vi"]["btn_clear"], self)
        btn_clear.triggered.connect(self._clear_all_data)
        toolbar.addAction(btn_clear)

        toolbar.addSeparator()

        btn_run = QAction("▶️ " + TRANSLATIONS["vi"]["btn_solve"], self)
        btn_run.triggered.connect(self.solve_truss)
        toolbar.addAction(btn_run)

        toolbar.addSeparator()

        lbl_lang = QLabel(" 🌐 Ngôn ngữ: ")
        toolbar.addWidget(lbl_lang)

        cmb_lang = QComboBox()
        cmb_lang.addItems(["Tiếng Việt (VN)", "English (EN)"])
        cmb_lang.currentIndexChanged.connect(self._change_language)
        toolbar.addWidget(cmb_lang)

    def _clear_all_data(self):
        """Xóa toàn bộ số liệu trên các bảng nhập."""
        self.editors.table_points.setRowCount(0)
        self.editors.table_materials.setRowCount(0)
        self.editors.table_members.setRowCount(0)
        self.editors.table_loads.setRowCount(0)
        self.editors.table_supports.setRowCount(0)
        self.editors.update_combo_boxes()
        self.update_canvas_from_tables()
        self.status_bar.showMessage(TRANSLATIONS[self.current_lang]["status_ready"])

    def _change_language(self, index: int):
        """Cập nhật giao diện khi chuyển đổi ngôn ngữ (Việt / Anh)."""
        self.current_lang = "vi" if index == 0 else "en"
        t = TRANSLATIONS[self.current_lang]

        self.setWindowTitle(t["app_title"])
        self.btn_back.setText(t["btn_back_overview"])
        self.btn_solve.setText(t["btn_solve"])
        self.results_panel.setTitle(t["panel_results"])

        if self.canvas.view_mode == "overview":
            self.lbl_view_mode.setText(t["mode_overview"])
        elif self.canvas.view_mode == "joint":
            self.lbl_view_mode.setText(t["mode_joint"] + f"({self.canvas.selected_target_id})")
        elif self.canvas.view_mode == "member":
            self.lbl_view_mode.setText(t["mode_member"] + f"({self.canvas.selected_target_id})")

        self.status_bar.showMessage(t["status_ready"])

    def _load_default_sample(self):
        """Nạp dữ liệu mô hình giàn tam giác đơn giản mẫu."""
        # 1. Vật liệu
        self.editors.table_materials.setRowCount(0)
        self.editors.table_materials.insertRow(0)
        self.editors.table_materials.setItem(0, 0, QTableWidgetItem("MAT1"))
        self.editors.table_materials.setItem(0, 1, QTableWidgetItem("Thép CT3"))
        self.editors.table_materials.setItem(0, 2, QTableWidgetItem("0.001"))
        self.editors.table_materials.setItem(0, 3, QTableWidgetItem("210.0"))
        self.editors.table_materials.setItem(0, 4, QTableWidgetItem("7850.0"))

        # 2. Các Nút P1(0,0), P2(4,0), P3(2,3)
        self.editors.table_points.setRowCount(0)
        pts = [("P1", "A", "0.0", "0.0"), ("P2", "B", "4.0", "0.0"), ("P3", "C", "2.0", "3.0")]
        for r, (p_id, name, x, y) in enumerate(pts):
            self.editors.table_points.insertRow(r)
            self.editors.table_points.setItem(r, 0, QTableWidgetItem(p_id))
            self.editors.table_points.setItem(r, 1, QTableWidgetItem(name))
            self.editors.table_points.setItem(r, 2, QTableWidgetItem(x))
            self.editors.table_points.setItem(r, 3, QTableWidgetItem(y))
        self.editors.update_combo_boxes()

        # 3. Các Thanh M1, M2, M3
        self.editors.table_members.setRowCount(0)
        mems = [
            ("M1", "AB", "P1", "P2", "MAT1"),
            ("M2", "BC", "P2", "P3", "MAT1"),
            ("M3", "CA", "P3", "P1", "MAT1"),
        ]
        for r, (m_id, name, s, e, mat) in enumerate(mems):
            self.editors.table_members.insertRow(r)
            self.editors.table_members.setItem(r, 0, QTableWidgetItem(m_id))
            self.editors.table_members.setItem(r, 1, QTableWidgetItem(name))
            self.editors.table_members.setItem(r, 2, QTableWidgetItem(s))
            self.editors.table_members.setItem(r, 3, QTableWidgetItem(e))
            self.editors.table_members.setItem(r, 4, QTableWidgetItem(mat))

        # 4. Tải trọng ngoài L1 tại P3
        self.editors.table_loads.setRowCount(0)
        self.editors.table_loads.insertRow(0)
        self.editors.table_loads.setItem(0, 0, QTableWidgetItem("L1"))
        self.editors.table_loads.setItem(0, 1, QTableWidgetItem("P3"))
        self.editors.table_loads.setItem(0, 2, QTableWidgetItem("0.0"))
        self.editors.table_loads.setItem(0, 3, QTableWidgetItem("-10000.0"))

        # 5. Gối tựa S1 tại P1 (Pin), S2 tại P2 (Roller Y)
        self.editors.table_supports.setRowCount(0)
        self.editors.table_supports.insertRow(0)
        self.editors.table_supports.setItem(0, 0, QTableWidgetItem("S1"))
        self.editors.table_supports.setItem(0, 1, QTableWidgetItem("P1"))
        self.editors.table_supports.setItem(0, 2, QTableWidgetItem("pin"))
        self.editors.table_supports.insertRow(1)
        self.editors.table_supports.setItem(1, 0, QTableWidgetItem("S2"))
        self.editors.table_supports.setItem(1, 1, QTableWidgetItem("P2"))
        self.editors.table_supports.setItem(1, 2, QTableWidgetItem("roller_y"))

        self.update_canvas_from_tables()

    def get_model_data_from_tables(self):
        """Thu thập dữ liệu mô hình từ các bảng trên giao diện."""
        points = {}
        for r in range(self.editors.table_points.rowCount()):
            item_id = self.editors.table_points.item(r, 0)
            item_name = self.editors.table_points.item(r, 1)
            item_x = self.editors.table_points.item(r, 2)
            item_y = self.editors.table_points.item(r, 3)
            if item_id and item_id.text().strip():
                try:
                    p_id = item_id.text().strip()
                    p_name = item_name.text().strip() if item_name else p_id
                    x = float(item_x.text()) if item_x else 0.0
                    y = float(item_y.text()) if item_y else 0.0
                    points[p_id] = (p_name, x, y)
                except ValueError:
                    pass

        materials = {}
        for r in range(self.editors.table_materials.rowCount()):
            item_id = self.editors.table_materials.item(r, 0)
            item_name = self.editors.table_materials.item(r, 1)
            item_a = self.editors.table_materials.item(r, 2)
            item_e = self.editors.table_materials.item(r, 3)
            item_den = self.editors.table_materials.item(r, 4)
            if item_id and item_id.text().strip():
                try:
                    mat_id = item_id.text().strip()
                    mat_name = item_name.text().strip() if item_name else mat_id
                    a = float(item_a.text()) if item_a else 0.001
                    e = float(item_e.text()) if item_e else 210.0
                    den = float(item_den.text()) if item_den else 7850.0
                    materials[mat_id] = (mat_name, a, e, den)
                except ValueError:
                    pass

        members = {}
        for r in range(self.editors.table_members.rowCount()):
            item_id = self.editors.table_members.item(r, 0)
            item_name = self.editors.table_members.item(r, 1)
            item_s = self.editors.table_members.item(r, 2)
            item_e = self.editors.table_members.item(r, 3)
            item_mat = self.editors.table_members.item(r, 4)
            if item_id and item_id.text().strip():
                m_id = item_id.text().strip()
                m_name = item_name.text().strip() if item_name else m_id
                s = item_s.text().strip() if item_s else ""
                e = item_e.text().strip() if item_e else ""
                mat = item_mat.text().strip() if item_mat else "MAT1"
                if s and e:
                    members[m_id] = (m_name, s, e, mat)

        loads = {}
        for r in range(self.editors.table_loads.rowCount()):
            item_id = self.editors.table_loads.item(r, 0)
            item_p = self.editors.table_loads.item(r, 1)
            item_fx = self.editors.table_loads.item(r, 2)
            item_fy = self.editors.table_loads.item(r, 3)
            if item_id and item_id.text().strip():
                try:
                    l_id = item_id.text().strip()
                    p_id = item_p.text().strip() if item_p else ""
                    fx = float(item_fx.text()) if item_fx else 0.0
                    fy = float(item_fy.text()) if item_fy else 0.0
                    if p_id:
                        loads[l_id] = (f"P_{l_id}", p_id, fx, fy)
                except ValueError:
                    pass

        supports = {}
        for r in range(self.editors.table_supports.rowCount()):
            item_id = self.editors.table_supports.item(r, 0)
            item_p = self.editors.table_supports.item(r, 1)
            item_type = self.editors.table_supports.item(r, 2)
            if item_id and item_id.text().strip():
                s_id = item_id.text().strip()
                p_id = item_p.text().strip() if item_p else ""
                stype = item_type.text().strip() if item_type else "pin"
                if p_id:
                    supports[s_id] = (f"S_{s_id}", p_id, stype)

        return points, members, materials, loads, supports

    def update_canvas_from_tables(self):
        """Cập nhật sơ đồ Canvas khi dữ liệu đầu vào thay đổi."""
        points, members, materials, loads, supports = self.get_model_data_from_tables()
        self.canvas.set_data(points, members, materials, loads, supports, self.canvas.results)

    def solve_truss(self):
        """Kích hoạt bộ giải tĩnh học và hiển thị kết quả."""
        points, members, materials, loads, supports = self.get_model_data_from_tables()
        reactions, forces, status_code = solve_truss_statics(points, members, materials, loads, supports)
        t = TRANSLATIONS[self.current_lang]

        if status_code != "solved":
            err_msg = t.get(f"status_{status_code}", t["status_invalid_input"])
            QMessageBox.warning(self, "Lỗi Phân tích Hệ Giàn", err_msg)
            self.status_bar.showMessage(err_msg)
            return

        results = {
            "reactions": reactions,
            "members": forces,
            "status": "solved",
        }
        self.canvas.set_data(points, members, materials, loads, supports, results)
        self.results_panel.display_results(reactions, forces)
        self.status_bar.showMessage(t["status_solved"])

    def _on_object_selected_on_canvas(self, obj_type: str, obj_id: str):
        """Chuyển chế độ xem khi click chọn Nút hoặc Thanh trên Canvas."""
        t = TRANSLATIONS[self.current_lang]
        if obj_type == "joint":
            self.canvas.set_view_mode("joint", obj_id)
            self.lbl_view_mode.setText(t["mode_joint"] + f"({obj_id})")
            self.btn_back.show()
        elif obj_type == "member":
            self.canvas.set_view_mode("member", obj_id)
            self.lbl_view_mode.setText(t["mode_member"] + f"({obj_id})")
            self.btn_back.show()

    def _back_to_overview(self):
        """Thoát chế độ xem chi tiết và quay lại sơ đồ tổng thể."""
        t = TRANSLATIONS[self.current_lang]
        self.canvas.set_view_mode("overview")
        self.lbl_view_mode.setText(t["mode_overview"])
        self.btn_back.hide()
