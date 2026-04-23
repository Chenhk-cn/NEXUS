"""Worker thread for EXFOR experimental data search."""

from PySide6.QtCore import QThread, Signal

from core.api_client import ApiClient


class ExperimentSearchWorker(QThread):
    """Searches EXFOR experimental data in a background thread."""
    search_finished = Signal(dict)
    search_error = Signal(str)

    def __init__(self, target: str, reaction: str, quantity: str, parent=None):
        super().__init__(parent)
        self.target = target
        self.reaction = reaction
        self.quantity = quantity
        self._api = ApiClient.instance()

    def run(self):
        try:
            result = self._api.search(
                self.target, self.reaction, self.quantity, include_table=True)
            self.search_finished.emit(result)
        except Exception as e:
            self.search_error.emit(str(e))
