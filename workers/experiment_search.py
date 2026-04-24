"""Worker thread for EXFOR experimental data search."""

from PySide6.QtCore import QThread, Signal

from core.api_client import ApiClient
from core.ai_client import AIClient
from core.settings import AppSettings


class ExperimentSearchWorker(QThread):
    """Searches EXFOR experimental data in a background thread."""
    search_finished = Signal(dict)
    search_error = Signal(str)
    ai_progress = Signal(int, int)  # current, total

    def __init__(self, target: str, reaction: str, quantity: str,
                 ai_enabled: bool = False, parent=None):
        super().__init__(parent)
        self.target = target
        self.reaction = reaction
        self.quantity = quantity
        self.ai_enabled = ai_enabled
        self._api = ApiClient.instance()

    def run(self):
        try:
            result = self._api.search(
                self.target, self.reaction, self.quantity, include_table=True)

            # AI literature search for missing DOIs
            if self.ai_enabled and AppSettings.instance().is_ai_configured():
                self._enrich_with_ai(result)

            self.search_finished.emit(result)
        except Exception as e:
            self.search_error.emit(str(e))

    def _enrich_with_ai(self, result: dict):
        """Enrich datasets missing DOI using AI search."""
        results = result.get('results', [])
        items_needing_doi = [
            (i, item) for i, item in enumerate(results)
            if not item.get('doi')
        ]

        total = len(items_needing_doi)
        if total == 0:
            return

        client = AIClient.instance()

        for count, (idx, item) in enumerate(items_needing_doi):
            self.ai_progress.emit(count + 1, total)

            ai_result = client.search_literature(
                authors=item.get('authors', []),
                year=item.get('year', 0),
                title=item.get('title', ''),
                journal=item.get('journal', ''),
                reaction=item.get('reaction', ''),
                target=item.get('target', '')
            )

            if ai_result.get('success'):
                results[idx]['ai_enriched'] = True
                results[idx]['ai_confidence'] = ai_result.get('confidence', 'low')

                # Store literature type
                if ai_result.get('type'):
                    results[idx]['ai_lit_type'] = ai_result['type']

                # Verified DOI
                if ai_result.get('doi'):
                    results[idx]['doi'] = ai_result['doi']
                elif ai_result.get('doi_unverified'):
                    results[idx]['doi_unverified'] = ai_result['doi_unverified']

                # Fill missing metadata from AI
                if ai_result.get('title') and not results[idx].get('title'):
                    results[idx]['title'] = ai_result['title']
                if ai_result.get('journal'):
                    results[idx]['journal'] = ai_result['journal']
                if ai_result.get('volume'):
                    results[idx]['ai_volume'] = ai_result['volume']
                if ai_result.get('pages'):
                    results[idx]['ai_pages'] = ai_result['pages']
                if ai_result.get('publisher'):
                    results[idx]['ai_publisher'] = ai_result['publisher']
                if ai_result.get('conference'):
                    results[idx]['ai_conference'] = ai_result['conference']
                if ai_result.get('report_number'):
                    results[idx]['ai_report_number'] = ai_result['report_number']
                if ai_result.get('institution'):
                    results[idx]['ai_institution'] = ai_result['institution']
                if ai_result.get('notes'):
                    results[idx]['ai_notes'] = ai_result['notes']
