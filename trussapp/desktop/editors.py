"""The five input tables of the desktop app (points, members, materials, loads, supports).

The widget reads and writes the plain truss dict used everywhere else
(see core/serialization.py); cells are kept as text and parsed by `truss_from_dict`,
so half-edited rows are reported by the validator instead of crashing.
"""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QHBoxLayout, QPushButton, QTableWidget, QTableWidgetItem,
                               QTabWidget, QVBoxLayout, QWidget)

from ..presentation.i18n import Translator

# table -> (id prefix, columns, default values of a new row)
TABLES = {
    "points": ("P", ["id", "name", "x", "y"], {"x": "0", "y": "0"}),
    "members": ("T", ["id", "name", "start_point", "end_point", "material"], {}),
    "materials": ("M", ["id", "name", "A", "E", "density"],
                  {"A": "0.001", "E": "200", "density": "7850"}),
    "loads": ("L", ["id", "name", "point", "Fx", "Fy"], {"Fx": "0", "Fy": "0"}),
    "supports": ("S", ["id", "name", "point", "type"], {"type": "pin"}),
}


def _text(value) -> str:
    return "" if value is None else str(value)


class _TablePage(QWidget):
    changed = Signal()

    def __init__(self, name: str):
        super().__init__()
        self.name = name
        self.prefix, self.columns, self.defaults = TABLES[name]
        self.table = QTableWidget(0, len(self.columns))
        self.add_button, self.delete_button = QPushButton(), QPushButton()
        buttons = QHBoxLayout()
        buttons.addWidget(self.add_button)
        buttons.addWidget(self.delete_button)
        buttons.addStretch()
        layout = QVBoxLayout(self)
        layout.addWidget(self.table)
        layout.addLayout(buttons)
        self.table.itemChanged.connect(lambda _item: self.changed.emit())
        self.add_button.clicked.connect(lambda: self.add_row())
        self.delete_button.clicked.connect(lambda: self.delete_row())

    def retranslate(self, t: Translator) -> None:
        self.table.setHorizontalHeaderLabels([t(f"col.{c}") for c in self.columns])
        self.add_button.setText(t("ui.add_row"))
        self.delete_button.setText(t("ui.delete"))

    def rows(self) -> list:
        def cell(r: int, i: int) -> str:
            item = self.table.item(r, i)
            return item.text().strip() if item else ""

        return [{c: cell(r, i) for i, c in enumerate(self.columns)}
                for r in range(self.table.rowCount())]

    def set_rows(self, rows: list) -> None:
        self.table.blockSignals(True)
        self.table.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for i, column in enumerate(self.columns):
                self.table.setItem(r, i, QTableWidgetItem(_text(row.get(column))))
        self.table.blockSignals(False)

    def add_row(self) -> None:
        used = {self.table.item(r, 0).text() for r in range(self.table.rowCount())
                if self.table.item(r, 0)}
        n = self.table.rowCount() + 1
        while f"{self.prefix}{n}" in used:
            n += 1
        row_id = f"{self.prefix}{n}"
        self.set_rows(self.rows() + [{"id": row_id, "name": row_id, **self.defaults}])
        self.changed.emit()

    def delete_row(self) -> None:
        row = self.table.currentRow()
        if row >= 0:
            self.table.removeRow(row)
            self.changed.emit()


class InputEditorsWidget(QTabWidget):
    data_changed = Signal()

    def __init__(self, translator: Translator | None = None, parent=None):
        super().__init__(parent)
        self._pages = {name: _TablePage(name) for name in TABLES}
        for page in self._pages.values():
            page.changed.connect(self.data_changed)
            self.addTab(page, "")
        self.retranslate(translator or Translator())

    def retranslate(self, t: Translator) -> None:
        for index, (name, page) in enumerate(self._pages.items()):
            self.setTabText(index, t(f"tab.{name}"))
            page.retranslate(t)

    def load(self, data: dict) -> None:
        """Fill the tables without emitting `data_changed`."""
        for name, page in self._pages.items():
            page.set_rows(data.get(name) or [])

    def to_dict(self) -> dict:
        return {name: page.rows() for name, page in self._pages.items()}
