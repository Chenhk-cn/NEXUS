"""Custom data input dialog."""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QTextEdit, QComboBox, QGroupBox, QGridLayout,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont


class CustomDataDialog(QDialog):
    """Dialog for entering custom experimental data."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("自定义数据输入")
        self.setMinimumSize(500, 400)
        self.setModal(True)
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("输入自定义数据 (四维)")
        title.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        layout.addWidget(title)

        hint = QLabel("每行一个数据点，格式: 能量 截面 [能量误差] [截面误差]")
        hint.setStyleSheet("color: #666;")
        layout.addWidget(hint)

        # Data input
        data_group = QGroupBox("数据")
        data_layout = QVBoxLayout()
        self.data_edit = QTextEdit()
        self.data_edit.setPlaceholderText(
            "1.0e6 1.5e3 0.05e6 0.1e3\n"
            "2.0e6 2.3e3\n"
            "3.0e6 1.8e3 0.1e6 0.2e3")
        data_layout.addWidget(self.data_edit)
        data_group.setLayout(data_layout)
        layout.addWidget(data_group)

        # Unit selection
        unit_group = QGroupBox("单位")
        unit_layout = QGridLayout()

        unit_layout.addWidget(QLabel("能量单位:"), 0, 0)
        self.ene_unit_combo = QComboBox()
        self.ene_unit_combo.addItems(['eV', 'keV', 'MeV'])
        self.ene_unit_combo.setCurrentText('MeV')
        unit_layout.addWidget(self.ene_unit_combo, 0, 1)

        unit_layout.addWidget(QLabel("截面单位:"), 1, 0)
        self.cs_unit_combo = QComboBox()
        self.cs_unit_combo.addItems(['b', 'mb', '\u00b5b', 'nb'])
        self.cs_unit_combo.setCurrentText('mb')
        unit_layout.addWidget(self.cs_unit_combo, 1, 1)

        unit_layout.addWidget(QLabel("标签:"), 2, 0)
        self.label_edit = QLineEdit("Custom")
        unit_layout.addWidget(self.label_edit, 2, 1)

        unit_group.setLayout(unit_layout)
        layout.addWidget(unit_group)

        # Buttons
        btn_layout = QHBoxLayout()
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.accept)
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

    def get_data(self) -> dict:
        """Parse and return the entered data."""
        text = self.data_edit.toPlainText().strip()
        if not text:
            return None

        energies, d_energies = [], []
        cross_sections, d_cross_sections = [], []

        for line in text.split('\n'):
            line = line.strip()
            if not line:
                continue
            parts = line.split()
            try:
                energies.append(float(parts[0]))
                cross_sections.append(float(parts[1]))
                d_energies.append(float(parts[2]) if len(parts) > 2 else 0)
                d_cross_sections.append(float(parts[3]) if len(parts) > 3 else 0)
            except (ValueError, IndexError):
                continue

        if not energies or not cross_sections:
            return None

        return {
            'energies': energies,
            'd_energies': d_energies,
            'cross_sections': cross_sections,
            'd_cross_sections': d_cross_sections,
            'energy_unit': self.ene_unit_combo.currentText(),
            'cross_section_unit': self.cs_unit_combo.currentText(),
            'label': self.label_edit.text() or 'Custom',
        }
