"""Single reaction search page (Mode 1)."""

from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton
from PySide6.QtCore import Signal
from PySide6.QtGui import QFont

from ui.components.search_form import SearchFormBase


class SingleSearchPage(SearchFormBase):
    """Single reaction search page - extends the base search form."""
    back_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)

        main_layout = self.layout()

        # Insert back button toolbar at top
        toolbar = QHBoxLayout()
        self.back_btn = QPushButton("← 返回")
        self.back_btn.setFont(QFont("Arial", 10))
        self.back_btn.setObjectName("backBtn")
        self.back_btn.clicked.connect(self.back_requested.emit)
        toolbar.addWidget(self.back_btn)
        toolbar.addStretch()
        main_layout.insertLayout(0, toolbar)
