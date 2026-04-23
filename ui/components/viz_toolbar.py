"""Shared visualization toolbar for unit selection and export."""

from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QLabel, QComboBox, QPushButton,
)
from PySide6.QtCore import Signal


class VizToolbar(QWidget):
    """Toolbar with unit selectors and export button.

    Shared between single-result and multi-result pages.
    """
    energy_unit_changed = Signal(str)
    cross_section_unit_changed = Signal(str)
    export_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_ui()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        layout.addWidget(QLabel("能量单位:"))
        self.energy_combo = QComboBox()
        self.energy_combo.addItems(['eV', 'keV', 'MeV'])
        self.energy_combo.setCurrentText('MeV')
        self.energy_combo.currentTextChanged.connect(self.energy_unit_changed.emit)
        layout.addWidget(self.energy_combo)

        layout.addSpacing(10)

        layout.addWidget(QLabel("截面单位:"))
        self.cs_combo = QComboBox()
        self.cs_combo.addItems(['b', 'mb', '\u00b5b', 'nb'])
        self.cs_combo.setCurrentText('mb')
        self.cs_combo.currentTextChanged.connect(self.cross_section_unit_changed.emit)
        layout.addWidget(self.cs_combo)

        layout.addStretch()

        self.export_btn = QPushButton("导出图片")
        self.export_btn.setObjectName("exportBtn")
        self.export_btn.clicked.connect(self.export_requested.emit)
        layout.addWidget(self.export_btn)

    @property
    def energy_unit(self) -> str:
        return self.energy_combo.currentText()

    @property
    def cross_section_unit(self) -> str:
        return self.cs_combo.currentText()
