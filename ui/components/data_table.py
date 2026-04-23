"""Data table widget with pagination and export."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QFileDialog, QMessageBox,
)
from PySide6.QtCore import Qt

from core.unit_converter import convert_energy, convert_cross_section, normalize_cs_unit


class DataTableWidget(QWidget):
    """Paginated data table with export functionality."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._pages = []       # [[{ene, dene, sig, dsig, year, authors}, ...], ...]
        self._page_keys = []   # [(authors, year), ...]
        self._current_page = 0
        self._ene_unit = 'MeV'
        self._sig_unit = 'mb'
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(4)
        self.table.setHorizontalHeaderLabels(['Ene', 'dEne', 'Sig', 'dSig'])
        layout.addWidget(self.table)

        # Info and pagination row
        bottom = QHBoxLayout()

        self.info_label = QLabel("作者: -\n年份: -")
        self.info_label.setFont(self.font())
        bottom.addWidget(self.info_label)

        bottom.addStretch()

        self.export_btn = QPushButton("导出数据")
        self.export_btn.clicked.connect(self._export_data)
        bottom.addWidget(self.export_btn)

        self.prev_btn = QPushButton("上一页")
        self.prev_btn.clicked.connect(self.prev_page)
        bottom.addWidget(self.prev_btn)

        self.next_btn = QPushButton("下一页")
        self.next_btn.clicked.connect(self.next_page)
        bottom.addWidget(self.next_btn)

        self.page_label = QLabel("共 0 页")
        self.page_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        bottom.addWidget(self.page_label)

        layout.addLayout(bottom)

    def update_table(self, selected_data: dict, custom_data: list,
                     ene_unit: str, sig_unit: str):
        """Update table data from selected datasets."""
        self._ene_unit = ene_unit
        self._sig_unit = sig_unit

        all_data = []
        for data_id, info in selected_data.items():
            if not info['selected']:
                continue
            data = info['data']
            tab = dict(info['tabulated'])
            tab['year'] = data.get('year', '')
            tab['authors'] = ', '.join(data.get('authors', []))
            all_data.append(tab)

        for custom in custom_data:
            c = dict(custom)
            c['year'] = c.get('label', 'Custom')
            c['authors'] = ''
            all_data.append(c)

        if not all_data:
            self.table.setRowCount(0)
            self.page_label.setText("共 0 页")
            self.info_label.setText("作者: -\n年份: -")
            return

        # Group by (authors, year)
        groups = {}
        for tab in all_data:
            ene = convert_energy(tab.get('energies', []),
                                 tab.get('energy_unit', 'MeV'), ene_unit) or []
            dene = convert_energy(tab.get('d_energies', []),
                                  tab.get('energy_unit', 'MeV'), ene_unit) or []
            sig = convert_cross_section(tab.get('cross_sections', []),
                                        normalize_cs_unit(tab.get('cross_section_unit', 'mb')),
                                        normalize_cs_unit(sig_unit)) or []
            dsig = convert_cross_section(tab.get('d_cross_sections', []),
                                         normalize_cs_unit(tab.get('cross_section_unit', 'mb')),
                                         normalize_cs_unit(sig_unit)) or []

            year = str(tab.get('year', ''))
            authors = tab.get('authors', '')
            key = (authors, year)
            if key not in groups:
                groups[key] = []

            n = min(len(ene), len(sig))
            for j in range(n):
                groups[key].append({
                    'ene': ene[j] if j < len(ene) else 0,
                    'dene': dene[j] if j < len(dene) else 0,
                    'sig': sig[j] if j < len(sig) else 0,
                    'dsig': dsig[j] if j < len(dsig) else 0,
                })

        self._pages = list(groups.values())
        self._page_keys = list(groups.keys())

        total_pages = max(len(self._pages), 1)
        if self._current_page >= total_pages:
            self._current_page = total_pages - 1
        if self._current_page < 0:
            self._current_page = 0

        self.page_label.setText(f"共 {total_pages} 页")
        self.prev_btn.setEnabled(self._current_page > 0)
        self.next_btn.setEnabled(self._current_page < total_pages - 1)
        self._display_page()

    def _display_page(self):
        if not self._pages:
            self.table.setRowCount(0)
            self.info_label.setText("作者: -\n年份: -")
            return

        page_data = self._pages[self._current_page]

        if self._current_page < len(self._page_keys):
            authors, year = self._page_keys[self._current_page]
            self.info_label.setText(f"作者: {authors}\n年份: {year}")
        else:
            self.info_label.setText("作者: -\n年份: -")

        self.table.setRowCount(len(page_data))
        for row, data in enumerate(page_data):
            self.table.setItem(row, 0, QTableWidgetItem(f"{data['ene']:.4e}"))
            self.table.setItem(row, 1, QTableWidgetItem(f"{data['dene']:.4e}"))
            self.table.setItem(row, 2, QTableWidgetItem(f"{data['sig']:.4e}"))
            self.table.setItem(row, 3, QTableWidgetItem(f"{data['dsig']:.4e}"))

        self.table.setHorizontalHeaderLabels([
            f'Ene ({self._ene_unit})', f'dEne ({self._ene_unit})',
            f'Sig ({self._sig_unit})', f'dSig ({self._sig_unit})',
        ])

    def prev_page(self):
        if self._current_page > 0:
            self._current_page -= 1
            self._display_page()

    def next_page(self):
        total = len(self._pages) if self._pages else 1
        if self._current_page < total - 1:
            self._current_page += 1
            self._display_page()

    def _export_data(self):
        if not self._pages or not self._page_keys:
            return

        page_data = self._pages[self._current_page]
        authors, year = self._page_keys[self._current_page] \
            if self._current_page < len(self._page_keys) else ("Unknown", "-")

        formats = [
            ("CSV文件 (*.csv)", "csv"),
            ("文本文件 (*.txt)", "txt"),
            ("Markdown文件 (*.md)", "md"),
            ("LaTeX文件 (*.latex)", "latex"),
        ]

        file_filter = ";;".join([f[0] for f in formats])
        file_path, selected_filter = QFileDialog.getSaveFileName(
            self, "导出数据", f"{authors}_{year}_data", file_filter)

        if not file_path:
            return

        ext = "csv"
        for name, e in formats:
            if name == selected_filter:
                ext = e
                break

        try:
            if ext == "csv":
                self._write_csv(file_path, page_data)
            elif ext == "txt":
                self._write_txt(file_path, page_data)
            elif ext == "md":
                self._write_md(file_path, page_data, authors, year)
            elif ext == "latex":
                self._write_latex(file_path, page_data, authors, year)
            QMessageBox.information(self, "导出成功", f"数据已导出到:\n{file_path}")
        except Exception as e:
            QMessageBox.warning(self, "导出失败", f"导出时出错:\n{str(e)}")

    def _write_csv(self, path, data):
        with open(path, 'w', encoding='utf-8') as f:
            f.write(f"Energy ({self._ene_unit}),dE ({self._ene_unit}),"
                    f"Cross-section ({self._sig_unit}),dSig ({self._sig_unit})\n")
            for d in data:
                f.write(f"{d['ene']:.6e},{d['dene']:.6e},{d['sig']:.6e},{d['dsig']:.6e}\n")

    def _write_txt(self, path, data):
        with open(path, 'w', encoding='utf-8') as f:
            f.write(f"Energy ({self._ene_unit})\tdE ({self._ene_unit})\t"
                    f"Cross-section ({self._sig_unit})\tdSig ({self._sig_unit})\n")
            for d in data:
                f.write(f"{d['ene']:.6e}\t{d['dene']:.6e}\t{d['sig']:.6e}\t{d['dsig']:.6e}\n")

    def _write_md(self, path, data, authors, year):
        with open(path, 'w', encoding='utf-8') as f:
            f.write(f"# Data from {authors} ({year})\n\n")
            f.write(f"| Energy ({self._ene_unit}) | dE ({self._ene_unit}) | "
                    f"Cross-section ({self._sig_unit}) | dSig ({self._sig_unit}) |\n")
            f.write("| --- | --- | --- | --- |\n")
            for d in data:
                f.write(f"| {d['ene']:.6e} | {d['dene']:.6e} | "
                        f"{d['sig']:.6e} | {d['dsig']:.6e} |\n")

    def _write_latex(self, path, data, authors, year):
        with open(path, 'w', encoding='utf-8') as f:
            f.write("\\begin{table}[h]\n\\centering\n")
            f.write("\\begin{tabular}{|c|c|c|c|}\n\\hline\n")
            f.write(f"E ({self._ene_unit}) & dE ({self._ene_unit}) & "
                    f"$\\sigma$ ({self._sig_unit}) & d$\\sigma$ ({self._sig_unit}) \\\\\n")
            f.write("\\hline\n")
            for d in data:
                f.write(f"{d['ene']:.6e} & {d['dene']:.6e} & "
                        f"{d['sig']:.6e} & {d['dsig']:.6e} \\\\\n")
            f.write("\\hline\n\\end{tabular}\n")
            f.write(f"\\caption{{Data from {authors} ({year})}}\n\\end{{table}}\n")
