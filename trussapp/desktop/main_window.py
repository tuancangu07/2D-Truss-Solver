"""Main window of the desktop app, styled to match the CAD web UI."""
from __future__ import annotations

import json
import math

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QGuiApplication, QKeySequence, QPen, QShortcut
from PySide6.QtWidgets import (
    QAbstractSpinBox, QApplication, QComboBox, QDialog, QFileDialog, QFrame,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox,
    QPushButton, QScrollArea, QSizePolicy, QSplitter, QStyledItemDelegate,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ..core.templates import list_templates, template_dict
from ..presentation.i18n import LANGUAGES
from ..presentation.panels import Table
from .canvas import (
    SceneCanvas, create_point_by_angle, fmt_num, normalize_deg,
    reflect_point, reflect_vector, round_coord, step_decimals,
)
from .controller import AppController, ViewModel
from .editors import InputEditorsWidget

BLANK_KEY = "__blank__"
SUPPORT_KINDS = ["pin", "roller_y", "roller_x"]

APP_QSS = """
QMainWindow, QWidget#root {
    background: #0f131a;
    color: #e6e9ef;
    font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    font-size: 13px;
}
QFrame#topbar {
    background: #171c26;
    border-bottom: 1px solid #2a3140;
}
QFrame.card {
    background: #171c26;
    border: 1px solid #2a3140;
    border-radius: 10px;
}
QFrame#stage_bar {
    border-bottom: 1px solid #2a3140;
    background: transparent;
}
QFrame#hud_bar {
    background: rgba(23, 28, 38, 228);
    border: 1px solid #2a3140;
    border-radius: 8px;
}
QFrame#selection_bar {
    background: rgba(23, 28, 38, 240);
    border: 1px solid #6ea0ff;
    border-radius: 10px;
}
QLabel#connect_banner {
    background: #6ea0ff;
    color: #0b1220;
    border-radius: 14px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 700;
}
QLabel#app_title {
    font-size: 15px;
    font-weight: 700;
    letter-spacing: 0.5px;
    color: #e6e9ef;
}
QLabel#app_caption {
    font-size: 12px;
    color: #98a2b3;
}
QLabel.ctrl_label {
    font-size: 11px;
    color: #98a2b3;
}
QLabel#sel_summary {
    font-weight: 600;
    color: #6ea0ff;
    padding: 0 4px;
}
QFrame.hud_sep {
    background: #2a3140;
    max-width: 1px;
    min-width: 1px;
}
QPushButton {
    background: #171c26;
    color: #e6e9ef;
    border: 1px solid #2a3140;
    border-radius: 6px;
    padding: 5px 10px;
}
QPushButton:hover {
    border-color: #6ea0ff;
}
QPushButton#primary_btn, QPushButton#back_btn {
    background: #6ea0ff;
    color: #0b1220;
    border-color: #6ea0ff;
    font-weight: 600;
}
QPushButton.danger {
    color: #ff9a8f;
}
QPushButton.danger:hover {
    background: #321513;
    border-color: #ff9a8f;
}
QPushButton#btn_guides {
    padding: 2px 8px;
    font-size: 12px;
    color: #98a2b3;
}
QPushButton#btn_guides:checked {
    background: rgba(251, 113, 133, 38);
    border: 1px solid #fb7185;
    color: #fb7185;
    font-weight: 600;
}
QPushButton.hud_btn {
    padding: 2px 7px;
    font-size: 12px;
}
QPushButton.sel_btn {
    padding: 3px 8px;
    font-size: 12px;
}
QPushButton.row_del_btn {
    padding: 3px 6px;
    font-size: 12px;
    color: #98a2b3;
}
QPushButton.row_del_btn:hover {
    color: #ff9a8f;
    border-color: #ff9a8f;
}
QPushButton#add_row_btn {
    padding: 5px 10px;
    font-size: 12px;
}
QComboBox, QLineEdit {
    background: #171c26;
    color: #e6e9ef;
    border: 1px solid #2a3140;
    border-radius: 6px;
    padding: 4px 8px;
}
QComboBox:hover, QLineEdit:focus {
    border-color: #6ea0ff;
}
QComboBox::drop-down {
    border: none;
    width: 18px;
}
QComboBox QAbstractItemView {
    background: #171c26;
    color: #e6e9ef;
    border: 1px solid #2a3140;
    selection-background-color: #6ea0ff;
    selection-color: #0b1220;
}
QComboBox.hud_combo {
    padding: 2px 6px;
    font-size: 12px;
}
QTabWidget::pane {
    border: none;
    border-top: 1px solid #2a3140;
}
QTabBar {
    background: transparent;
}
QTabBar::tab {
    background: transparent;
    color: #98a2b3;
    padding: 5px 10px;
    border-radius: 6px;
    margin: 6px 2px;
    font-size: 13px;
}
QTabBar::tab:hover {
    color: #e6e9ef;
}
QTabBar::tab:selected {
    background: #6ea0ff;
    color: #0b1220;
    font-weight: 600;
}
QTableWidget {
    border: none;
    background: #171c26;
    color: #e6e9ef;
    gridline-color: #2a3140;
}
QHeaderView::section {
    background: #171c26;
    color: #98a2b3;
    font-weight: 600;
    font-size: 11px;
    border: none;
    padding: 3px 4px;
}
QScrollArea, QWidget#results_body {
    border: none;
    background: transparent;
}
QSplitter::handle {
    background: #0f131a;
}
QFrame#ctx_menu {
    background: #171c26;
    border: 1px solid #2a3140;
    border-radius: 10px;
}
QLabel.ctx_title {
    padding: 4px 8px 3px 8px;
    font-size: 11px;
    font-weight: 700;
    color: #98a2b3;
}
QFrame.ctx_sep {
    background: #2a3140;
    max-height: 1px;
    min-height: 1px;
    margin: 3px 2px;
}
QPushButton.ctx_item {
    border: none;
    border-radius: 6px;
    background: transparent;
    color: #e6e9ef;
    text-align: left;
    padding: 6px 9px;
    font-size: 13px;
}
QPushButton.ctx_item:hover {
    background: rgba(110, 160, 255, 36);
}
QPushButton.ctx_item_danger {
    border: none;
    border-radius: 6px;
    background: transparent;
    color: #ff9a8f;
    text-align: left;
    padding: 6px 9px;
    font-size: 13px;
}
QPushButton.ctx_item_danger:hover {
    background: #321513;
}
QPushButton.ctx_pill {
    padding: 4px 8px;
    font-size: 12px;
    border: 1px solid #2a3140;
    border-radius: 6px;
    background: transparent;
    color: #e6e9ef;
}
QPushButton.ctx_pill:hover {
    border-color: #6ea0ff;
}
QPushButton.ctx_pill_active {
    padding: 4px 8px;
    font-size: 12px;
    border: 1px solid #6ea0ff;
    border-radius: 6px;
    background: #6ea0ff;
    color: #0b1220;
    font-weight: 600;
}
QDialog#mini_modal {
    background: #171c26;
    border: 1px solid #2a3140;
    border-radius: 12px;
}
"""

STATUS_STYLE = {
    "solved": "background:#0f2a1b; color:#6ee7a0;",
    "indeterminate": "background:#2d2410; color:#f5c453;",
}
STATUS_ERROR_STYLE = "background:#321513; color:#ff9a8f;"


def _blank_truss() -> dict:
    return {
        "points": [],
        "members": [],
        "materials": [{"id": "M1", "name": "M1", "A": "0.001", "E": "200", "density": "7850"}],
        "loads": [],
        "supports": [],
    }


def _to_float(val, default: float = 0.0) -> float:
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


class _RowBorderDelegate(QStyledItemDelegate):
    """Draws subtle bottom divider lines on result table rows."""

    def paint(self, painter, option, index) -> None:
        super().paint(painter, option, index)
        painter.save()
        painter.setPen(QPen(QColor("#2a3140"), 1))
        rect = option.rect
        painter.drawLine(rect.left(), rect.bottom(), rect.right(), rect.bottom())
        painter.restore()


class ContextMenuPopup(QFrame):
    """Floating right-click menu matching the web UI's ContextMenu card."""

    def __init__(self, parent=None):
        super().__init__(parent, Qt.Popup | Qt.FramelessWindowHint)
        self.setObjectName("ctx_menu")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(6, 6, 6, 6)
        self._layout.setSpacing(2)

    def popup_entries(self, global_pos: QPoint, entries: list[dict]) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
            elif item.layout():
                while item.layout().count():
                    sub = item.layout().takeAt(0)
                    if sub.widget():
                        sub.widget().deleteLater()

        for entry in entries:
            if entry.get("sep"):
                sep = QFrame()
                sep.setProperty("class", "ctx_sep")
                self._layout.addWidget(sep)
            elif "title" in entry:
                lbl = QLabel(entry["title"].upper())
                lbl.setProperty("class", "ctx_title")
                self._layout.addWidget(lbl)
            elif "pills" in entry:
                row = QHBoxLayout()
                row.setContentsMargins(4, 2, 4, 2)
                row.setSpacing(5)
                for p in entry["pills"]:
                    btn = QPushButton(p["label"])
                    btn.setProperty("class", "ctx_pill_active" if p.get("active") else "ctx_pill")
                    act = p["action"]
                    btn.clicked.connect(lambda _chk=False, fn=act: (self.hide(), fn()))
                    row.addWidget(btn, 1)
                self._layout.addLayout(row)
            else:
                act = entry["action"]
                label_text = entry["label"]
                if entry.get("meta"):
                    label_text = f"{label_text}    {entry['meta']}"
                btn = QPushButton(label_text)
                btn.setProperty("class", "ctx_item_danger" if entry.get("danger") else "ctx_item")
                btn.clicked.connect(lambda _chk=False, fn=act: (self.hide(), fn()))
                self._layout.addWidget(btn)

        self.adjustSize()
        screen = QGuiApplication.screenAt(global_pos) or QGuiApplication.primaryScreen()
        geo = screen.availableGeometry()
        pad = 8
        x = max(geo.left() + pad, min(global_pos.x(), geo.right() - self.width() - pad))
        y = max(geo.top() + pad, min(global_pos.y(), geo.bottom() - self.height() - pad))
        self.move(x, y)
        self.show()


class MiniModalDialog(QDialog):
    """Compact dark-mode modal matching MiniModal in the web UI."""

    def __init__(self, parent, title: str, fields: list[dict], ok_label: str, cancel_label: str):
        super().__init__(parent, Qt.Dialog | Qt.FramelessWindowHint)
        self.setObjectName("mini_modal")
        self.setMinimumWidth(320)
        self._fields = fields
        self._inputs: dict[str, QLineEdit] = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(10)

        hdr = QLabel(title)
        hdr.setStyleSheet("font-size: 14px; font-weight: 700; color: #e6e9ef; margin-bottom: 2px;")
        layout.addWidget(hdr)

        for idx, f in enumerate(fields):
            lbl = QLabel(f["label"])
            lbl.setStyleSheet("font-size: 12px; color: #98a2b3;")
            inp = QLineEdit("" if f.get("value") is None else str(f["value"]))
            if f.get("placeholder"):
                inp.setPlaceholderText(f["placeholder"])
            layout.addWidget(lbl)
            layout.addWidget(inp)
            self._inputs[f["name"]] = inp
            if idx == 0:
                inp.setFocus()
                inp.selectAll()

        actions = QHBoxLayout()
        actions.setContentsMargins(0, 6, 0, 0)
        actions.addStretch()
        btn_cancel = QPushButton(cancel_label)
        btn_ok = QPushButton(ok_label)
        btn_ok.setObjectName("primary_btn")
        btn_cancel.clicked.connect(self.reject)
        btn_ok.clicked.connect(self.accept)
        actions.addWidget(btn_cancel)
        actions.addWidget(btn_ok)
        layout.addLayout(actions)

    def values(self) -> dict:
        out: dict = {}
        for f in self._fields:
            raw = self._inputs[f["name"]].text().strip()
            if f.get("type", "number") == "number":
                if raw == "" and f.get("required") is False:
                    out[f["name"]] = None
                else:
                    out[f["name"]] = _to_float(raw, 0.0)
            else:
                out[f["name"]] = raw
        return out


class ResultsView(QScrollArea):
    """Status line, issues and the result tables."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self._body = QWidget(objectName="results_body")
        self._layout = QVBoxLayout(self._body)
        self._layout.setAlignment(Qt.AlignTop)
        self._layout.setContentsMargins(12, 12, 12, 12)
        self._layout.setSpacing(6)
        self._row_delegate = _RowBorderDelegate(self)
        self.setWidget(self._body)

    def show_view(self, view: ViewModel) -> None:
        while self._layout.count():
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        status = QLabel(view.status_text)
        status.setWordWrap(True)
        status.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        status.setStyleSheet(
            "font-weight:600; padding:8px 10px; border-radius:8px;"
            + STATUS_STYLE.get(view.status, STATUS_ERROR_STYLE)
        )
        self._layout.addWidget(status)

        for issue in view.issues:
            label = QLabel("• " + issue)
            label.setWordWrap(True)
            label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            label.setStyleSheet("color:#ff9a8f; margin-top:2px;")
            self._layout.addWidget(label)

        for table in view.tables:
            self._add_table(table)

        self._layout.addStretch(1)

    def _add_table(self, table: Table) -> None:
        title = QLabel(table.title)
        title.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        title.setStyleSheet("font-weight:700; font-size:13px; color:#e6e9ef; margin-top:12px; margin-bottom:2px;")

        grid = QTableWidget(len(table.rows), len(table.columns))
        grid.setEditTriggers(QTableWidget.NoEditTriggers)
        grid.setSelectionMode(QTableWidget.NoSelection)
        grid.setFocusPolicy(Qt.NoFocus)
        grid.setShowGrid(False)
        grid.setItemDelegate(self._row_delegate)
        grid.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        grid.setStyleSheet(
            "QTableWidget { background: transparent; border: none; color: #e6e9ef; font-size: 12px; }"
            "QTableWidget::item { padding: 3px 8px 3px 0; }"
            "QHeaderView::section { background: transparent; color: #98a2b3; font-weight: 600; "
            "font-size: 12px; border: none; border-bottom: 1px solid #2a3140; padding: 3px 8px 3px 0; }"
        )
        if any(table.columns):
            grid.setHorizontalHeaderLabels(table.columns)
        else:
            grid.horizontalHeader().hide()
        grid.verticalHeader().hide()

        for r, row in enumerate(table.rows):
            grid.setRowHeight(r, 24)
            for c, value in enumerate(row):
                grid.setItem(r, c, QTableWidgetItem(value))

        hdr = grid.horizontalHeader()
        hdr.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        for c in range(len(table.columns)):
            hdr.setSectionResizeMode(c, QHeaderView.Stretch if c == len(table.columns) - 1 else QHeaderView.ResizeToContents)

        header_h = (hdr.height() or 24) if any(table.columns) else 0
        grid.setFixedHeight(header_h + len(table.rows) * 24 + 4)

        self._layout.addWidget(title)
        self._layout.addWidget(grid)

        if table.note:
            note = QLabel(table.note)
            note.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            note.setStyleSheet(
                "font-weight:600; margin-top:4px; color:" + ("#6ee7a0" if table.note_ok else "#ff9a8f")
            )
            self._layout.addWidget(note)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.controller = AppController()
        self.resize(1440, 860)
        self.setStyleSheet(APP_QSS)
        self._ctx_menu = ContextMenuPopup(self)

        root = QWidget(objectName="root")
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        root_layout.addWidget(self._build_topbar())

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(12, 12, 12, 12)

        left_card = QFrame()
        left_card.setProperty("class", "card")
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(0, 0, 0, 0)
        self.editors = InputEditorsWidget(self.controller.t)
        left_layout.addWidget(self.editors)

        center_card = QFrame()
        center_card.setProperty("class", "card")
        center_layout = QVBoxLayout(center_card)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(0)
        center_layout.addWidget(self._build_stage_bar())

        self.canvas = SceneCanvas()
        center_layout.addWidget(self.canvas, 1)
        self._build_overlays()

        right_card = QFrame()
        right_card.setProperty("class", "card")
        right_layout = QVBoxLayout(right_card)
        right_layout.setContentsMargins(0, 0, 0, 0)
        self.results = ResultsView()
        right_layout.addWidget(self.results)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(12)
        for card in (left_card, center_card, right_card):
            splitter.addWidget(card)
        splitter.setSizes([310, 710, 420])
        content_layout.addWidget(splitter)
        root_layout.addWidget(content, 1)
        self.setCentralWidget(root)

        self.editors.data_changed.connect(self._on_table_edited)
        self.canvas.selected.connect(self.controller.select)
        self.canvas.pointer_moved.connect(self._update_coords)
        self.canvas.zoom_changed.connect(lambda pct: self.hud_zoom.setText(f"{pct}%"))
        self.canvas.context_requested.connect(self._open_context_menu)
        self.canvas.nodes_moved.connect(self._update_multiple_points)
        self.canvas.selection_changed.connect(self._update_selection_bar)
        self.canvas.tool_picked.connect(self._handle_tool_pick)
        self.canvas.tool_cancelled.connect(self._cancel_tool)
        self.canvas.resized.connect(self._position_overlays)
        self.back_button.clicked.connect(lambda: self.controller.back())

        QShortcut(QKeySequence(Qt.Key_Escape), self, activated=self._escape)
        QShortcut(QKeySequence("Ctrl+A"), self, activated=self._shortcut_select_all)
        QShortcut(QKeySequence("Ctrl+D"), self, activated=self._shortcut_copy)
        QShortcut(QKeySequence(Qt.Key_Delete), self, activated=self._shortcut_delete)
        QShortcut(QKeySequence(Qt.Key_Backspace), self, activated=self._shortcut_delete)

        self.controller.changed.connect(self._refresh)

        self._retranslate()
        self._load_template()

    def _build_topbar(self) -> QFrame:
        bar = QFrame(objectName="topbar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 10, 16, 10)
        layout.setSpacing(8)

        brand = QVBoxLayout()
        brand.setSpacing(2)
        self.app_title = QLabel(objectName="app_title")
        self.app_caption = QLabel(objectName="app_caption")
        brand.addWidget(self.app_title)
        brand.addWidget(self.app_caption)
        layout.addLayout(brand)
        layout.addStretch()

        self.language_box = QComboBox()
        self.language_box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        for code, name in LANGUAGES.items():
            self.language_box.addItem(name, code)
        self.language_box.currentIndexChanged.connect(self._language_changed)

        self.template_box = QComboBox()
        self.template_box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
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
        for w in (self.language_box, self.template_box, self.load_btn, self.open_btn, self.save_btn):
            w.setFixedHeight(30)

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
        self.title_label.setStyleSheet("font-weight:700; font-size:14px; color:#e6e9ef;")
        self.hint_label = QLabel()
        self.hint_label.setStyleSheet("color:#98a2b3; font-size:12px;")
        title_col.addWidget(self.title_label)
        title_col.addWidget(self.hint_label)
        layout.addLayout(title_col)
        layout.addStretch()

        self.legend_widget = QWidget()
        legend_layout = QHBoxLayout(self.legend_widget)
        legend_layout.setContentsMargins(0, 0, 0, 0)
        legend_layout.setSpacing(12)
        self.legend_labels = {}
        for key, color in (("tension", "#ff7a4d"), ("compression", "#6ea6ff"), ("zero", "#7c8597")):
            swatch = QFrame()
            swatch.setFixedSize(18, 4)
            swatch.setStyleSheet(f"background:{color}; border-radius:2px;")
            lbl = QLabel()
            lbl.setStyleSheet("font-size:12px; color:#e6e9ef;")
            self.legend_labels[key] = lbl
            item = QHBoxLayout()
            item.setSpacing(5)
            item.addWidget(swatch)
            item.addWidget(lbl)
            legend_layout.addLayout(item)
        layout.addWidget(self.legend_widget)
        return bar

    def _build_overlays(self) -> None:
        self.connect_banner = QLabel(self.canvas, objectName="connect_banner")
        self.connect_banner.hide()

        self.selection_bar = QFrame(self.canvas, objectName="selection_bar")
        sel_lay = QHBoxLayout(self.selection_bar)
        sel_lay.setContentsMargins(10, 5, 10, 5)
        sel_lay.setSpacing(6)
        self.sel_summary = QLabel(objectName="sel_summary")
        self.btn_sel_copy = QPushButton()
        self.btn_sel_mirror_v = QPushButton()
        self.btn_sel_mirror_h = QPushButton()
        self.btn_sel_delete = QPushButton()
        self.btn_sel_clear = QPushButton("✕")
        self.btn_sel_clear.setToolTip("ESC")
        for b in (self.btn_sel_copy, self.btn_sel_mirror_v, self.btn_sel_mirror_h, self.btn_sel_delete, self.btn_sel_clear):
            b.setProperty("class", "sel_btn danger" if b is self.btn_sel_delete else "sel_btn")
        self.btn_sel_copy.clicked.connect(lambda: self._start_copy_interactive())
        self.btn_sel_mirror_v.clicked.connect(lambda: self._start_mirror("vertical"))
        self.btn_sel_mirror_h.clicked.connect(lambda: self._start_mirror("horizontal"))
        self.btn_sel_delete.clicked.connect(self._delete_selection)
        self.btn_sel_clear.clicked.connect(self.canvas.clear_selection)
        for w in (self.sel_summary, self.btn_sel_copy, self.btn_sel_mirror_v, self.btn_sel_mirror_h, self.btn_sel_delete, self.btn_sel_clear):
            sel_lay.addWidget(w)
        self.selection_bar.hide()

        self.hud = QFrame(self.canvas, objectName="hud_bar")
        layout = QHBoxLayout(self.hud)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)

        self.hud_coords = QLabel("X: 0.00  Y: 0.00")
        self.hud_coords.setStyleSheet("font-family: Consolas, 'Cascadia Mono', monospace; min-width: 124px; color: #e6e9ef;")
        layout.addWidget(self.hud_coords)

        layout.addWidget(self._make_hud_sep())

        self.lbl_snap = QLabel("Snap")
        self.lbl_snap.setStyleSheet("color: #98a2b3; font-size: 12px;")
        layout.addWidget(self.lbl_snap)

        self.snap_box = QComboBox()
        self.snap_box.setProperty("class", "hud_combo")
        self.snap_box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        for label, val in (("Auto (≤ 1)", None), ("1", 1.0), ("0.5", 0.5), ("0.25", 0.25), ("0.2", 0.2), ("0.1", 0.1)):
            self.snap_box.addItem(label, val)
        self.snap_box.currentIndexChanged.connect(
            lambda: self.canvas.set_snap_step(self.snap_box.currentData())
        )
        layout.addWidget(self.snap_box)

        self.btn_guides = QPushButton("Guides", objectName="btn_guides")
        self.btn_guides.setCheckable(True)
        self.btn_guides.setChecked(True)
        self.btn_guides.clicked.connect(lambda checked: self.canvas.set_guides_enabled(checked))
        layout.addWidget(self.btn_guides)

        self.lbl_polar = QLabel("Polar")
        self.lbl_polar.setStyleSheet("color: #98a2b3; font-size: 12px;")
        layout.addWidget(self.lbl_polar)

        self.polar_box = QComboBox()
        self.polar_box.setProperty("class", "hud_combo")
        self.polar_box.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        for label, deg in (("15°", 15.0), ("30°", 30.0), ("45°", 45.0), ("Off", 0.0)):
            self.polar_box.addItem(label, deg)
        self.polar_box.currentIndexChanged.connect(
            lambda: self.canvas.set_polar_step(self.polar_box.currentData())
        )
        layout.addWidget(self.polar_box)

        layout.addWidget(self._make_hud_sep())

        btn_out = QPushButton("−")
        btn_out.setProperty("class", "hud_btn")
        self.hud_zoom = QLabel("100%")
        self.hud_zoom.setStyleSheet("min-width: 40px; color: #98a2b3; font-size: 12px;")
        self.hud_zoom.setAlignment(Qt.AlignCenter)
        btn_in = QPushButton("+")
        btn_in.setProperty("class", "hud_btn")
        self.btn_fit = QPushButton("Fit")
        self.btn_fit.setProperty("class", "hud_btn")
        btn_out.clicked.connect(lambda: self.canvas.zoom_by(0.8))
        btn_in.clicked.connect(lambda: self.canvas.zoom_by(1.25))
        self.btn_fit.clicked.connect(self.canvas.fit_bounds)

        for w in (btn_out, self.hud_zoom, btn_in, self.btn_fit):
            layout.addWidget(w)
        self.hud.adjustSize()

    @staticmethod
    def _make_hud_sep() -> QFrame:
        sep = QFrame()
        sep.setProperty("class", "hud_sep")
        sep.setFixedHeight(16)
        return sep

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._position_overlays()

    def _position_overlays(self) -> None:
        if not hasattr(self, "hud"):
            return
        cw = self.canvas.width()
        ch = self.canvas.height()
        self.hud.adjustSize()
        self.hud.move(10, max(10, ch - self.hud.height() - 10))
        if self.connect_banner.isVisible():
            self.connect_banner.adjustSize()
            self.connect_banner.move(max(10, (cw - self.connect_banner.width()) // 2), 10)
        if self.selection_bar.isVisible():
            self.selection_bar.adjustSize()
            self.selection_bar.move(max(10, (cw - self.selection_bar.width()) // 2), 10)

    def _retranslate(self) -> None:
        t = self.controller.t
        ct = self.controller.cad_t
        self.setWindowTitle(t("app.title"))
        self.app_title.setText(t("app.title"))
        self.app_caption.setText(t("app.caption"))
        self.template_label.setText(t("ui.template"))
        self.language_label.setText(t("ui.language"))
        self.load_btn.setText(t("ui.load_template"))
        self.open_btn.setText(t("ui.open"))
        self.save_btn.setText(t("ui.save"))
        self.back_button.setText(t("ui.back"))

        self.lbl_snap.setText(ct("cad.snap"))
        self.snap_box.setItemText(0, ct("cad.auto"))
        self.btn_guides.setText(ct("cad.guides"))
        self.lbl_polar.setText(ct("cad.polar"))
        self.polar_box.setItemText(3, ct("cad.off"))
        self.btn_fit.setText(ct("cad.fit"))

        self.btn_sel_copy.setText(ct("cad.copy_interactive"))
        self.btn_sel_mirror_v.setText(ct("cad.mirror_v"))
        self.btn_sel_mirror_h.setText(ct("cad.mirror_h"))
        self.btn_sel_delete.setText(ct("cad.del_selected"))

        for key, lbl in self.legend_labels.items():
            lbl.setText(t(f"ui.legend_{key}"))
        for i in range(self.template_box.count()):
            key = self.template_box.itemData(i)
            text = ct("cad.blank_space") if key == BLANK_KEY else t(f"template.{key}")
            self.template_box.setItemText(i, text)

        self.editors.retranslate(t)
        self._update_selection_bar(self.canvas.selected_nodes, self.canvas.selected_members)
        self._position_overlays()

    def _load_template(self) -> None:
        self._cancel_
