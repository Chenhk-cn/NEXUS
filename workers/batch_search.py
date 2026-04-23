"""Worker thread for batch ENDF evaluated data search."""

from PySide6.QtCore import QThread, Signal

from core.api_client import ApiClient


class BatchSearchWorker(QThread):
    """Batch searches multiple reactions against ENDF data."""
    search_finished = Signal(dict)
    search_error = Signal(str)
    progress_updated = Signal(int, int)  # current, total

    def __init__(self, reactions: list, library: str = 'ENDF', parent=None):
        super().__init__(parent)
        self.reactions = reactions
        self.library = library
        self._api = ApiClient.instance()

    def run(self):
        try:
            total = len(self.reactions)
            for i, reaction in enumerate(self.reactions):
                self.progress_updated.emit(i + 1, total)

            result = self._api.batch_search_evaluated(self.reactions, self.library)
            self.search_finished.emit(result)
        except Exception as e:
            self.search_error.emit(str(e))
