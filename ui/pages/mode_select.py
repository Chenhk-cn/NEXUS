"""Mode selection page."""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFrame
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from ui.components.bg_page import BgPageMixin


class ModeSelectPage(BgPageMixin, QWidget):
    """Mode selection page with two cards."""
    single_search_requested = Signal()
    multi_search_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._init_bg()
        self._init_ui()
        self._apply_child_transparency()

    def _init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(6)
        layout.setContentsMargins(20, 10, 20, 10)
        self.setLayout(layout)

        # Title
        title = QLabel("NEXUS")
        title.setFont(QFont("Arial", 26, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("Nuclear EXFOR/ENDF Xplorer Unified Suite")
        subtitle.setFont(QFont("Arial", 12))
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: gray;")
        layout.addWidget(subtitle)

        layout.addSpacing(8)

        # Cards
        card_layout = QHBoxLayout()
        card_layout.setSpacing(8)

        card1 = self._create_mode_card(
            "反应查找模式",
            "单反应搜索",
            "输入单个靶核-反应-物理量\n查找实验和评估数据",
            self.single_search_requested,
        )
        card_layout.addWidget(card1)

        card2 = self._create_mode_card(
            "反应道查找模式",
            "多反应批量搜索",
            "同时添加多个靶核-反应-物理量\n批量获取ENDF评估数据",
            self.multi_search_requested,
        )
        card_layout.addWidget(card2)

        layout.addStretch()
        layout.addLayout(card_layout)
        layout.addStretch()

    def _create_mode_card(self, title: str, subtitle: str,
                          description: str, signal) -> QFrame:
        card = QFrame()
        card.setObjectName("modeCard")
        card.setMinimumSize(220, 150)
        card.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout()
        layout.setSpacing(4)
        layout.setContentsMargins(12, 10, 12, 10)
        card.setLayout(layout)

        title_label = QLabel(title)
        title_label.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title_label)

        subtitle_label = QLabel(subtitle)
        subtitle_label.setFont(QFont("Arial", 11))
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_label.setStyleSheet("color: #0078d4;")
        layout.addWidget(subtitle_label)

        desc_label = QLabel(description)
        desc_label.setFont(QFont("Arial", 10))
        desc_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_label.setStyleSheet("color: gray;")
        layout.addWidget(desc_label)

        layout.addStretch()

        btn = QPushButton("进入")
        btn.setFont(QFont("Arial", 11))
        btn.setFixedWidth(80)
        btn.clicked.connect(signal.emit)
        layout.addWidget(btn, alignment=Qt.AlignmentFlag.AlignCenter)

        return card
