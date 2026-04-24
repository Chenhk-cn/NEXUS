"""Persistent settings management.

Non-sensitive settings (URL, model name, enabled state) use QSettings.
Sensitive settings (API Key) are stored in a separate JSON config file
that is excluded from version control via .gitignore.
"""

import os
import json

from PySide6.QtCore import QSettings


class AppSettings:
    """Application-wide persistent settings."""

    _instance = None

    # Config file for sensitive data (outside version control)
    _CONFIG_FILE = os.path.join(
        os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
        'nexus_ai_config.json'
    )

    # Default values (non-sensitive)
    DEFAULTS = {
        'ai_api_url': '',
        'ai_api_key': '',
        'ai_model': '',
        'ai_enabled': False,
    }

    @classmethod
    def instance(cls):
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    def __init__(self):
        self._settings = QSettings('NEXUS', 'NuclearExplorer')
        self._file_config = self._load_config_file()

    # ── Config File (sensitive data) ─────────────────────────────────

    def _load_config_file(self) -> dict:
        """Load sensitive config from external JSON file."""
        if os.path.exists(self._CONFIG_FILE):
            try:
                with open(self._CONFIG_FILE, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except (json.JSONDecodeError, OSError):
                return {}
        return {}

    def _save_config_file(self):
        """Save sensitive config to external JSON file."""
        try:
            with open(self._CONFIG_FILE, 'w', encoding='utf-8') as f:
                json.dump(self._file_config, f, indent=2)
        except OSError:
            pass

    # ── QSettings (non-sensitive data) ───────────────────────────────

    def get(self, key: str, default=None):
        if default is None:
            default = self.DEFAULTS.get(key, '')
        value = self._settings.value(key, default)
        # QSettings returns strings; convert bool defaults properly
        if isinstance(default, bool):
            if isinstance(value, str):
                return value.lower() == 'true'
            return bool(value)
        return value

    def set(self, key: str, value):
        self._settings.setValue(key, value)

    # ── AI Settings ──────────────────────────────────────────────────

    @property
    def ai_api_url(self) -> str:
        return self.get('ai_api_url')

    @ai_api_url.setter
    def ai_api_url(self, value: str):
        self.set('ai_api_url', value)

    @property
    def ai_api_key(self) -> str:
        """API Key stored in config file, never in QSettings."""
        return self._file_config.get('ai_api_key', '')

    @ai_api_key.setter
    def ai_api_key(self, value: str):
        self._file_config['ai_api_key'] = value
        self._save_config_file()

    @property
    def ai_model(self) -> str:
        return self.get('ai_model')

    @ai_model.setter
    def ai_model(self, value: str):
        self.set('ai_model', value)

    @property
    def ai_enabled(self) -> bool:
        return self.get('ai_enabled', False)

    @ai_enabled.setter
    def ai_enabled(self, value: bool):
        self.set('ai_enabled', value)

    def is_ai_configured(self) -> bool:
        return bool(self.ai_api_key and self.ai_api_url)
