"""Main window of the desktop app.

Pure UI around one AppController: input tables on the left, drawing in the middle,
results on the right. Editing a table re-analyses the truss (debounced), exactly like
the web page; the controller owns the model, the analysis and the view model.
"""
from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QKeySequence, QShortcut
from PySide6.QtWidgets import (QComboBox, QFileDialog, QHBoxLayout, QHeaderView, QLabel,
                               QMainWindow, QMessageBox, QPushButton, QScrollArea, QSplitter,
                               QTableWidget, QTableWidgetItem, QToolBar, QVBoxLayout, QWidget)

from ..core.templates import list_templates
from ..presentation.i18n import LANGUAGES
from .canvas import COLORS, SceneCanvas
from .controller import AppController, ViewModel
from .editors import InputEditorsWidget

EDIT_DELAY_MS = 350
STATUS_COLORS = {"solved": ("#e6f6ec", "#0f6b36"), "indeterminate": ("#fff4dc", "#8a5a00")}
ERROR_COLORS = ("#fde8e6", "#a3241a")
NOTE_COLORS = {True: "#0f6b36", False: "#a3241a"}
LEGEND_STATES = ("tension", "compression", "zero")


class ResultsView(QScrollArea):
    """Status, issues and the result tables of the current view."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWidgetResizable(True)
        self._status = QLabel()
        self._status.setWordWrap(True)
        self._status.setMargin(8)
        self._issues = QLabel()
        self._issues.setWordWrap(True)
        self._issues.setStyleSheet(f"color: {ERROR_COLORS[1]};")
        self._tables = QVBoxLayout()

        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setAlignment(Qt.AlignTop)
        layout.addWidget(self._status)
        layout.addWidget(self._issues)
        layout.addLayout(self._tables)
        self.setWidget(body)

    def show_view(self, view: ViewModel) -> None:
        background, color = STATUS_COLORS.get(view.status, ERROR_COLORS)
        self._status.setText(view.status_text)
        self._status.setStyleSheet(
            f"background: {background}; color: {color}; font-weight: 600; border-radius: 6px;")
        self._issues.setText("\n".join(f"• {issue}" for issue in view.issues))
        self._issues.setVisible(bool(view.issues))
        while self._tables.count():
            self._tables.takeAt(0).widget().deleteLater()
        for table in view.tables:
            self._add_table(table.to_dict())

    def _add_table(self, data: dict) -> None:
        title = QLabel(data["title"])
        title.setStyleSheet("font-weight: 600; margin-top: 8px;")
        self._tables.addWidget(title)

        columns, rows = data["columns"], data["rows"]
        grid = QTableWidget(len(rows), len(columns))
        grid.setEditTriggers(QTableWidget.NoEditTriggers)
        grid.setSelectionMode(QTableWidget.NoSelection)
        grid.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        grid.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        grid.verticalHeader().hide()
        header = grid.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeToContents)
        header.setStretchLastSection(True)
        has_header = any(columns)
        if has_header:
            grid.setHorizontalHeaderLabels(columns)
        else:
            header.hide()
        for r, row in enumerate(rows):
            for c, cell in enumerate(row):
                grid.setItem(r, c, QTableWidgetItem(str(cell)))
        height = (header.sizeHint().height() if has_header else 0) + 2 * grid.frameWidth()
        grid.setFixedHeight(height + sum(grid.rowHeight(r) for r in range(len(rows))))
        self._tables.addWidget(grid)

        if data.get("note"):
            note = QLabel(data["note"])
            note.setWordWrap(True)
            note.setStyleSheet(f"font-weight: 600; color: {NOTE_COLORS[bool(data['note_ok'])]};")
            self._tables.addWidget(note)


class MainWindow(QMainWindow):
    def __init__(self, controller: AppController | None = None):
        super().__init__()
        self.controller = controller or AppController()
        self._templates = list_templates()
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(EDIT_DELAY_MS)
        self._timer.timeout.connect(self._apply_edits)

        self._build_toolbar()
        self._build_body()
        self.resize(1400, 800)

        self.controller.changed.connect(self._render)
        self.canvas.selected.connect(self.controller.select)
        self.editors.data_changed.connect(self._timer.start)
        QShortcut(QKeySequence(Qt.Key_Escape), self, activated=self._back)

        self._retranslate()
        self._replace_model(self.controller.load_template, self._templates[0]["key"])

    # ---- construction --------------------------------------------------------------
    def _build_toolbar(self) -> None:
        bar = QToolBar()
        bar.setMovable(False)
        self.addToolBar(bar)
        self._lbl_template, self._combo_template = QLabel(), QComboBox()
        self._act_load, self._act_open, self._act_save = QAction(self), QAction(self), QAction(self)
        self._act_load.triggered.connect(self._load_selected_template)
        self._act_open.triggered.connect(self._open_file)
        self._act_save.triggered.connect(self._save_file)
        bar.addWidget(self._lbl_template)
        bar.addWidget(self._combo_template)
        for action in (self._act_load, self._act_open, self._act_save):
            bar.addAction(action)
        bar.addSeparator()
        self._lbl_language, self._combo_language = QLabel(), QComboBox()
        for code, name in LANGUAGES.items():
            self._combo_language.addItem(name, code)
        self._combo_language.setCurrentIndex(self._combo_language.findData(self.controller.lang))
        self._combo_language.currentIndexChanged.connect(self._change_language)
        bar.addWidget(self._lbl_language)
        bar.addWidget(self._combo_language)

    def _build_body(self) -> None:
        self.editors = InputEditorsWidget(self.controller.t)
        self.canvas = SceneCanvas()
        self.results = ResultsView()
        self.btn_back = QPushButton()
        self.btn_back.clicked.connect(self.controller.back)
        self.btn_back.hide()
        self._lbl_title, self._lbl_hint, self._lbl_legend = QLabel(), QLabel(), QLabel()
        self._lbl_title.setStyleSheet("font-weight: 600;")
        self._lbl_hint.setStyleSheet("color: #667085;")

        titles = QVBoxLayout()
        titles.addWidget(self._lbl_title)
        titles.addWidget(self._lbl_hint)
        top = QHBoxLayout()
        top.addWidget(self.btn_back)
        top.addLayout(titles)
        top.addStretch()
        top.addWidget(self._lbl_legend)
        stage = QWidget()
        layout = QVBoxLayout(stage)
        layout.addLayout(top)
        layout.addWidget(self.canvas, 1)

        splitter = QSplitter(Qt.Horizontal)
        for part in (self.editors, stage, self.results):
            splitter.addWidget(part)
        splitter.setSizes([420, 640, 440])
        self.setCentralWidget(splitter)

    # ---- texts ---------------------------------------------------------------------
    def _retranslate(self) -> None:
        t = self.controller.t
        self.setWindowTitle(t("app.title"))
        self._lbl_template.setText(t("ui.template"))
        self._lbl_language.setText(t("ui.language"))
        self._act_load.setText(t("ui.load_template"))
        self._act_open.setText(t("ui.open"))
        self._act_save.setText(t("ui.save"))
        self.btn_back.setText(t("ui.back"))
        current, bundle = self._combo_template.currentData(), t.bundle()
        self._combo_template.clear()
        for template in self._templates:
            key = template["key"]
            self._combo_template.addItem(bundle.get(f"template.{key}", template["name"]), key)
        self._combo_template.setCurrentIndex(max(self._combo_template.findData(current), 0))
        self.editors.retranslate(t)

    def _change_language(self) -> None:
        self.controller.set_language(self._combo_language.currentData())
        self._retranslate()

    # ---- view ----------------------------------------------------------------------
    def _render(self) -> None:
        view, t = self.controller.view, self.controller.t
        self.canvas.set_scene(view.scene)
        self._lbl_title.setText(view.scene.title)
        if view.mode == "overview":
            self._lbl_hint.setText(t("ui.hint_overview"))
        else:
            self._lbl_hint.setText(t(f"ui.hint_{view.mode}", name=view.target))
        self.btn_back.setVisible(view.mode != "overview")
        self._lbl_legend.setText(self._legend() if view.solved else "")
        self.results.show_view(view)

    def _legend(self) -> str:
        t = self.controller.t
        return "&nbsp;&nbsp;".join(
            f'<span style="color:{COLORS[state]}">■</span> {t(f"ui.legend_{state}")}'
            for state in LEGEND_STATES)

    def _back(self) -> None:
        if self.controller.view.mode != "overview":
            self.controller.back()

    # ---- model ---------------------------------------------------------------------
    def _apply_edits(self) -> None:
        self.controller.load_dict(self.editors.data())

    def _flush(self) -> None:
        """Apply pending table edits right now."""
        if self._timer.isActive():
            self._timer.stop()
            self._apply_edits()

    def _replace_model(self, load, *args) -> None:
        """Load a whole model through the controller, then show it in the tables."""
        self._timer.stop()
        load(*args)
        self.editors.set_data(self.controller.to_dict())

    def _load_selected_template(self) -> None:
        self._replace_model(self.controller.load_template, self._combo_template.currentData())

    def _open_file(self) -> None:
        t = self.controller.t
        path, _filter = QFileDialog.getOpenFileName(self, t("ui.open"), "", "JSON (*.json)")
        if not path:
            return
        try:
            data = json.loads(Path(path).read_text("utf-8"))
            if not isinstance(data, dict):
                raise ValueError(path)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, t("ui.error"), str(exc))
            return
        self._replace_model(self.controller.load_dict, data)

    def _save_file(self) -> None:
        t = self.controller.t
        path, _filter = QFileDialog.getSaveFileName(self, t("ui.save"), "truss.json", "JSON (*.json)")
        if not path:
            return
        self._flush()
        try:
            Path(path).write_text(
                json.dumps(self.controller.to_dict(), indent=2, ensure_ascii=False), "utf-8")
        except OSError as exc:
            QMessageBox.warning(self, t("ui.error"), str(exc))
