"""Multi-reaction result page (Mode 2)."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QCheckBox, QPushButton, QFileDialog,
    QMessageBox, QProgressDialog, QSplitter,
)
from PySide6.QtCore import Qt, Signal

from core.api_client import ApiClient
from core.data_processor import parse_endf_response
from ui.plotting.canvas import MplCanvas
from ui.plotting.plot_manager import PlotManager
from ui.components.viz_toolbar import VizToolbar
from ui.components.data_table import DataTableWidget
from ui.components.data_item import EvalDataItemWidget
from workers.batch_search import BatchSearchWorker
from workers.endf_data import EndfDataWorker


class MultiResultPage(QWidget):
    """Result page for multi-reaction batch search (Mode 2)."""
    back_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._api = ApiClient.instance()
        self.all_results = {}     # {data_id: raw_data_dict}
        self.data_loaded = {}     # {data_id: {data, tabulated}}
        self._endf_threads = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # Top toolbar (matches single result page style)
        toolbar = QHBoxLayout()

        self.back_btn = QPushButton("← 返回")
        self.back_btn.setObjectName("backBtn")
        self.back_btn.clicked.connect(self.back_requested.emit)
        toolbar.addWidget(self.back_btn)

        toolbar.addStretch()

        self.viz_toolbar = VizToolbar()
        self.viz_toolbar.energy_unit_changed.connect(self._update_plot)
        self.viz_toolbar.cross_section_unit_changed.connect(self._update_plot)
        self.viz_toolbar.export_requested.connect(self._export_image)
        toolbar.addWidget(self.viz_toolbar)

        # Data export button
        self.export_data_btn = QPushButton("导出数据")
        self.export_data_btn.setObjectName("exportBtn")
        self.export_data_btn.clicked.connect(self._export_data)
        toolbar.addWidget(self.export_data_btn)

        layout.addLayout(toolbar)

        # Main content - splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: result list
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        header = QHBoxLayout()
        title = QLabel("搜索结果")
        title.setFont(title.font())
        header.addWidget(title)
        header.addStretch()

        self.select_all_checkbox = QCheckBox("全选")
        self.select_all_checkbox.stateChanged.connect(self._on_select_all_changed)
        header.addWidget(self.select_all_checkbox)
        left_layout.addLayout(header)

        self.result_list = QListWidget()
        left_layout.addWidget(self.result_list)

        self.stats_label = QLabel("共 0 条结果")
        self.stats_label.setStyleSheet("color: gray;")
        left_layout.addWidget(self.stats_label)

        splitter.addWidget(left_widget)

        # Right: visualization
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)

        # Canvas - same size as single result page
        self.canvas = MplCanvas(self, width=10, height=8, dpi=100)
        self.canvas.setMinimumSize(400, 320)
        right_layout.addWidget(self.canvas)

        # Data table
        self.data_table = DataTableWidget()
        right_layout.addWidget(self.data_table)

        splitter.addWidget(right_widget)
        splitter.setSizes([280, 520])
        layout.addWidget(splitter)

        self.plot_manager = PlotManager(self.canvas)

    def start_search(self, search_data: dict):
        """Start batch search from the given search data."""
        reactions = search_data.get('reactions', [])
        library = search_data.get('library', 'ENDF')

        self.all_results = {}
        self.data_loaded = {}
        self.result_list.clear()
        self._endf_threads = []

        # Progress
        self.progress_dialog = QProgressDialog(
            f"正在搜索 {len(reactions)} 个反应条件...", "取消", 0, 0, self)
        self.progress_dialog.setWindowTitle("搜索中")
        self.progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
        self.progress_dialog.show()

        self.search_worker = BatchSearchWorker(reactions, library)
        self.search_worker.search_finished.connect(self._on_search_finished)
        self.search_worker.search_error.connect(self._on_search_error)
        self.search_worker.start()

    def _on_search_finished(self, result: dict):
        self.progress_dialog.close()

        results = result.get('results', [])
        errors = result.get('errors', [])
        library = result.get('library', 'ENDF')

        if errors:
            QMessageBox.warning(self, "搜索警告",
                                "部分搜索失败:\n" + "\n".join(errors[:5]))

        if not results:
            QMessageBox.information(self, "提示", f"未找到 {library} 库的数据")
            return

        for data in results:
            data_id = str(data.get('dataset_id', data.get('id', '')))
            if data_id:
                self.all_results[data_id] = data

        self._update_result_list()
        self._load_all_endf_data()

    def _on_search_error(self, error: str):
        self.progress_dialog.close()
        QMessageBox.critical(self, "搜索错误", f"搜索失败: {error}")

    def _update_result_list(self):
        self.result_list.clear()
        for data_id, data in self.all_results.items():
            list_item = QListWidgetItem()
            self.result_list.addItem(list_item)

            widget = EvalDataItemWidget(data_id, data)
            widget.toggled.connect(self._on_item_toggled)
            list_item.setSizeHint(widget.sizeHint())
            self.result_list.setItemWidget(list_item, widget)

        self.stats_label.setText(f"共 {len(self.all_results)} 条结果")

    def _load_all_endf_data(self):
        """Load ENDF detailed data for all results."""
        items_to_load = []
        for data_id, data in self.all_results.items():
            datatable = data.get('datatable', {})
            has_data = bool(datatable and (datatable.get('en_inc') or datatable.get('energies')))
            if not has_data:
                pen_sect_id = data.get('pen_sect_id', '')
                sect_id = data.get('sect_id', data_id)
                if pen_sect_id or sect_id:
                    items_to_load.append((data_id, pen_sect_id, sect_id))

        if not items_to_load:
            return

        self._loading_progress = QProgressDialog(
            "正在加载详细数据...", "取消", 0, len(items_to_load), self)
        self._loading_progress.setWindowTitle("加载中")
        self._loading_progress.setWindowModality(Qt.WindowModality.WindowModal)
        self._loading_progress.show()

        self._pending_endf = len(items_to_load)
        self._endf_threads = []

        for data_id, pen_sect_id, sect_id in items_to_load:
            worker = EndfDataWorker(data_id, pen_sect_id or None, sect_id or None)
            worker.data_ready.connect(self._on_endf_data_ready)
            worker.data_error.connect(self._on_endf_data_error)
            worker.finished.connect(self._on_endf_thread_finished)
            self._endf_threads.append(worker)
            worker.start()

    def _on_endf_data_ready(self, data_id: str, tabulated: dict):
        self.data_loaded[data_id] = {
            'data': self.all_results.get(data_id, {}),
            'tabulated': tabulated,
        }
        if hasattr(self, '_loading_progress'):
            self._loading_progress.setValue(self._loading_progress.value() + 1)

    def _on_endf_data_error(self, data_id: str, error: str):
        if hasattr(self, '_loading_progress'):
            self._loading_progress.setValue(self._loading_progress.value() + 1)

    def _on_endf_thread_finished(self):
        if all(t.isFinished() for t in self._endf_threads):
            if hasattr(self, '_loading_progress'):
                self._loading_progress.close()
            self._update_plot()

    def _on_item_toggled(self, data_id: str, checked: bool):
        self._update_plot()

    def _on_select_all_changed(self, state):
        checked = state == Qt.CheckState.Checked
        for i in range(self.result_list.count()):
            item = self.result_list.item(i)
            widget = self.result_list.itemWidget(item)
            if isinstance(widget, EvalDataItemWidget):
                widget.checkbox.setChecked(checked)

    def _update_plot(self):
        """Update plot with selected evaluated data."""
        selected_data = {}
        evaluated_data = {}

        ene_unit = self.viz_toolbar.energy_unit
        cs_unit = self.viz_toolbar.cross_section_unit

        for i in range(self.result_list.count()):
            item = self.result_list.item(i)
            widget = self.result_list.itemWidget(item)
            if isinstance(widget, EvalDataItemWidget) and widget.checkbox.isChecked():
                data_id = widget.data_id
                if data_id not in self.data_loaded:
                    continue

                loaded = self.data_loaded[data_id]
                tabulated = loaded.get('tabulated', {})
                data = loaded.get('data', widget.data)

                if tabulated.get('energies') and tabulated.get('cross_sections'):
                    idx = len(evaluated_data)
                    evaluated_data[idx] = {
                        'data': data,
                        'tabulated': tabulated,
                        'selected': True,
                    }

        if evaluated_data:
            self.plot_manager.update_plot(
                selected_data, [], evaluated_data,
                ene_unit, cs_unit, True, True,
                eval_label_mode='reaction')
            self.data_table.update_table(
                evaluated_data, [], ene_unit, cs_unit)
        else:
            self.canvas.axes.clear()
            self.canvas.draw()
            self.data_table.update_table({}, [], ene_unit, cs_unit)

    def _export_image(self):
        formats = [
            ("PDF Files (*.pdf)", "pdf"),
            ("EPS Files (*.eps)", "eps"),
            ("PNG Files (*.png)", "png"),
            ("SVG Files (*.svg)", "svg"),
        ]
        file_filter = ";;".join([f[0] for f in formats])
        file_path, selected_filter = QFileDialog.getSaveFileName(
            self, "导出图片", "", file_filter)

        if not file_path:
            return

        ext = "pdf"
        for name, e in formats:
            if name == selected_filter:
                ext = e
                break

        if not file_path.lower().endswith(f'.{ext}'):
            file_path = f"{file_path}.{ext}"

        self.plot_manager.export_plot(file_path, ext)

    def _export_data(self):
        """Export selected data via the DataTableWidget's built-in export."""
        self.data_table._export_data()
