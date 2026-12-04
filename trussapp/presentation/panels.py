"""
Bảng hiển thị kết quả phản lực liên kết và ứng lực dọc thanh.
"""
from typing import Dict, Tuple
from PySide6.QtGui import QColor, QBrush
from PySide6.QtWidgets import QGroupBox, QVBoxLayout, QTableWidget, QTableWidgetItem, QLabel, QHeaderView


class ResultsPanelWidget(QGroupBox):
    """Bảng hiển thị Phản lực gối tựa và Ứng lực dọc thanh."""

    def __init__(self, parent=None):
        super().__init__("Kết quả Phân tích Tĩnh học", parent)
        layout = QVBoxLayout(self)

        self.tbl_reactions = QTableWidget(0, 3)
        self.tbl_reactions.setHorizontalHeaderLabels(["Nút Gối Tựa", "Phản lực Rx (N)", "Phản lực Ry (N)"])
        self.tbl_reactions.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        self.tbl_forces = QTableWidget(0, 3)
        self.tbl_forces.setHorizontalHeaderLabels(["Thanh", "Ứng lực N (N)", "Trạng thái"])
        self.tbl_forces.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)

        layout.addWidget(QLabel("<b>Phản lực liên kết tại các gối tựa:</b>"))
        layout.addWidget(self.tbl_reactions)
        layout.addWidget(QLabel("<b>Ứng lực dọc trong các thanh giàn:</b>"))
        layout.addWidget(self.tbl_forces)

    def display_results(self, reactions: Dict[str, Tuple[float, float]], forces: Dict[str, float]):
        self.tbl_reactions.setRowCount(0)
        for p_id, (rx, ry) in reactions.items():
            r = self.tbl_reactions.rowCount()
            self.tbl_reactions.insertRow(r)
            self.tbl_reactions.setItem(r, 0, QTableWidgetItem(p_id))
            self.tbl_reactions.setItem(r, 1, QTableWidgetItem(f"{rx:.2f}"))
            self.tbl_reactions.setItem(r, 2, QTableWidgetItem(f"{ry:.2f}"))

        self.tbl_forces.setRowCount(0)
        for m_id, n_val in forces.items():
            r = self.tbl_forces.rowCount()
            self.tbl_forces.insertRow(r)
            self.tbl_forces.setItem(r, 0, QTableWidgetItem(m_id))
            self.tbl_forces.setItem(r, 1, QTableWidgetItem(f"{n_val:.2f}"))

            state_str = "Thanh 0"
            color = QColor(100, 100, 100)
            if n_val > 1e-3:
                state_str = "Kéo (+)"
                color = QColor(220, 30, 30)
            elif n_val < -1e-3:
                state_str = "Nén (-)"
                color = QColor(30, 110, 230)

            item = QTableWidgetItem(state_str)
            item.setForeground(QBrush(color))
            self.tbl_forces.setItem(r, 2, item)
