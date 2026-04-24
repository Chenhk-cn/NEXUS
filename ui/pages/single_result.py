"""Single reaction result page (Mode 1)."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QCheckBox, QComboBox,
    QSplitter, QTableWidget, QFileDialog, QMessageBox,
    QProgressDialog, QMenu, QDialog, QLineEdit,
)
from PySide6.QtCore import Qt, Signal, QTimer
from PySide6.QtGui import QFont, QAction

from core.api_client import ApiClient
from core.data_processor import parse_exfor_datatable, parse_endf_response
from ui.plotting.canvas import MplCanvas
from ui.plotting.plot_manager import PlotManager
from ui.components.viz_toolbar import VizToolbar
from ui.components.data_table import DataTableWidget
from ui.components.data_item import DataItemWidget
from workers.experiment_search import ExperimentSearchWorker
from workers.evaluated_search import EvaluatedSearchWorker
from workers.endf_data import EndfDataWorker


class SingleResultPage(QWidget):
    """Result page for single reaction search (Mode 1)."""
    back_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._api = ApiClient.instance()
        self.selected_data = {}    # id -> {data, tabulated, selected}
        self.evaluated_data = {}
        self.custom_data = []
        self._endf_threads = []
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # Top toolbar
        toolbar = QHBoxLayout()

        self.back_btn = QPushButton("← 返回")
        self.back_btn.setObjectName("backBtn")
        self.back_btn.clicked.connect(self.back_requested.emit)
        self.back_btn.setEnabled(False)
        toolbar.addWidget(self.back_btn)

        self.error_compare_btn = QPushButton("误差对比")
        self.error_compare_btn.setObjectName("errorCompareBtn")
        self.error_compare_btn.clicked.connect(self._show_error_comparison)
        toolbar.addWidget(self.error_compare_btn)

        self.export_ref_btn = QPushButton("导出文献")
        self.export_ref_btn.setObjectName("exportRefBtn")
        self.export_ref_btn.setToolTip("导出选中数据的文献引用信息")
        self.export_ref_btn.clicked.connect(self._export_references)
        toolbar.addWidget(self.export_ref_btn)

        self.search_info_label = QLabel("")
        self.search_info_label.setStyleSheet("color: #666;")
        toolbar.addWidget(self.search_info_label)
        toolbar.addStretch()

        # Unit selection and action buttons
        self.viz_toolbar = VizToolbar()
        self.viz_toolbar.energy_unit_changed.connect(self._on_unit_changed)
        self.viz_toolbar.cross_section_unit_changed.connect(self._on_unit_changed)
        self.viz_toolbar.export_requested.connect(self._export_plot)
        toolbar.addWidget(self.viz_toolbar)

        self.custom_btn = QPushButton("+ 自定义数据")
        self.custom_btn.clicked.connect(self._show_custom_data_dialog)
        toolbar.addWidget(self.custom_btn)

        layout.addLayout(toolbar)

        # Main content - splitter
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: result lists
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        left_label = QLabel("搜索结果列表")
        left_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        left_layout.addWidget(left_label)

        # Tab buttons for experiment/evaluated
        tab_layout = QHBoxLayout()
        self.exp_tab_btn = QPushButton("实验数据")
        self.exp_tab_btn.setCheckable(True)
        self.exp_tab_btn.setChecked(True)
        self.exp_tab_btn.setObjectName("expTabBtn")
        self.exp_tab_btn.clicked.connect(lambda: self._switch_tab('experiment'))
        tab_layout.addWidget(self.exp_tab_btn)

        self.eval_tab_btn = QPushButton("数据库评估")
        self.eval_tab_btn.setCheckable(True)
        self.eval_tab_btn.setObjectName("evalTabBtn")
        self.eval_tab_btn.clicked.connect(lambda: self._switch_tab('evaluated'))
        tab_layout.addWidget(self.eval_tab_btn)
        left_layout.addLayout(tab_layout)

        # Selection options
        selection_layout = QHBoxLayout()
        selection_layout.addStretch()

        self.select_all_checkbox = QCheckBox("全选")
        self.select_all_checkbox.stateChanged.connect(self._on_select_all)
        selection_layout.addWidget(self.select_all_checkbox)

        self.show_x_error_cb = QCheckBox("X误差")
        self.show_x_error_cb.setChecked(True)
        self.show_x_error_cb.stateChanged.connect(self._on_unit_changed)
        selection_layout.addWidget(self.show_x_error_cb)

        self.show_y_error_cb = QCheckBox("Y误差")
        self.show_y_error_cb.setChecked(True)
        self.show_y_error_cb.stateChanged.connect(self._on_unit_changed)
        selection_layout.addWidget(self.show_y_error_cb)
        left_layout.addLayout(selection_layout)

        # Experiment data list
        self.result_list = QListWidget()
        self.result_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        left_layout.addWidget(self.result_list)

        # Evaluated data list (initially hidden)
        self.eval_result_list = QListWidget()
        self.eval_result_list.setSelectionMode(QListWidget.SelectionMode.ExtendedSelection)
        self.eval_result_list.setVisible(False)
        left_layout.addWidget(self.eval_result_list)

        self.select_eval_checkbox = QCheckBox("全选")
        self.select_eval_checkbox.setVisible(False)
        self.select_eval_checkbox.stateChanged.connect(self._on_select_eval_all)
        left_layout.addWidget(self.select_eval_checkbox)

        splitter.addWidget(left_widget)

        # Right: plot and table
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)

        right_label = QLabel("数据可视化")
        right_label.setFont(QFont("Arial", 11, QFont.Weight.Bold))
        right_layout.addWidget(right_label)

        # Canvas
        self.canvas = MplCanvas(self, width=10, height=8, dpi=100)
        self.canvas.setMinimumSize(400, 320)
        self.canvas.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.canvas.customContextMenuRequested.connect(self._show_canvas_menu)
        right_layout.addWidget(self.canvas)

        # Data table
        self.data_table = DataTableWidget()
        right_layout.addWidget(self.data_table)

        splitter.addWidget(right_widget)
        splitter.setSizes([280, 520])
        layout.addWidget(splitter)

        # Init plot manager
        self.plot_manager = PlotManager(self.canvas)

    def start_search(self, target: str, reaction: str, quantity: str,
                     ai_enabled: bool = False):
        """Start searching for data."""
        self._target = target
        self._reaction = reaction
        self._quantity = quantity
        self._ai_enabled = ai_enabled

        self.search_info_label.setText(f"搜索: {target} + {reaction} → {quantity}")
        self.back_btn.setEnabled(False)

        # Clear previous data
        self.selected_data = {}
        self.evaluated_data = {}
        self.custom_data = []
        self.result_list.clear()
        self.eval_result_list.clear()
        self._endf_threads = []

        # Show progress
        self.progress_dialog = QProgressDialog(
            "正在连接 IAEA EXFOR 数据库...\n正在同时搜索实验数据和评估数据...",
            None, 0, 0, self)
        self.progress_dialog.setWindowTitle("加载中")
        self.progress_dialog.setWindowModality(Qt.WindowModality.WindowModal)
        self.progress_dialog.setCancelButton(None)
        self.progress_dialog.setMinimumDuration(0)
        self.progress_dialog.setRange(0, 0)
        self.progress_dialog.show()

        self._timer = QTimer()
        self._timer.timeout.connect(self._update_timer)
        self._elapsed = 0
        self._update_timer()
        self._timer.start(1000)

        self._finished_threads = 0
        self._total_threads = 2
        self._exp_data_ready = False
        self._eval_data_ready = False
        self._pending_endf_count = 0

        # Start experiment search
        self.exp_worker = ExperimentSearchWorker(target, reaction, quantity,
                                                  ai_enabled=self._ai_enabled)
        self.exp_worker.search_finished.connect(self._on_exp_finished)
        self.exp_worker.search_error.connect(self._on_search_error)
        self.exp_worker.finished.connect(self._on_one_thread_finished)
        self.exp_worker.start()

        # Start evaluated search
        self.eval_worker = EvaluatedSearchWorker(target, reaction, quantity)
        self.eval_worker.search_finished.connect(self._on_eval_finished)
        self.eval_worker.search_error.connect(self._on_search_error)
        self.eval_worker.finished.connect(self._on_one_thread_finished)
        self.eval_worker.start()

    def _update_timer(self):
        self._elapsed += 1
        m, s = divmod(self._elapsed, 60)
        self.progress_dialog.setLabelText(
            f"正在连接 IAEA EXFOR 数据库...\n已等待 {m} 分 {s} 秒")

    def _on_exp_finished(self, result: dict):
        results = result.get('results', [])
        self.result_list.clear()
        self.selected_data = {}

        results.sort(key=lambda x: x.get('year', 0), reverse=True)

        for item in results:
            datatable = item.get('datatable', {})
            tabulated = parse_exfor_datatable(datatable, convert_cs_to_mb=True) if datatable else {}

            data_id = str(item['id'])
            self.selected_data[data_id] = {
                'data': item,
                'tabulated': tabulated,
                'selected': False,
            }

            list_item = QListWidgetItem(self.result_list)
            widget = DataItemWidget(item)
            widget.toggled.connect(self._on_data_toggled)
            list_item.setSizeHint(widget.sizeHint())
            self.result_list.setItemWidget(list_item, widget)

        self._exp_data_ready = True
        self._check_all_finished()

    def _on_eval_finished(self, result: dict):
        results = result.get('results', [])
        self.eval_result_list.clear()
        self.evaluated_data = {}

        items_needing_endf = []

        for item in results:
            datatable = item.get('datatable', {})
            tabulated = parse_exfor_datatable(datatable, convert_cs_to_mb=False) if datatable else {}

            data_id = str(item['id'])
            pen_sect_id = item.get('pen_sect_id', '')
            sect_id = item.get('sect_id', data_id)

            if not tabulated or not tabulated.get('energies'):
                if pen_sect_id or sect_id:
                    items_needing_endf.append({
                        'data_id': data_id,
                        'data': item,
                        'pen_sect_id': pen_sect_id,
                        'sect_id': sect_id,
                    })
                tabulated = {}

            self.evaluated_data[data_id] = {
                'data': item,
                'tabulated': tabulated,
                'selected': False,
            }

            list_item = QListWidgetItem(self.eval_result_list)
            widget = DataItemWidget(item)
            widget.toggled.connect(self._on_eval_data_toggled)
            list_item.setSizeHint(widget.sizeHint())
            self.eval_result_list.setItemWidget(list_item, widget)

        if items_needing_endf:
            self._pending_endf_count = len(items_needing_endf)
            self._endf_threads = []
            for info in items_needing_endf:
                worker = EndfDataWorker(
                    info['data_id'],
                    info['pen_sect_id'] or None,
                    info['sect_id'] or None,
                )
                worker.data_ready.connect(self._on_endf_data_ready)
                worker.data_error.connect(self._on_endf_data_error)
                worker.finished.connect(self._on_endf_thread_finished)
                self._endf_threads.append(worker)
                worker.start()
        else:
            self._eval_data_ready = True
            self._check_all_finished()

    def _on_endf_data_ready(self, data_id: str, tabulated: dict):
        if data_id in self.evaluated_data:
            self.evaluated_data[data_id]['tabulated'] = tabulated

    def _on_endf_data_error(self, data_id: str, error: str):
        if data_id in self.evaluated_data:
            self.evaluated_data[data_id]['tabulated'] = {}

    def _on_one_thread_finished(self):
        self._finished_threads += 1
        if self._finished_threads >= self._total_threads:
            self._check_all_finished()

    def _on_endf_thread_finished(self):
        self._pending_endf_count -= 1
        if self._pending_endf_count <= 0:
            self._eval_data_ready = True
            self._check_all_finished()

    def _check_all_finished(self):
        all_main = self._finished_threads >= self._total_threads
        exp_ready = getattr(self, '_exp_data_ready', False)
        eval_ready = getattr(self, '_eval_data_ready', False) or self._pending_endf_count <= 0

        if all_main and exp_ready and eval_ready:
            self._timer.stop()
            self.progress_dialog.close()
            self.back_btn.setEnabled(True)

    def _on_search_error(self, error: str):
        self._timer.stop()
        self.progress_dialog.close()
        QMessageBox.critical(self, "搜索错误", f"搜索失败: {error}")

    # ── Tab Switching ──────────────────────────────────────────────────

    def _switch_tab(self, tab: str):
        if tab == 'experiment':
            self.result_list.setVisible(True)
            self.eval_result_list.setVisible(False)
            self.select_all_checkbox.setVisible(True)
            self.select_eval_checkbox.setVisible(False)
            self.show_x_error_cb.setVisible(True)
            self.show_y_error_cb.setVisible(True)
            self.eval_tab_btn.setChecked(False)
        else:
            self.result_list.setVisible(False)
            self.eval_result_list.setVisible(True)
            self.select_all_checkbox.setVisible(False)
            self.select_eval_checkbox.setVisible(True)
            self.show_x_error_cb.setVisible(False)
            self.show_y_error_cb.setVisible(False)
            self.exp_tab_btn.setChecked(False)

    # ── Data Selection ─────────────────────────────────────────────────

    def _on_data_toggled(self, data_id: str, checked: bool):
        if data_id in self.selected_data:
            self.selected_data[data_id]['selected'] = checked
            self._update_plot()
            self._update_table()

    def _on_eval_data_toggled(self, data_id: str, checked: bool):
        if data_id in self.evaluated_data:
            self.evaluated_data[data_id]['selected'] = checked
            self._update_plot()
            self._update_table()

    def _on_select_all(self, state):
        checked = bool(state)
        for data_id in self.selected_data:
            self.selected_data[data_id]['selected'] = checked
        for i in range(self.result_list.count()):
            item = self.result_list.item(i)
            widget = self.result_list.itemWidget(item)
            if widget:
                widget.checkbox.setChecked(checked)
        self._update_plot()
        self._update_table()

    def _on_select_eval_all(self, state):
        checked = bool(state)
        for data_id in self.evaluated_data:
            self.evaluated_data[data_id]['selected'] = checked
        for i in range(self.eval_result_list.count()):
            item = self.eval_result_list.item(i)
            widget = self.eval_result_list.itemWidget(item)
            if widget:
                widget.checkbox.setChecked(checked)
        self._update_plot()
        self._update_table()

    # ── Plot & Table Updates ───────────────────────────────────────────

    def _on_unit_changed(self, text=None):
        self._update_plot()
        self._update_table()

    def _update_plot(self):
        self.plot_manager.update_plot(
            self.selected_data,
            self.custom_data,
            self.evaluated_data,
            self.viz_toolbar.energy_unit,
            self.viz_toolbar.cross_section_unit,
            self.show_x_error_cb.isChecked(),
            self.show_y_error_cb.isChecked(),
        )

    def _update_table(self):
        self.data_table.update_table(
            self.selected_data,
            self.custom_data,
            self.viz_toolbar.energy_unit,
            self.viz_toolbar.cross_section_unit,
        )

    # ── Canvas Context Menu ────────────────────────────────────────────

    def _show_canvas_menu(self, position):
        menu = QMenu(self)

        xscale_menu = menu.addMenu("X轴刻度")
        for scale in ['线性', '对数']:
            action = xscale_menu.addAction(scale)
            s = 'linear' if scale == '线性' else 'log'
            action.triggered.connect(lambda checked, sc=s: self._set_scale('x', sc))

        yscale_menu = menu.addMenu("Y轴刻度")
        for scale in ['线性', '对数']:
            action = yscale_menu.addAction(scale)
            s = 'linear' if scale == '线性' else 'log'
            action.triggered.connect(lambda checked, sc=s: self._set_scale('y', sc))

        menu.addSeparator()

        zoom_in = menu.addAction("放大")
        zoom_out = menu.addAction("缩小")
        reset_view = menu.addAction("重置视图")
        zoom_in.triggered.connect(self.plot_manager.zoom_in)
        zoom_out.triggered.connect(self.plot_manager.zoom_out)
        reset_view.triggered.connect(self.plot_manager.reset_view)

        menu.addSeparator()

        legend_menu = menu.addMenu("图例列数")
        for ncol in range(1, 6):
            action = legend_menu.addAction(f"{ncol}列")
            action.triggered.connect(lambda checked, n=ncol: self._set_legend_ncol(n))

        marker_menu = menu.addMenu("数据尺寸")
        for size in [1, 3, 5, 7, 9, 11, 13, 15]:
            action = marker_menu.addAction(f"{size}px")
            action.triggered.connect(lambda checked, s=size: self._set_marker_size(s))

        line_menu = menu.addMenu("数据线宽")
        for width in [0.5, 1.0, 1.5, 2.0, 2.5, 3.0]:
            action = line_menu.addAction(f"{width}px")
            action.triggered.connect(lambda checked, w=width: self._set_line_width(w))

        menu.exec(self.canvas.mapToGlobal(position))

    def _set_scale(self, axis: str, scale: str):
        if axis == 'x':
            self.plot_manager.set_xscale(scale)
        else:
            self.plot_manager.set_yscale(scale)
        self._update_plot()

    def _set_legend_ncol(self, ncol: int):
        self.plot_manager.set_legend_ncol(ncol)
        self._update_plot()

    def _set_marker_size(self, size: int):
        self.plot_manager.set_marker_size(size)
        self._update_plot()

    def _set_line_width(self, width: float):
        self.plot_manager.set_line_width(width)
        self._update_plot()

    # ── Export ──────────────────────────────────────────────────────────

    def _export_plot(self):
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
        QMessageBox.information(self, "导出成功", f"图片已保存到:\n{file_path}")

    # ── Custom Data ────────────────────────────────────────────────────

    def _show_custom_data_dialog(self):
        from ui.dialogs.custom_data import CustomDataDialog
        dialog = CustomDataDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            if data:
                self.custom_data.append(data)
                self._update_plot()
                self._update_table()

    # ── Export References ───────────────────────────────────────────────

    def _export_references(self):
        """Export literature references for selected experimental datasets."""
        from core.ref_exporter import generate_bibtex, generate_txt

        selected_items = []
        for data_id, info in self.selected_data.items():
            if info['selected']:
                selected_items.append(info['data'])

        if not selected_items:
            QMessageBox.information(self, "提示", "请先勾选至少一组实验数据")
            return

        formats = [
            ("BibTeX文件 (*.bib)", "bib"),
            ("文本参考文献 (*.txt)", "txt"),
        ]
        file_filter = ";;".join([f[0] for f in formats])
        file_path, selected_filter = QFileDialog.getSaveFileName(
            self, "导出文献引用", "references", file_filter)

        if not file_path:
            return

        ext = "bib"
        for name, e in formats:
            if name == selected_filter:
                ext = e
                break

        if not file_path.lower().endswith(f'.{ext}'):
            file_path = f"{file_path}.{ext}"

        try:
            if ext == "bib":
                content = generate_bibtex(selected_items)
            else:
                content = generate_txt(selected_items)

            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)

            QMessageBox.information(self, "导出成功", f"文献引用已导出到:\n{file_path}")
        except Exception as e:
            QMessageBox.warning(self, "导出失败", f"导出时出错:\n{str(e)}")

    # ── Error Comparison ───────────────────────────────────────────────

    def _show_error_comparison(self):
        from ui.dialogs.error_comparison import ErrorComparisonDialog
        exp_list = []
        for data_id, info in self.selected_data.items():
            if info['selected'] and info.get('tabulated'):
                exp_list.append({
                    'id': data_id,
                    'data': info['data'],
                    'tabulated': info['tabulated'],
                })

        eval_list = []
        for data_id, info in self.evaluated_data.items():
            if info['selected'] and info.get('tabulated'):
                eval_list.append({
                    'id': data_id,
                    'data': info['data'],
                    'tabulated': info['tabulated'],
                })

        if not exp_list and not eval_list:
            QMessageBox.information(self, "提示", "请先选择至少一组数据进行对比")
            return

        dialog = ErrorComparisonDialog(
            self, exp_list, eval_list,
            self.viz_toolbar.energy_unit,
            self.viz_toolbar.cross_section_unit)
        dialog.exec()
