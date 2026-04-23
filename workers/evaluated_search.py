"""Worker thread for ENDF evaluated data search."""

from PySide6.QtCore import QThread, Signal

from core.api_client import ApiClient


class EvaluatedSearchWorker(QThread):
    """Searches ENDF evaluated data in a background thread."""
    search_finished = Signal(dict)
    search_error = Signal(str)

    def __init__(self, target: str, reaction: str, quantity: str,
                 library: str = 'ENDF', parent=None):
        super().__init__(parent)
        self.target = target
        self.reaction = reaction
        self.quantity = quantity
        self.library = library
        self._api = ApiClient.instance()

    def run(self):
        try:
            result = self._api.search_evaluated(
                self.target, self.reaction, self.quantity, self.library)
            self.search_finished.emit(result)
        except Exception as e:
            self.search_error.emit(str(e))
