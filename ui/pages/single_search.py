"""Single reaction search page (Mode 1)."""

from PySide6.QtWidgets import QWidget, QHBoxLayout, QPushButton, QCheckBox
from PySide6.QtCore import Signal
from PySide6.QtGui import QFont

from ui.components.search_form import SearchFormBase
from core.settings import AppSettings


class SingleSearchPage(SearchFormBase):
    """Single reaction search page - extends the base search form."""
    back_requested = Signal()
    ai_enabled_changed = Signal(bool)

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

        # AI settings button
        self.ai_settings_btn = QPushButton("⚙")
        self.ai_settings_btn.setObjectName("aiSettingsBtn")
        self.ai_settings_btn.setToolTip("AI文献搜索设置")
        self.ai_settings_btn.setFixedSize(28, 28)
        self.ai_settings_btn.setFont(QFont("Arial", 14))
        self.ai_settings_btn.clicked.connect(self._show_ai_settings)
        toolbar.addWidget(self.ai_settings_btn)

        # AI enable checkbox
        self.ai_checkbox = QCheckBox("启用AI文献搜索")
        self.ai_checkbox.setObjectName("aiCheckbox")
        self.ai_checkbox.setToolTip("启用后将自动搜索缺失DOI的文献出处")
        self.ai_checkbox.stateChanged.connect(self._on_ai_enabled_changed)
        toolbar.addWidget(self.ai_checkbox)

        main_layout.insertLayout(0, toolbar)

        # Restore saved state
        settings = AppSettings.instance()
        self.ai_checkbox.setChecked(settings.ai_enabled)

    def _on_ai_enabled_changed(self, state):
        enabled = bool(state)
        settings = AppSettings.instance()
        settings.ai_enabled = enabled

        if enabled and not settings.is_ai_configured():
            self._show_ai_settings()

        self.ai_enabled_changed.emit(enabled)

    def _show_ai_settings(self):
        from ui.dialogs.ai_settings import AISettingsDialog
        dialog = AISettingsDialog(self)
        dialog.exec()
