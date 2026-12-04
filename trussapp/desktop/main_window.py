"""Main window: a thin view over AppController (all logic lives in the controller)."""
from __future__ import annotations

import json

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QColor, QKeySequence, QShortcut
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHeaderView, QLabel, QMainWindow,
                               QMessageBox, QPushButton, QScrollArea, QSplitter, QTableWidget,
                               QTableWidgetItem, QToolBar, QVBoxLayout, QWidget)

from ..core.templates import list_templates
from ..presentation.i18n import LANGUAGES
from .canvas import SceneCanvas
from .controller import AppController
from .editors import InputEditorsWidget

DEFAULT_TEMPLATE = "warren_example"
ROLE_COLORS = {"tension": "#d62828", "compression": "#1d5fd1", "zero": "#6f6f6f",
               "load": "#e07a00", "reaction": "#168a3c"}


class TablesPanel(QScrollArea):
    """Shows the `Table` objects produced by PanelPresenter."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self._body = QWidget()
        self._layout = QVBoxLayout(self._body)
        self._layout.addStretch(1)
        self.setWidget(self._body)

    def show_tables(self, tables: list) -> None:
        while self._layout.count() > 1:  # keep the trailing stretch
            item = self._layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        for position, table in enumerate(tables):
            title = QLabel(f"<b>{table.title}</b>")
            self._layout.insertWidget(2 * position, title)
            self._layout.insertWidget(2 * position + 1, self._make_table(table))

    @staticmethod
    def _make_table(table) -> QTableWidget:
        widget = QTableWidget(len(table.rows), len(table.columns))
        widget.setHorizontalHeaderLabels(table.columns)
        widget.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        widget.setEditTriggers(QTableWidget.NoEditTriggers)
        for r, row in enumerate(table.rows):
            role = table.row_roles[r] if r < len(table.row_roles) else None
            for c, value in enumerate(row):
                item = QTableWidgetItem(value)
                if role in ROLE_COLORS:
                    item.setForeground(QColor(ROLE_COLORS[role]))
                widget.setItem(r, c, item)
        widget.resizeRowsToContents()
        widget.setFixedHeight(widget.horizontalHeader().height() + widget.verticalHeader().length() + 6)
        return widget


class MainWindow(QMainWindow):
    def __init__(self, controller: AppController | None = None):
        super().__init__()
        self.controller = controller or AppController()
        self.resize(1280, 780)
        self._build_toolbar()
        self._build_body()
        self.controller.changed.connect(self._render)
        QShortcut(QKeySequence(Qt.Key_Escape), self, activated=self._back)
        self._apply_language()
        self._load_data_from_template(DEFAULT_TEMPLATE)

    # ---- construction -----------------------------------------------------
    def _build_toolbar(self) -> None:
        bar = QToolBar()
        bar.setMovable(False)
        self.addToolBar(bar)
        self.lbl_template = QLabel()
        self.cmb_template = QComboBox()
        for item in list_templates():
            self.cmb_template.addItem(item["name"], item["key"])
        self.act_sample = QAction(self)
        self.act_sample.triggered.connect(
            lambda: self._load_data_from_template(self.cmb_template.currentData()))
        self.act_clear = QAction(self)
        self.act_clear.triggered.connect(lambda: self._load_data({}))
        self.act_open = QAction(self)
        self.act_open.triggered.connect(self._open_file)
        self.act_save = QAction(self)
        self.act_save.triggered.connect(self._save_file)
        self.lbl_lang = QLabel()
        self.cmb_lang = QComboBox()
        for code, name in LANGUAGES.items():
            self.cmb_lang.addItem(name, code)
        self.cmb_lang.setCurrentIndex(self.cmb_lang.findData(self.controller.lang))
        self.cmb_lang.currentIndexChanged.connect(self._change_language)

        bar.addWidget(self.lbl_template)
        bar.addWidget(self.cmb_template)
        bar.addAction(self.act_sample)
        bar.addAction(self.act_clear)
        bar.addSeparator()
        bar.addAction(self.act_open)
        bar.addAction(self.act_save)
        bar.addSeparator()
        bar.addWidget(self.lbl_lang)
        bar.addWidget(self.cmb_lang)

    def _build_body(self) -> None:
        splitter = QSplitter(Qt.Horizontal)
        self.setCentralWidget(splitter)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        self.lbl_title = QLabel()
        self.lbl_title.setStyleSheet("font-weight: bold; font-size: 14px; color: #1a73e8;")
        self.canvas = SceneCanvas()
        self.canvas.clicked.connect(self.controller.select)
        self.btn_back = QPushButton()
        self.btn_back.clicked.connect(self._back)
        left_layout.addWidget(self.lbl_title)
        left_layout.addWidget(self.canvas, 1)
        left_layout.addWidget(self.btn_back)
        splitter.addWidget(left)

        right = QSplitter(Qt.Vertical)
        self.editors = InputEditorsWidget()
        self.editors.data_changed.connect(self._on_edited)
        self.lbl_status = QLabel()
        self.lbl_status.setWordWrap(True)
        self.tables = TablesPanel()
        status_and_tables = QWidget()
        sl = QVBoxLayout(status_and_tables)
        sl.addWidget(self.lbl_status)
        sl.addWidget(self.tables, 1)
        right.addWidget(self.editors)
        right.addWidget(status_and_tables)
        right.setSizes([330, 420])
        splitter.addWidget(right)
        splitter.setSizes([700, 580])

    # ---- model <-> tables -------------------------------------------------
    def _on_edited(self) -> None:
        self.controller.load_dict(self.editors.to_dict())

    def _load_data(self, data: dict) -> None:
        self.controller.load_dict(data)
        self.editors.load(self.controller.to_dict())

    def _load_data_from_template(self, key: str) -> None:
        self.controller.load_template(key)
        self.editors.load(self.controller.to_dict())

    def _back(self) -> None:
        if self.controller.view and self.controller.view.mode != "overview":
            self.controller.back()

    # ---- files ------------------------------------------------------------
    def _open_file(self) -> None:
        t = self.controller.t
        path, _ = QFileDialog.getOpenFileName(self, t("dialog.open"), "", t("dialog.filter"))
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as handle:
                data = json.load(handle)
            if not isinstance(data, dict):
                raise ValueError("the JSON root must be an object")
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, t("msg.error_title"), t("msg.file_error", error=exc))
            return
        self._load_data(data)

    def _save_file(self) -> None:
        t = self.controller.t
        path, _ = QFileDialog.getSaveFileName(self, t("dialog.save"), "truss.json", t("dialog.filter"))
        if not path:
            return
        try:
            with open(path, "w", encoding="utf-8") as handle:
                json.dump(self.controller.to_dict(), handle, indent=2, ensure_ascii=False)
        except OSError as exc:
            QMessageBox.warning(self, t("msg.error_title"), t("msg.save_error", error=exc))

    # ---- language and drawing ---------------------------------------------
    def _change_language(self, _index: int) -> None:
        self.controller.set_language(self.cmb_lang.currentData())
        self._apply_language()

    def _apply_language(self) -> None:
        t = self.controller.t
        self.setWindowTitle(t("app.title"))
        self.lbl_template.setText(" " + t("toolbar.template") + " ")
        self.act_sample.setText(t("btn.load_sample"))
        self.act_clear.setText(t("btn.clear"))
        self.act_open.setText(t("btn.open"))
        self.act_save.setText(t("btn.save"))
        self.lbl_lang.setText(" " + t("lang.label") + " ")
        self.btn_back.setText(t("btn.back"))
        self.editors.set_translator(t)

    def _render(self) -> None:
        view = self.controller.view
        if view is None:
            return
        self.canvas.set_scene(view.scene)
        self.lbl_title.setText(view.scene.title)
        self.btn_back.setVisible(view.mode != "overview")
        color = "#168a3c" if view.solved else "#d62828"
        lines = [f"<b style='color:{color}'>{view.status_text}</b>"] + view.issues
        self.lbl_status.setText("<br>".join(lines))
        self.tables.show_tables(view.tables)
