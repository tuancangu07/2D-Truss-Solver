from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QTableWidget, 
    QTableWidgetItem, QLabel, QLineEdit, QComboBox, QDoubleSpinBox, 
    QPushButton, QHeaderView
)
from trussapp.presentation.i18n import TRANSLATIONS

class InputEditorsWidget(QTabWidget):
    """Bảng biên tập số liệu đầu vào với 5 tab."""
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
        if not name: return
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

        form.addWidget(QL
