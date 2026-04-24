"""AI settings dialog for configuring API URL, Key, and Model."""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QGroupBox, QGridLayout, QMessageBox,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from core.settings import AppSettings
from core.ai_client import AIClient


class AISettingsDialog(QDialog):
    """Dialog for configuring AI literature search settings."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("AI文献搜索设置")
        self.setMinimumWidth(480)
        self.setModal(True)
        self._init_ui()
        self._load_settings()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # Title
        title = QLabel("AI文献搜索服务配置")
        title.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        layout.addWidget(title)

        # Config group
        config_group = QGroupBox("API 服务配置")
        config_layout = QGridLayout()
        config_layout.setColumnStretch(1, 1)

        # API URL
        config_layout.addWidget(QLabel("API URL:"), 0, 0)
        self.url_input = QLineEdit()
        self.url_input.setPlaceholderText("")
        config_layout.addWidget(self.url_input, 0, 1)

        # API Key
        config_layout.addWidget(QLabel("API Key:"), 1, 0)
        key_layout = QHBoxLayout()
        self.key_input = QLineEdit()
        self.key_input.setPlaceholderText("sk-xxxxxxxxxxxxxxxx")
        self.key_input.setEchoMode(QLineEdit.EchoMode.Password)
        key_layout.addWidget(self.key_input)

        self.toggle_key_btn = QPushButton("显示")
        self.toggle_key_btn.setFixedWidth(50)
        self.toggle_key_btn.clicked.connect(self._toggle_key_visibility)
        key_layout.addWidget(self.toggle_key_btn)
        config_layout.addLayout(key_layout, 1, 1)

        # Model name
        config_layout.addWidget(QLabel("模型名称:"), 2, 0)
        self.model_input = QLineEdit()
        self.model_input.setPlaceholderText("")
        config_layout.addWidget(self.model_input, 2, 1)

        config_group.setLayout(config_layout)
        layout.addWidget(config_group)

        # Hint
        hint = QLabel(
            "提示: 配置信息将自动保存，下次打开无需重新输入。\n"
            "支持 OpenAI 兼容 API（DeepSeek、OpenAI、通义千问等）。"
        )
        hint.setStyleSheet("color: #666; font-size: 11px;")
        layout.addWidget(hint)

        # Status label (for test results)
        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)

        # Buttons
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        self.test_btn = QPushButton("测试连接")
        self.test_btn.setObjectName("testBtn")
        self.test_btn.clicked.connect(self._test_connection)
        btn_layout.addWidget(self.test_btn)

        self.ok_btn = QPushButton("确定")
        self.ok_btn.setObjectName("searchBtn")
        self.ok_btn.clicked.connect(self._save_and_accept)
        btn_layout.addWidget(self.ok_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.setObjectName("clearBtn")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)

    def _load_settings(self):
        settings = AppSettings.instance()
        self.url_input.setText(settings.ai_api_url)
        self.key_input.setText(settings.ai_api_key)
        self.model_input.setText(settings.ai_model)

    def _toggle_key_visibility(self):
        if self.key_input.echoMode() == QLineEdit.EchoMode.Password:
            self.key_input.setEchoMode(QLineEdit.EchoMode.Normal)
            self.toggle_key_btn.setText("隐藏")
        else:
            self.key_input.setEchoMode(QLineEdit.EchoMode.Password)
            self.toggle_key_btn.setText("显示")

    def _save_settings(self):
        settings = AppSettings.instance()
        settings.ai_api_url = self.url_input.text().strip()
        settings.ai_api_key = self.key_input.text().strip()
        settings.ai_model = self.model_input.text().strip()

    def _save_and_accept(self):
        self._save_settings()
        self.accept()

    def _test_connection(self):
        url = self.url_input.text().strip()
        key = self.key_input.text().strip()
        model = self.model_input.text().strip()

        if not url or not key:
            self.status_label.setStyleSheet("color: red;")
            self.status_label.setText("请填写 API URL 和 API Key")
            return

        self.status_label.setStyleSheet("color: #666;")
        self.status_label.setText("正在测试连接...")
        self.test_btn.setEnabled(False)

        # Save first so AIClient can pick up the config
        self._save_settings()

        client = AIClient.instance()
        result = client.test_connection(url, key, model)

        self.test_btn.setEnabled(True)

        if result['success']:
            self.status_label.setStyleSheet("color: green;")
        else:
            self.status_label.setStyleSheet("color: red;")
        self.status_label.setText(result['message'])
