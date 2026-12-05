"""Main window of the desktop app, styled to match the CAD web UI."""
from __future__ import annotations

import json

from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout,
    QFrame, QHBoxLayout, QHeaderView, QLabel, QMainWindow, QMenu, QMessageBox,
    QPushButton, QScrollArea, QSizePolicy, QSplitter, QTableWidget, QTableWidgetItem,
    QVBoxLayout, QWidget,
)

from ..core.templates import list_templates, template_dict
from ..presentation.i18n import LANGUAGES
from ..presentation.panels import Table
from .canvas import SceneCanvas
from .controller import AppController, ViewModel
from .editors import InputEditorsWidget

BLANK_KEY = "__blank__"

APP_QSS = """
QMainWindow, QWidget#root, QWidget#content_area {
    background-color: #f4f5f7;
    color: #1c2230;
    font-family: "Segoe UI", system-ui, sans-serif;
    font-size: 13px;
}
QSplitter, QSplitter::handle {
    background-color: #f4f5f7;
}
QFrame#topbar {
    background-color: #ffffff;
    border-bottom: 1px solid #dfe3ea;
}
QFrame.card {
    background-color: #ffffff;
    border: 1px solid #dfe3ea;
    border-radius: 10px;
}
QFrame#stage_bar {
    border-bottom: 1px solid #dfe3ea;
    background-color: transparent;
}
QFrame#hud_bar {
    background-color: rgba(255, 255, 255, 238);
    border: 1px solid #dfe3ea;
    border-radius: 8px;
}
QLabel {
    color: #1c2230;
    background-color: transparent;
}
QLabel#app_title {
    font-size: 15px;
    font-weight: 700;
    letter-spacing: 0.5px;
    color: #1c2230;
}
QLabel#app_caption {
    font-size: 12px;
    color: #667085;
}
QLabel.ctrl_label {
    font-size: 11px;
    color: #667085;
}
QPushButton {
    background-color: #ffffff;
    color: #1c2230;
    border: 1px solid #dfe3ea;
    border-radius: 6px;
    padding: 5px 10px;
}
QPushButton:hover {
    border-color: #1d4ed8;
}
QPushButton#back_btn {
    background-color: #1d4ed8;
    color: #ffffff;
    border-color: #1d4ed8;
    font-weight: 600;
}
QPushButton#guides_btn:checked {
    background-color: #ffe4e6;
    border-color: #e11d48;
    color: #e11d48;
    font-weight: 600;
}
QComboBox {
    background-color: #ffffff;
    color: #1c2230;
    border: 1px solid #dfe3ea;
    border-radius: 6px;
    padding: 4px 8px;
}
QComboBox:hover {
    border-color: #1d4ed8;
}
QComboBox QAbstractItemView {
    background-color: #ffffff;
    color: #1c2230;
    border: 1px solid #dfe3ea;
    selection-background-color: #1d4ed8;
    selection-color: #ffffff;
    outline: 0;
}
QComboBox QAbstractItemView::item {
    background-color: #ffffff;
    color: #1c2230;
    padding: 4px 8px;
    min-height: 22px;
}
QComboBox QAbstractItemView::item:selected,
QComboBox QAbstractItemView::item:hover {
    background-color: #1d4ed8;
    color: #ffffff;
}
QTabWidget::pane {
    border: none;
    border-top: 1px solid #dfe3ea;
    background-color: #ffffff;
}
QTabBar::tab {
    background-color: transparent;
    color: #667085;
    padding: 5px 8px;
    border-radius: 6px;
    margin: 4px 2px;
    font-size: 12px;
}
QTabBar::tab:selected {
    background-color: #1d4ed8;
    color: #ffffff;
    font-weight: 600;
}
QTableWidget {
    background-color: #ffffff;
    color: #1c2230;
    border: none;
    gridline-color: #eef1f6;
    selection-background-color: #dbeafe;
    selection-color: #1c2230;
}
QTableWidget::item {
    background-color: #ffffff;
    color: #1c2230;
    padding: 2px 4px;
}
QTableWidget::item:selected {
    background-color: #dbeafe;
    color: #1c2230;
}
QLineEdit {
    background-color: #ffffff;
    color: #1c2230;
    border: 1px solid #1d4ed8;
    padding: 1px 4px;
}
QHeaderView::section {
    background-color: #ffffff;
    color: #667085;
    font-weight: 600;
    font-size: 11px;
    border: none;
    border-bottom: 1px solid #dfe3ea;
    padding: 4px;
}
QTableCornerButton::section {
    background-color: #ffffff;
    border: none;
    border-bottom: 1px solid #dfe3ea;
}
QScrollArea, QWidget#results_body {
    background-color: #ffffff;
    border: none;
}
QMenu {
    background-color: #ffffff;
    color: #1c2230;
    border: 1px solid #dfe3ea;
    padding: 4px;
}
QMenu::item {
    padding: 5px 16px;
    border-radius: 4px;
}
QMenu::item:selected {
    background-color: #eff6ff;
    color: #1d4ed8;
}
QDialog {
    background-color: #ffffff;
    color: #1c2230;
}
"""

STATUS_STYLE = {
    "solved": "background:#e6f6ec; color:#0f6b36;",
    "indeterminate": "background:#fff4dc; color:#8a5a00;",
}
STATUS_ERROR_STYLE = "background:#fde8e6; color:#a3241a;"


def _blank_truss() -> dict:
    return {
        "points": [],
        "members": [],
        "materials": [{"id": "M1", "name": "M1", "A": "0.001", "E": "200", "density": "7850"}],
        "loads": [],
        "supports": [],
    }


class ResultsView(QScrollArea):
    """Status line, issues and the result tables."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.viewport().setStyleSheet("background-color: #ffffff;")
        self._body = QWidget(objectName="results_body")
        self._layout = QVBoxLayout(self._body)
        self._layout.setAlignment(Qt.AlignTop)
        self._layout.setContentsMargins(12, 12, 12, 12)
        self.setWidget(self._body)

    def show_view(self, view: ViewModel) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        status = QLabel(view.status_text)
        status.setWordWrap(True)
        status.setStyleSheet("font-weight:600; padding:8px 10px; border-radius:8px;"
                             + STATUS_STYLE.get(view.status, STATUS_ERROR_STYLE))
        self._layout.addWidget(status)
        for issue in view.issues:
            label = QLabel("• " + issue)
            label.setWordWrap(True)
            label.setStyleSheet("color:#a3241a; margin-top:2px;")
            self._layout.addWidget(label)
        for table in view.tables:
            self._add_table(table)

    def _add_table(self, table: Table) -> None:
        title = QLabel(table.title)
        title.setStyleSheet("font-weight:700; font-size:13px; color:#1c2230; margin-top:12px; margin-bottom:2px;")
        grid = QTableWidget(len(table.rows), len(table.columns))
        grid.setEditTriggers(QTableWidget.NoEditTriggers)
        grid.setSelectionMode(QTableWidget.NoSelection)
        grid.setFocusPolicy(Qt.NoFocus)
        grid.setShowGrid(True)
        if any(table.columns):
            grid.setHorizontalHeaderLabels(table.columns)
        else:
            grid.horizontalHeader().hide()
        grid.verticalHeader().hide()
        for r, row in enumerate(table.rows):
            grid.setRowHeight(r, 24)
            for c, value in enumerate(row):
                item = QTableWidgetItem(value)
                item.setForeground(QColor("#1c2230"))
                item.setBackground(QColor("#ffffff"))
                grid.setItem(r, c, item)
        grid.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        grid.horizontalHeader().setStretchLastSection(True)
        header = grid.horizontalHeader().height() if any(table.columns) else 0
        grid.setFixedHeight(header + sum(grid.rowHeight(r) for r in range(grid.rowCount())) + 6)
        self._layout.addWidget(title)
        self._layout.addWidget(grid)
        if table.note:
            note = QLabel(table.note)
            note.setStyleSheet("font-weight:600; margin-top:4px; color:"
                               + ("#0f6b36" if table.note_ok else "#a3241a"))
            self._layout.addWidget(note)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.controller = AppController()
        self.resize(1420, 820)
        self.setStyleSheet(APP_QSS)

        root = QWidget(objectName="root")
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self._build_topbar())

        content = QWidget(objectName="content_area")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(12, 12, 12, 12)

        # Left card: Editors
        left_card = QFrame()
        left_card.setProperty("class", "card")
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(6, 6, 6, 6)
        self.editors = InputEditorsWidget(self.controller.t)
        self.editors.tabBar().setUsesScrollButtons(False)
        for page in self.editors._pages.values():
            page.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
            page.table.verticalHeader().setDefaultSectionSize(25)
        left_layout.addWidget(self.editors)

        # Center card: Stage
        center_card = QFrame()
        center_card.setProperty("class", "card")
        center_layout = QVBoxLayout(center_card)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(0)
        center_layout.addWidget(self._build_stage_bar())

        self.canvas = SceneCanvas()
        self.canvas.installEventFilter(self)
        center_layout.addWidget(self.canvas, 1)
        self._build_hud()

        # Right card: Results
        right_card = QFrame()
        right_card.setProperty("class", "card")
        right_layout = QVBoxLayout(right_card)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self.results = ResultsView()
        right_layout.addWidget(self.results)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(10)
        for card in (left_card, center_card, right_card):
            splitter.addWidget(card)
        splitter.setSizes([360, 660, 400])
        content_layout.addWidget(splitter)
        root_layout.addWidget(content, 1)
        self.setCentralWidget(root)

        # Signals
        self.editors.data_changed.connect(lambda: self.controller.load_dict(self.editors.to_dict()))
        self.canvas.selected.connect(self.controller.select)
        self.canvas.pointer_moved.connect(self._update_coords)
        self.canvas.zoom_changed.connect(lambda pct: self.hud_zoom.setText(f"{pct}%"))
        self.canvas.context_requested.connect(self._open_context_menu)
        self.canvas.connect_picked.connect(self._finish_connect)
        self.back_button.clicked.connect(lambda: self.controller.back())
        QShortcut(QKeySequence(Qt.Key_Escape), self, activated=self._escape)
        self.controller.changed.connect(self._refresh)

        self._retranslate()
        self._load_template()

    # ---- UI builders -----------------------------------------------------------
    def _build_topbar(self) -> QFrame:
        bar = QFrame(objectName="topbar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 10, 16, 10)

        brand = QVBoxLayout()
        brand.setSpacing(2)
        self.app_title = QLabel(objectName="app_title")
        self.app_caption = QLabel(objectName="app_caption")
        brand.addWidget(self.app_title)
        brand.addWidget(self.app_caption)
        layout.addLayout(brand)
        layout.addStretch()

        self.language_box = QComboBox()
        for code, name in LANGUAGES.items():
            self.language_box.addItem(name, code)
        self.language_box.currentIndexChanged.connect(self._language_changed)

        self.template_box = QComboBox()
        for tpl in list_templates():
            self.template_box.addItem(tpl["name"], tpl["key"])
        self.template_box.addItem("Blank space", BLANK_KEY)

        self.language_label = QLabel()
        self.language_label.setProperty("class", "ctrl_label")
        self.template_label = QLabel()
        self.template_label.setProperty("class", "ctrl_label")

        self.load_btn = QPushButton()
        self.open_btn = QPushButton()
        self.save_btn = QPushButton()
        self.load_btn.clicked.connect(self._load_template)
        self.open_btn.clicked.connect(self._open_file)
        self.save_btn.clicked.connect(self._save_file)

        for lbl, box in ((self.language_label, self.language_box), (self.template_label, self.template_box)):
            col = QVBoxLayout()
            col.setSpacing(2)
            col.addWidget(lbl)
            col.addWidget(box)
            layout.addLayout(col)

        for btn in (self.load_btn, self.open_btn, self.save_btn):
            layout.addWidget(btn, alignment=Qt.AlignBottom)
        return bar

    def _build_stage_bar(self) -> QFrame:
        bar = QFrame(objectName="stage_bar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(12)

        self.back_button = QPushButton(objectName="back_btn")
        self.back_button.hide()
        layout.addWidget(self.back_button)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        self.title_label = QLabel()
        self.title_label.setStyleSheet("font-weight:700; font-size:14px; color:#1c2230;")
        self.hint_label = QLabel()
        self.hint_label.setStyleSheet("color:#667085; font-size:12px;")
        title_col.addWidget(self.title_label)
        title_col.addWidget(self.hint_label)
        layout.addLayout(title_col)
        layout.addStretch()

        self.legend_widget = QWidget()
        legend_layout = QHBoxLayout(self.legend_widget)
        legend_layout.setContentsMargins(0, 0, 0, 0)
        legend_layout.setSpacing(12)
        self.legend_labels = {}
        for key, color in (("tension", "#d1431b"), ("compression", "#1d5fd1"), ("zero", "#8a93a3")):
            swatch = QFrame()
            swatch.setFixedSize(16, 4)
            swatch.setStyleSheet(f"background:{color}; border-radius:2px;")
            lbl = QLabel()
            lbl.setStyleSheet("font-size:12px; color:#1c2230;")
            self.legend_labels[key] = lbl
            item = QHBoxLayout()
            item.setSpacing(5)
            item.addWidget(swatch)
            item.addWidget(lbl)
            legend_layout.addLayout(item)
        layout.addWidget(self.legend_widget)
        return bar

    def _build_hud(self) -> None:
        self.hud = QFrame(self.canvas, objectName="hud_bar")
        self.hud.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        layout = QHBoxLayout(self.hud)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)

        self.hud_coords = QLabel("X: 0.00  Y: 0.00")
        self.hud_coords.setStyleSheet("font-family: Consolas, monospace; font-size: 12px; color: #1c2230; min-width: 112px;")
        layout.addWidget(self.hud_coords)

        self.snap_lbl = QLabel("Snap")
        self.snap_lbl.setStyleSheet("font-size: 12px; color: #667085;")
        layout.addWidget(self.snap_lbl)

        self.snap_box = QComboBox()
        self.snap_box.setStyleSheet("padding: 2px 6px; font-size: 12px;")
        for label, val in (("Auto (≤ 1)", None), ("1", 1.0), ("0.5", 0.5), ("0.25", 0.25), ("0.1", 0.1)):
            self.snap_box.addItem(label, val)
        self.snap_box.currentIndexChanged.connect(
            lambda: self.canvas.set_snap_step(self.snap_box.currentData())
        )
        layout.addWidget(self.snap_box)

        self.guides_btn = QPushButton("Guides", objectName="guides_btn")
        self.guides_btn.setCheckable(True)
        self.guides_btn.setChecked(True)
        self.guides_btn.setStyleSheet("padding: 2px 8px; font-size: 12px;")
        self.guides_btn.toggled.connect(self.canvas.set_guides_enabled)
        layout.addWidget(self.guides_btn)

        self.polar_lbl = QLabel("Polar")
        self.polar_lbl.setStyleSheet("font-size: 12px; color: #667085;")
        layout.addWidget(self.polar_lbl)

        self.polar_box = QComboBox()
        self.polar_box.setStyleSheet("padding: 2px 6px; font-size: 12px;")
        for label, deg in (("15°", 15), ("30°", 30), ("45°", 45), ("Off", 0)):
            self.polar_box.addItem(label, deg)
        self.polar_box.currentIndexChanged.connect(
            lambda: self.canvas.set_polar_step(self.polar_box.currentData())
        )
        layout.addWidget(self.polar_box)

        btn_out = QPushButton("−")
        self.hud_zoom = QLabel("100%")
        self.hud_zoom.setStyleSheet("min-width: 38px; font-size: 12px; color: #667085;")
        self.hud_zoom.setAlignment(Qt.AlignCenter)
        btn_in = QPushButton("+")
        btn_fit = QPushButton("Fit")
        for b in (btn_out, btn_in, btn_fit):
            b.setStyleSheet("padding: 2px 7px; font-size: 12px;")
        btn_out.clicked.connect(lambda: self.canvas.zoom_by(0.8))
        btn_in.clicked.connect(lambda: self.canvas.zoom_by(1.25))
        btn_fit.clicked.connect(self.canvas.fit_bounds)

        for w in (btn_out, self.hud_zoom, btn_in, btn_fit):
            layout.addWidget(w)
        self._position_hud()

    def eventFilter(self, obj, event) -> bool:
        if obj is self.canvas and event.type() == QEvent.Resize:
            self._position_hud()
        return super().eventFilter(obj, event)

    def _position_hud(self) -> None:
        if hasattr(self, "hud"):
            self.hud.adjustSize()
            self.hud.move(10, max(10, self.canvas.height() - self.hud.height() - 10))

    # ---- i18n ------------------------------------------------------------------
    def _retranslate(self) -> None:
        t = self.controller.t
        vi = self.controller.lang == "vi"
        self.setWindowTitle(t("app.title"))
        self.app_title.setText(t("app.title"))
        self.app_caption.setText(t("app.caption"))
        self.template_label.setText(t("ui.template"))
        self.language_label.setText(t("ui.language"))
        self.load_btn.setText(t("ui.load_template"))
        self.open_btn.setText(t("ui.open"))
        self.save_btn.setText(t("ui.save"))
        self.back_button.setText(t("ui.back"))
        self.snap_lbl.setText("Lưới" if vi else "Snap")
        self.guides_btn.setText("Gióng" if vi else "Guides")
        self.polar_lbl.setText("Góc" if vi else "Polar")
        for key, lbl in self.legend_labels.items():
            lbl.setText(t(f"ui.legend_{key}"))
        for i in range(self.template_box.count()):
            key = self.template_box.itemData(i)
            text = ("Mặt phẳng trống" if vi else "Blank space") if key == BLANK_KEY else t(f"template.{key}")
            self.template_box.setItemText(i, text)
        self.editors.retranslate(t)
        self._position_hud()

    # ---- actions ---------------------------------------------------------------
    def _load_template(self) -> None:
        key = self.template_box.currentData()
        data = _blank_truss() if key == BLANK_KEY else template_dict(key)
        self._load_data(data, fit=True)

    def _load_data(self, data: dict, fit: bool = False) -> None:
        self.editors.load(data)
        self.controller.load_dict(data)
        if fit:
            self.canvas.fit_bounds()

    def _language_changed(self) -> None:
        self.controller.set_language(self.language_box.currentData())
        self._retranslate()

    def _escape(self) -> None:
        self.canvas.cancel_connect_mode()
        if self.controller.view and self.controller.view.mode != "overview":
            self.controller.back()

    def _update_coords(self, wx: float, wy: float) -> None:
        self.hud_coords.setText(f"X: {wx:.2f}  Y: {wy:.2f}")
        self._position_hud()

    def _open_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "", "", "JSON (*.json)")
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                self._load_data(json.load(f), fit=True)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, self.controller.t("ui.error"), str(exc))

    def _save_file(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "", "truss.json", "JSON (*.json)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.controller.to_dict(), f, indent=2, ensure_ascii=False)

    # ---- CAD context menu ------------------------------------------------------
    def _open_context_menu(self, hit: dict, global_pos) -> None:
        menu = QMenu(self)
        kind = hit["kind"]
        if kind == "non_overview":
            menu.addAction(self.controller.t("ui.back"), self.controller.back)
            menu.addAction("Fit", self.canvas.fit_bounds)
        elif kind == "empty":
            x, y = hit["x"], hit["y"]
            menu.addAction(f"＋ Add node at ({x:g}, {y:g})", lambda: self._add_node(x, y))
            menu.addSeparator()
            menu.addAction("Reset view", self.canvas.fit_bounds)
        elif kind == "joint":
            pid = hit["id"]
            pt = next((p for p in self.controller.truss.points if p.id == pid), None)
            if pt:
                menu.addAction("╱ Connect member from here...",
                               lambda: self.canvas.start_connect_mode(pid, pt.x, pt.y))
                menu.addAction("↓ Add load...", lambda: self._prompt_add_load(pid))
                sub = menu.addMenu("Support")
                for skind in ("pin", "roller_y", "roller_x"):
                    sub.addAction(self.controller.t(f"support.{skind}"),
                                  lambda k=skind: self._set_support(pid, k))
                menu.addSeparator()
                menu.addAction("🔍 Inspect joint", lambda: self.controller.select("joint", pid))
                menu.addAction(f"🗑 Delete node {pid}", lambda: self._delete_node(pid))
        elif kind == "member":
            mid = hit["id"]
            menu.addAction("🔍 Inspect member", lambda: self.controller.select("member", mid))
            menu.addAction(f"🗑 Delete member {mid}", lambda: self._delete_member(mid))
        menu.exec(global_pos)

    def _next_id(self, rows: list, prefix: str) -> str:
        used = {r.get("id") for r in rows}
        n = len(rows) + 1
        while f"{prefix}{n}" in used:
            n += 1
        return f"{prefix}{n}"

    def _add_node(self, x: float, y: float) -> None:
        data = self.editors.to_dict()
        nid = self._next_id(data["points"], "P")
        data["points"].append({"id": nid, "name": nid, "x": str(x), "y": str(y)})
        self._load_data(data)

    def _finish_connect(self, from_id: str, wx: float, wy: float, snap_node_id) -> None:
        data = self.editors.to_dict()
        target_id = snap_node_id
        if not target_id:
            target_id = self._next_id(data["points"], "P")
            data["points"].append({"id": target_id, "name": target_id, "x": str(wx), "y": str(wy)})
        if target_id != from_id:
            if not data["materials"]:
                data["materials"].append({"id": "M1", "name": "M1", "A": "0.001", "E": "200", "density": "7850"})
            mid = self._next_id(data["members"], "T")
            data["members"].append({
                "id": mid, "name": mid, "start_point": from_id,
                "end_point": target_id, "material": data["materials"][0]["id"],
            })
        self._load_data(data)

    def _prompt_add_load(self, pid: str) -> None:
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Add load at {pid}")
        form = QFormLayout(dlg)
        fx, fy = QDoubleSpinBox(), QDoubleSpinBox()
        for box in (fx, fy):
            box.setRange(-1e9, 1e9)
            box.setDecimals(2)
        fy.setValue(-1000.0)
        form.addRow("Fx (N):", fx)
        form.addRow("Fy (N):", fy)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        form.addRow(btns)
        if dlg.exec() == QDialog.Accepted:
            data = self.editors.to_dict()
            lid = self._next_id(data["loads"], "L")
            data["loads"].append({"id": lid, "name": lid, "point": pid,
                                  "Fx": str(fx.value()), "Fy": str(fy.value())})
            self._load_data(data)

    def _set_support(self, pid: str, kind: str) -> None:
        data = self.editors.to_dict()
        existing = next((s for s in data["supports"] if s.get("point") == pid), None)
        if existing:
            existing["type"] = kind
        else:
            sid = self._next_id(data["supports"], "S")
            data["supports"].append({"id": sid, "name": sid, "point": pid, "type": kind})
        self._load_data(data)

    def _delete_node(self, pid: str) -> None:
        data = self.editors.to_dict()
        data["points"] = [p for p in data["points"] if p.get("id") != pid]
        data["members"] = [m for m in data["members"]
                           if m.get("start_point") != pid and m.get("end_point") != pid]
        data["loads"] = [l for l in data["loads"] if l.get("point") != pid]
        data["supports"] = [s for s in data["supports"] if s.get("point") != pid]
        self._load_data(data)

    def _delete_member(self, mid: str) -> None:
        data = self.editors.to_dict()
        data["members"] = [m for m in data["members"] if m.get("id") != mid]
        self._load_data(data)

    # ---- view ------------------------------------------------------------------
    def _refresh(self) -> None:
        view, t = self.controller.view, self.controller.t
        self.canvas.show_scene(view.scene)
        self.title_label.setText(view.scene.title)
        name = view.scene.title.split(" ", 1)[-1]
        self.hint_label.setText(t("ui.hint_overview") if view.mode == "overview"
                                else t(f"ui.hint_{view.mode}", name=name))
        self.back_button.setVisible(view.mode != "overview")
        self.legend_widget.setVisible(view.solved)
        self.results.show_view(view)
        self._position_hud()
