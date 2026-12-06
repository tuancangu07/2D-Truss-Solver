"""Main window of the desktop app: Dark-mode CAD UI matching the web client."""
from __future__ import annotations

import json
import math

from PySide6.QtCore import QEvent, QPoint, Qt
from PySide6.QtGui import QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox, QFileDialog, QFormLayout,
    QFrame, QGraphicsDropShadowEffect, QHBoxLayout, QHeaderView, QLabel, QLineEdit,
    QMainWindow, QMessageBox, QPushButton, QScrollArea, QSizePolicy, QSplitter,
    QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from ..core.templates import list_templates, template_dict
from ..presentation.i18n import LANGUAGES
from ..presentation.panels import Table
from .canvas import SceneCanvas, reflect_point, reflect_vector
from .controller import AppController, ViewModel
from .editors import InputEditorsWidget

BLANK_KEY = "__blank__"

APP_QSS = """
QMainWindow, QWidget#root, QWidget#content_area {
    background-color: #0f131a;
    color: #e6e9ef;
    font-family: "Segoe UI", system-ui, sans-serif;
    font-size: 13px;
}
QSplitter, QSplitter::handle {
    background-color: #0f131a;
}
QFrame#topbar {
    background-color: #171c26;
    border-bottom: 1px solid #2a3140;
}
QFrame.card {
    background-color: #171c26;
    border: 1px solid #2a3140;
    border-radius: 10px;
}
QFrame#stage_bar {
    border-bottom: 1px solid #2a3140;
    background-color: transparent;
}
QFrame#hud_bar {
    background-color: rgba(23, 28, 38, 232);
    border: 1px solid #2a3140;
    border-radius: 8px;
}
QLabel#connect_banner {
    background-color: #6ea0ff;
    color: #0b1220;
    font-weight: 700;
    font-size: 12px;
    padding: 6px 14px;
    border-radius: 14px;
}
QFrame#selection_bar {
    background-color: rgba(23, 28, 38, 242);
    border: 1px solid #6ea0ff;
    border-radius: 10px;
}
QLabel {
    color: #e6e9ef;
    background-color: transparent;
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
QPushButton {
    background-color: #171c26;
    color: #e6e9ef;
    border: 1px solid #2a3140;
    border-radius: 6px;
    padding: 5px 10px;
}
QPushButton:hover {
    border-color: #6ea0ff;
}
QPushButton#back_btn {
    background-color: #6ea0ff;
    color: #0b1220;
    border-color: #6ea0ff;
    font-weight: 700;
}
QPushButton#guides_btn:checked {
    background-color: rgba(251, 113, 133, 40);
    border-color: #fb7185;
    color: #fb7185;
    font-weight: 600;
}
QPushButton.danger_btn {
    color: #ff9a8f;
}
QPushButton.danger_btn:hover {
    background-color: #321513;
    border-color: #ff9a8f;
}
QComboBox {
    background-color: #171c26;
    color: #e6e9ef;
    border: 1px solid #2a3140;
    border-radius: 6px;
    padding: 4px 8px;
}
QComboBox:hover {
    border-color: #6ea0ff;
}
QComboBox QAbstractItemView {
    background-color: #171c26;
    color: #e6e9ef;
    border: 1px solid #2a3140;
    selection-background-color: #6ea0ff;
    selection-color: #0b1220;
    outline: 0;
}
QComboBox QAbstractItemView::item {
    background-color: #171c26;
    color: #e6e9ef;
    padding: 5px 8px;
    min-height: 22px;
}
QComboBox QAbstractItemView::item:selected,
QComboBox QAbstractItemView::item:hover {
    background-color: #6ea0ff;
    color: #0b1220;
}
QTabWidget::pane {
    border: none;
    border-top: 1px solid #2a3140;
    background-color: #171c26;
}
QTabBar::tab {
    background-color: transparent;
    color: #98a2b3;
    padding: 5px 8px;
    border-radius: 6px;
    margin: 4px 2px;
    font-size: 12px;
}
QTabBar::tab:selected {
    background-color: #6ea0ff;
    color: #0b1220;
    font-weight: 700;
}
QTableWidget {
    background-color: #171c26;
    color: #e6e9ef;
    border: none;
    gridline-color: #2a3140;
}
QTableWidget::item {
    background-color: #171c26;
    color: #e6e9ef;
    padding: 2px 4px;
}
QLineEdit, QDoubleSpinBox {
    background-color: #171c26;
    color: #e6e9ef;
    border: 1px solid #2a3140;
    border-radius: 6px;
    padding: 4px 6px;
}
QLineEdit:focus, QDoubleSpinBox:focus {
    border-color: #6ea0ff;
}
QHeaderView::section {
    background-color: #171c26;
    color: #98a2b3;
    font-weight: 600;
    font-size: 11px;
    border: none;
    border-bottom: 1px solid #2a3140;
    padding: 4px;
}
QTableCornerButton::section {
    background-color: #171c26;
    border: none;
}
QScrollArea, QWidget#results_body {
    background-color: #171c26;
    border: none;
}
QDialog {
    background-color: #171c26;
    color: #e6e9ef;
    border: 1px solid #2a3140;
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


class CadContextMenu(QFrame):
    """Floating dark CAD context menu matching the web ContextMenu component."""

    def __init__(self, parent=None):
        super().__init__(parent, Qt.Popup | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)

        self._card = QFrame()
        self._card.setStyleSheet("""
            QFrame {
                background-color: #171c26;
                border: 1px solid #2a3140;
                border-radius: 10px;
            }
        """)
        shadow = QGraphicsDropShadowEffect(self._card)
        shadow.setBlurRadius(24)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 150))
        self._card.setGraphicsEffect(shadow)

        self._layout = QVBoxLayout(self._card)
        self._layout.setContentsMargins(6, 6, 6, 6)
        self._layout.setSpacing(2)
        outer.addWidget(self._card)

    def add_title(self, text: str) -> None:
        lbl = QLabel(text.upper())
        lbl.setStyleSheet("""
            border: none; background: transparent;
            color: #98a2b3; font-size: 11px; font-weight: 700;
            letter-spacing: 0.4px; padding: 4px 8px 5px 8px;
        """)
        self._layout.addWidget(lbl)

    def add_separator(self) -> None:
        line = QFrame()
        line.setFixedHeight(1)
        line.setStyleSheet("border: none; background-color: #2a3140; margin: 4px 2px;")
        self._layout.addWidget(line)

    def add_item(self, label: str, callback, meta: str = "", danger: bool = False) -> None:
        btn = QPushButton()
        btn.setCursor(Qt.PointingHandCursor)
        color = "#ff9a8f" if danger else "#e6e9ef"
        hover_bg = "#321513" if danger else "rgba(110, 160, 255, 34)"
        btn.setStyleSheet(f"""
            QPushButton {{
                border: none; border-radius: 6px; background: transparent;
                color: {color}; text-align: left; padding: 6px 9px; font-size: 13px;
            }}
            QPushButton:hover {{
                background-color: {hover_bg};
            }}
        """)
        row = QHBoxLayout(btn)
        row.setContentsMargins(9, 0, 9, 0)
        row.setSpacing(12)
        txt = QLabel(label)
        txt.setStyleSheet(f"border: none; background: transparent; color: {color}; font-size: 13px;")
        row.addWidget(txt)
        row.addStretch()
        if meta:
            m = QLabel(meta)
            m.setStyleSheet("border: none; background: transparent; color: #98a2b3; font-size: 11px;")
            row.addWidget(m)
        btn.clicked.connect(lambda: (self.close(), callback()))
        self._layout.addWidget(btn)

    def add_pills(self, options: list[tuple[str, bool, object]]) -> None:
        wrap = QWidget()
        wrap.setStyleSheet("border: none; background: transparent;")
        row = QHBoxLayout(wrap)
        row.setContentsMargins(4, 3, 4, 3)
        row.setSpacing(5)
        for label, active, callback in options:
            btn = QPushButton(label)
            btn.setCursor(Qt.PointingHandCursor)
            if active:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: #6ea0ff; color: #0b1220;
                        border: 1px solid #6ea0ff; border-radius: 6px;
                        padding: 5px 10px; font-size: 12px; font-weight: 700;
                    }
                """)
            else:
                btn.setStyleSheet("""
                    QPushButton {
                        background-color: transparent; color: #e6e9ef;
                        border: 1px solid #2a3140; border-radius: 6px;
                        padding: 5px 10px; font-size: 12px;
                    }
                    QPushButton:hover {
                        border-color: #6ea0ff;
                    }
                """)
            btn.clicked.connect(lambda _chk=False, cb=callback: (self.close(), cb()))
            row.addWidget(btn)
        self._layout.addWidget(wrap)

    def popup_at(self, global_pos: QPoint) -> None:
        self.adjustSize()
        screen = self.screen().availableGeometry() if self.screen() else None
        x, y = global_pos.x(), global_pos.y()
        if screen is not None:
            x = max(screen.left() + 8, min(x, screen.right() - self.width() - 8))
            y = max(screen.top() + 8, min(y, screen.bottom() - self.height() - 8))
        self.move(x, y)
        self.show()


class ResultsView(QScrollArea):
    """Status line, issues and the result tables."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.NoFrame)
        self.viewport().setStyleSheet("background-color: #171c26;")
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
            label.setStyleSheet("color:#ff9a8f; margin-top:2px;")
            self._layout.addWidget(label)
        for table in view.tables:
            self._add_table(table)

    def _add_table(self, table: Table) -> None:
        title = QLabel(table.title)
        title.setStyleSheet("font-weight:700; font-size:13px; color:#e6e9ef; margin-top:12px; margin-bottom:2px;")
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
                item.setForeground(QColor("#e6e9ef"))
                item.setBackground(QColor("#171c26"))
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
                               + ("#6ee7a0" if table.note_ok else "#ff9a8f"))
            self._layout.addWidget(note)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.controller = AppController()
        self.resize(1440, 840)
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
        self._build_overlays()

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
        splitter.setSizes([350, 680, 410])
        content_layout.addWidget(splitter)
        root_layout.addWidget(content, 1)
        self.setCentralWidget(root)

        # Signals
        self.editors.data_changed.connect(self._on_editor_changed)
        self.canvas.selected.connect(self.controller.select)
        self.canvas.pointer_moved.connect(self._update_coords)
        self.canvas.zoom_changed.connect(lambda pct: self.hud_zoom.setText(f"{pct}%"))
        self.canvas.context_requested.connect(self._open_context_menu)
        self.canvas.selection_changed.connect(self._update_selection_bar)
        self.canvas.nodes_moved.connect(self._move_nodes)
        self.canvas.tool_picked.connect(self._handle_tool_pick)
        self.canvas.tool_cancelled.connect(self._cancel_tool)
        self.back_button.clicked.connect(lambda: self.controller.back())

        QShortcut(QKeySequence(Qt.Key_Escape), self, activated=self._escape)
        QShortcut(QKeySequence("Ctrl+A"), self, activated=self._select_all)
        QShortcut(QKeySequence("Ctrl+D"), self, activated=self._start_copy_interactive)
        QShortcut(QKeySequence(Qt.Key_Delete), self, activated=self._delete_selection)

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
            swatch.setFixedSize(16, 4)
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
        # Top floating banner (connect/copy/mirror hints)
        self.connect_banner = QLabel(self.canvas, objectName="connect_banner")
        self.connect_banner.hide()

        # Top floating selection bar
        self.selection_bar = QFrame(self.canvas, objectName="selection_bar")
        sel_layout = QHBoxLayout(self.selection_bar)
        sel_layout.setContentsMargins(10, 5, 10, 5)
        sel_layout.setSpacing(6)

        self.sel_summary = QLabel()
        self.sel_summary.setStyleSheet("font-weight: 700; color: #6ea0ff; font-size: 12px;")
        sel_layout.addWidget(self.sel_summary)

        self.btn_sel_copy = QPushButton("⧉ Copy")
        self.btn_sel_mv = QPushButton("⇋ Mirror X")
        self.btn_sel_mh = QPushButton("⇕ Mirror Y")
        self.btn_sel_del = QPushButton("🗑 Delete")
        self.btn_sel_del.setProperty("class", "danger_btn")
        self.btn_sel_clear = QPushButton("✕")
        for b in (self.btn_sel_copy, self.btn_sel_mv, self.btn_sel_mh, self.btn_sel_del, self.btn_sel_clear):
            b.setStyleSheet("padding: 3px 8px; font-size: 12px;")
            sel_layout.addWidget(b)

        self.btn_sel_copy.clicked.connect(self._start_copy_interactive)
        self.btn_sel_mv.clicked.connect(lambda: self._start_mirror("vertical"))
        self.btn_sel_mh.clicked.connect(lambda: self._start_mirror("horizontal"))
        self.btn_sel_del.clicked.connect(self._delete_selection)
        self.btn_sel_clear.clicked.connect(self.canvas.clear_selection)
        self.selection_bar.hide()

        # Bottom-left CAD HUD
        self.hud = QFrame(self.canvas, objectName="hud_bar")
        self.hud.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        layout = QHBoxLayout(self.hud)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(6)

        self.hud_coords = QLabel("X: 0.00  Y: 0.00")
        self.hud_coords.setStyleSheet("font-family: Consolas, monospace; font-size: 12px; color: #e6e9ef; min-width: 118px;")
        layout.addWidget(self.hud_coords)

        self.snap_lbl = QLabel("Snap")
        self.snap_lbl.setStyleSheet("font-size: 12px; color: #98a2b3;")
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
        self.polar_lbl.setStyleSheet("font-size: 12px; color: #98a2b3;")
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
        self.hud_zoom.setStyleSheet("min-width: 38px; font-size: 12px; color: #98a2b3;")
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
        self._position_overlays()

    def eventFilter(self, obj, event) -> bool:
        if obj is self.canvas and event.type() == QEvent.Resize:
            self._position_overlays()
        return super().eventFilter(obj, event)

    def _position_overlays(self) -> None:
        cw = self.canvas.width()
        ch = self.canvas.height()
        if hasattr(self, "hud"):
            self.hud.adjustSize()
            self.hud.move(10, max(10, ch - self.hud.height() - 10))
        if hasattr(self, "connect_banner") and self.connect_banner.isVisible():
            self.connect_banner.adjustSize()
            self.connect_banner.move(max(10, (cw - self.connect_banner.width()) // 2), 10)
        if hasattr(self, "selection_bar") and self.selection_bar.isVisible():
            self.selection_bar.adjustSize()
            self.selection_bar.move(max(10, (cw - self.selection_bar.width()) // 2), 10)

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
        self._update_selection_bar(self.canvas.sel_nodes, self.canvas.sel_members)
        self._position_overlays()

    # ---- data sync -------------------------------------------------------------
    def _on_editor_changed(self) -> None:
        data = self.editors.to_dict()
        self.canvas.set_truss_data(data)
        self.controller.load_dict(data)

    def _load_template(self) -> None:
        self._cancel_tool()
        self.canvas.clear_selection()
        key = self.template_box.currentData()
        data = _blank_truss() if key == BLANK_KEY else template_dict(key)
        self._load_data(data, fit=True)

    def _load_data(self, data: dict, fit: bool = False) -> None:
        self.editors.load(data)
        self.canvas.set_truss_data(data)
        self.controller.load_dict(data)
        if fit:
            self.canvas.fit_bounds()

    def _language_changed(self) -> None:
        self.controller.set_language(self.language_box.currentData())
        self._retranslate()

    def _escape(self) -> None:
        if self.canvas.tool_mode is not None:
            self._cancel_tool()
            return
        if self.canvas.sel_nodes or self.canvas.sel_members:
            self.canvas.clear_selection()
            return
        if self.controller.view and self.controller.view.mode != "overview":
            self.controller.back()

    def _update_coords(self, wx: float, wy: float, step: float) -> None:
        dec = 2 if step >= 0.05 else 3
        self.hud_coords.setText(f"X: {wx:.{dec}f}  Y: {wy:.{dec}f}")
        self._position_overlays()

    def _open_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "", "", "JSON (*.json)")
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                self._cancel_tool()
                self.canvas.clear_selection()
                self._load_data(json.load(f), fit=True)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, self.controller.t("ui.error"), str(exc))

    def _save_file(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "", "truss.json", "JSON (*.json)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.controller.to_dict(), f, indent=2, ensure_ascii=False)

    # ---- selection, subgraph, copy & mirror ------------------------------------
    def _select_all(self) -> None:
        if self.controller.view and self.controller.view.mode != "overview":
            return
        data = self.editors.to_dict()
        self.canvas.set_selection(
            {p["id"] for p in data["points"] if p.get("id")},
            {m["id"] for m in data["members"] if m.get("id")},
        )

    def _update_selection_bar(self, nodes: set, members: set) -> None:
        n, m = len(nodes), len(members)
        if (n == 0 and m == 0) or self.canvas.tool_mode is not None:
            self.selection_bar.hide()
            return
        vi = self.controller.lang == "vi"
        self.sel_summary.setText(
            f"Đã chọn: {n} nút, {m} thanh" if vi else f"Selected: {n} nodes, {m} members"
        )
        self.selection_bar.show()
        self._position_overlays()

    def _set_banner(self, text: str | None) -> None:
        if not text:
            self.connect_banner.hide()
        else:
            self.connect_banner.setText(text)
            self.connect_banner.show()
        self._update_selection_bar(self.canvas.sel_nodes, self.canvas.sel_members)
        self._position_overlays()

    def _cancel_tool(self) -> None:
        self.canvas.set_tool_mode(None)
        self._set_banner(None)

    def _extract_subgraph(self, seed_nodes: set | None = None, seed_members: set | None = None) -> dict:
        data = self.editors.to_dict()
        node_ids = set(self.canvas.sel_nodes if seed_nodes is None else seed_nodes)
        member_ids = set(self.canvas.sel_members if seed_members is None else seed_members)
        members = []
        for m in data["members"]:
            if m["id"] in member_ids or (m["start_point"] in node_ids and m["end_point"] in node_ids):
                members.append(dict(m))
                node_ids.add(m["start_point"])
                node_ids.add(m["end_point"])
        points = [dict(p) for p in data["points"] if p["id"] in node_ids]
        loads = [dict(l) for l in data["loads"] if l["point"] in node_ids]
        supports = [dict(s) for s in data["supports"] if s["point"] in node_ids]
        return {"points": points, "members": members, "loads": loads, "supports": supports}

    def _start_connect(self, pid: str) -> None:
        self.canvas.set_tool_mode({"type": "connect", "from_id": pid})
        vi = self.controller.lang == "vi"
        self._set_banner(
            f"Chọn nút hoặc điểm lưới để nối từ {pid} (ESC / Chuột phải để hủy)"
            if vi else f"Click a node or grid point to connect from {pid} (ESC / Right-click to cancel)"
        )

    def _start_angle_tool(self, pid: str, deg: float) -> None:
        self.canvas.set_tool_mode({"type": "angle", "from_id": pid, "angle_deg": deg})
        vi = self.controller.lang == "vi"
        self._set_banner(
            f"Di chuột dọc tia {deg:g}° từ {pid} (ESC / Chuột phải để hủy)"
            if vi else f"Move along {deg:g}° ray from {pid} (ESC / Right-click to cancel)"
        )

    def _start_copy_interactive(self, seed_nodes=None, seed_members=None) -> None:
        sub = self._extract_subgraph(seed_nodes, seed_members)
        if not sub["points"]:
            return
        base = sorted(sub["points"], key=lambda p: (float(p["x"]), float(p["y"])))[0]
        self.canvas.set_tool_mode({
            "type": "copy",
            "base_x": float(base["x"]),
            "base_y": float(base["y"]),
            "subgraph": sub,
        })
        vi = self.controller.lang == "vi"
        self._set_banner(
            "Click điểm đặt bản sao (ESC / Chuột phải để xong)"
            if vi else "Click to stamp copy on grid (repeat as needed — ESC / Right-click to finish)"
        )

    def _start_mirror(self, axis_mode: str, seed_nodes=None, seed_members=None) -> None:
        sub = self._extract_subgraph(seed_nodes, seed_members)
        if not sub["points"]:
            return
        self.canvas.set_tool_mode({
            "type": "mirror",
            "axis_mode": axis_mode,
            "p1": None,
            "subgraph": sub,
        })
        vi = self.controller.lang == "vi"
        hints = {
            "vertical": "Click vị trí trục đứng X để đối xứng" if vi else "Click vertical mirror axis X (ESC / Right-click to cancel)",
            "horizontal": "Click vị trí trục ngang Y để đối xứng" if vi else "Click horizontal mirror axis Y (ESC / Right-click to cancel)",
            "two_point": "Click điểm thứ 1 của trục đối xứng" if vi else "Click 1st point of mirror axis",
        }
        self._set_banner(hints[axis_mode])

    def _handle_tool_pick(self, tool: dict, wx: float, wy: float, snap_node_id) -> None:
        t = tool.get("type")
        if t in ("connect", "angle"):
            self._cancel_tool()
            self._finish_connect(tool["from_id"], wx, wy, snap_node_id)
        elif t == "copy":
            dx = round(wx - tool["base_x"], 6)
            dy = round(wy - tool["base_y"], 6)
            if abs(dx) > 1e-9 or abs(dy) > 1e-9:
                self._apply_copy(tool["subgraph"], dx, dy)
        elif t == "mirror":
            if tool["axis_mode"] == "two_point" and tool["p1"] is None:
                self.canvas.tool_mode["p1"] = (wx, wy)
                vi = self.controller.lang == "vi"
                self._set_banner("Click điểm thứ 2 của trục đối xứng" if vi else "Click 2nd point of mirror axis")
                return
            axis = self.canvas.get_mirror_axis(tool, wx, wy)
            if axis:
                self._cancel_tool()
                self._apply_mirror(tool["subgraph"], axis[0], axis[1])

    def _apply_copy(self, sub: dict, dx: float, dy: float) -> None:
        data = self.editors.to_dict()
        id_map = {}
        new_nodes, new_members = set(), set()
        for p in sub["points"]:
            nx = round(float(p["x"]) + dx, 6) or 0.0
            ny = round(float(p["y"]) + dy, 6) or 0.0
            existing = next(
                (ep for ep in data["points"] if math.hypot(float(ep["x"]) - nx, float(ep["y"]) - ny) <= 1e-5),
                None,
            )
            if existing:
                id_map[p["id"]] = existing["id"]
                new_nodes.add(existing["id"])
            else:
                nid = self._next_id(data["points"], "P")
                data["points"].append({"id": nid, "name": nid, "x": f"{nx:g}", "y": f"{ny:g}"})
                id_map[p["id"]] = nid
                new_nodes.add(nid)

        mat_id = self._ensure_material(data)
        for m in sub["members"]:
            a, b = id_map.get(m["start_point"]), id_map.get(m["end_point"])
            if a and b and a != b and not self._member_exists(data, a, b):
                mid = self._next_id(data["members"], "T")
                data["members"].append({
                    "id": mid, "name": mid, "start_point": a, "end_point": b,
                    "material": m.get("material") or mat_id,
                })
                new_members.add(mid)

        for l in sub["loads"]:
            target = id_map.get(l["point"])
            if target:
                lid = self._next_id(data["loads"], "L")
                data["loads"].append({"id": lid, "name": lid, "point": target, "Fx": l["Fx"], "Fy": l["Fy"]})

        self._load_data(data)
        self.canvas.set_selection(new_nodes, new_members)

    def _apply_mirror(self, sub: dict, p1: tuple, p2: tuple) -> None:
        data = self.editors.to_dict()
        id_map = {}
        welded = set()
        new_nodes, new_members = set(), set()
        for p in sub["points"]:
            rx, ry = reflect_point(float(p["x"]), float(p["y"]), p1[0], p1[1], p2[0], p2[1])
            existing = next(
                (ep for ep in data["points"] if math.hypot(float(ep["x"]) - rx, float(ep["y"]) - ry) <= 1e-5),
                None,
            )
            if existing:
                id_map[p["id"]] = existing["id"]
                welded.add(existing["id"])
                new_nodes.add(existing["id"])
            else:
                nid = self._next_id(data["points"], "P")
                data["points"].append({"id": nid, "name": nid, "x": f"{rx:g}", "y": f"{ry:g}"})
                id_map[p["id"]] = nid
                new_nodes.add(nid)

        mat_id = self._ensure_material(data)
        for m in sub["members"]:
            a, b = id_map.get(m["start_point"]), id_map.get(m["end_point"])
            if a and b and a != b and not self._member_exists(data, a, b):
                mid = self._next_id(data["members"], "T")
                data["members"].append({
                    "id": mid, "name": mid, "start_point": a, "end_point": b,
                    "material": m.get("material") or mat_id,
                })
                new_members.add(mid)

        for l in sub["loads"]:
            target = id_map.get(l["point"])
            if target and target not in welded:
                rfx, rfy = reflect_vector(float(l["Fx"]), float(l["Fy"]), p1[0], p1[1], p2[0], p2[1])
                lid = self._next_id(data["loads"], "L")
                data["loads"].append({"id": lid, "name": lid, "point": target, "Fx": f"{rfx:g}", "Fy": f"{rfy:g}"})

        for s in sub["supports"]:
            target = id_map.get(s["point"])
            if target and target not in welded and not any(es["point"] == target for es in data["supports"]):
                sid = self._next_id(data["supports"], "S")
                data["supports"].append({"id": sid, "name": sid, "point": target, "type": s["type"]})

        self._load_data(data)
        self.canvas.set_selection(new_nodes, new_members)

    # ---- CAD context menu (matches image_ea121c.png) ---------------------------
    def _append_selection_entries(self, menu: CadContextMenu, seed_nodes=None, seed_members=None) -> None:
        sub = self._extract_subgraph(seed_nodes, seed_members)
        if not sub["points"]:
            return
        vi = self.controller.lang == "vi"
        n, m = len(sub["points"]), len(sub["members"])
        menu.add_separator()
        menu.add_title(f"CỤM ĐANG CHỌN ({n} NÚT, {m} THANH)" if vi else f"SELECTION ({n} NODES, {m} MEMBERS)")
        menu.add_item(
            "⧉  Sao chép đặt trên lưới (Ctrl+D)" if vi else "⧉  Copy & place on grid (Ctrl+D)",
            lambda: self._start_copy_interactive(seed_nodes, seed_members),
        )
        menu.add_item(
            "⧉  Sao chép theo khoảng cách (Δx, Δy)..." if vi else "⧉  Copy by offset (Δx, Δy)...",
            lambda: self._prompt_copy_offset(seed_nodes, seed_members),
        )
        menu.add_item(
            "⇋  Đối xứng trục đứng (X)" if vi else "⇋  Mirror vertical axis (X)",
            lambda: self._start_mirror("vertical", seed_nodes, seed_members),
        )
        menu.add_item(
            "⇕  Đối xứng trục ngang (Y)" if vi else "⇕  Mirror horizontal axis (Y)",
            lambda: self._start_mirror("horizontal", seed_nodes, seed_members),
        )
        menu.add_item(
            "╱  Đối xứng qua 2 điểm..." if vi else "╱  Mirror across 2-point line...",
            lambda: self._start_mirror("two_point", seed_nodes, seed_members),
        )

    def _open_context_menu(self, hit: dict, global_pos: QPoint) -> None:
        menu = CadContextMenu(self)
        vi = self.controller.lang == "vi"
        kind = hit["kind"]

        if kind == "non_overview":
            menu.add_item("← Quay lại toàn cảnh" if vi else "← Back to overview", self.controller.back)
            menu.add_item("⌖ Đặt lại góc nhìn" if vi else "⌖ Reset view", self.canvas.fit_bounds)
            menu.popup_at(global_pos)
            return

        data = self.editors.to_dict()

        if kind == "empty":
            x, y = hit["x"], hit["y"]
            menu.add_title(f"MẶT PHẲNG ({x:g}, {y:g})" if vi else f"CANVAS ({x:g}, {y:g})")
            menu.add_item(
                f"＋  Thêm nút tại ({x:g}, {y:g})" if vi else f"＋  Add node at ({x:g}, {y:g})",
                lambda: self._add_node(x, y),
            )
            if data["points"]:
                menu.add_item("⬚  Chọn tất cả (Ctrl+A)" if vi else "⬚  Select all (Ctrl+A)", self._select_all)
            if self.canvas.sel_nodes or self.canvas.sel_members:
                self._append_selection_entries(menu)
                menu.add_item(
                    "🗑  Xóa cụm đang chọn" if vi else "🗑  Delete selected",
                    self._delete_selection,
                    danger=True,
                )
                menu.add_item("✕  Bỏ chọn" if vi else "✕  Clear selection", self.canvas.clear_selection)
            menu.add_separator()
            menu.add_item("⌖  Đặt lại góc nhìn" if vi else "⌖  Reset view", self.canvas.fit_bounds)
            menu.popup_at(global_pos)
            return

        if kind == "joint":
            pid = hit["id"]
            pt = next((p for p in data["points"] if p["id"] == pid), None)
            if not pt:
                return
            in_multi = pid in self.canvas.sel_nodes and (len(self.canvas.sel_nodes) + len(self.canvas.sel_members)) > 1
            loads = [l for l in data["loads"] if l["point"] == pid]
            support = next((s for s in data["supports"] if s["point"] == pid), None)

            menu.add_title(f"NÚT {pid} ({pt['x']}, {pt['y']})" if vi else f"NODE {pid} ({pt['x']}, {pt['y']})")
            menu.add_item(
                "╱  Nối thanh từ nút này..." if vi else "╱  Connect member from here...",
                lambda: self._start_connect(pid),
            )
            menu.add_item(
                "∠  Tạo thanh theo góc..." if vi else "∠  Create member by angle...",
                lambda: self._prompt_create_angle(pid),
            )
            menu.add_item(
                "↓  Thêm lực tại nút này..." if vi else "↓  Add load at node...",
                lambda: self._prompt_load(pid),
            )

            if loads:
                menu.add_separator()
                for l in loads:
                    vec = f"({l['Fx']}, {l['Fy']})"
                    menu.add_item(
                        f"✎  Sửa lực {l['id']}" if vi else f"✎  Edit load {l['id']}",
                        lambda ld=l: self._prompt_load(pid, ld),
                        meta=vec,
                    )
                    menu.add_item(
                        f"✕  Xóa lực {l['id']}" if vi else f"✕  Delete load {l['id']}",
                        lambda lid=l["id"]: self._delete_load(lid),
                        danger=True,
                    )

            menu.add_separator()
            menu.add_title("LIÊN KẾT TẠI NÚT" if vi else "SUPPORT")
            menu.add_pills([
                (self.controller.t(f"support.{k}"), bool(support and support["type"] == k), lambda sk=k: self._set_support(pid, sk))
                for k in ("pin", "roller_y", "roller_x")
            ])
            if support:
                menu.add_item(
                    f"✕  Xóa liên kết ({support['id']})" if vi else f"✕  Remove support ({support['id']})",
                    lambda: self._delete_support_by_point(pid),
                    danger=True,
                )

            if in_multi:
                self._append_selection_entries(menu)
            else:
                self._append_selection_entries(menu, {pid}, set())

            menu.add_separator()
            menu.add_item(
                "✎  Sửa tọa độ nút..." if vi else "✎  Edit coordinates...",
                lambda: self._prompt_point(pt),
            )
            menu.add_item(
                "🔍  Xem phân tích nút" if vi else "🔍  Inspect joint",
                lambda: self.controller.select("joint", pid),
            )
            menu.add_item(
                ("🗑  Xóa cụm đang chọn" if vi else "🗑  Delete selected")
                if in_multi else (f"🗑  Xóa nút {pid}" if vi else f"🗑  Delete node {pid}"),
                self._delete_selection if in_multi else (lambda: self._delete_node(pid)),
                danger=True,
            )
            menu.popup_at(global_pos)
            return

        if kind == "member":
            mid = hit["id"]
            mb = next((m for m in data["members"] if m["id"] == mid), None)
            if not mb:
                return
            in_multi = mid in self.canvas.sel_members and (len(self.canvas.sel_nodes) + len(self.canvas.sel_members)) > 1
            menu.add_title(
                f"THANH {mid} ({mb['start_point']} – {mb['end_point']})"
                if vi else f"MEMBER {mid} ({mb['start_point']} – {mb['end_point']})"
            )
            menu.add_item(
                "🔍  Xem phân tích thanh" if vi else "🔍  Inspect member",
                lambda: self.controller.select("member", mid),
            )
            if len(data["materials"]) > 1:
                menu.add_separator()
                menu.add_title("VẬT LIỆU" if vi else "MATERIAL")
                menu.add_pills([
                    (mat["id"], mb["material"] == mat["id"], lambda m_id=mat["id"]: self._set_member_material(mid, m_id))
                    for mat in data["materials"]
                ])
            if in_multi:
                self._append_selection_entries(menu)
            else:
                self._append_selection_entries(menu, set(), {mid})
            menu.add_separator()
            menu.add_item(
                ("🗑  Xóa cụm đang chọn" if vi else "🗑  Delete selected")
                if in_multi else (f"🗑  Xóa thanh {mid}" if vi else f"🗑  Delete member {mid}"),
                self._delete_selection if in_multi else (lambda: self._delete_member(mid)),
                danger=True,
            )
            menu.popup_at(global_pos)

    # ---- CRUD & dialogs --------------------------------------------------------
    def _next_id(self, rows: list, prefix: str) -> str:
        used = {r.get("id") for r in rows}
        n = len(rows) + 1
        while f"{prefix}{n}" in used:
            n += 1
        return f"{prefix}{n}"

    def _ensure_material(self, data: dict) -> str:
        if not data["materials"]:
            data["materials"].append({"id": "M1", "name": "M1", "A": "0.001", "E": "200", "density": "7850"})
        return data["materials"][0]["id"]

    def _member_exists(self, data: dict, a: str, b: str) -> bool:
        return any(
            (m["start_point"] == a and m["end_point"] == b) or (m["start_point"] == b and m["end_point"] == a)
            for m in data["members"]
        )

    def _add_node(self, x: float, y: float) -> None:
        data = self.editors.to_dict()
        nid = self._next_id(data["points"], "P")
        data["points"].append({"id": nid, "name": nid, "x": f"{x:g}", "y": f"{y:g}"})
        self._load_data(data)

    def _move_nodes(self, updates: dict) -> None:
        data = self.editors.to_dict()
        for p in data["points"]:
            if p["id"] in updates:
                nx, ny = updates[p["id"]]
                p["x"], p["y"] = f"{nx:g}", f"{ny:g}"
        self._load_data(data)

    def _finish_connect(self, from_id: str, wx: float, wy: float, snap_node_id) -> None:
        data = self.editors.to_dict()
        target_id = snap_node_id
        if not target_id:
            existing = next(
                (p for p in data["points"] if math.hypot(float(p["x"]) - wx, float(p["y"]) - wy) <= 1e-5),
                None,
            )
            if existing:
                target_id = existing["id"]
            else:
                target_id = self._next_id(data["points"], "P")
                data["points"].append({"id": target_id, "name": target_id, "x": f"{wx:g}", "y": f"{wy:g}"})
        if target_id != from_id and not self._member_exists(data, from_id, target_id):
            mat_id = self._ensure_material(data)
            mid = self._next_id(data["members"], "T")
            data["members"].append({
                "id": mid, "name": mid, "start_point": from_id,
                "end_point": target_id, "material": mat_id,
            })
        self._load_data(data)

    def _prompt_create_angle(self, pid: str) -> None:
        vi = self.controller.lang == "vi"
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Tạo thanh theo góc từ nút {pid}" if vi else f"Create member by angle from {pid}")
        form = QFormLayout(dlg)
        ang_box = QDoubleSpinBox()
        ang_box.setRange(-360.0, 360.0)
        ang_box.setDecimals(2)
        ang_box.setValue(45.0)
        len_edit = QLineEdit()
        len_edit.setPlaceholderText("Để trống để kéo & snap..." if vi else "Leave blank to pick & snap...")
        form.addRow("Góc θ (độ, ngược chiều KĐH từ +X):" if vi else "Angle θ (deg, CCW from +X axis):", ang_box)
        form.addRow("Chiều dài L (để trống = kéo chuột):" if vi else "Length L (blank = pick along ray):", len_edit)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        form.addRow(btns)
        if dlg.exec() == QDialog.Accepted:
            deg = ang_box.value()
            raw_len = len_edit.text().strip()
            if raw_len:
                try:
                    length = float(raw_len)
                    if length > 0:
                        data = self.editors.to_dict()
                        orig = next((p for p in data["points"] if p["id"] == pid), None)
                        if orig:
                            rad = math.radians(deg)
                            nx = round(float(orig["x"]) + math.cos(rad) * length, 6)
                            ny = round(float(orig["y"]) + math.sin(rad) * length, 6)
                            self._finish_connect(pid, nx, ny, None)
                        return
                except ValueError:
                    pass
            self._start_angle_tool(pid, deg)

    def _prompt_copy_offset(self, seed_nodes=None, seed_members=None) -> None:
        sub = self._extract_subgraph(seed_nodes, seed_members)
        if not sub["points"]:
            return
        vi = self.controller.lang == "vi"
        dlg = QDialog(self)
        dlg.setWindowTitle("Sao chép cụm giàn theo (Δx, Δy)" if vi else "Copy selection by offset (Δx, Δy)")
        form = QFormLayout(dlg)
        dx_box, dy_box = QDoubleSpinBox(), QDoubleSpinBox()
        for b in (dx_box, dy_box):
            b.setRange(-1e6, 1e6)
            b.setDecimals(3)
        dx_box.setValue(4.0)
        form.addRow("Δx:", dx_box)
        form.addRow("Δy:", dy_box)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        form.addRow(btns)
        if dlg.exec() == QDialog.Accepted:
            self._apply_copy(sub, dx_box.value(), dy_box.value())

    def _prompt_load(self, pid: str, existing: dict | None = None) -> None:
        vi = self.controller.lang == "vi"
        dlg = QDialog(self)
        if existing:
            dlg.setWindowTitle(f"Sửa lực {existing['id']} (nút {pid})" if vi else f"Edit load {existing['id']} ({pid})")
        else:
            dlg.setWindowTitle(f"Thêm lực tại nút {pid}" if vi else f"Add load at {pid}")
        form = QFormLayout(dlg)
        fx, fy = QDoubleSpinBox(), QDoubleSpinBox()
        for box in (fx, fy):
            box.setRange(-1e9, 1e9)
            box.setDecimals(2)
        fx.setValue(float(existing["Fx"]) if existing else 0.0)
        fy.setValue(float(existing["Fy"]) if existing else -1000.0)
        form.addRow("Fx (N):", fx)
        form.addRow("Fy (N):", fy)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        form.addRow(btns)
        if dlg.exec() == QDialog.Accepted:
            data = self.editors.to_dict()
            if existing:
                for l in data["loads"]:
                    if l["id"] == existing["id"]:
                        l["Fx"], l["Fy"] = f"{fx.value():g}", f"{fy.value():g}"
            else:
                lid = self._next_id(data["loads"], "L")
                data["loads"].append({"id": lid, "name": lid, "point": pid,
                                      "Fx": f"{fx.value():g}", "Fy": f"{fy.value():g}"})
            self._load_data(data)

    def _prompt_point(self, pt: dict) -> None:
        vi = self.controller.lang == "vi"
        dlg = QDialog(self)
        dlg.setWindowTitle(f"Sửa nút {pt['id']}" if vi else f"Edit node {pt['id']}")
        form = QFormLayout(dlg)
        name_edit = QLineEdit(pt.get("name") or pt["id"])
        x_box, y_box = QDoubleSpinBox(), QDoubleSpinBox()
        for b in (x_box, y_box):
            b.setRange(-1e6, 1e6)
            b.setDecimals(4)
        x_box.setValue(float(pt["x"]))
        y_box.setValue(float(pt["y"]))
        form.addRow("Tên:" if vi else "Name:", name_edit)
        form.addRow("X:", x_box)
        form.addRow("Y:", y_box)
        btns = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(dlg.accept)
        btns.rejected.connect(dlg.reject)
        form.addRow(btns)
        if dlg.exec() == QDialog.Accepted:
            data = self.editors.to_dict()
            for p in data["points"]:
                if p["id"] == pt["id"]:
                    p["name"] = name_edit.text().strip() or pt["id"]
                    p["x"] = f"{x_box.value():g}"
                    p["y"] = f"{y_box.value():g}"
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
            if m["id"] == mid:
                m["material"] = mat_id
        self._load_data(data)

    def _delete_load(self, lid: str) -> None:
        data = self.editors.to_dict()
        data["loads"] = [l for l in data["loads"] if l.get("id") != lid]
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

    def _delete_selection(self) -> None:
        del_n = set(self.canvas.sel_nodes)
        del_m = set(self.canvas.sel_members)
        if not del_n and not del_m:
            return
        data = self.editors.to_dict()
        data["points"] = [p for p in data["points"] if p.get("id") not in del_n]
        data["members"] = [
            m for m in data["members"]
            if m.get("id") not in del_m and m.get("start_point") not in del_n and m.get("end_point") not in del_n
        ]
        data["loads"] = [l for l in data["loads"] if l.get("point") not in del_n]
        data["supports"] = [s for s in data["supports"] if s.get("point") not in del_n]
        self.canvas.clear_selection()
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
        self._position_overlays()
