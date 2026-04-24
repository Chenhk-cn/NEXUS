"""Data item widget for result lists."""

from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QCheckBox
from PySide6.QtCore import Qt, Signal


class DataItemWidget(QWidget):
    """Single data item in the result list (experimental or evaluated)."""
    toggled = Signal(str, bool)  # data_id, checked

    def __init__(self, data: dict, parent=None):
        super().__init__(parent)
        self.data = data
        self._init_ui()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)

        self.checkbox = QCheckBox()
        self.checkbox.stateChanged.connect(
            lambda state: self.toggled.emit(str(self.data['id']), bool(state)))
        layout.addWidget(self.checkbox)

        is_evaluated = self.data.get('is_evaluated', False)

        def format_sig_figs(value, n=4):
            if value is None or value == 0 or value == 'N/A':
                return 'N/A'
            try:
                f = float(value)
                if f == 0:
                    return '0'
                if abs(f) >= 1e6 or (abs(f) < 1e-3 and f != 0):
                    return f'{f:.{n - 1}e}'
                return f'{f:.{n}g}'
            except (ValueError, TypeError):
                return str(value)

        e_min_val = self.data.get('e_min', 'N/A')
        e_max_val = self.data.get('e_max', 'N/A')
        e_min_str = format_sig_figs(e_min_val) if e_min_val not in [None, 'N/A'] else 'N/A'
        e_max_str = format_sig_figs(e_max_val) if e_max_val not in [None, 'N/A'] else 'N/A'

        if is_evaluated:
            info_text = (
                f"<b>ID:</b> {self.data.get('id', 'N/A')}<br>"
                f"<b>年份:</b> {self.data.get('year', 'N/A')} | "
                f"<b>作者:</b> {', '.join(self.data.get('authors', []))}<br>"
                f"<b>数据库:</b> {self.data.get('library', 'ENDF')}"
            )
        else:
            doi = self.data.get('doi', '')
            ai_enriched = self.data.get('ai_enriched', False)
            ai_confidence = self.data.get('ai_confidence', '')

            if doi:
                doi_html = f'<a href="https://doi.org/{doi}" style="color: blue;">{doi}</a>'
                if ai_enriched:
                    conf_colors = {'high': '#4CAF50', 'medium': '#FF9800', 'low': '#F44336'}
                    conf_labels = {'high': '高', 'medium': '中', 'low': '低'}
                    color = conf_colors.get(ai_confidence, '#999')
                    label = conf_labels.get(ai_confidence, '未知')
                    doi_html = (
                        f'{doi_html} '
                        f'<span style="color:{color}; font-size:10px;">'
                        f'[AI,{label}]</span>'
                    )
            else:
                doi_html = '-'

            info_text = (
                f"<b>ID:</b> {self.data.get('id', 'N/A')}<br>"
                f"<b>年份:</b> {self.data.get('year', 'N/A')} | "
                f"<b>作者:</b> {', '.join(self.data.get('authors', []))}<br>"
                f"<b>能区:</b> {e_min_str} - {e_max_str} MeV | "
                f"<b>点数:</b> {self.data.get('num_points', 'N/A')}<br>"
                f"<b>DOI:</b> {doi_html}"
            )

        info_label = QLabel(info_text)
        info_label.setTextFormat(Qt.TextFormat.RichText)
        info_label.setOpenExternalLinks(True)
        layout.addWidget(info_label, 1)


class EvalDataItemWidget(QWidget):
    """Result item for ENDF evaluated data in multi-result list."""
    toggled = Signal(str, bool)

    def __init__(self, data_id: str, data: dict, parent=None):
        super().__init__(parent)
        self.data_id = data_id
        self.data = data
        self._init_ui()

    def _init_ui(self):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        self.checkbox = QCheckBox()
        self.checkbox.setChecked(False)
        self.checkbox.stateChanged.connect(
            lambda state: self.toggled.emit(str(self.data_id), bool(state)))
        layout.addWidget(self.checkbox)

        target = self.data.get('_query_target', self.data.get('target', ''))
        reaction = self.data.get('_query_reaction', self.data.get('reaction', ''))
        quantity = self.data.get('_query_quantity', self.data.get('quantity', ''))
        year = self.data.get('year', '')
        library = self.data.get('library', '')
        authors = self.data.get('authors', [])
        eval_group = self.data.get('eval_group', '')

        info_html = (
            f"<b>ID:</b> {self.data_id}<br>"
            f"<b>反应:</b> {target}({reaction}) {quantity} | "
            f"<b>年份:</b> {year if year else 'N/A'}<br>"
            f"<b>评估:</b> {eval_group if eval_group else 'N/A'} | "
            f"<b>作者:</b> {authors[0] if authors and authors[0] else 'N/A'}<br>"
            f"<b>数据库:</b> {library if library else 'ENDF'}"
        )

        label = QLabel(info_html)
        label.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(label, 1)
        layout.addStretch()
