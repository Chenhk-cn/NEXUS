"""Worker thread for fetching ENDF detailed data points."""

from PySide6.QtCore import QThread, Signal

from core.api_client import ApiClient


class EndfDataWorker(QThread):
    """Fetches detailed ENDF data points via e4sig API."""
    data_ready = Signal(str, dict)   # data_id, tabulated_data
    data_error = Signal(str, str)    # data_id, error_msg

    def __init__(self, data_id: str, pen_sect_id: str = None,
                 sect_id: str = None, parent=None):
        super().__init__(parent)
        self.data_id = data_id
        self.pen_sect_id = pen_sect_id
        self.sect_id = sect_id
        self._api = ApiClient.instance()

    def run(self):
        try:
            endf_data = self._api.get_endf_data(
                pen_sect_id=self.pen_sect_id,
                sect_id=self.sect_id,
            )
            if endf_data.get('energies'):
                tabulated = {
                    'energies': endf_data.get('energies', []),
                    'd_energies': endf_data.get('d_energies', []),
                    'cross_sections': endf_data.get('cross_sections', []),
                    'd_cross_sections': endf_data.get('d_cross_sections', []),
                    'energy_unit': 'eV',
                    'cross_section_unit': 'b',
                }
                self.data_ready.emit(self.data_id, tabulated)
            else:
                self.data_error.emit(self.data_id, "No ENDF data available")
        except Exception as e:
            self.data_error.emit(self.data_id, str(e))
