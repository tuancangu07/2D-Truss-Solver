"""
Cửa sổ chính của ứng dụng Desktop.
Tương tác trực tiếp với core.statics.solve_statics và core.validation.validate_truss.
"""
import json
from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QAction
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QSplitter, QLabel, QComboBox,
    QPushButton, QMessageBox, QStatusBar, QToolBar, QTableWidgetItem,
    QFileDialog
)

from trussapp.core.domain import TrussModel, Point, Member, Material, Load, Support
from trussapp.core.statics import solve_statics
from trussapp.desktop.canvas import TrussCanvas
from trussapp.desktop.editors import InputEditorsWidget
from trussapp.presentation.panels import ResultsPanelWidget
from trussapp.presentation.i18n import TRANSLATIONS


class TrussMainWindow(QMainWindow):
    """Cửa sổ ứng dụng chính kết nối giao diện PySide6 với lõi tính toán tĩnh học."""

    def __init__(self):
        super().__init__()
        self.current_lang = "vi"
        self.setWindowTitle(TRANSLATIONS["vi"]["app_title"])
        self.resize(1180, 740)

        self._create_toolbar()

        splitter = QSplitter(Qt.Horizontal)
        self.setCentralWidget(splitter)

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
        splitter.setSizes([650, 500])

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        self.status_bar.showMessage(TRANSLATIONS["vi"]["status_ready"])

        shortcut_esc = QAction(self)
        shortcut_esc.setShortcut(QKeySequence(Qt.Key_Escape))
        shortcut_esc.triggered.connect(self._back_to_overview)
        self.addAction(shortcut_esc)

        self._load_default_sample()

    def _create_toolbar(self):
        toolbar = QToolBar("Main Toolbar")
        toolbar.setMovable(False)
        self.addToolBar(toolbar)

        btn_sample = QAction("📂 " + TRANSLATIONS["vi"]["sample_btn"], self)
        btn_sample.triggered.connect(self._load_default_sample)
        toolbar.addAction(btn_sample)

        btn_open = QAction("📖 " + TRANSLATIONS["vi"]["open_btn"], self)
        btn_open.triggered.connect(self._open_json_file)
        toolbar.addAction(btn_open)

        btn_save = QAction("💾 " + TRANSLATIONS["vi"]["save_btn"], self)
        btn_save.triggered.connect(self._save_json_file)
        toolbar.addAction(btn_save)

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
        self.editors.table_points.setRowCount(0)
        self.editors.table_materials.setRowCount(0)
        self.editors.table_members.setRowCount(0)
        self.editors.table_loads.setRowCount(0)
        self.editors.table_supports.setRowCount(0)
        self.editors.update_combo_boxes()
        self.update_canvas_from_tables()
        self.status_bar.showMessage(TRANSLATIONS[self.current_lang]["status_ready"])

    def _change_language(self, index: int):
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

    def build_truss_model_from_tables(self) -> TrussModel:
        model = TrussModel()

        for r in range(self.editors.table_points.rowCount()):
            item_id = self.editors.table_points.item(r, 0)
            item_name = self.editors.table_points.item(r, 1)
            item_x = self.editors.table_points.item(r, 2)
            item_y = self.editors.table_points.item(r, 3)
            if item_id and item_id.text().strip():
                p_id = item_id.text().strip()
                p_name = item_name.text().strip() if item_name else p_id
                x = float(item_x.text()) if item_x and item_x.text().strip() else 0.0
                y = float(item_y.text()) if item_y and item_y.text().strip() else 0.0
                model.points[p_id] = Point(id=p_id, name=p_name, x=x, y=y)

        for r in range(self.editors.table_materials.rowCount()):
            item_id = self.editors.table_materials.item(r, 0)
            item_name = self.editors.table_materials.item(r, 1)
            item_a = self.editors.table_materials.item(r, 2)
            item_e = self.editors.table_materials.item(r, 3)
            item_den = self.editors.table_materials.item(r, 4)
            if item_id and item_id.text().strip():
                mat_id = item_id.text().strip()
                mat_name = item_name.text().strip() if item_name else mat_id
                a = float(item_a.text()) if item_a and item_a.text().strip() else 0.001
                e = float(item_e.text()) if item_e and item_e.text().strip() else 210.0
                den = float(item_den.text()) if item_den and item_den.text().strip() else 7850.0
                model.materials[mat_id] = Material(id=mat_id, name=mat_name, A=a, E=e, density=den)

        for r in range(self.editors.table_members.rowCount()):
            item_id = self.editors.table_members.item(r, 0)
            item_name = self.editors.table_members.item(r, 1)
            item_s = self.editors.table_members.item(r, 2)
            item_e = self.editors.table_members.item(r, 3)
            item_mat = self.editors.table_members.item(r, 4)
            if item_id and item_id.text().strip():
                m_id = item_id.text().strip()
                m_name = item_name.text().strip() if item_name else m_id
                s_id = item_s.text().strip() if item_s else ""
                e_id = item_e.text().strip() if item_e else ""
                mat_id = item_mat.text().strip() if item_mat else "MAT1"
                if s_id and e_id:
                    model.members[m_id] = Member(id=m_id, name=m_name, start_point=s_id, end_point=e_id, material=mat_id)

        for r in range(self.editors.table_loads.rowCount()):
            item_id = self.editors.table_loads.item(r, 0)
            item_p = self.editors.table_loads.item(r, 1)
            item_fx = self.editors.table_loads.item(r, 2)
            item_fy = self.editors.table_loads.item(r, 3)
            if item_id and item_id.text().strip():
                l_id = item_id.text().strip()
                p_id = item_p.text().strip() if item_p else ""
                fx = float(item_fx.text()) if item_fx and item_fx.text().strip() else 0.0
                fy = float(item_fy.text()) if item_fy and item_fy.text().strip() else 0.0
                if p_id:
                    model.loads[l_id] = Load(id=l_id, name=f"P_{l_id}", point=p_id, Fx=fx, Fy=fy)

        for r in range(self.editors.table_supports.rowCount()):
            item_id = self.editors.table_supports.item(r, 0)
            item_p = self.editors.table_supports.item(r, 1)
            item_type = self.editors.table_supports.item(r, 2)
            if item_id and item_id.text().strip():
                s_id = item_id.text().strip()
                p_id = item_p.text().strip() if item_p else ""
                stype = item_type.text().strip() if item_type else "pin"
                if p_id:
                    model.supports[s_id] = Support(id=s_id, name=f"S_{s_id}", point=p_id, type=stype)

        return model

    def load_truss_model_to_tables(self, model: TrussModel):
        self.editors.table_materials.setRowCount(0)
        for r, mat in enumerate(model.materials.values()):
            self.editors.table_materials.insertRow(r)
            self.editors.table_materials.setItem(r, 0, QTableWidgetItem(mat.id))
            self.editors.table_materials.setItem(r, 1, QTableWidgetItem(mat.name))
            self.editors.table_materials.setItem(r, 2, QTableWidgetItem(str(mat.A)))
            self.editors.table_materials.setItem(r, 3, QTableWidgetItem(str(mat.E)))
            self.editors.table_materials.setItem(r, 4, QTableWidgetItem(str(mat.density)))

        self.editors.table_points.setRowCount(0)
        for r, p in enumerate(model.points.values()):
            self.editors.table_points.insertRow(r)
            self.editors.table_points.setItem(r, 0, QTableWidgetItem(p.id))
            self.editors.table_points.setItem(r, 1, QTableWidgetItem(p.name))
            self.editors.table_points.setItem(r, 2, QTableWidgetItem(str(p.x)))
            self.editors.table_points.setItem(r, 3, QTableWidgetItem(str(p.y)))

        self.editors.update_combo_boxes()

        self.editors.table_members.setRowCount(0)
        for r, m in enumerate(model.members.values()):
            self.editors.table_members.insertRow(r)
            self.editors.table_members.setItem(r, 0, QTableWidgetItem(m.id))
            self.editors.table_members.setItem(r, 1, QTableWidgetItem(m.name))
            self.editors.table_members.setItem(r, 2, QTableWidgetItem(m.start_point))
            self.editors.table_members.setItem(r, 3, QTableWidgetItem(m.end_point))
            self.editors.table_members.setItem(r, 4, QTableWidgetItem(m.material))

        self.editors.table_loads.setRowCount(0)
        for r, l in enumerate(model.loads.values()):
            self.editors.table_loads.insertRow(r)
            self.editors.table_loads.setItem(r, 0, QTableWidgetItem(l.id))
            self.editors.table_loads.setItem(r, 1, QTableWidgetItem(l.point))
            self.editors.table_loads.setItem(r, 2, QTableWidgetItem(str(l.Fx)))
            self.editors.table_loads.setItem(r, 3, QTableWidgetItem(str(l.Fy)))

        self.editors.table_supports.setRowCount(0)
        for r, s in enumerate(model.supports.values()):
            self.editors.table_supports.insertRow(r)
            self.editors.table_supports.setItem(r, 0, QTableWidgetItem(s.id))
            self.editors.table_supports.setItem(r, 1, QTableWidgetItem(s.point))
            self.editors.table_supports.setItem(r, 2, QTableWidgetItem(s.type))

        self.update_canvas_from_tables()

    def update_canvas_from_tables(self):
        model = self.build_truss_model_from_tables()
        self.canvas.set_model_and_results(model, self.canvas.results)

    def solve_truss(self):
        model = self.build_truss_model_from_tables()
        results = solve_statics(model)
        t = TRANSLATIONS[self.current_lang]
        status_code = results.get("status", "invalid_input")

        if status_code != "solved":
            err_msg = t.get(f"status_{status_code}", t["status_invalid_input"])
            QMessageBox.warning(self, "Lỗi Phân tích Hệ Giàn", err_msg)
            self.status_bar.showMessage(err_msg)
            return

        self.canvas.set_model_and_results(model, results)
        self.results_panel.display_results(
            reactions=results.get("reactions", {}),
            forces=results.get("members", {})
        )
        self.status_bar.showMessage(t["status_solved"])

    def _on_object_selected_on_canvas(self, obj_type: str, obj_id: str):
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
        t = TRANSLATIONS[self.current_lang]
        self.canvas.set_view_mode("overview")
        self.lbl_view_mode.setText(t["mode_overview"])
        self.btn_back.hide()

    def _load_default_sample(self):
        model = TrussModel()
        model.materials["MAT1"] = Material("MAT1", "Thép CT3", 0.001, 210.0, 7850.0)
        model.points["P1"] = Point("P1", "A", 0.0, 0.0)
        model.points["P2"] = Point("P2", "B", 4.0, 0.0)
        model.points["P3"] = Point("P3", "C", 2.0, 3.0)
        model.members["M1"] = Member("M1", "AB", "P1", "P2", "MAT1")
        model.members["M2"] = Member("M2", "BC", "P2", "P3", "MAT1")
        model.members["M3"] = Member("M3", "CA", "P3", "P1", "MAT1")
        model.loads["L1"] = Load("L1", "P_L1", "P3", 0.0, -10000.0)
        model.supports["S1"] = Support("S1", "S_S1", "P1", "pin")
        model.supports["S2"] = Support("S2", "S_S2", "P2", "roller_y")
        self.load_truss_model_to_tables(model)

    def _open_json_file(self):
        file_path, _ = QFileDialog.getOpenFileName(self, "Mở file hệ giàn JSON", "", "JSON Files (*.json)")
        if file_path:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                model = TrussModel.from_dict(data)
                self.load_truss_model_to_tables(model)
                self.status_bar.showMessage("Đã mở file thành công!")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi đọc file", f"Không thể đọc file JSON:\n{str(e)}")

    def _save_json_file(self):
        file_path, _ = QFileDialog.getSaveFileName(self, "Lưu file hệ giàn JSON", "truss.json", "JSON Files (*.json)")
        if file_path:
            try:
                model = self.build_truss_model_from_tables()
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(model.to_dict(), f, indent=2, ensure_ascii=False)
                self.status_bar.showMessage("Đã lưu file thành công!")
            except Exception as e:
                QMessageBox.critical(self, "Lỗi lưu file", f"Không thể lưu file JSON:\n{str(e)}")
