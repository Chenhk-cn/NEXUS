"""Autocomplete input field using the singleton API client."""

from PySide6.QtWidgets import QLineEdit, QCompleter
from PySide6.QtCore import Qt, QStringListModel, QTimer

from core.api_client import ApiClient


class AutocompleteLineEdit(QLineEdit):
    """Line edit with autocomplete suggestions from EXFOR dictionary."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._api = ApiClient.instance()
        self._field = 'target'
        self._debounce_timer = QTimer(self)
        self._debounce_timer.setSingleShot(True)
        self._debounce_timer.setInterval(300)  # 300ms debounce
        self._debounce_timer.timeout.connect(self._update_suggestions)
        self._init_completer()

    def _init_completer(self):
        self._completer = QCompleter(self)
        self._completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self._completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self._completer.popup().setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setCompleter(self._completer)
        self._completer.popup().installEventFilter(self)

    def eventFilter(self, obj, event):
        if obj == self._completer.popup():
            if event.type() == event.Type.MouseButtonPress:
                global_pos = event.globalPosition().toPoint()
                popup = self._completer.popup()
                popup_rect = popup.rect().translated(popup.mapToGlobal(popup.rect().topLeft()))
                if not popup_rect.contains(global_pos):
                    self._completer.popup().close()
                    return True
            elif event.type() == event.Type.FocusOut:
                QTimer.singleShot(50, lambda: self._completer.popup().close()
                                  if self._completer.popup().isVisible() else None)
        return super().eventFilter(obj, event)

    def set_field(self, field: str):
        """Set the field type for autocomplete ('target', 'reaction', 'quantity')."""
        self._field = field
        self._update_suggestions()

    def _update_suggestions(self):
        text = self.text().strip()
        suggestions = self._api.get_autocomplete_suggestions(self._field, text)
        self._completer.setModel(QStringListModel(suggestions, self._completer))

    def keyPressEvent(self, event):
        is_return = event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter)
        if is_return:
            if self._completer.popup().isVisible():
                self._completer.popup().close()
            super().keyPressEvent(event)
            return
        super().keyPressEvent(event)
        # Debounce: restart the timer on each keystroke
        self._debounce_timer.start()

    def event(self, event):
        if event.type() == event.Type.KeyPress:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                return super().event(event)
            if self._completer.popup().isVisible():
                if event.key() in (Qt.Key.Key_Down, Qt.Key.Key_Up):
                    return False
        return super().event(event)

    def focusInEvent(self, event):
        super().focusInEvent(event)
        QTimer.singleShot(100, self._update_suggestions)
