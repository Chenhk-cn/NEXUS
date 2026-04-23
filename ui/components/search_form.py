"""Base search form widget shared between single and multi search modes."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QPushButton,
)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from ui.components.autocomplete_input import AutocompleteLineEdit


class SearchFormBase(QWidget):
    """Base search form with target/reaction/quantity inputs.

    Subclasses should add mode-specific UI elements.
    """
    search_requested = Signal(str, str, str)  # target, reaction, quantity

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_base_ui()

    def _init_base_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(6)
        layout.setContentsMargins(20, 8, 20, 8)

        # Title
        title = QLabel("NEXUS - 反应查找模式")
        title.setFont(QFont("Arial", 22, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("单反应搜索 - 实验和评估数据")
        subtitle.setFont(QFont("Arial", 11))
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: gray;")
        layout.addWidget(subtitle)

        layout.addSpacing(4)

        # Input area
        input_group = QGroupBox("输入查询条件")
        input_layout = QGridLayout()
        input_layout.setColumnStretch(1, 1)

        # Target
        target_label = QLabel("Target (靶核):")
        target_label.setFont(QFont("Arial", 10))
        self.target_input = AutocompleteLineEdit()
        self.target_input.setPlaceholderText("例如: Fe56, U235, Al27")
        self.target_input.set_field('target')
        self.target_input.returnPressed.connect(self._on_enter_pressed)
        input_layout.addWidget(target_label, 0, 0)
        input_layout.addWidget(self.target_input, 0, 1)

        # Reaction
        reaction_label = QLabel("Reaction (反应):")
        reaction_label.setFont(QFont("Arial", 10))
        self.reaction_input = AutocompleteLineEdit()
        self.reaction_input.setPlaceholderText("例如: n,p, n,2n, n,g")
        self.reaction_input.set_field('reaction')
        self.reaction_input.returnPressed.connect(self._on_enter_pressed)
        input_layout.addWidget(reaction_label, 1, 0)
        input_layout.addWidget(self.reaction_input, 1, 1)

        # Quantity
        quantity_label = QLabel("Quantity (物理量):")
        quantity_label.setFont(QFont("Arial", 10))
        self.quantity_input = AutocompleteLineEdit()
        self.quantity_input.setPlaceholderText("例如: SIG, TOT, EL")
        self.quantity_input.set_field('quantity')
        self.quantity_input.returnPressed.connect(self._on_enter_pressed)
        input_layout.addWidget(quantity_label, 2, 0)
        input_layout.addWidget(self.quantity_input, 2, 1)

        # Hint
        hint_label = QLabel("提示: 输入时可以选择下拉建议，或直接输入自定义内容")
        hint_label.setStyleSheet("color: #666; font-size: 10px;")
        hint_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        input_layout.addWidget(hint_label, 3, 0, 1, 2)

        input_group.setLayout(input_layout)
        layout.addWidget(input_group)

        # Button row - subclasses can add more buttons
        self._btn_layout = QHBoxLayout()

        self.clear_btn = QPushButton("清空 (Clear)")
        self.clear_btn.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        self.clear_btn.setMinimumHeight(36)
        self.clear_btn.setObjectName("clearBtn")
        self.clear_btn.clicked.connect(self._on_clear)
        self._btn_layout.addWidget(self.clear_btn)

        self.search_btn = QPushButton("搜索 (Search)")
        self.search_btn.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        self.search_btn.setMinimumHeight(36)
        self.search_btn.setObjectName("searchBtn")
        self.search_btn.clicked.connect(self._on_search)
        self._btn_layout.addWidget(self.search_btn)

        layout.addLayout(self._btn_layout)
        layout.addStretch()

        # Footer
        info_label = QLabel("数据来源: IAEA EXFOR (https://www-nds.iaea.org/exfor/)")
        info_label.setFont(QFont("Arial", 9))
        info_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        info_label.setStyleSheet("color: gray;")
        layout.addWidget(info_label)

        self.setLayout(layout)

    def _on_search(self):
        target = self.target_input.text().strip()
        reaction = self.reaction_input.text().strip()
        quantity = self.quantity_input.text().strip()
        if not target and not reaction and not quantity:
            return
        self.search_requested.emit(target, reaction, quantity)

    def _on_clear(self):
        self.target_input.clear()
        self.reaction_input.clear()
        self.quantity_input.clear()
        self.target_input.setFocus()

    def _on_enter_pressed(self):
        """Enter key: jump to empty field, or search if all filled."""
        if not self.target_input.text().strip():
            self.target_input.setFocus()
            return
        if not self.reaction_input.text().strip():
            self.reaction_input.setFocus()
            return
        if not self.quantity_input.text().strip():
            self.quantity_input.setFocus()
            return
        self._on_search()

    def get_params(self):
        """Get current search parameters as a tuple."""
        return (
            self.target_input.text().strip(),
            self.reaction_input.text().strip(),
            self.quantity_input.text().strip(),
        )
