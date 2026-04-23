"""Error comparison dialog."""

import numpy as np

from PySide6.QtWidgets import (
    QDialog, QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QTableWidget, QTableWidgetItem,
    QListWidget, QListWidgetItem, QGroupBox, QSplitter,
    QHeaderView, QMessageBox, QDoubleSpinBox, QSpinBox,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from core.unit_converter import convert_energy, convert_cross_section, normalize_cs_unit


class ErrorComparisonDialog(QDialog):
    """Dialog for comparing errors between datasets."""

    def __init__(self, parent=None, selected_data=None, evaluated_data=None,
                 ene_unit='MeV', sig_unit='mb'):
        super().__init__(parent)
        self.setWindowTitle("误差对比")
        self.setModal(True)
        self.resize(900, 600)

        # Normalize input data
        self.selected_data = self._normalize_data(selected_data or {})
        self.evaluated_data = self._normalize_data(evaluated_data or {})
        self.ene_unit = ene_unit
        self.sig_unit = sig_unit

        self.compare_data = None
        self.compare_data_type = None
        self.baseline_data = None
        self.baseline_data_type = None

        self.energy_min = None
        self.energy_max = None
        self.num_points = 1000

        self._init_ui()

    @staticmethod
    def _normalize_data(data):
        if isinstance(data, list):
            result = {}
            for item in data:
                data_id = item.get('id', '')
                result[data_id] = {
                    'data': item.get('data', {}),
                    'tabulated': item.get('tabulated', {}),
                    'selected': True,
                }
            return result
        return data

    def _init_ui(self):
        layout = QVBoxLayout(self)

        title = QLabel("数据误差对比分析")
        title.setFont(QFont("Arial", 16, QFont.Weight.Bold))
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(title)

        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Left: data selection
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)

        # Compare data
        compare_group = QGroupBox("对比数据（待比较的数据）")
        compare_layout = QVBoxLayout()
        compare_layout.setSpacing(3)
        self.compare_list = QListWidget()
        self.compare_list.setMaximumHeight(150)
        self._populate_data_list(self.compare_list)
        self.compare_list.itemClicked.connect(self._on_compare_selected)
        compare_layout.addWidget(self.compare_list)
        self.compare_label = QLabel("未选择")
        self.compare_label.setStyleSheet("color: gray; font-size: 10px;")
        compare_layout.addWidget(self.compare_label)
        compare_group.setLayout(compare_layout)
        left_layout.addWidget(compare_group)

        # Baseline data
        baseline_group = QGroupBox("基准数据（作为参考的标准）")
        baseline_layout = QVBoxLayout()
        baseline_layout.setSpacing(3)
        self.baseline_list = QListWidget()
        self.baseline_list.setMaximumHeight(150)
        self._populate_data_list(self.baseline_list)
        self.baseline_list.itemClicked.connect(self._on_baseline_selected)
        baseline_layout.addWidget(self.baseline_list)
        self.baseline_label = QLabel("未选择")
        self.baseline_label.setStyleSheet("color: gray; font-size: 10px;")
        baseline_layout.addWidget(self.baseline_label)
        baseline_group.setLayout(baseline_layout)
        left_layout.addWidget(baseline_group)

        # Energy range settings
        self.energy_range_group = QGroupBox("能量范围设置（数据库对比）")
        self.energy_range_group.setVisible(False)
        energy_layout = QGridLayout()
        energy_layout.addWidget(QLabel("最小能量 (MeV):"), 0, 0)
        self.ene_min_spin = QDoubleSpinBox()
        self.ene_min_spin.setRange(1e-6, 1e6)
        self.ene_min_spin.setDecimals(6)
        self.ene_min_spin.setValue(0.001)
        energy_layout.addWidget(self.ene_min_spin, 0, 1)
        energy_layout.addWidget(QLabel("最大能量 (MeV):"), 1, 0)
        self.ene_max_spin = QDoubleSpinBox()
        self.ene_max_spin.setRange(1e-6, 1e6)
        self.ene_max_spin.setDecimals(6)
        self.ene_max_spin.setValue(20.0)
        energy_layout.addWidget(self.ene_max_spin, 1, 1)
        energy_layout.addWidget(QLabel("插值点数:"), 2, 0)
        self.num_points_spin = QSpinBox()
        self.num_points_spin.setRange(10, 10000)
        self.num_points_spin.setValue(1000)
        energy_layout.addWidget(self.num_points_spin, 2, 1)
        self.energy_range_group.setLayout(energy_layout)
        left_layout.addWidget(self.energy_range_group)

        # Compare button
        self.compare_btn = QPushButton("开始对比")
        self.compare_btn.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        self.compare_btn.setObjectName("searchBtn")
        self.compare_btn.clicked.connect(self._on_compare)
        self.compare_btn.setEnabled(False)
        left_layout.addWidget(self.compare_btn)

        # Stats
        self.stats_group = QGroupBox("误差统计")
        self.stats_group.setVisible(False)
        stats_layout = QVBoxLayout()
        self.min_error_label = QLabel("最小相对误差: -")
        self.max_error_label = QLabel("最大相对误差: -")
        self.mean_error_label = QLabel("平均相对误差: -")
        stats_layout.addWidget(self.min_error_label)
        stats_layout.addWidget(self.max_error_label)
        stats_layout.addWidget(self.mean_error_label)
        self.stats_group.setLayout(stats_layout)
        left_layout.addWidget(self.stats_group)

        left_layout.addStretch()
        close_btn = QPushButton("关闭")
        close_btn.clicked.connect(self.close)
        left_layout.addWidget(close_btn)

        splitter.addWidget(left_widget)

        # Right: results table
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        result_label = QLabel("对比结果")
        result_label.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        right_layout.addWidget(result_label)

        self.result_table = QTableWidget()
        self.result_table.setColumnCount(5)
        self.result_table.setHorizontalHeaderLabels([
            "能量 (MeV)", "对比数据值", "基准数据值", "相对误差 (%)", "绝对误差"])
        self.result_table.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch)
        right_layout.addWidget(self.result_table)
        splitter.addWidget(right_widget)

        splitter.setSizes([350, 650])
        layout.addWidget(splitter, stretch=1)

    def _populate_data_list(self, list_widget):
        list_widget.clear()

        if self.selected_data:
            header = QListWidgetItem("=== 实验数据 ===")
            header.setFlags(Qt.ItemFlag.NoItemFlags)
            header.setBackground(Qt.GlobalColor.lightGray)
            list_widget.addItem(header)
            for data_id, info in self.selected_data.items():
                data = info.get('data', {})
                text = f"[EXP] {data.get('year', 'N/A')} - {', '.join(data.get('authors', [])[:2])}"
                if len(data.get('authors', [])) > 2:
                    text += " et al."
                item = QListWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, ('experiment', data_id))
                item.setData(Qt.ItemDataRole.UserRole + 1, info)
                list_widget.addItem(item)

        if self.evaluated_data:
            header = QListWidgetItem("=== 数据库数据 ===")
            header.setFlags(Qt.ItemFlag.NoItemFlags)
            header.setBackground(Qt.GlobalColor.lightGray)
            list_widget.addItem(header)
            for data_id, info in self.evaluated_data.items():
                data = info.get('data', {})
                library = data.get('library', 'ENDF')
                text = f"[EVAL] {library} - {data.get('year', 'N/A')}"
                item = QListWidgetItem(text)
                item.setData(Qt.ItemDataRole.UserRole, ('evaluated', data_id))
                item.setData(Qt.ItemDataRole.UserRole + 1, info)
                list_widget.addItem(item)

    def _on_compare_selected(self, item):
        data = item.data(Qt.ItemDataRole.UserRole)
        if not data:
            return
        self.compare_data_type, data_id = data
        self.compare_data = item.data(Qt.ItemDataRole.UserRole + 1)
        if not self.compare_data:
            self.compare_data = (self.selected_data if self.compare_data_type == 'experiment'
                                 else self.evaluated_data).get(data_id)
        self.compare_label.setText(f"已选择: {item.text()}")
        self.compare_label.setStyleSheet("color: green;")
        self._check_can_compare()

    def _on_baseline_selected(self, item):
        data = item.data(Qt.ItemDataRole.UserRole)
        if not data:
            return
        self.baseline_data_type, data_id = data
        self.baseline_data = (self.selected_data if self.baseline_data_type == 'experiment'
                              else self.evaluated_data).get(data_id)
        self.baseline_label.setText(f"已选择: {item.text()}")
        self.baseline_label.setStyleSheet("color: green;")
        self._check_can_compare()

    def _check_can_compare(self):
        can_compare = self.compare_data is not None and self.baseline_data is not None
        self.compare_btn.setEnabled(can_compare)
        self.energy_range_group.setVisible(
            can_compare and self.compare_data_type == 'evaluated'
            and self.baseline_data_type == 'evaluated')

    def _get_data_arrays(self, data_info):
        """Get energy and cross-section arrays in MeV and mb."""
        tabulated = data_info.get('tabulated', {})
        energies = tabulated.get('energies', [])
        cross_sections = tabulated.get('cross_sections', [])
        if not energies or not cross_sections:
            return None, None

        energies = np.array([float(e) for e in energies if e is not None])
        cross_sections = np.array([float(s) for s in cross_sections if s is not None])

        orig_ene = tabulated.get('energy_unit', 'MeV')
        orig_sig = normalize_cs_unit(tabulated.get('cross_section_unit', 'mb'))

        # Convert to MeV and mb
        ene_list = convert_energy(energies.tolist(), orig_ene, 'MeV')
        sig_list = convert_cross_section(cross_sections.tolist(), orig_sig, 'mb')

        if not ene_list or not sig_list:
            return None, None

        energies = np.array(ene_list)
        cross_sections = np.array(sig_list)

        sort_idx = np.argsort(energies)
        return energies[sort_idx], cross_sections[sort_idx]

    def _on_compare(self):
        if not self.compare_data or not self.baseline_data:
            return

        compare_ene, compare_sig = self._get_data_arrays(self.compare_data)
        baseline_ene, baseline_sig = self._get_data_arrays(self.baseline_data)

        if compare_ene is None or baseline_ene is None:
            QMessageBox.warning(self, "错误", "无法获取数据，请检查数据是否完整")
            return

        is_exp_vs_eval = (self.compare_data_type == 'experiment'
                          and self.baseline_data_type == 'evaluated')
        is_eval_vs_eval = (self.compare_data_type == 'evaluated'
                           and self.baseline_data_type == 'evaluated')

        if is_exp_vs_eval:
            result_ene = compare_ene
            result_compare_sig = compare_sig
            result_baseline_sig = np.interp(result_ene, baseline_ene, baseline_sig)
        elif is_eval_vs_eval:
            if self.energy_min is None:
                self.energy_min = max(compare_ene.min(), baseline_ene.min())
                self.energy_max = min(compare_ene.max(), baseline_ene.max())
                self.ene_min_spin.setValue(self.energy_min)
                self.ene_max_spin.setValue(self.energy_max)
            result_ene = np.linspace(self.energy_min, self.energy_max, self.num_points)
            result_compare_sig = np.interp(result_ene, compare_ene, compare_sig)
            result_baseline_sig = np.interp(result_ene, baseline_ene, baseline_sig)
        else:
            result_ene = baseline_ene
            result_baseline_sig = baseline_sig
            result_compare_sig = np.interp(result_ene, compare_ene, compare_sig)

        with np.errstate(divide='ignore', invalid='ignore'):
            relative_error = np.where(
                result_baseline_sig != 0,
                (result_compare_sig - result_baseline_sig) / result_baseline_sig * 100,
                np.inf)
        absolute_error = result_compare_sig - result_baseline_sig

        valid = np.isfinite(relative_error) & np.isfinite(absolute_error)
        result_ene = result_ene[valid]
        result_compare_sig = result_compare_sig[valid]
        result_baseline_sig = result_baseline_sig[valid]
        relative_error = relative_error[valid]
        absolute_error = absolute_error[valid]

        self._display_results(result_ene, result_compare_sig, result_baseline_sig,
                              relative_error, absolute_error)

    def _display_results(self, energies, compare_sig, baseline_sig,
                         relative_error, absolute_error):
        self.result_table.setRowCount(len(energies))
        for i in range(len(energies)):
            self.result_table.setItem(i, 0, QTableWidgetItem(f"{energies[i]:.6e}"))
            self.result_table.setItem(i, 1, QTableWidgetItem(f"{compare_sig[i]:.6e}"))
            self.result_table.setItem(i, 2, QTableWidgetItem(f"{baseline_sig[i]:.6e}"))
            self.result_table.setItem(i, 3, QTableWidgetItem(f"{relative_error[i]:.4f}"))
            self.result_table.setItem(i, 4, QTableWidgetItem(f"{absolute_error[i]:.6e}"))

        if len(relative_error) > 0:
            self.min_error_label.setText(f"最小相对误差: {np.min(relative_error):.4f}%")
            self.max_error_label.setText(f"最大相对误差: {np.max(relative_error):.4f}%")
            self.mean_error_label.setText(f"平均相对误差: {np.mean(relative_error):.4f}%")
            self.stats_group.setVisible(True)
