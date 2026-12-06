"""Main window of the desktop app, styled to match the CAD web UI."""
from __future__ import annotations

import json
import math

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QBrush, QColor, QGuiApplication, QKeySequence, QPen, QShortcut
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
    letter-spacing: 0.4px;
    color: #e6e9ef;
    padding: 2px 0;
}
QLabel#app_caption {
    font-size: 12px;
    color: #98a2b3;
    padding: 1px 0;
}
QLabel.ctrl_label {
    font-size: 11px;
    color: #98a2b3;
    padding: 1px 0;
}
QLabel#sel_summary {
    font-weight: 600;
    color: #6ea0ff;
    padding: 2px 4px;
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
    padding: 3px 9px;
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
    padding: 3px 8px;
    font-size: 12px;
}
QPushButton.sel_btn {
    padding: 3px 8px;
    font-size: 12px;
}
QPushButton.row_del_btn {
    padding: 0px;
    font-size: 11px;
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
    padding: 5px 8px;
    min-height: 22px;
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
    outline: 0;
}
QComboBox QAbstractItemView::item {
    padding: 5px 10px;
    min-height: 24px;
}
QComboBox.hud_combo {
    padding: 3px 8px;
    min-height: 20px;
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
    padding: 6px 10px;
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
    padding: 5px 4px;
    min-height: 22px;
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
        hdr.setStyleSheet("font-size: 14px; font-weight: 700; color: #e6e9ef; padding: 2px 0;")
        layout.addWidget(hdr)

        for idx, f in enumerate(fields):
            lbl = QLabel(f["label"])
            lbl.setStyleSheet("font-size: 12px; color: #98a2b3; padding: 1px 0;")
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
        btn_ok.setDefault(True)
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
            "font-weight:600; padding:9px 10px; border-radius:8px;"
            + STATUS_STYLE.get(view.status, STATUS_ERROR_STYLE)
        )
        self._layout.addWidget(status)

        for issue in view.issues:
            label = QLabel("• " + issue)
            label.setWordWrap(True)
            label.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            label.setStyleSheet("color:#ff9a8f; margin-top:2px; padding:2px 0;")
            self._layout.addWidget(label)

        for table in view.tables:
            self._add_table(table)

        self._layout.addStretch(1)

    @staticmethod
    def _state_brush(text: str) -> QBrush | None:
        low = text.strip().lower()
        if low in ("kéo", "tension", "traction"):
            return QBrush(QColor("#ff7a4d"))
        if low in ("nén", "compression"):
            return QBrush(QColor("#6ea6ff"))
        if low in ("thanh 0", "zero", "zero-force", "0"):
            return QBrush(QColor("#7c8597"))
        return None

    def _add_table(self, table: Table) -> None:
        title = QLabel(table.title)
        title.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        title.setStyleSheet("font-weight:700; font-size:13px; color:#e6e9ef; margin-top:12px; padding:2px 0;")

        row_h = 30
        grid = QTableWidget(len(table.rows), len(table.columns))
        grid.setEditTriggers(QTableWidget.NoEditTriggers)
        grid.setSelectionMode(QTableWidget.NoSelection)
        grid.setFocusPolicy(Qt.NoFocus)
        grid.setShowGrid(False)
        grid.setItemDelegate(self._row_delegate)
        grid.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        grid.setStyleSheet(
            "QTableWidget { background: transparent; border: none; color: #e6e9ef; font-size: 12px; }"
            "QTableWidget::item { padding: 4px 10px 4px 0; }"
            "QHeaderView::section { background: transparent; color: #98a2b3; font-weight: 600; "
            "font-size: 12px; border: none; border-bottom: 1px solid #2a3140; padding: 5px 10px 5px 0; }"
        )
        if any(table.columns):
            grid.setHorizontalHeaderLabels(table.columns)
        else:
            grid.horizontalHeader().hide()
        grid.verticalHeader().hide()

        for r, row in enumerate(table.rows):
            grid.setRowHeight(r, row_h)
            for c, value in enumerate(row):
                cell = QTableWidgetItem(value)
                brush = self._state_brush(value)
                if brush is not None:
                    cell.setForeground(brush)
                grid.setItem(r, c, cell)

        hdr = grid.horizontalHeader()
        hdr.setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        hdr.setMinimumHeight(30)
        for c in range(len(table.columns)):
            hdr.setSectionResizeMode(c, QHeaderView.Stretch if c == len(table.columns) - 1 else QHeaderView.ResizeToContents)

        header_h = max(30, hdr.sizeHint().height()) if any(table.columns) else 0
        grid.setFixedHeight(header_h + len(table.rows) * row_h + 4)

        self._layout.addWidget(title)
        self._layout.addWidget(grid)

        if table.note:
            note = QLabel(table.note)
            note.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            note.setStyleSheet(
                "font-weight:600; margin-top:4px; padding:2px 0; color:" + ("#6ee7a0" if table.note_ok else "#ff9a8f")
            )
            self._layout.addWidget(note)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.controller = AppController()
        self.resize(1440, 860)
        self.setStyleSheet(APP_QSS)
        self._ctx_menu = ContextMenuPopup(self)
        self._first_shown = False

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
        left_card.setMinimumWidth(280)
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(0, 0, 0, 0)
        self.editors = InputEditorsWidget(self.controller.t)
        left_layout.addWidget(self.editors)

        center_card = QFrame()
        center_card.setProperty("class", "card")
        center_card.setMinimumWidth(420)
        center_layout = QVBoxLayout(center_card)
        center_layout.setContentsMargins(0, 0, 0, 0)
        center_layout.setSpacing(0)
        center_layout.addWidget(self._build_stage_bar())

        self.canvas = SceneCanvas()
        center_layout.addWidget(self.canvas, 1)
        self._build_overlays()

        right_card = QFrame()
        right_card.setProperty("class", "card")
        right_card.setMinimumWidth(340)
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

    def showEvent(self, event) -> None:
        super().showEvent(event)
        if not self._first_shown:
            self._first_shown = True
            self.canvas.fit_bounds()
            self._position_overlays()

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
            w.setMinimumHeight(34)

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
        title_col.setSpacing(2)
        self.title_label = QLabel()
        self.title_label.setStyleSheet("font-weight:700; font-size:14px; color:#e6e9ef; padding:2px 0;")
        self.hint_label = QLabel()
        self.hint_label.setStyleSheet("color:#98a2b3; font-size:12px; padding:1px 0;")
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
            lbl.setStyleSheet("font-size:12px; color:#e6e9ef; padding:2px 0;")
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
        self.hud_coords.setStyleSheet("font-family: Consolas, 'Cascadia Mono', monospace; min-width: 138px; color: #e6e9ef;")
        layout.addWidget(self.hud_coords)

        layout.addWidget(self._make_hud_sep())

        self.lbl_snap = QLabel("Snap")
        self.lbl_snap.setStyleSheet("color: #98a2b3; font-size: 12px; padding: 2px 0;")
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
        self.lbl_polar.setStyleSheet("color: #98a2b3; font-size: 12px; padding: 2px 0;")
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
        for w in (self.snap_box, self.polar_box, self.btn_guides, self.btn_fit):
            w.adjustSize()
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

        self.template_box.adjustSize()
        self.language_box.adjustSize()
        self.editors.retranslate(t)
        self._update_selection_bar(self.canvas.selected_nodes, self.canvas.selected_members)
        self._position_overlays()

    def _load_template(self) -> None:
        self._cancel_tool()
        self.canvas.clear_selection()
        key = self.template_box.currentData()
        data = _blank_truss() if key == BLANK_KEY else template_dict(key)
        self._load_data(data, fit=True)

    def _on_table_edited(self) -> None:
        data = self.editors.to_dict()
        self._sync_canvas_model(data)
        self.controller.load_dict(data)

    def _load_data(self, data: dict, fit: bool = False) -> None:
        self.editors.load(data)
        self._sync_canvas_model(data)
        self.controller.load_dict(data)
        if fit:
            self.canvas.fit_bounds()

    def _sync_canvas_model(self, data: dict) -> None:
        pts = []
        for p in data.get("points") or []:
            try:
                pts.append({
                    "id": p.get("id", ""),
                    "name": p.get("name", p.get("id", "")),
                    "x": float(p["x"]),
                    "y": float(p["y"]),
                })
            except (KeyError, TypeError, ValueError):
                continue
        self.canvas.set_model_data(pts, data.get("members") or [])

    def _next_id(self, rows: list[dict], prefix: str, used_extra: set[str] | None = None) -> str:
        used = {r.get("id", "") for r in rows}
        if used_extra:
            used.update(used_extra)
        n = len(rows) + 1
        while f"{prefix}{n}" in used:
            n += 1
        nid = f"{prefix}{n}"
        if used_extra is not None:
            used_extra.add(nid)
        return nid

    def _ensure_material(self, data: dict) -> str:
        mats = data.setdefault("materials", [])
        if not mats:
            mats.append({"id": "M1", "name": "M1", "A": "0.001", "E": "200", "density": "7850"})
        return mats[0]["id"]

    def _find_coincident_point(self, points: list[dict], x: float, y: float, tol: float = 1e-5) -> dict | None:
        for p in points:
            try:
                if math.hypot(float(p["x"]) - x, float(p["y"]) - y) <= tol:
                    return p
            except (KeyError, TypeError, ValueError):
                continue
        return None

    def _member_exists(self, members: list[dict], a: str, b: str) -> bool:
        return any(
            (m.get("start_point") == a and m.get("end_point") == b)
            or (m.get("start_point") == b and m.get("end_point") == a)
            for m in members
        )

    @staticmethod
    def _is_typing_in_input() -> bool:
        w = QApplication.focusWidget()
        return isinstance(w, (QLineEdit, QAbstractSpinBox, QComboBox))

    def _shortcut_select_all(self) -> None:
        if self._is_typing_in_input() or not self.canvas.is_overview():
            return
        data = self.editors.to_dict()
        self.canvas.set_selection(
            {p["id"] for p in data.get("points", []) if p.get("id")},
            {m["id"] for m in data.get("members", []) if m.get("id")},
        )

    def _shortcut_copy(self) -> None:
        if self._is_typing_in_input() or not self.canvas.is_overview():
            return
        if self.canvas.selected_nodes or self.canvas.selected_members:
            self._start_copy_interactive()

    def _shortcut_delete(self) -> None:
        if self._is_typing_in_input() or not self.canvas.is_overview():
            return
        if self.canvas.selected_nodes or self.canvas.selected_members:
            self._delete_selection()

    def _escape(self) -> None:
        if self._ctx_menu.isVisible():
            self._ctx_menu.hide()
            return
        if self.canvas.tool_mode is not None:
            self._cancel_tool()
            return
        if self.canvas.selected_nodes or self.canvas.selected_members:
            self.canvas.clear_selection()
            return
        if self.controller.view and self.controller.view.mode != "overview":
            self.controller.back()

    def _language_changed(self) -> None:
        self.controller.set_language(self.language_box.currentData())
        self._retranslate()

    def _update_coords(self, wx: float, wy: float, step: float) -> None:
        d = max(2, step_decimals(step))
        self.hud_coords.setText(f"X: {wx:.{d}f}  Y: {wy:.{d}f}")

    def _set_banner(self, text: str | None) -> None:
        if not text:
            self.connect_banner.hide()
        else:
            self.connect_banner.setText(text)
            self.connect_banner.show()
        self._update_selection_bar(self.canvas.selected_nodes, self.canvas.selected_members)
        self._position_overlays()

    def _update_selection_bar(self, nodes: set[str], members: set[str]) -> None:
        n, m = len(nodes), len(members)
        if (n == 0 and m == 0) or self.canvas.tool_mode is not None:
            self.selection_bar.hide()
            return
        self.sel_summary.setText(self.controller.cad_t("cad.sel_summary", n=n, m=m))
        self.selection_bar.show()
        self._position_overlays()

    def _cancel_tool(self) -> None:
        self.canvas.set_tool_mode(None)
        self._set_banner(None)

    def _open_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "", "", "JSON (*.json)")
        if not path:
            return
        try:
            self._cancel_tool()
            self.canvas.clear_selection()
            with open(path, encoding="utf-8") as f:
                self._load_data(json.load(f), fit=True)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, self.controller.t("ui.error"), str(exc))

    def _save_file(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "", "truss.json", "JSON (*.json)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.controller.to_dict(), f, indent=2, ensure_ascii=False)

    def _extract_subgraph(self, seed_nodes: set[str] | None = None, seed_members: set[str] | None = None) -> dict:
        data = self.editors.to_dict()
        node_ids = set(self.canvas.selected_nodes if seed_nodes is None else seed_nodes)
        member_set = set(self.canvas.selected_members if seed_members is None else seed_members)
        members = []

        for m in data.get("members", []):
            sp, ep = m.get("start_point"), m.get("end_point")
            if m.get("id") in member_set or (sp in node_ids and ep in node_ids):
                members.append(dict(m))
                if sp:
                    node_ids.add(sp)
                if ep:
                    node_ids.add(ep)

        points = []
        for p in data.get("points", []):
            if p.get("id") in node_ids:
                try:
                    points.append({**p, "x": float(p["x"]), "y": float(p["y"])})
                except (KeyError, TypeError, ValueError):
                    continue

        loads = [
            {**l, "Fx": _to_float(l.get("Fx")), "Fy": _to_float(l.get("Fy"))}
            for l in data.get("loads", [])
            if l.get("point") in node_ids
        ]
        supports = [dict(s) for s in data.get("supports", []) if s.get("point") in node_ids]
        return {"points": points, "members": members, "loads": loads, "supports": supports}

    def _start_copy_interactive(self, seed_nodes: set[str] | None = None, seed_members: set[str] | None = None) -> None:
        subgraph = self._extract_subgraph(seed_nodes, seed_members)
        if not subgraph["points"]:
            return
        base = sorted(subgraph["points"], key=lambda p: (p["x"], p["y"]))[0]
        self.canvas.set_tool_mode({
            "type": "copy",
            "base_x": base["x"],
            "base_y": base["y"],
            "subgraph": subgraph,
        })
        self._set_banner(self.controller.cad_t("cad.copy_hint"))

    def _prompt_copy_offset(self, seed_nodes: set[str] | None = None, seed_members: set[str] | None = None) -> None:
        subgraph = self._extract_subgraph(seed_nodes, seed_members)
        if not subgraph["points"]:
            return
        ct = self.controller.cad_t
        dlg = MiniModalDialog(
            self,
            title=ct("cad.modal_copy_offset"),
            fields=[
                {"name": "dx", "label": "Δx", "type": "number", "value": 4},
                {"name": "dy", "label": "Δy", "type": "number", "value": 0},
            ],
            ok_label=ct("cad.save"),
            cancel_label=ct("cad.cancel"),
        )
        if dlg.exec() == QDialog.Accepted:
            vals = dlg.values()
            self._apply_copy(subgraph, vals["dx"], vals["dy"])

    def _apply_copy(self, subgraph: dict, dx: float, dy: float) -> None:
        if not subgraph["points"]:
            return
        data = self.editors.to_dict()
        used_pts: set[str] = set()
        used_mbs: set[str] = set()
        used_lds: set[str] = set()
        id_map: dict[str, str] = {}
        new_nodes: set[str] = set()
        new_members: set[str] = set()

        for p in subgraph["points"]:
            nx = round_coord(p["x"] + dx)
            ny = round_coord(p["y"] + dy)
            existing = self._find_coincident_point(data["points"], nx, ny)
            if existing:
                id_map[p["id"]] = existing["id"]
                new_nodes.add(existing["id"])
            else:
                nid = self._next_id(data["points"], "P", used_pts)
                data["points"].append({"id": nid, "name": nid, "x": fmt_num(nx, 6), "y": fmt_num(ny, 6)})
                id_map[p["id"]] = nid
                new_nodes.add(nid)

        default_mat = self._ensure_material(data)
        for m in subgraph["members"]:
            a = id_map.get(m["start_point"])
            b = id_map.get(m["end_point"])
            if not a or not b or a == b or self._member_exists(data["members"], a, b):
                continue
            mid = self._next_id(data["members"], "T", used_mbs)
            data["members"].append({
                "id": mid,
                "name": mid,
                "start_point": a,
                "end_point": b,
                "material": m.get("material") or default_mat,
            })
            new_members.add(mid)

        for l in subgraph["loads"]:
            target_pt = id_map.get(l["point"])
            if not target_pt:
                continue
            lid = self._next_id(data["loads"], "L", used_lds)
            data["loads"].append({
                "id": lid,
                "name": lid,
                "point": target_pt,
                "Fx": fmt_num(l["Fx"], 6),
                "Fy": fmt_num(l["Fy"], 6),
            })

        self._load_data(data)
        self.canvas.set_selection(new_nodes, new_members)

    def _start_mirror(self, axis_mode: str, seed_nodes: set[str] | None = None, seed_members: set[str] | None = None) -> None:
        subgraph = self._extract_subgraph(seed_nodes, seed_members)
        if not subgraph["points"]:
            return
        self.canvas.set_tool_mode({
            "type": "mirror",
            "axis_mode": axis_mode,
            "p1": None,
            "subgraph": subgraph,
        })
        key = {
            "vertical": "cad.mirror_v_hint",
            "horizontal": "cad.mirror_h_hint",
        }.get(axis_mode, "cad.mirror_2pt_1")
        self._set_banner(self.controller.cad_t(key))

    def _apply_mirror(self, subgraph: dict, p1: tuple[float, float], p2: tuple[float, float]) -> None:
        if not subgraph["points"]:
            return
        data = self.editors.to_dict()
        used_pts: set[str] = set()
        used_mbs: set[str] = set()
        used_lds: set[str] = set()
        used_sps: set[str] = set()
        id_map: dict[str, str] = {}
        welded_ids: set[str] = set()
        new_nodes: set[str] = set()
        new_members: set[str] = set()

        for p in subgraph["points"]:
            rx, ry = reflect_point(p["x"], p["y"], p1[0], p1[1], p2[0], p2[1])
            existing = self._find_coincident_point(data["points"], rx, ry)
            if existing:
                id_map[p["id"]] = existing["id"]
                welded_ids.add(existing["id"])
                new_nodes.add(existing["id"])
            else:
                nid = self._next_id(data["points"], "P", used_pts)
                data["points"].append({"id": nid, "name": nid, "x": fmt_num(rx, 6), "y": fmt_num(ry, 6)})
                id_map[p["id"]] = nid
                new_nodes.add(nid)

        default_mat = self._ensure_material(data)
        for m in subgraph["members"]:
            a = id_map.get(m["start_point"])
            b = id_map.get(m["end_point"])
            if not a or not b or a == b or self._member_exists(data["members"], a, b):
                continue
            mid = self._next_id(data["members"], "T", used_mbs)
            data["members"].append({
                "id": mid,
                "name": mid,
                "start_point": a,
                "end_point": b,
                "material": m.get("material") or default_mat,
            })
            new_members.add(mid)

        for l in subgraph["loads"]:
            target_pt = id_map.get(l["point"])
            if not target_pt or target_pt in welded_ids:
                continue
            rfx, rfy = reflect_vector(l["Fx"], l["Fy"], p1[0], p1[1], p2[0], p2[1])
            lid = self._next_id(data["loads"], "L", used_lds)
            data["loads"].append({
                "id": lid,
                "name": lid,
                "point": target_pt,
                "Fx": fmt_num(rfx, 6),
                "Fy": fmt_num(rfy, 6),
            })

        for s in subgraph["supports"]:
            target_pt = id_map.get(s["point"])
            if not target_pt or target_pt in welded_ids:
                continue
            if any(ex.get("point") == target_pt for ex in data["supports"]):
                continue
            sid = self._next_id(data["supports"], "S", used_sps)
            data["supports"].append({"id": sid, "name": sid, "point": target_pt, "type": s["type"]})

        self._load_data(data)
        self.canvas.set_selection(new_nodes, new_members)

    def _append_selection_entries(self, items: list[dict], seed_nodes: set[str] | None = None,
                                  seed_members: set[str] | None = None) -> None:
        sub = self._extract_subgraph(seed_nodes, seed_members)
        if not sub["points"]:
            return
        ct = self.controller.cad_t
        items.extend([
            {"sep": True},
            {"title": ct("cad.sel_title", n=len(sub["points"]), m=len(sub["members"]))},
            {"label": ct("cad.copy_interactive"), "action": lambda: self._start_copy_interactive(seed_nodes, seed_members)},
            {"label": ct("cad.copy_offset"), "action": lambda: self._prompt_copy_offset(seed_nodes, seed_members)},
            {"label": ct("cad.mirror_v"), "action": lambda: self._start_mirror("vertical", seed_nodes, seed_members)},
            {"label": ct("cad.mirror_h"), "action": lambda: self._start_mirror("horizontal", seed_nodes, seed_members)},
            {"label": ct("cad.mirror_2pt"), "action": lambda: self._start_mirror("two_point", seed_nodes, seed_members)},
        ])

    def _open_context_menu(self, hit: dict, global_pos: QPoint) -> None:
        ct = self.controller.cad_t
        kind = hit["kind"]

        if kind == "non_overview":
            self._ctx_menu.popup_entries(global_pos, [
                {"label": ct("cad.back_overview"), "action": self.controller.back},
                {"label": ct("cad.reset_view"), "action": self.canvas.fit_bounds},
            ])
            return

        data = self.editors.to_dict()

        if kind == "empty":
            x, y = hit["x"], hit["y"]
            sx, sy = fmt_num(x, 3), fmt_num(y, 3)
            items: list[dict] = [
                {"title": ct("cad.empty_title", x=sx, y=sy)},
                {"label": ct("cad.add_point", x=sx, y=sy), "action": lambda: self._add_node(x, y)},
            ]
            if data.get("points"):
                items.append({"label": ct("cad.select_all"), "action": self._shortcut_select_all})
            if self.canvas.selected_nodes or self.canvas.selected_members:
                self._append_selection_entries(items)
                items.extend([
                    {"label": ct("cad.del_selected"), "danger": True, "action": self._delete_selection},
                    {"label": ct("cad.clear_sel"), "action": self.canvas.clear_selection},
                ])
            items.extend([
                {"sep": True},
                {"label": ct("cad.reset_view"), "action": self.canvas.fit_bounds},
            ])
            self._ctx_menu.popup_entries(global_pos, items)
            return

        if kind == "joint":
            pid = hit["id"]
            pt_row = next((p for p in data.get("points", []) if p.get("id") == pid), None)
            if not pt_row:
                return
            px, py = _to_float(pt_row.get("x")), _to_float(pt_row.get("y"))
            in_multi = pid in self.canvas.selected_nodes and (
                len(self.canvas.selected_nodes) + len(self.canvas.selected_members) > 1
            )
            loads = [l for l in data.get("loads", []) if l.get("point") == pid]
            support = next((s for s in data.get("supports", []) if s.get("point") == pid), None)

            items = [
                {"title": ct("cad.node_title", id=pid, x=fmt_num(px, 3), y=fmt_num(py, 3))},
                {"label": ct("cad.connect_member"), "action": lambda: self._start_connect(pid)},
                {"label": ct("cad.create_angle"), "action": lambda: self._prompt_create_angle(pid)},
                {"label": ct("cad.add_load"), "action": lambda: self._prompt_load(pid)},
            ]

            if loads:
                items.append({"sep": True})
                for l in loads:
                    vec = f"({fmt_num(_to_float(l.get('Fx')), 2)}, {fmt_num(_to_float(l.get('Fy')), 2)})"
                    lid = l["id"]
                    items.append({
                        "label": ct("cad.edit_load", id=lid),
                        "meta": vec,
                        "action": lambda row=dict(l): self._prompt_load(pid, row),
                    })
                    items.append({
                        "label": ct("cad.del_load", id=lid),
                        "danger": True,
                        "action": lambda target_lid=lid: self._delete_load(target_lid),
                    })

            items.extend([
                {"sep": True},
                {"title": ct("cad.support_label")},
                {
                    "pills": [
                        {
                            "label": self.controller.t(f"support.{sk}"),
                            "active": support is not None and support.get("type") == sk,
                            "action": lambda k=sk: self._set_support(pid, k),
                        }
                        for sk in SUPPORT_KINDS
                    ]
                },
            ])
            if support:
                items.append({
                    "label": ct("cad.del_support", id=support["id"]),
                    "danger": True,
                    "action": lambda: self._delete_support_by_point(pid),
                })

            if in_multi:
                self._append_selection_entries(items)
            else:
                self._append_selection_entries(items, {pid}, set())

            items.extend([
                {"sep": True},
                {"label": ct("cad.edit_point"), "action": lambda row=dict(pt_row): self._prompt_point(row)},
                {"label": ct("cad.inspect_node"), "action": lambda: self.controller.select("joint", pid)},
                {
                    "label": ct("cad.del_selected") if in_multi else ct("cad.del_node", id=pid),
                    "danger": True,
                    "action": self._delete_selection if in_multi else (lambda: self._delete_node(pid)),
                },
            ])
            self._ctx_menu.popup_entries(global_pos, items)
            return

        if kind == "member":
            mid = hit["id"]
            mb_row = next((m for m in data.get("members", []) if m.get("id") == mid), None)
            if not mb_row:
                return
            in_multi = mid in self.canvas.selected_members and (
                len(self.canvas.selected_nodes) + len(self.canvas.selected_members) > 1
            )
            mats = data.get("materials", [])
            items = [
                {"title": ct("cad.member_title", id=mid, a=mb_row.get("start_point", ""), b=mb_row.get("end_point", ""))},
                {"label": ct("cad.inspect_member"), "action": lambda: self.controller.select("member", mid)},
            ]
            if len(mats) > 1:
                items.extend([
                    {"sep": True},
                    {"title": ct("cad.material_label")},
                    {
                        "pills": [
                            {
                                "label": mat["id"],
                                "active": mb_row.get("material") == mat["id"],
                                "action": lambda mat_id=mat["id"]: self._set_member_material(mid, mat_id),
                            }
                            for mat in mats
                        ]
                    },
                ])
            if in_multi:
                self._append_selection_entries(items)
            else:
                self._append_selection_entries(items, set(), {mid})
            items.extend([
                {"sep": True},
                {
                    "label": ct("cad.del_selected") if in_multi else ct("cad.del_member", id=mid),
                    "danger": True,
                    "action": self._delete_selection if in_multi else (lambda: self._delete_member(mid)),
                },
            ])
            self._ctx_menu.popup_entries(global_pos, items)

    def _start_connect(self, pid: str) -> None:
        self.canvas.set_tool_mode({"type": "connect", "from_id": pid})
        self._set_banner(self.controller.cad_t("cad.connect_hint", id=pid))

    def _start_angle_tool(self, pid: str, angle_deg: float) -> None:
        self.canvas.set_tool_mode({"type": "angle", "from_id": pid, "angle_deg": float(angle_deg)})
        self._set_banner(self.controller.cad_t("cad.angle_hint", id=pid, deg=fmt_num(normalize_deg(angle_deg), 1)))

    def _handle_tool_pick(self, tool: dict, ptr: dict) -> None:
        ttype = tool.get("type")
        if ttype in ("connect", "angle"):
            self._cancel_tool()
            self._connect_to_position(tool["from_id"], ptr["wx"], ptr["wy"], ptr.get("snap_node_id"))
            return

        if ttype == "copy":
            dx = round_coord(ptr["wx"] - tool["base_x"])
            dy = round_coord(ptr["wy"] - tool["base_y"])
            if abs(dx) > 1e-9 or abs(dy) > 1e-9:
                self._apply_copy(tool["subgraph"], dx, dy)
            return

        if ttype == "mirror":
            if tool.get("axis_mode") == "two_point" and not tool.get("p1"):
                self.canvas.tool_mode["p1"] = (ptr["wx"], ptr["wy"])
                self._set_banner(self.controller.cad_t("cad.mirror_2pt_2"))
                self.canvas._redraw()
                return
            axis = self.canvas.get_mirror_axis(self.canvas.tool_mode, ptr)
            if not axis:
                return
            self._cancel_tool()
            self._apply_mirror(tool["subgraph"], axis[0], axis[1])

    def _connect_to_position(self, from_id: str, x: float, y: float, snap_node_id: str | None = None) -> None:
        data = self.editors.to_dict()
        target_id = snap_node_id
        if not target_id:
            existing = self._find_coincident_point(data["points"], x, y)
            if existing:
                target_id = existing["id"]
            else:
                target_id = self._next_id(data["points"], "P")
                data["points"].append({"id": target_id, "name": target_id, "x": fmt_num(x, 6), "y": fmt_num(y, 6)})
        if target_id and target_id != from_id and not self._member_exists(data["members"], from_id, target_id):
            mat_id = self._ensure_material(data)
            mid = self._next_id(data["members"], "T")
            data["members"].append({
                "id": mid,
                "name": mid,
                "start_point": from_id,
                "end_point": target_id,
                "material": mat_id,
            })
        self._load_data(data)

    def _add_node(self, x: float, y: float) -> None:
        data = self.editors.to_dict()
        nid = self._next_id(data["points"], "P")
        data["points"].append({"id": nid, "name": nid, "x": fmt_num(x, 6), "y": fmt_num(y, 6)})
        self._load_data(data)

    def _update_multiple_points(self, updates: list[tuple[str, float, float]]) -> None:
        by_id = {nid: (nx, ny) for nid, nx, ny in updates}
        data = self.editors.to_dict()
        for p in data.get("points", []):
            if p.get("id") in by_id:
                nx, ny = by_id[p["id"]]
                p["x"] = fmt_num(nx, 6)
                p["y"] = fmt_num(ny, 6)
        self._load_data(data)

    def _prompt_create_angle(self, pid: str) -> None:
        ct = self.controller.cad_t
        dlg = MiniModalDialog(
            self,
            title=ct("cad.modal_create_angle", id=pid),
            fields=[
                {"name": "angle", "label": ct("cad.angle_deg"), "type": "number", "value": 45},
                {
                    "name": "length",
                    "label": ct("cad.angle_len"),
                    "type": "number",
                    "value": "",
                    "placeholder": ct("cad.angle_len_placeholder"),
                    "required": False,
                },
            ],
            ok_label=ct("cad.save"),
            cancel_label=ct("cad.cancel"),
        )
        if dlg.exec() == QDialog.Accepted:
            vals = dlg.values()
            angle = vals["angle"]
            length = vals["length"]
            if length is not None and length > 0:
                data = self.editors.to_dict()
                origin_row = next((p for p in data["points"] if p.get("id") == pid), None)
                if origin_row:
                    nx, ny = create_point_by_angle((_to_float(origin_row["x"]), _to_float(origin_row["y"])), angle, length)
                    self._connect_to_position(pid, nx, ny)
            else:
                self._start_angle_tool(pid, angle)

    def _prompt_load(self, pid: str, existing: dict | None = None) -> None:
        ct = self.controller.cad_t
        title = (
            ct("cad.modal_edit_load", id=existing["id"], point=pid)
            if existing
            else ct("cad.modal_add_load", id=pid)
        )
        dlg = MiniModalDialog(
            self,
            title=title,
            fields=[
                {"name": "Fx", "label": "Fx", "type": "number", "value": existing["Fx"] if existing else 0},
                {"name": "Fy", "label": "Fy", "type": "number", "value": existing["Fy"] if existing else -10},
            ],
            ok_label=ct("cad.save"),
            cancel_label=ct("cad.cancel"),
        )
        if dlg.exec() == QDialog.Accepted:
            vals = dlg.values()
            data = self.editors.to_dict()
            if existing:
                for l in data["loads"]:
                    if l.get("id") == existing["id"]:
                        l["Fx"] = fmt_num(vals["Fx"], 6)
                        l["Fy"] = fmt_num(vals["Fy"], 6)
            else:
                lid = self._next_id(data["loads"], "L")
                data["loads"].append({
                    "id": lid,
                    "name": lid,
                    "point": pid,
                    "Fx": fmt_num(vals["Fx"], 6),
                    "Fy": fmt_num(vals["Fy"], 6),
                })
            self._load_data(data)

    def _prompt_point(self, pt_row: dict) -> None:
        ct = self.controller.cad_t
        pid = pt_row["id"]
        dlg = MiniModalDialog(
            self,
            title=ct("cad.modal_edit_point", id=pid),
            fields=[
                {"name": "name", "label": self.controller.t("col.name"), "type": "text", "value": pt_row.get("name") or pid},
                {"name": "x", "label": "X", "type": "number", "value": pt_row.get("x", 0)},
                {"name": "y", "label": "Y", "type": "number", "value": pt_row.get("y", 0)},
            ],
            ok_label=ct("cad.save"),
            cancel_label=ct("cad.cancel"),
        )
        if dlg.exec() == QDialog.Accepted:
            vals = dlg.values()
            data = self.editors.to_dict()
            for p in data["points"]:
                if p.get("id") == pid:
                    p["name"] = vals["name"] or pid
                    p["x"] = fmt_num(vals["x"], 6)
                    p["y"] = fmt_num(vals["y"], 6)
            self._load_data(data)

    def _delete_load(self, lid: str) -> None:
        data = self.editors.to_dict()
        data["loads"] = [l for l in data["loads"] if l.get("id") != lid]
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

    def _delete_support_by_point(self, pid: str) -> None:
        data = self.editors.to_dict()
        data["supports"] = [s for s in data["supports"] if s.get("point") != pid]
        self._load_data(data)

    def _set_member_material(self, mid: str, mat_id: str) -> None:
        data = self.editors.to_dict()
        for m in data["members"]:
            if m.get("id") == mid:
                m["material"] = mat_id
        self._load_data(data)

    def _delete_node(self, pid: str) -> None:
        data = self.editors.to_dict()
        data["points"] = [p for p in data["points"] if p.get("id") != pid]
        data["members"] = [m for m in data["members"] if m.get("start_point") != pid and m.get("end_point") != pid]
        data["loads"] = [l for l in data["loads"] if l.get("point") != pid]
        data["supports"] = [s for s in data["supports"] if s.get("point") != pid]
        self._load_data(data)

    def _delete_member(self, mid: str) -> None:
        data = self.editors.to_dict()
        data["members"] = [m for m in data["members"] if m.get("id") != mid]
        self._load_data(data)

    def _delete_selection(self) -> None:
        del_nodes = set(self.canvas.selected_nodes)
        del_members = set(self.canvas.selected_members)
        if not del_nodes and not del_members:
            return
        data = self.editors.to_dict()
        data["points"] = [p for p in data["points"] if p.get("id") not in del_nodes]
        data["members"] = [
            m for m in data["members"]
            if m.get("id") not in del_members
            and m.get("start_point") not in del_nodes
            and m.get("end_point") not in del_nodes
        ]
        data["loads"] = [l for l in data["loads"] if l.get("point") not in del_nodes]
        data["supports"] = [s for s in data["supports"] if s.get("point") not in del_nodes]
        self.canvas.clear_selection()
        self._load_data(data)

    def _refresh(self) -> None:
        view, t = self.controller.view, self.controller.t
        self.canvas.show_scene(view.scene)
        self.title_label.setText(view.scene.title)
        name = view.scene.title.split(" ", 1)[-1]
        self.hint_label.setText(
            t("ui.hint_overview") if view.mode == "overview" else t(f"ui.hint_{view.mode}", name=name)
        )
        self.back_button.setVisible(view.mode != "overview")
        self.legend_widget.setVisible(view.solved)
        self.results.show_view(view)
        self._position_overlays()
