"""The five input tables of the desktop app (points, members, materials, loads, supports)."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QComboBox, QHBoxLayout, QHeaderView, QLineEdit, QPushButton,
    QSizePolicy, QTableWidget, QTabWidget, QVBoxLayout, QWidget,
)

from ..presentation.i18n import Translator

SUPPORT_KINDS = ["pin", "roller_y", "roller_x"]

TABLES: dict[str, tuple[str, list[tuple[str, str]], dict[str, str]]] = {
    "points": ("P", [("id", "text"), ("name", "text"), ("x", "number"), ("y", "number")], {"x": "0", "y": "0"}),
    "members": ("T", [("id", "text"), ("name", "text"), ("start_point", "points"), ("end_point", "points"), ("material", "materials")], {}),
    "materials": ("M", [("id", "text"), ("name", "text"), ("A", "number"), ("E", "number"), ("density", "number")],
                  {"A": "0.001", "E": "200", "density": "7850"}),
    "loads": ("L", [("id", "text"), ("name", "text"), ("point", "points"), ("Fx", "number"), ("Fy", "number")], {"Fx": "0", "Fy": "0"}),
    "supports": ("S", [("id", "text"), ("name", "text"), ("point", "points"), ("type", "kinds")], {"type": "pin"}),
}


def _text(value) -> str:
    return "" if value is None else str(value)


class _TablePage(QWidget):
    changed = Signal()
    point_deleted = Signal(str)
    ids_updated = Signal()

    def __init__(self, name: str, parent_editor: "InputEditorsWidget"):
        super().__init__()
        self.name = name
        self._editor = parent_editor
        self.prefix, self.columns, self.defaults = TABLES[name]
        self._rows_data: list[dict[str, str]] = []
        self._translator = Translator()

        self.table = QTableWidget(0, len(self.columns) + 1)
        self.table.verticalHeader().hide()
        self.table.setShowGrid(False)
        self.table.setSelectionMode(QTableWidget.NoSelection)
        self.table.setFocusPolicy(Qt.NoFocus)
        self.table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Maximum)

        header = self.table.horizontalHeader()
        for i in range(len(self.columns)):
            header.setSectionResizeMode(i, QHeaderView.Stretch)
        header.setSectionResizeMode(len(self.columns), QHeaderView.ResizeToContents)

        self.add_button = QPushButton()
        self.add_button.setObjectName("add_row_btn")
        self.add_button.clicked.connect(self.add_row)

        btn_row = QHBoxLayout()
        btn_row.setContentsMargins(2, 6, 2, 0)
        btn_row.addWidget(self.add_button)
        btn_row.addStretch()

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(2)
        layout.addWidget(self.table)
        layout.addLayout(btn_row)
        layout.addStretch(1)

    def retranslate(self, t: Translator) -> None:
        self._translator = t
        labels = [t(f"col.{c}") for c, _ in self.columns] + [""]
        self.table.setHorizontalHeaderLabels(labels)
        add_lbl = t("ui.add_row")
        self.add_button.setText(add_lbl if add_lbl.startswith("+") or add_lbl.startswith("＋") else f"+ {add_lbl}")
        self._rebuild_widgets()

    def rows(self) -> list[dict[str, str]]:
        return [dict(r) for r in self._rows_data]

    def set_rows(self, rows: list[dict]) -> None:
        self._rows_data = [
            {c: _text(row.get(c)) for c, _ in self.columns}
            for row in (rows or [])
        ]
        self._rebuild_widgets()

    def refresh_dropdowns(self) -> None:
        if any(ftype not in ("text", "number") for _, ftype in self.columns):
            self._rebuild_widgets()

    def _options_for(self, ftype: str) -> list[tuple[str, str]]:
        if ftype == "points":
            pts = self._editor.page_rows("points")
            return [(r.get("id", ""), r.get("id", "")) for r in pts if r.get("id")]
        if ftype == "materials":
            mats = self._editor.page_rows("materials")
            return [(r.get("id", ""), r.get("id", "")) for r in mats if r.get("id")]
        return [(k, self._translator(f"support.{k}")) for k in SUPPORT_KINDS]

    def _rebuild_widgets(self) -> None:
        self.table.blockSignals(True)
        self.table.setRowCount(len(self._rows_data))

        row_h = 34
        for r, row in enumerate(self._rows_data):
            self.table.setRowHeight(r, row_h)
            for i, (col_key, ftype) in enumerate(self.columns):
                val = row.get(col_key, "")
                if ftype in ("text", "number"):
                    edit = QLineEdit(val)
                    edit.setProperty("class", "cell_input")
                    edit.editingFinished.connect(
                        lambda r_idx=r, k=col_key, w=edit: self._on_edit_finished(r_idx, k, w.text())
                    )
                    self.table.setCellWidget(r, i, self._wrap_cell(edit))
                else:
                    combo = QComboBox()
                    combo.setProperty("class", "cell_input")
                    opts = self._options_for(ftype)
                    if not any(v == val for v, _ in opts):
                        opts.insert(0, (val, val or "—"))
                    for opt_val, opt_lbl in opts:
                        combo.addItem(opt_lbl, opt_val)
                    idx = combo.findData(val)
                    if idx >= 0:
                        combo.setCurrentIndex(idx)
                    combo.currentIndexChanged.connect(
                        lambda _ix, r_idx=r, k=col_key, w=combo: self._on_combo_changed(r_idx, k, w.currentData())
                    )
                    self.table.setCellWidget(r, i, self._wrap_cell(combo))

            del_btn = QPushButton("✕")
            del_btn.setProperty("class", "row_del_btn")
            del_btn.setToolTip(self._translator("ui.delete"))
            del_btn.setFixedWidth(28)
            del_btn.clicked.connect(lambda _chk=False, r_idx=r: self.delete_at(r_idx))
            self.table.setCellWidget(r, len(self.columns), self._wrap_cell(del_btn))

        header_h = max(24, self.table.horizontalHeader().sizeHint().height())
        total_h = header_h + len(self._rows_data) * row_h + 4
        self.table.setMaximumHeight(total_h)
        self.table.setMinimumHeight(min(total_h, header_h + 18 * row_h + 4))
        self.table.blockSignals(False)

    @staticmethod
    def _wrap_cell(widget: QWidget) -> QWidget:
        box = QWidget()
        lay = QHBoxLayout(box)
        lay.setContentsMargins(2, 2, 2, 2)
        lay.setSpacing(0)
        lay.addWidget(widget)
        return box

    def _on_edit_finished(self, r_idx: int, key: str, raw: str) -> None:
        if not (0 <= r_idx < len(self._rows_data)):
            return
        text = raw.strip()
        if self._rows_data[r_idx].get(key, "") == text:
            return
        self._rows_data[r_idx][key] = text
        if key == "id":
            self.ids_updated.emit()
        self.changed.emit()

    def _on_combo_changed(self, r_idx: int, key: str, val) -> None:
        if not (0 <= r_idx < len(self._rows_data)):
            return
        text = _text(val)
        if self._rows_data[r_idx].get(key, "") == text:
            return
        self._rows_data[r_idx][key] = text
        self.changed.emit()

    def add_row(self) -> None:
        used = {r.get("id", "") for r in self._rows_data}
        n = len(self._rows_data) + 1
        while f"{self.prefix}{n}" in used:
            n += 1
        row_id = f"{self.prefix}{n}"

        pts = self._editor.page_rows("points")
        mats = self._editor.page_rows("materials")
        first_pt = pts[0]["id"] if pts else ""
        first_mat = mats[0]["id"] if mats else ""

        new_row = {"id": row_id, "name": row_id}
        for col_key, ftype in self.columns:
            if col_key in ("id", "name"):
                continue
            if col_key in self.defaults:
                new_row[col_key] = self.defaults[col_key]
            elif ftype == "points":
                new_row[col_key] = first_pt
            elif ftype == "materials":
                new_row[col_key] = first_mat
            else:
                new_row[col_key] = ""

        self._rows_data.append(new_row)
        self._rebuild_widgets()
        if self.name in ("points", "materials"):
            self.ids_updated.emit()
        self.changed.emit()

    def delete_at(self, row: int) -> None:
        if not (0 <= row < len(self._rows_data)):
            return
        removed = self._rows_data.pop(row)
        self._rebuild_widgets()
        if self.name == "points" and removed.get("id"):
            self.point_deleted.emit(removed["id"])
        else:
            if self.name == "materials":
                self.ids_updated.emit()
            self.changed.emit()


class InputEditorsWidget(QTabWidget):
    data_changed = Signal()

    def __init__(self, translator: Translator | None = None, parent=None):
        super().__init__(parent)
        self.setDocumentMode(True)
        self._pages = {name: _TablePage(name, self) for name in TABLES}
        for page in self._pages.values():
            page.changed.connect(self.data_changed)
            page.point_deleted.connect(self._on_point_deleted)
            page.ids_updated.connect(self._on_ids_updated)
            self.addTab(page, "")
        self.retranslate(translator or Translator())

    def page_rows(self, name: str) -> list[dict[str, str]]:
        return self._pages[name].rows()

    def _on_ids_updated(self) -> None:
        for name in ("members", "loads", "supports"):
            self._pages[name].refresh_dropdowns()

    def _on_point_deleted(self, pid: str) -> None:
        for coll, keys in (("members", ("start_point", "end_point")), ("loads", ("point",)), ("supports", ("point",))):
            filtered = [r for r in self._pages[coll].rows() if all(r.get(k) != pid for k in keys)]
            self._pages[coll].set_rows(filtered)
        self._on_ids_updated()
        self.data_changed.emit()

    def retranslate(self, t: Translator) -> None:
        for index, (name, page) in enumerate(self._pages.items()):
            self.setTabText(index, t(f"tab.{name}"))
            page.retranslate(t)

    def load(self, data: dict) -> None:
        for name, page in self._pages.items():
            page.set_rows(data.get(name) or [])
        self._on_ids_updated()

    def to_dict(self) -> dict:
        return {name: page.rows() for name, page in self._pages.items()}
