"""Multi-reaction search page (Mode 2)."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGridLayout, QGroupBox,
    QLabel, QPushButton, QListWidget, QListWidgetItem, QComboBox,
    QMessageBox, QFrame,
)
from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont

from ui.components.search_form import SearchFormBase
from ui.components.autocomplete_input import AutocompleteLineEdit


class ReactionItemWidget(QFrame):
    """Reaction list item with remove button."""
    remove_clicked = Signal(int)

    def __init__(self, index: int, target: str, reaction: str, quantity: str, parent=None):
        super().__init__(parent)
        self.index = index
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        self.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Raised)

        info = QLabel(f"{target} ({reaction}) {quantity}")
        info.setFont(QFont("Arial", 12))
        layout.addWidget(info)
        layout.addStretch()

        remove_btn = QPushButton("×")
        remove_btn.setFixedSize(25, 25)
        remove_btn.setFont(QFont("Arial", 14))
        remove_btn.setObjectName("removeBtn")
        remove_btn.clicked.connect(lambda: self.remove_clicked.emit(self.index))
        layout.addWidget(remove_btn)


class MultiSearchPage(QWidget):
    """Multi-reaction batch search page (Mode 2)."""
    back_requested = Signal()
    search_requested = Signal(dict)  # {reactions: [...], library: str}

    def __init__(self, parent=None):
        super().__init__(parent)
        self.reactions = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout()
        layout.setSpacing(6)
        layout.setContentsMargins(12, 8, 12, 8)
        self.setLayout(layout)

        # Back button + title
        toolbar = QHBoxLayout()
        self.back_btn = QPushButton("← 返回")
        self.back_btn.setObjectName("backBtn")
        self.back_btn.clicked.connect(self.back_requested.emit)
        toolbar.addWidget(self.back_btn)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        title = QLabel("NEXUS - 反应道查找模式")
        title.setFont(QFont("Arial", 20, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        subtitle = QLabel("多反应批量搜索 - ENDF评估数据")
        subtitle.setFont(QFont("Arial", 12))
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet("color: gray;")
        layout.addWidget(subtitle)

        layout.addSpacing(4)

        # Library selection
        db_group = QGroupBox("选择评估库")
        db_layout = QHBoxLayout()
        db_group.setLayout(db_layout)

        self.db_combo = QComboBox()
        self.db_combo.addItems([
            'ENDF/B-VIII.1', 'ENDF/B-VIII.0', 'ENDF/B-VII.1', 'ENDF/B-VII.0',
            'ENDF/B-VI.8', 'ENDF/B-VI.6',
            'JEFF-3.3', 'JEFF-3.2', 'JEFF-3.1.1', 'JEFF-3.1',
            'JENDL-5', 'JENDL-4.0', 'JENDL-3.3',
            'CENDL-3.2', 'CENDL-3.1',
            'BROND-3', 'BROND-2',
            'TENDL-2021', 'TENDL-2019', 'TENDL-2017',
            'FENDL-3.1', 'IRDFF-II',
        ])
        self.db_combo.setCurrentText('ENDF/B-VIII.1')
        self.db_combo.setEditable(True)
        self.db_combo.setMinimumWidth(180)
        db_layout.addWidget(QLabel("数据库:"))
        db_layout.addWidget(self.db_combo)
        db_layout.addStretch()
        layout.addWidget(db_group)

        # Input area
        input_group = QGroupBox("输入查询条件")
        input_layout = QGridLayout()
        input_layout.setColumnStretch(1, 1)

        self.target_input = AutocompleteLineEdit()
        self.target_input.setPlaceholderText("例如: Fe56, U235, Al27")
        self.target_input.set_field('target')
        self.target_input.returnPressed.connect(self._on_enter_pressed)

        self.reaction_input = AutocompleteLineEdit()
        self.reaction_input.setPlaceholderText("例如: n,p, n,2n, n,g")
        self.reaction_input.set_field('reaction')
        self.reaction_input.returnPressed.connect(self._on_enter_pressed)

        self.quantity_input = AutocompleteLineEdit()
        self.quantity_input.setPlaceholderText("例如: SIG, TOT, EL")
        self.quantity_input.set_field('quantity')
        self.quantity_input.returnPressed.connect(self._on_enter_pressed)

        for i, (label_text, widget) in enumerate([
            ("Target (靶核):", self.target_input),
            ("Reaction (反应):", self.reaction_input),
            ("Quantity (物理量):", self.quantity_input),
        ]):
            label = QLabel(label_text)
            label.setFont(QFont("Arial", 10))
            input_layout.addWidget(label, i, 0)
            input_layout.addWidget(widget, i, 1)

        hint = QLabel("提示: 输入 'n,*' 可匹配所有中子反应通道")
        hint.setStyleSheet("color: #666; font-size: 10px;")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        input_layout.addWidget(hint, 3, 0, 1, 2)
        input_group.setLayout(input_layout)
        layout.addWidget(input_group)

        # Add button
        add_btn = QPushButton("添加 (Add)")
        add_btn.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        add_btn.setMinimumHeight(32)
        add_btn.setObjectName("addBtn")
        add_btn.clicked.connect(self._add_reaction)
        layout.addWidget(add_btn)

        # Reaction list
        self.reaction_list_group = QGroupBox("已添加的反应")
        list_layout = QVBoxLayout()
        self.reaction_list = QListWidget()
        self.reaction_list.setMinimumHeight(60)
        self.reaction_list.setMaximumHeight(100)
        list_layout.addWidget(self.reaction_list)

        self.count_label = QLabel("共 0 个反应")
        self.count_label.setStyleSheet("color: gray;")
        list_layout.addWidget(self.count_label)
        self.reaction_list_group.setLayout(list_layout)
        layout.addWidget(self.reaction_list_group)

        # Buttons
        btn_layout = QHBoxLayout()

        clear_btn = QPushButton("清空 (Clear)")
        clear_btn.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        clear_btn.setMinimumHeight(38)
        clear_btn.setObjectName("clearBtn")
        clear_btn.clicked.connect(self._clear_reactions)
        btn_layout.addWidget(clear_btn)

        search_btn = QPushButton("搜索 (Search)")
        search_btn.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        search_btn.setMinimumHeight(38)
        search_btn.setObjectName("searchBtn")
        search_btn.clicked.connect(self._do_search)
        btn_layout.addWidget(search_btn)

        layout.addLayout(btn_layout)

    def _add_reaction(self):
        target = self.target_input.text().strip()
        reaction = self.reaction_input.text().strip()
        quantity = self.quantity_input.text().strip()

        if not target or not reaction or not quantity:
            QMessageBox.warning(self, "提示", "请填写完整的靶核、反应和物理量")
            return

        for r in self.reactions:
            if r['target'] == target and r['reaction'] == reaction and r['quantity'] == quantity:
                QMessageBox.warning(self, "提示", "该反应已添加")
                return

        self.reactions.append({'target': target, 'reaction': reaction, 'quantity': quantity})
        self._update_reaction_list()

        self.target_input.clear()
        self.reaction_input.clear()
        self.quantity_input.clear()
        self.target_input.setFocus()

    def _on_enter_pressed(self):
        if not self.target_input.text().strip():
            self.target_input.setFocus()
            return
        if not self.reaction_input.text().strip():
            self.reaction_input.setFocus()
            return
        if not self.quantity_input.text().strip():
            self.quantity_input.setFocus()
            return
        self._add_reaction()

    def _remove_reaction(self, index: int):
        if 0 <= index < len(self.reactions):
            self.reactions.pop(index)
            self._update_reaction_list()

    def _update_reaction_list(self):
        self.reaction_list.clear()
        for i, r in enumerate(self.reactions):
            item = QListWidgetItem()
            item.setSizeHint(QSize(300, 40))
            self.reaction_list.addItem(item)
            widget = ReactionItemWidget(i, r['target'], r['reaction'], r['quantity'])
            widget.remove_clicked.connect(self._remove_reaction)
            self.reaction_list.setItemWidget(item, widget)
        self.count_label.setText(f"共 {len(self.reactions)} 个反应")

    def _do_search(self):
        if not self.reactions:
            QMessageBox.warning(self, "提示", "请先添加至少一个反应")
            return

        library = self.db_combo.currentText()
        self.search_requested.emit({
            'reactions': list(self.reactions),
            'library': library,
        })

    def _clear_reactions(self):
        self.reactions.clear()
        self._update_reaction_list()
        self.target_input.clear()
        self.reaction_input.clear()
        self.quantity_input.clear()
        self.target_input.setFocus()
