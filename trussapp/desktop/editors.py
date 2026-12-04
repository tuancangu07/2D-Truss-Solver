"""Input tables of the desktop app: one editable table per truss table (5 tabs).

The widgets only read and write plain dicts with the JSON keys of the input
specification; parsing and validation stay in the core.
"""
from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QHeaderView, QPushButton, QTableWidget,
                               QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)

from ..core.domain import SUPPORTS
from ..presentation.i18n import Translator


@dataclass(frozen=True)
class Column:
    key: str  # JSON key
    header: str  # translation key
    default: str = ""  # "@id" copies the generated id
    choices: tuple = ()


# table key -> (id prefix, columns)
SPECS = {
    "points": ("P", (Column("id", "col.id"), Column("name", "col.name", "@id"),
                     Column("x", "col.x", "0"), Column("y", "col.y", "0"))),
    "members": ("M", (Column("id", "col.id"), Column("name", "col.name", "@id"),
                      Column("start_point", "col.start"), Column("end_point", "col.end"),
                      Column("material", "col.material"))),
    "materials": ("MAT", (Column("id", "col.id"), Column("name", "col.name", "@id"),
                          Column("A", "col.area", "0.001"), Column("E", "col.modulus", "200"),
                          Column("density", "col.density", "7850"))),
    "loads": ("L", (Column("id", "col.id"), Column("name", "col.name", "@id"),
                    Column("point", "col.point"), Column("Fx", "col.fx", "0"),
                    Column("Fy", "col.fy", "0"))),
    "supports": ("S", (Column("id", "col.id"), Column("name", "col.name", "@id"),
                       Column("point", "col.point"),
                       Column("type", "col.type", "pin", tuple(SUPPORTS.keys())))),
}


def _text(value) -> str:
    return "" if value is None else str(value)


class EditableTable(QWidget):
    changed = Signal()

    def __init__(self, prefix: str, columns: tuple, parent=None):
        super().__init__(parent)
        self._prefix, self._columns, self._loading = prefix, columns, False
        self.table = QTableWidget(0, len(columns))
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.itemChanged.connect(self._edited)
        self.btn_add, self.btn_delete = QPushButton(), QPushButton()
        self.btn_add.clicked.connect(self.add_row)
        self.btn_delete.clicked.connect(self.delete_row)
        buttons = QHBoxLayout()
        buttons.addWidget(self.btn_add)
        buttons.addWidget(self.btn_delete)
        buttons.addStretch(1)
        layout = QVBoxLayout(self)
        layout.addWidget(self.table)
        layout.addLayout(buttons)

    def retranslate(self, t: Translator) -> None:
        self.table.setHorizontalHeaderLabels([t(c.header) for c in self._columns])
        self.btn_add.setText(t("btn.add"))
        self.btn_delete.setText(t("btn.delete"))

    # ---- data -------------------------------------------------------------
    def rows(self) -> list:
        return [{c.key: self._cell_text(r, i) for i, c in enumerate(self._columns)}
                for r in range(self.table.rowCount())]

    def set_rows(self, rows: list) -> None:
        self._loading = True
        try:
            self.table.setRowCount(0)
            for row in rows:
                self._append({c.key: _text(row.get(c.key)) for c in self._columns})
        finally:
            self._loading = False

    def add_row(self) -> None:
        used = {r["id"] for r in self.rows()}
        n = 1
        while f"{self._prefix}{n}" in used:
            n += 1
        new_id = f"{self._prefix}{n}"
        self._loading = True
        try:
            self._append({c.key: new_id if c.default == "@id" else c.default
                          for c in self._columns} | {"id": new_id})
        finally:
            self._loading = False
        self.changed.emit()

    def delete_row(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)
            self.changed.emit()

    # ---- internals --------------------------------------------------------
    def _append(self, values: dict) -> None:
        row = self.table.rowCount()
        self.table.insertRow(row)
        for col, column in enumerate(self._columns):
            value = values[column.key]
            if column.choices:
                combo = QComboBox()
                combo.addItems(column.choices)
                if value not in column.choices:
                    combo.addItem(value)  # keep an invalid value visible; the validator reports it
                combo.setCurrentText(value)
                combo.currentTextChanged.connect(self._edited)
                self.table.setCellWidget(row, col, combo)
            else:
                self.table.setItem(row, col, QTableWidgetItem(value))

    def _cell_text(self, row: int, col: int) -> str:
        widget = self.table.cellWidget(row, col)
        if isinstance(widget, QComboBox):
            return widget.currentText()
        item = self.table.item(row, col)
        return item.text().strip() if item else ""

    def _edited(self, *_args) -> None:
        if not self._loading:
            self.changed.emit()


class InputEditorsWidget(QTabWidget):
    """The five input tables; `data_changed` fires after any user edit."""

    data_changed = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.tables = {}
        for key, (prefix, columns) in SPECS.items():
            editor = EditableTable(prefix, columns)
            editor.changed.connect(self.data_changed)
            self.tables[key] = editor
            self.addTab(editor, key)
        self.set_translator(Translator("en"))

    def set_translator(self, t: Translator) -> None:
        for index, (key, editor) in enumerate(self.tables.items()):
            self.setTabText(index, t(f"tab.{key}"))
            editor.retranslate(t)

    def to_dict(self) -> dict:
        return {key: editor.rows() for key, editor in self.tables.items()}

    def load(self, data: dict) -> None:
        """Fill the tables without emitting `data_changed`."""
        for key, editor in self.tables.items():
            editor.set_rows(data.get(key) or [])
