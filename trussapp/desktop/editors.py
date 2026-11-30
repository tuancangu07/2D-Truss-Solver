from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QTableWidget, 
    QTableWidgetItem, QLabel, QLineEdit, QComboBox, QDoubleSpinBox, 
    QPushButton, QHeaderView
)

class InputEditorsWidget(QTabWidget):
    """Bảng nhập dữ liệu nút, thanh, vật liệu, tải trọng, gối tựa."""

    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.tab_points = QWidget()
        self._setup_points_tab()
        self.addTab(self.tab_points, "Nút (Points)")

        self.tab_members = QWidget()
        self._setup_members_tab()
        self.addTab(self.tab_members, "Thanh (Members)")

        self.tab_loads = QWidget()
        self._setup_loads_tab()
        self.addTab(self.tab_loads, "Tải trọng (Loads)")

        self.tab_supports = QWidget()
        self._setup_supports_tab()
        self.addTab(self.tab_supports, "Gối tựa (Supports)")

    def _setup_points_tab(self):
        layout = QVBoxLayout(self.tab_points)
        self.table_points = QTableWidget(0, 4)
        self.table_points.setHorizontalHeaderLabels(["ID", "Tên Nút", "X (m)", "Y (m)"])
        self.table_points.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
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
        
        form.addWidget(QLabel("Tên:")); form.addWidget(self.txt_p_name)
        form.addWidget(QLabel("X:")); form.addWidget(self.spn_p_x)
        form.addWidget(QLabel("Y:")); form.addWidget(self.spn_p_y)
        form.addWidget(btn_add)
        layout.addLayout(form)

    def _add_point(self):
        name = self.txt_p_name.text().strip()
        if not name: return
        row = self.table_points.rowCount()
        self.table_points.insertRow(row)
        p_id = f"P{row+1}"
        self.table_points.setItem(row, 0, QTableWidgetItem(p_id))
        self.table_points.setItem(row, 1, QTableWidgetItem(name))
        self.table_points.setItem(row, 2, QTableWidgetItem(str(self.spn_p_x.value())))
        self.table_points.setItem(row, 3, QTableWidgetItem(str(self.spn_p_y.value())))
        self.txt_p_name.clear()

    def _setup_members_tab(self):
        layout = QVBoxLayout(self.tab_members)
        self.table_members = QTableWidget(0, 4)
        self.table_members.setHorizontalHeaderLabels(["ID", "Tên Thanh", "Nút Đầu", "Nút Cuối"])
        self.table_members.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table_members)

        form = QHBoxLayout()
        self.txt_m_name = QLineEdit()
        self.txt_m_name.setPlaceholderText("Thanh (vd: AB)")
        self.cmb_m_start = QComboBox()
        self.cmb_m_end = QComboBox()
        
        btn_add = QPushButton("Thêm Thanh")
        btn_add.clicked.connect(self._add_member)
        
        form.addWidget(QLabel("Tên:")); form.addWidget(self.txt_m_name)
        form.addWidget(QLabel("Từ:")); form.addWidget(self.cmb_m_start)
        form.addWidget(QLabel("Đến:")); form.addWidget(self.cmb_m_end)
        form.addWidget(btn_add)
        layout.addLayout(form)

    def _add_member(self):
        name = self.txt_m_name.text().strip()
        start = self.cmb_m_start.currentText()
        end = self.cmb_m_end.currentText()
        if not name or not start or not end or start == end: return
        row = self.table_members.rowCount()
        self.table_members.insertRow(row)
        m_id = f"M{row+1}"
        self.table_members.setItem(row, 0, QTableWidgetItem(m_id))
        self.table_members.setItem(row, 1, QTableWidgetItem(name))
        self.table_members.setItem(row, 2, QTableWidgetItem(start))
        self.table_members.setItem(row, 3, QTableWidgetItem(end))
        self.txt_m_name.clear()

    def _setup_loads_tab(self):
        layout = QVBoxLayout(self.tab_loads)
        self.table_loads = QTableWidget(0, 4)
        self.table_loads.setHorizontalHeaderLabels(["ID", "Tại Nút", "Fx (N)", "Fy (N)"])
        self.table_loads.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table_loads)

        form = QHBoxLayout()
        self.cmb_l_point = QComboBox()
        self.spn_l_fx = QDoubleSpinBox()
        self.spn_l_fx.setRange(-1e6, 1e6)
        self.spn_l_fy = QDoubleSpinBox()
        self.spn_l_fy.setRange(-1e6, 1e6)
        
        btn_add = QPushButton("Thêm Tải")
        btn_add.clicked.connect(self._add_load)
        
        form.addWidget(QLabel("Nút:")); form.addWidget(self.cmb_l_point)
        form.addWidget(QLabel("Fx:")); form.addWidget(self.spn_l_fx)
        form.addWidget(QLabel("Fy:")); form.addWidget(self.spn_l_fy)
        form.addWidget(btn_add)
        layout.addLayout(form)

    def _add_load(self):
        p_id = self.cmb_l_point.currentText()
        if not p_id: return
        row = self.table_loads.rowCount()
        self.table_loads.insertRow(row)
        l_id = f"L{row+1}"
        self.table_loads.setItem(row, 0, QTableWidgetItem(l_id))
        self.table_loads.setItem(row, 1, QTableWidgetItem(p_id))
        self.table_loads.setItem(row, 2, QTableWidgetItem(str(self.spn_l_fx.value())))
        self.table_loads.setItem(row, 3, QTableWidgetItem(str(self.spn_l_fy.value())))

    def _setup_supports_tab(self):
        layout = QVBoxLayout(self.tab_supports)
        self.table_supports = QTableWidget(0, 3)
        self.table_supports.setHorizontalHeaderLabels(["ID", "Tại Nút", "Loại Gối"])
        self.table_supports.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table_supports)

        form = QHBoxLayout()
        self.cmb_s_point = QComboBox()
        self.cmb_s_type = QComboBox()
        self.cmb_s_type.addItems(["pin", "roller_y", "roller_x"])
        
        btn_add = QPushButton("Thêm Gối")
        btn_add.clicked.connect(self._add_support)
        
        form.addWidget(QLabel("Nút:")); form.addWidget(self.cmb_s_point)
        form.addWidget(QLabel("Gối:")); form.addWidget(self.cmb_s_type)
        form.addWidget(btn_add)
        layout.addLayout(form)

    def _add_support(self):
        p_id = self.cmb_s_point.currentText()
        s_type = self.cmb_s_type.currentText()
        if not p_id: return
        row = self.table_supports.rowCount()
        self.table_supports.insertRow(row)
        s_id = f"S{row+1}"
        self.table_supports.setItem(row, 0, QTableWidgetItem(s_id))
        self.table_supports.setItem(row, 1, QTableWidgetItem(p_id))
        self.table_supports.setItem(row, 2, QTableWidgetItem(s_type))

    def update_combo_boxes(self):
        points = []
        for r in range(self.table_points.rowCount()):
            item = self.table_points.item(r, 0)
            if item: points.append(item.text())
                
        for cmb in [self.cmb_m_start, self.cmb_m_end, self.cmb_l_point, self.cmb_s_point]:
            curr = cmb.currentText()
            cmb.clear()
            cmb.addItems(points)
            cmb.setCurrentText(curr)
