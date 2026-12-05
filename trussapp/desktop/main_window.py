"""Main window of the desktop app.

It only shows the controller's ViewModel (scene + tables + status) and forwards user
actions (edit tables, click joint/member, Esc) to the controller.
"""
from __future__ import annotations

import json

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHeaderView, QLabel, QMainWindow,
                               QMessageBox, QPushButton, QScrollArea, QSplitter, QTableWidget,
                               QTableWidgetItem, QToolBar, QVBoxLayout, QWidget)

from ..core.templates import list_templates, template_dict
from ..presentation.i18n import LANGUAGES, Translator
from ..presentation.panels import Table
from .canvas import SceneCanvas
from .controller import AppController, ViewModel
from .editors import InputEditorsWidget

STATUS_STYLE = {
    "solved": "background:#e6f6ec; color:#0f6b36;",
    "indeterminate": "background:#fff4dc; color:#8a5a00;",
}
STATUS_ERROR_STYLE = "background:#fde8e6; color:#a3241a;"


class ResultsView(QScrollArea):
    """Status line, issues and the result tables."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self._body = QWidget()
        self._layout = QVBoxLayout(self._body)
        self._layout.setAlignment(Qt.AlignTop)
        self.setWidget(self._body)

    def show_view(self, view: ViewModel) -> None:
        while self._layout.count():
            self._layout.takeAt(0).widget().deleteLater()
        status = QLabel(view.status_text)
        status.setWordWrap(True)
        status.setStyleSheet("font-weight:600; padding:6px; border-radius:6px;"
                             + STATUS_STYLE.get(view.status, STATUS_ERROR_STYLE))
        self._layout.addWidget(status)
        for issue in view.issues:
            label = QLabel("• " + issue)
            label.setWordWrap(True)
            label.setStyleSheet("color:#a3241a;")
            self._layout.addWidget(label)
        for table in view.tables:
            self._add_table(table)

    def _add_table(self, table: Table) -> None:
        title = QLabel(table.title)
        title.setStyleSheet("font-weight:600; margin-top:8px;")
        grid = QTableWidget(len(table.rows), len(table.columns))
        grid.setEditTriggers(QTableWidget.NoEditTriggers)
        if any(table.columns):
            grid.setHorizontalHeaderLabels(table.columns)
        else:
            grid.horizontalHeader().hide()
        grid.verticalHeader().hide()
        for r, row in enumerate(table.rows):
            for c, value in enumerate(row):
                grid.setItem(r, c, QTableWidgetItem(value))
        grid.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        grid.horizontalHeader().setStretchLastSection(True)
        header = grid.horizontalHeader().height() if any(table.columns) else 0
        grid.setFixedHeight(header + sum(grid.rowHeight(r) for r in range(grid.rowCount())) + 4)
        self._layout.addWidget(title)
        self._layout.addWidget(grid)
        if table.note:
            note = QLabel(table.note)
            note.setStyleSheet("font-weight:600; color:" + ("#0f6b36" if table.note_ok else "#a3241a"))
            self._layout.addWidget(note)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.controller = AppController()
        self.resize(1360, 780)

        self.editors = InputEditorsWidget(self.controller.t)
        self.canvas = SceneCanvas()
        self.results = ResultsView()
        self.title_label = QLabel()
        self.title_label.setStyleSheet("font-weight:600; font-size:14px;")
        self.hint_label = QLabel()
        self.hint_label.setStyleSheet("color:#667085;")
        self.back_button = QPushButton()
        self.back_button.setStyleSheet("background:#1d4ed8; color:white; padding:5px 10px;")
        self.back_button.hide()

        center = QWidget()
        layout = QVBoxLayout(center)
        layout.addWidget(self.title_label)
        layout.addWidget(self.hint_label)
        layout.addWidget(self.canvas, 1)
        layout.addWidget(self.back_button)
        splitter = QSplitter(Qt.Horizontal)
        for widget in (self.editors, center, self.results):
            splitter.addWidget(widget)
        splitter.setSizes([380, 620, 360])
        self.setCentralWidget(splitter)

        self._build_toolbar()
        self.editors.data_changed.connect(lambda: self.controller.load_dict(self.editors.to_dict()))
        self.canvas.selected.connect(self.controller.select)
        self.back_button.clicked.connect(lambda: self.controller.back())
        QShortcut(QKeySequence(Qt.Key_Escape), self, activated=self._escape)
        self.controller.changed.connect(self._refresh)

        self._retranslate()
        self._load_data(template_dict(self.template_box.currentData()))

    # ---- toolbar ----------------------------------------------------------------
    def _build_toolbar(self) -> None:
        bar = QToolBar()
        bar.setMovable(False)
        self.addToolBar(bar)
        self.template_box = QComboBox()
        for tpl in list_templates():
            self.template_box.addItem(tpl["name"], tpl["key"])
        self.language_box = QComboBox()
        for code, name in LANGUAGES.items():
            self.language_box.addItem(name, code)
        self.language_box.currentIndexChanged.connect(self._language_changed)
        self.load_action = QAction(self)
        self.open_action = QAction(self)
        self.save_action = QAction(self)
        self.load_action.triggered.connect(
            lambda: self._load_data(template_dict(self.template_box.currentData())))
        self.open_action.triggered.connect(self._open_file)
        self.save_action.triggered.connect(self._save_file)
        self.language_label, self.template_label = QLabel(), QLabel()
        bar.addWidget(self.template_label)
        bar.addWidget(self.template_box)
        bar.addAction(self.load_action)
        bar.addSeparator()
        bar.addAction(self.open_action)
        bar.addAction(self.save_action)
        bar.addSeparator()
        bar.addWidget(self.language_label)
        bar.addWidget(self.language_box)

    def _retranslate(self) -> None:
        t = self.controller.t
        self.setWindowTitle(t("app.title"))
        self.template_label.setText(" " + t("ui.template") + " ")
        self.language_label.setText(" " + t("ui.language") + " ")
        self.load_action.setText(t("ui.load_template"))
        self.open_action.setText(t("ui.open"))
        self.save_action.setText(t("ui.save"))
        self.back_button.setText(t("ui.back"))
        for i in range(self.template_box.count()):
            key = self.template_box.itemData(i)
            self.template_box.setItemText(i, t(f"template.{key}"))
        self.editors.retranslate(t)

    # ---- actions ----------------------------------------------------------------
    def _load_data(self, data: dict) -> None:
        self.editors.load(data)
        self.controller.load_dict(data)

    def _language_changed(self) -> None:
        self.controller.set_language(self.language_box.currentData())
        self._retranslate()

    def _escape(self) -> None:
        if self.controller.view and self.controller.view.mode != "overview":
            self.controller.back()

    def _open_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "", "", "JSON (*.json)")
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                self._load_data(json.load(f))
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, self.controller.t("ui.error"), str(exc))

    def _save_file(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "", "truss.json", "JSON (*.json)")
        if path:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(self.controller.to_dict(), f, indent=2, ensure_ascii=False)

    # ---- view -------------------------------------------------------------------
    def _refresh(self) -> None:
        view, t = self.controller.view, self.controller.t
        self.canvas.show_scene(view.scene)
        self.title_label.setText(view.scene.title)
        name = view.scene.title.split(" ", 1)[-1]
        self.hint_label.setText(t("ui.hint_overview") if view.mode == "overview"
                                else t(f"ui.hint_{view.mode}", name=name))
        self.back_button.setVisible(view.mode != "overview")
        self.results.show_view(view)
