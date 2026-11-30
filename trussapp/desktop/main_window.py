from PySide6.QtCore import Qt
from PySide6.QtGui import QKeySequence, QAction
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QSplitter, QTableWidgetItem, 
    QPushButton, QStatusBar, QToolBar, QComboBox, QLabel
)

# Import các thành phần từ file khác
from trussapp.desktop.canvas import TrussCanvas
from trussapp.desktop.editors import InputEditorsWidget
from trussapp.presentation.panels import ResultsPanelWidget
from trussapp.presentation.i18n import TRANSLATIONS

class TrussMainWindow(QMainWindow):
    """Cửa sổ chính của ứng dụng máy tính 2D Truss Solver."""

    def __init__(self):
        super().__init__()
        self.current_lang = "vi"
        self.setWindowTitle(TRANSLATIONS["vi"]["app_title"])
        self.resize(1100, 700)

        self._create_toolbar()

        splitter = QSplitter(Qt.Horizontal)
        self.setCentralWidget(splitter)

        # Trái: Sơ đồ canvas
        canvas_container = QWidget()
        cc_layout = QVBoxLayout(canvas_container)
        self.canvas = TrussCanvas()
        self.btn_back = QPushButton(TRANSLATIONS["vi"]["btn_back_overview"])
        self.btn_back.clicked.connect(self._back_to_overview)
        self.btn_back.hide()
        cc_layout.addWidget(self.canvas)
        cc_layout.addWidget(self.btn_back)
        splitter.addWidget(canvas_container)

        # Phải: Tabs nhập dữ liệu và bảng kết quả
        right_panel = QWidget()
        rp_layout = QVBoxLayout(right_panel)
        
        self.editors = InputEditorsWidget()
        self.editors.table_points.itemChanged.connect(lambda: self.editors.update_combo_boxes())
        self.results_panel = ResultsPanelWidget()
        
        btn_solve = QPushButton(TRANSLATIONS["vi"]["btn_solve"])
        btn_solve.setStyleSheet("font-weight: bold; background-color: #2b78e4; color: white; height: 35px;")
        btn_solve.clicked.connect(self.solve_truss)
        
        rp_layout.addWidget(self.editors)
        rp_layout.addWidget(btn_solve)
        rp_layout.addWidget(self.results_panel)
        splitter.addWidget(right_panel)
        
        splitter.setSizes([600, 500])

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
        self.addToolBar(toolbar)

        btn_sample = QAction("Nạp Giàn Mẫu", self)
        btn_sample.triggered.connect(self._load_default_sample)
        toolbar.addAction(btn_sample)
        
        toolbar.addSeparator()
        
        lbl_lang = QLabel(" Ngôn ngữ: ")
        toolbar.addWidget(lbl_lang)
        
        cmb_lang = QComboBox()
        cmb_lang.addItems(["Tiếng Việt (VN)", "English (EN)"])
        cmb_lang.currentIndexChanged.connect(self._change_language)
        toolbar.addWidget(cmb_lang)

    def _change_language(self, index: int):
        self.current_lang = "vi" if index == 0 else "en"
        t = TRANSLATIONS[self.current_lang]
        self.setWindowTitle(t["app_title"])
        self.btn_back.setText(t["btn_back_overview"])
        self.status_bar.showMessage(t["status_ready"])

    def _load_default_sample(self):
        self.editors.table_points.setRowCount(0)
        pts = [("P1", "A", "0.0", "0.0"), ("P2", "B", "4.0", "0.0"), ("P3", "C", "2.0", "3.0")]
        for r, (p_id, name, x, y) in enumerate(pts):
            self.editors.table_points.insertRow(r)
            self.editors.table_points.setItem(r, 0, QTableWidgetItem(p_id))
            self.editors.table_points.setItem(r, 1, QTableWidgetItem(name))
            self.editors.table_points.setItem(r, 2, QTableWidgetItem(x))
            self.editors.table_points.setItem(r, 3, QTableWidgetItem(y))
        self.editors.update_combo_boxes()

        self.editors.table_members.setRowCount(0)
        mems = [("M1", "AB", "P1", "P2"), ("M2", "BC", "P2", "P3"), ("M3", "CA", "P3", "P1")]
        for r, (m_id, name, s, e) in enumerate(mems):
            self.editors.table_members.insertRow(r)
            self.editors.table_members.setItem(r, 0, QTableWidgetItem(m_id))
            self.editors.table_members.setItem(r, 1, QTableWidgetItem(name))
            self.editors.table_members.setItem(r, 2, QTableWidgetItem(s))
            self.editors.table_members.setItem(r, 3, QTableWidgetItem(e))

        self.editors.table_loads.setRowCount(0)
        self.editors.table_loads.insertRow(0)
        self.editors.table_loads.setItem(0, 0, QTableWidgetItem("L1"))
        self.editors.table_loads.setItem(0, 1, QTableWidgetItem("P3"))
        self.editors.table_loads.setItem(0, 2, QTableWidgetItem("0.0"))
        self.editors.table_loads.setItem(0, 3, QTableWidgetItem("-10000.0"))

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

    def update_canvas_from_tables(self, results=None):
        points = {}
        for r in range(self.editors.table_points.rowCount()):
            p_id = self.editors.table_points.item(r, 0).text()
            p_name = self.editors.table_points.item(r, 1).text()
            x = float(self.editors.table_points.item(r, 2).text())
            y = float(self.editors.table_points.item(r, 3).text())
            points[p_id] = (p_name, x, y)

        members = {}
        for r in range(self.editors.table_members.rowCount()):
            m_id = self.editors.table_members.item(r, 0).text()
            m_name = self.editors.table_members.item(r, 1).text()
            s = self.editors.table_members.item(r, 2).text()
            e = self.editors.table_members.item(r, 3).text()
            members[m_id] = (m_name, s, e)

        loads = {}
        for r in range(self.editors.table_loads.row
