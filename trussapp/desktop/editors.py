"""Input tables of the desktop app: points, members, materials, loads, supports.

The tables read and write plain dicts in the JSON format of
`core.serialization` (cells stay text; `truss_from_dict` parses them tolerantly and
the validator reports what is missing). Same columns as the web editor.
"""
from __future__ import annotations

from contextlib import contextmanager

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QHBoxLayout, QHeaderView,
                               QPushButton, QTableWidget, QTableWidgetItem, QTabWidget,
                               QVBoxLayout, QWidget)

from ..core.domain import SUPPORTS

# table -> (id prefix, [(json key, cell kind)]); kinds: text | number | points | materials | kinds
SPECS = {
    "points": ("P", [("id", "text"), ("name", "text"), ("x", "number"), ("y", "number")]),
    "members": ("T", [("id", "text"), ("name", "text"), ("start_point", "points"),
                      ("end_point", "points"), ("material", "materials")]),
    "materials": ("M", [("id", "text"), ("name", "text"), ("A", "number"), ("E", "number"),
                        ("density", "number")]),
    "loads": ("L", [("id", "text"), ("name", "text"), ("point", "points"), ("Fx", "number"),
                    ("Fy", "number")]),
    "supports": ("S", [("id", "text"), ("name", "text"), ("point", "points"), ("type", "kinds")]),
}
CHOICE_KINDS = ("points", "materials", "kinds")  # cells shown as a combo box


@contextmanager
def _silenced(widget):
    widget.blockSignals(True)
    try:
        yield
    finally:
        widget.blockSignals(False)


def _text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, float) and value.is_integer():
        return str(int(value))
    return str(value)


class EntityTable(QWidget):
    """One editable table with add / delete buttons."""

    changed = Signal()

    def __init__(self, columns: list, blank_row, parent=None):
        super().__init__(parent)
        self._columns, self._blank_row = columns, blank_row
        self._options: dict = {}  # choice kind -> [(value, label)]

        self._table = QTableWidget(0, len(columns))
        self._table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self._table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self._table.itemChanged.connect(lambda _item: self.changed.emit())
        self._add = QPushButton()
        self._add.clicked.connect(lambda: self._insert(self._blank_row()))
        self._delete = QPushButton()
        self._delete.clicked.connect(self._delete_current)

        buttons = QHBoxLayout()
        buttons.addWidget(self._add)
        buttons.addWidget(self._delete)
        buttons.addStretch()
        layout = QVBoxLayout(self)
        layout.addWidget(self._table)
        layout.addLayout(buttons)

    def set_labels(self, headers: list, add_text: str, delete_text: str) -> None:
        self._table.setHorizontalHeaderLabels(headers)
        self._add.setText(add_text)
        self._delete.setText(delete_text)

    def set_options(self, kind: str, options: list) -> None:
        self._options[kind] = options
        for row in range(self._table.rowCount()):
            for col, (_key, cell_kind) in enumerate(self._columns):
                if cell_kind == kind:
                    combo = self._table.cellWidget(row, col)
                    self._fill(combo, kind, combo.currentData() or "")

    def rows(self) -> list:
        out = []
        for row in range(self._table.rowCount()):
            values = {}
            for col, (key, kind) in enumerate(self._columns):
                if kind in CHOICE_KINDS:
                    values[key] = self._table.cellWidget(row, col).currentData() or ""
                else:
                    item = self._table.item(row, col)
                    values[key] = item.text().strip() if item else ""
            out.append(values)
        return out

    def set_rows(self, rows: list) -> None:
        with _silenced(self._table):
            self._table.setRowCount(0)
            for values in rows:
                self._populate(self._table.rowCount(), values)

    # ---- internals -----------------------------------------------------------------
    def _insert(self, values: dict) -> None:
        with _silenced(self._table):
            self._populate(self._table.rowCount(), values)
        self.changed.emit()

    def _delete_current(self) -> None:
        row = self._table.currentRow()
        if row >= 0:
            self._table.removeRow(row)
            self.changed.emit()

    def _populate(self, row: int, values: dict) -> None:
        self._table.insertRow(row)
        for col, (key, kind) in enumerate(self._columns):
            value = _text(values.get(key))
            if kind in CHOICE_KINDS:
                combo = QComboBox()
                self._fill(combo, kind, value)
                combo.currentIndexChanged.connect(lambda _index: self.changed.emit())
                self._table.setCellWidget(row, col, combo)
            else:
                self._table.setItem(row, col, QTableWidgetItem(value))

    def _fill(self, combo: QComboBox, kind: str, value: str) -> None:
        """Fill the combo; an unknown current value stays visible (the validator flags it)."""
        options = list(self._options.get(kind, []))
        if value and all(v != value for v, _label in options):
            options.insert(0, (value, value))
        with _silenced(combo):
            combo.clear()
            for option_value, label in options:
                combo.addItem(label, option_value)
            combo.setCurrentIndex(max(combo.findData(value), 0))


class InputEditorsWidget(QTabWidget):
    """The five input tables as tabs."""

    data_changed = Signal()

    def __init__(self, translator, parent=None):
        super().__init__(parent)
        self._t = translator
        self._tables = {}
        for name, (_prefix, columns) in SPECS.items():
            table = EntityTable(columns, lambda n=name: self._blank_row(n))
            table.changed.connect(lambda n=name: self._on_changed(n))
            self._tables[name] = table
            self.addTab(table, name)
        self.retranslate(translator)

    def data(self) -> dict:
        return {name: table.rows() for name, table in self._tables.items()}

    def set_data(self, data: dict) -> None:
        for name, table in self._tables.items():
            table.set_rows(data.get(name) or [])
        self._refresh_options()

    def retranslate(self, translator) -> None:
        self._t = translator
        for index, (name, table) in enumerate(self._tables.items()):
            self.setTabText(index, translator(f"tab.{name}"))
            table.set_labels([translator(f"col.{key}") for key, _kind in SPECS[name][1]],
                             translator("ui.add_row"), translator("ui.delete"))
        self._refresh_options()

    # ---- internals -----------------------------------------------------------------
    def _on_changed(self, name: str) -> None:
        if name in ("points", "materials"):
            self._refresh_options()
        self.data_changed.emit()

    def _ids(self, name: str) -> list:
        return [(row["id"], row["id"]) for row in self._tables[name].rows() if row["id"]]

    def _refresh_options(self) -> None:
        options = {"points": self._ids("points"), "materials": self._ids("materials"),
                   "kinds": [(key, self._t(f"support.{key}")) for key in SUPPORTS.keys()]}
        for table in self._tables.values():
            for kind, values in options.items():
                table.set_options(kind, values)

    def _first_id(self, name: str) -> str:
        rows = self._tables[name].rows()
        return rows[0]["id"] if rows else ""

    def _blank_row(self, name: str) -> dict:
        prefix = SPECS[name][0]
        used = {row["id"] for row in self._tables[name].rows()}
        n = len(used) + 1
        while f"{prefix}{n}" in used:
            n += 1
        row_id = f"{prefix}{n}"
        point, material = self._first_id("points"), self._first_id("materials")
        extra = {
            "points": {"x": "0", "y": "0"},
            "members": {"start_point": point, "end_point": point, "material": material},
            "materials": {"A": "0.001", "E": "200", "density": "7850"},
            "loads": {"point": point, "Fx": "0", "Fy": "0"},
            "supports": {"point": point, "type": "pin"},
        }[name]
        return {"id": row_id, "name": row_id, **extra}
