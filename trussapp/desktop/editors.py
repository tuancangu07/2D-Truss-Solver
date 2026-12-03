"""
Các bảng nhập liệu (Tab Control) tương tác trên giao diện Desktop.
"""

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QTabWidget, QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
    QTableWidgetItem, QLineEdit, QDoubleSpinBox, QPushButton, QLabel,
    QComboBox, QHeaderView
)

from trussapp.presentation.i18n import TRANSLATIONS

class InputEditorsWidget(QTabWidget):
    """Bảng nhập dữ liệu mô hình gồm 5 tab."""
    data_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        self.tab_points = QWidget()
        self._setup_points_tab()
        self.addTab(self.tab_points, TRANSLATIONS["vi"]["tab_points"])

        self.tab_materials = QWidget()
        self._setup_materials_tab()
        self.addTab(self.tab_materials, TRANSLATIONS["vi"]["tab_materials"])

        self.tab_members = QWidget()
        self._setup_members_tab()
        self.addTab(self.tab_members, TRANSLATIONS["vi"]["tab_members"])

        self.tab_loads = QWidget()
        self._setup_loads_tab()
        self.addTab(self.tab_loads, TRANSLATIONS["vi"]["tab_loads"])

        self.tab_supports = QWidget()
        self._setup_supports_tab()
        self.addTab(self.tab_supports, TRANSLATIONS["vi"]["tab_supports"])

    def _setup_points_tab(self):
        layout = QVBoxLayout(self.tab_points)
        self.table_points = QTableWidget(0, 4)
        self.table_points.setHorizontalHeaderLabels(["ID", "Tên Nút", "X (m)", "Y (m)"])
        self.table_points.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_points.itemChanged.connect(self._on_table_changed)
        layout.addWidget(self.table_points)

        form = QHBoxLayout()
        self.txt_p_name = QLineEdit()
        self.txt_p_name.setPlaceholderText("Tên nút (vd: A)")
        self.spn_p_x = QDoubleSpinBox()
        self.spn_p_x.setRange(-1000, 1000)
        self.spn_p_y = QDoubleSpinBox()
        self.spn_p_y.setRange(-1000, 1000)
        btn_add = QPushButton("Thêm Nút")
        btn_add.clicked.connect(self._add_point)
        btn_del = QPushButton("Xóa dòng")
        btn_del.clicked.connect(lambda: self._delete_row(self.table_points))

        form.addWidget(QLabel("Tên:"))
        form.addWidget(self.txt_p_name)
        form.addWidget(QLabel("X:"))
        form.addWidget(self.spn_p_x)
        form.addWidget(QLabel("Y:"))
        form.addWidget(self.spn_p_y)
        form.addWidget(btn_add)
        form.addWidget(btn_del)
        layout.addLayout(form)

    def _add_point(self):
        name = self.txt_p_name.text().strip()
        if not name:
            return
        row = self.table_points.rowCount()
        self.table_points.blockSignals(True)
        self.table_points.insertRow(row)
        p_id = f"P{row+1}"
        self.table_points.setItem(row, 0, QTableWidgetItem(p_id))
        self.table_points.setItem(row, 1, QTableWidgetItem(name))
        self.table_points.setItem(row, 2, QTableWidgetItem(str(self.spn_p_x.value())))
        self.table_points.setItem(row, 3, QTableWidgetItem(str(self.spn_p_y.value())))
        self.table_points.blockSignals(False)
        self.txt_p_name.clear()
        self.update_combo_boxes()
        self.data_changed.emit()

    def _setup_materials_tab(self):
        layout = QVBoxLayout(self.tab_materials)
        self.table_materials = QTableWidget(0, 5)
        self.table_materials.setHorizontalHeaderLabels(["ID", "Tên Vật liệu", "A (m²)", "E (10⁹ Pa)", "Khối lượng riêng (kg/m³)"])
        self.table_materials.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_materials.itemChanged.connect(self._on_table_changed)
        layout.addWidget(self.table_materials)

        form = QHBoxLayout()
        self.txt_mat_name = QLineEdit()
        self.txt_mat_name.setPlaceholderText("Vật liệu (vd: Thép)")
        self.spn_mat_a = QDoubleSpinBox()
        self.spn_mat_a.setRange(0.00001, 1.0)
        self.spn_mat_a.setDecimals(5)
        self.spn_mat_a.setValue(0.001)
        self.spn_mat_e = QDoubleSpinBox()
        self.spn_mat_e.setRange(0.1, 1000.0)
        self.spn_mat_e.setValue(210.0)
        btn_add = QPushButton("Thêm Vật liệu")
        btn_add.clicked.connect(self._add_material)
        btn_del = QPushButton("Xóa dòng")
        btn_del.clicked.connect(lambda: self._delete_row(self.table_materials))

        form.addWidget(QLabel("Tên:"))
        form.addWidget(self.txt_mat_name)
        form.addWidget(QLabel("A:"))
        form.addWidget(self.spn_mat_a)
        form.addWidget(QLabel("E:"))
        form.addWidget(self.spn_mat_e)
        form.addWidget(btn_add)
        form.addWidget(btn_del)
        layout.addLayout(form)

    def _add_material(self):
        name = self.txt_mat_name.text().strip()
        if not name:
            return
        row = self.table_materials.rowCount()
        self.table_materials.blockSignals(True)
        self.table_materials.insertRow(row)
        mat_id = f"MAT{row+1}"
        self.table_materials.setItem(row, 0, QTableWidgetItem(mat_id))
        self.table_materials.setItem(row, 1, QTableWidgetItem(name))
        self.table_materials.setItem(row, 2, QTableWidgetItem(str(self.spn_mat_a.value())))
        self.table_materials.setItem(row, 3, QTableWidgetItem(str(self.spn_mat_e.value())))
        self.table_materials.setItem(row, 4, QTableWidgetItem("7850.0"))
        self.table_materials.blockSignals(False)
        self.txt_mat_name.clear()
        self.update_combo_boxes()
        self.data_changed.emit()

    def _setup_members_tab(self):
        layout = QVBoxLayout(self.tab_members)
        self.table_members = QTableWidget(0, 5)
        self.table_members.setHorizontalHeaderLabels(["ID", "Tên Thanh", "Nút Đầu", "Nút Cuối", "Vật liệu"])
        self.table_members.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_members.itemChanged.connect(self._on_table_changed)
        layout.addWidget(self.table_members)

        form = QHBoxLayout()
        self.txt_m_name = QLineEdit()
        self.txt_m_name.setPlaceholderText("Thanh (vd: AB)")
        self.cmb_m_start = QComboBox()
        self.cmb_m_end = QComboBox()
        self.cmb_m_mat = QComboBox()
        btn_add = QPushButton("Thêm Thanh")
        btn_add.clicked.connect(self._add_member)
        btn_del = QPushButton("Xóa dòng")
        btn_del.clicked.connect(lambda: self._delete_row(self.table_members))

        form.addWidget(QLabel("Tên:"))
        form.addWidget(self.txt_m_name)
        form.addWidget(QLabel("Từ:"))
        form.addWidget(self.cmb_m_start)
        form.addWidget(QLabel("Đến:"))
        form.addWidget(self.cmb_m_end)
        form.addWidget(QLabel("Vật liệu:"))
        form.addWidget(self.cmb_m_mat)
        form.addWidget(btn_add)
        form.addWidget(btn_del)
        layout.addLayout(form)

    def _add_member(self):
        name = self.txt_m_name.text().strip()
        start = self.cmb_m_start.currentText()
        end = self.cmb_m_end.currentText()
        mat = self.cmb_m_mat.currentText()
        if not name or not start or not end or start == end:
            return
        row = self.table_members.rowCount()
        self.table_members.blockSignals(True)
        self.table_members.insertRow(row)
        m_id = f"M{row+1}"
        self.table_members.setItem(row, 0, QTableWidgetItem(m_id))
        self.table_members.setItem(row, 1, QTableWidgetItem(name))
        self.table_members.setItem(row, 2, QTableWidgetItem(start))
        self.table_members.setItem(row, 3, QTableWidgetItem(end))
        self.table_members.setItem(row, 4, QTableWidgetItem(mat if mat else "MAT1"))
        self.table_members.blockSignals(False)
        self.txt_m_name.clear()
        self.data_changed.emit()

    def _setup_loads_tab(self):
        layout = QVBoxLayout(self.tab_loads)
        self.table_loads = QTableWidget(0, 4)
        self.table_loads.setHorizontalHeaderLabels(["ID", "Tại Nút", "Fx (N)", "Fy (N)"])
        self.table_loads.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_loads.itemChanged.connect(self._on_table_changed)
        layout.addWidget(self.table_loads)

        form = QHBoxLayout()
        self.cmb_l_point = QComboBox()
        self.spn_l_fx = QDoubleSpinBox()
        self.spn_l_fx.setRange(-1e7, 1e7)
        self.spn_l_fy = QDoubleSpinBox()
        self.spn_l_fy.setRange(-1e7, 1e7)
        btn_add = QPushButton("Thêm Tải")
        btn_add.clicked.connect(self._add_load)
        btn_del = QPushButton("Xóa dòng")
        btn_del.clicked.connect(lambda: self._delete_row(self.table_loads))

        form.addWidget(QLabel("Nút:"))
        form.addWidget(self.cmb_l_point)
        form.addWidget(QLabel("Fx:"))
        form.addWidget(self.spn_l_fx)
        form.addWidget(QLabel("Fy:"))
        form.addWidget(self.spn_l_fy)
        form.addWidget(btn_add)
        form.addWidget(btn_del)
        layout.addLayout(form)

    def _add_load(self):
        p_id = self.cmb_l_point.currentText()
        if not p_id:
            return
        row = self.table_loads.rowCount()
        self.table_loads.blockSignals(True)
        self.table_loads.insertRow(row)
        l_id = f"L{row+1}"
        self.table_loads.setItem(row, 0, QTableWidgetItem(l_id))
        self.table_loads.setItem(row, 1, QTableWidgetItem(p_id))
        self.table_loads.setItem(row, 2, QTableWidgetItem(str(self.spn_l_fx.value())))
        self.table_loads.setItem(row, 3, QTableWidgetItem(str(self.spn_l_fy.value())))
        self.table_loads.blockSignals(False)
        self.data_changed.emit()

    def _setup_supports_tab(self):
        layout = QVBoxLayout(self.tab_supports)
        self.table_supports = QTableWidget(0, 3)
        self.table_supports.setHorizontalHeaderLabels(["ID", "Tại Nút", "Loại Gối"])
        self.table_supports.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table_supports.itemChanged.connect(self._on_table_changed)
        layout.addWidget(self.table_supports)

        form = QHBoxLayout()
        self.cmb_s_point = QComboBox()
        self.cmb_s_type = QComboBox()
        self.cmb_s_type.addItems(["pin", "roller_y", "roller_x"])
        btn_add = QPushButton("Thêm Gối")
        btn_add.clicked.connect(self._add_support)
        btn_del = QPushButton("Xóa dòng")
        btn_del.clicked.connect(lambda: self._delete_row(self.table_supports))

        form.addWidget(QLabel("Nút:"))
        form.addWidget(self.cmb_s_point)
        form.addWidget(QLabel("Gối:"))
        form.addWidget(self.cmb_s_type)
        form.addWidget(btn_add)
        form.addWidget(btn_del)
        layout.addLayout(form)

    def _add_support(self):
        p_id = self.cmb_s_point.currentText()
        s_type = self.cmb_s_type.currentText()
        if not p_id:
            return
        row = self.table_supports.rowCount()
        self.table_supports.blockSignals(True)
        self.table_supports.insertRow(row)
        s_id = f"S{row+1}"
        self.table_supports.setItem(row, 0, QTableWidgetItem(s_id))
        self.table_supports.setItem(row, 1, QTableWidgetItem(p_id))
        self.table_supports.setItem(row, 2, QTableWidgetItem(s_type))
        self.table_supports.blockSignals(False)
        self.data_changed.emit()

    def _delete_row(self, table: QTableWidget):
        curr_row = table.currentRow()
        if curr_row >= 0:
            table.removeRow(curr_row)
            self.update_combo_boxes()
            self.data_changed.emit()

    def _on_table_changed(self, item):
        self.update_combo_boxes()
        self.data_changed.emit()

    def update_combo_boxes(self):
        points = []
        for r in range(self.table_points.rowCount()):
            item = self.table_points.item(r, 0)
            if item and item.text().strip():
                points.append(item.text().strip())

        mats = []
        for r in range(self.table_materials.rowCount()):
            item = self.table_materials.item(r, 0)
            if item and item.text().strip():
                mats.append(item.text().strip())

        for cmb in [self.cmb_m_start, self.cmb_m_end, self.cmb_l_point, self.cmb_s_point]:
            curr = cmb.currentText()
            cmb.blockSignals(True)
            cmb.clear()
            cmb.addItems(points)
            if curr in points:
                cmb.setCurrentText(curr)
            cmb.blockSignals(False)

        curr_mat = self.cmb_m_mat.currentText()
        self.cmb_m_mat.blockSignals(True)
        self.cmb_m_mat.clear()
        self.cmb_m_mat.addItems(mats)
        if curr_mat in mats:
            self.cmb_m_mat.setCurrentText(curr_mat)
        self.cmb_m_mat.blockSignals(False)
