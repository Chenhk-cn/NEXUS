"""Plot manager - manages data visualization with unit conversion."""

from ui.plotting.canvas import MplCanvas
from core.unit_converter import (
    convert_cross_section, convert_energy, convert_cross_section_to_mb,
    convert_energy_to_mev, normalize_cs_unit,
)
from core.reaction_formatter import format_reaction_label


class DataPlotter:
    """Handles plotting of nuclear data with unit conversion."""

    COLORS = [
        '#1f77b4', '#ff7f0e', '#2ca02c', '#d62728', '#9467bd',
        '#8c564b', '#e377c2', '#7f7f7f', '#bcbd22', '#17becf',
        '#aec7e8', '#ffbb78', '#98df8a', '#ff9896', '#c5b0d5',
        '#c49c94', '#f7b6d2', '#c7c7c7', '#dbdb8d', '#9edae5',
        '#393b79', '#637939', '#8c6d31', '#843c39', '#7b4173',
        '#5254a3', '#8ca252', '#bd9e39', '#ad494a', '#a55194',
    ]
    MARKERS = ['o', 's', '^', 'D', 'v', 'p', 'h', '*', 'X', 'P', '<', '>']

    def __init__(self, canvas: MplCanvas):
        self.canvas = canvas
        self.xscale = 'log'
        self.yscale = 'log'
        self.legend_ncol = 1
        self.exp_marker_size = 5
        self.eval_line_width = 1.0

    def plot_data(self, selected_data: dict, custom_data: list,
                  evaluated_data: dict, ene_unit: str, sig_unit: str,
                  show_x_error: bool, show_y_error: bool,
                  eval_label_mode: str = 'library'):
        """Plot selected experimental, custom, and evaluated data.

        Args:
            eval_label_mode: 'library' shows library name only (single mode),
                             'reaction' shows reaction expression only (multi mode).
        """
        xlim = self.canvas.axes.get_xlim()
        ylim = self.canvas.axes.get_ylim()
        xlim_auto = self.canvas.axes.get_autoscalex_on()
        ylim_auto = self.canvas.axes.get_autoscaley_on()

        self.canvas.axes.clear()
        self.canvas.fig.subplots_adjust(left=0.18, right=0.92, top=0.93, bottom=0.16)

        self.canvas.axes.set_xlabel(f'Energy ({ene_unit})', fontsize=11)
        self.canvas.axes.set_ylabel(f'Cross Section ({sig_unit})', fontsize=11)
        self.canvas.axes.grid(True, alpha=0.3)

        legend_handles = []
        all_labels = []
        idx = 0

        # Plot experimental data
        for data_id, info in selected_data.items():
            if not info['selected']:
                continue

            tabulated = info['tabulated']
            data = info['data']

            if not tabulated or not tabulated.get('energies'):
                continue

            orig_ene_unit = tabulated.get('energy_unit', 'MeV')
            orig_sig_unit = normalize_cs_unit(tabulated.get('cross_section_unit', 'mb'))

            ene = convert_energy(tabulated['energies'], orig_ene_unit, ene_unit)
            sig = convert_cross_section(tabulated['cross_sections'], orig_sig_unit,
                                        normalize_cs_unit(sig_unit))

            dene = None
            dsig = None
            if show_x_error and tabulated.get('d_energies'):
                dene = convert_energy(tabulated['d_energies'], orig_ene_unit, ene_unit)
            if show_y_error and tabulated.get('d_cross_sections'):
                dsig = convert_cross_section(tabulated['d_cross_sections'], orig_sig_unit,
                                             normalize_cs_unit(sig_unit))

            if not ene or not sig:
                continue

            color = self.COLORS[idx % len(self.COLORS)]
            marker = self.MARKERS[idx % len(self.MARKERS)]

            label_text = self._make_exp_label(data)

            if dene or dsig:
                container = self.canvas.axes.errorbar(
                    ene, sig, xerr=dene, yerr=dsig,
                    fmt=marker, markersize=self.exp_marker_size,
                    color=color, capsize=2, capthick=1, alpha=0.7, label=label_text)
                handle = container[0] if container[0] else container
            else:
                handle = self.canvas.axes.plot(
                    ene, sig, marker, markersize=self.exp_marker_size,
                    color=color, alpha=0.7, label=label_text)[0]

            legend_handles.append(handle)
            all_labels.append(label_text)
            idx += 1

        # Plot custom data
        for custom in custom_data:
            c_ene_unit = custom.get('energy_unit', 'MeV')
            c_sig_unit = normalize_cs_unit(custom.get('cross_section_unit', 'mb'))
            ene = convert_energy(custom['energies'], c_ene_unit, ene_unit)
            sig = convert_cross_section(custom['cross_sections'], c_sig_unit,
                                        normalize_cs_unit(sig_unit))

            dene = None
            dsig = None
            if show_x_error and custom.get('d_energies'):
                dene = convert_energy(custom['d_energies'], c_ene_unit, ene_unit)
            if show_y_error and custom.get('d_cross_sections'):
                dsig = convert_cross_section(custom['d_cross_sections'], c_sig_unit,
                                             normalize_cs_unit(sig_unit))

            if not ene or not sig:
                continue

            if dene or dsig:
                self.canvas.axes.errorbar(
                    ene, sig, xerr=dene, yerr=dsig,
                    fmt='s', markersize=6, color='red',
                    capsize=2, capthick=1, alpha=0.8)
            else:
                self.canvas.axes.plot(ene, sig, 's', markersize=6, color='red', alpha=0.8)

        # Plot evaluated data
        eval_idx = len(legend_handles)
        for data_id, info in evaluated_data.items():
            if not info['selected']:
                continue

            data = info['data']
            tabulated = info.get('tabulated', {})

            if not tabulated or not tabulated.get('energies'):
                continue

            orig_ene_unit = tabulated.get('energy_unit', 'MeV')
            orig_sig_unit = normalize_cs_unit(tabulated.get('cross_section_unit', 'b'))

            ene = convert_energy(tabulated.get('energies', []), orig_ene_unit, ene_unit)
            sig = convert_cross_section(tabulated.get('cross_sections', []),
                                        orig_sig_unit, normalize_cs_unit(sig_unit))

            if not ene or not sig:
                continue

            n = min(len(ene), len(sig))
            ene = ene[:n]
            sig = sig[:n]

            color = self.COLORS[eval_idx % len(self.COLORS)]
            library = data.get('library', 'ENDF')

            if eval_label_mode == 'reaction':
                target = data.get('_query_target', data.get('target', ''))
                reaction = data.get('_query_reaction', data.get('reaction', ''))
                label_text = format_reaction_label(target, reaction)
            else:
                label_text = library

            handle = self.canvas.axes.plot(
                ene, sig, color=color, alpha=0.9,
                linestyle='-', linewidth=self.eval_line_width, label=label_text)[0]

            legend_handles.append(handle)
            all_labels.append(label_text)
            eval_idx += 1

        # Check for negative values (force linear scale if needed)
        all_sig = []
        for data_id, info in selected_data.items():
            if info['selected'] and info['tabulated'].get('cross_sections'):
                orig_sig_unit = normalize_cs_unit(info['tabulated'].get('cross_section_unit', 'mb'))
                sig = convert_cross_section_to_mb(info['tabulated']['cross_sections'], orig_sig_unit)
                if sig:
                    all_sig.extend(sig)
        for data_id, info in evaluated_data.items():
            if info['selected']:
                tabulated = info.get('tabulated', {})
                if tabulated and tabulated.get('cross_sections'):
                    orig_sig_unit = normalize_cs_unit(tabulated.get('cross_section_unit', 'b'))
                    sig = convert_cross_section_to_mb(tabulated['cross_sections'], orig_sig_unit)
                    if sig:
                        all_sig.extend(sig)
        for custom in custom_data:
            sig = convert_cross_section_to_mb(
                custom.get('cross_sections', []),
                normalize_cs_unit(custom.get('cross_section_unit', 'mb')))
            if sig:
                all_sig.extend(sig)

        has_negative = any(s <= 0 for s in all_sig if s is not None)
        if has_negative and self.yscale == 'log':
            self.yscale = 'linear'

        self.canvas.axes.set_xscale(self.xscale)
        self.canvas.axes.set_yscale(self.yscale)

        if legend_handles:
            legend = self.canvas.axes.legend(
                legend_handles, all_labels,
                loc='upper right', bbox_to_anchor=(0.95, 0.95),
                fontsize=8, ncol=self.legend_ncol, framealpha=0.9)
            if legend:
                legend.set_draggable(True)

        if not xlim_auto:
            self.canvas.axes.set_xlim(xlim)
        if not ylim_auto:
            self.canvas.axes.set_ylim(ylim)

        self.canvas.draw()

    @staticmethod
    def _make_exp_label(data: dict) -> str:
        year = data.get('year', '')
        authors = data.get('authors', [])
        label = f"{year}, {', '.join(authors[:3])}"
        if len(authors) > 3:
            label += " et al."
        return label

    def set_xscale(self, scale: str):
        self.xscale = scale

    def set_yscale(self, scale: str):
        self.yscale = scale

    def zoom_in(self):
        xlim = self.canvas.axes.get_xlim()
        ylim = self.canvas.axes.get_ylim()
        self.canvas.axes.set_xlim([xlim[0] * 1.2, xlim[1] / 1.2])
        self.canvas.axes.set_ylim([ylim[0] * 1.2, ylim[1] / 1.2])
        self.canvas.draw()

    def zoom_out(self):
        xlim = self.canvas.axes.get_xlim()
        ylim = self.canvas.axes.get_ylim()
        self.canvas.axes.set_xlim([xlim[0] / 1.2, xlim[1] * 1.2])
        self.canvas.axes.set_ylim([ylim[0] / 1.2, ylim[1] * 1.2])
        self.canvas.draw()

    def reset_view(self):
        self.canvas.axes.relim()
        self.canvas.axes.autoscale_view()
        self.canvas.draw()

    def export_plot(self, file_path: str, ext: str):
        dpi = 300 if ext == 'png' else None
        self.canvas.fig.savefig(file_path, format=ext, bbox_inches='tight',
                                dpi=dpi)


class PlotManager:
    """Manages plot operations."""

    def __init__(self, canvas: MplCanvas):
        self.canvas = canvas
        self.plotter = DataPlotter(canvas)

    def update_plot(self, selected_data: dict, custom_data: list,
                    evaluated_data: dict, ene_unit: str, sig_unit: str,
                    show_x_error: bool = True, show_y_error: bool = True,
                    eval_label_mode: str = 'library'):
        self.plotter.plot_data(selected_data, custom_data, evaluated_data,
                               ene_unit, sig_unit, show_x_error, show_y_error,
                               eval_label_mode)

    def set_xscale(self, scale: str):
        self.plotter.set_xscale(scale)

    def set_yscale(self, scale: str):
        self.plotter.set_yscale(scale)

    def zoom_in(self):
        self.plotter.zoom_in()

    def zoom_out(self):
        self.plotter.zoom_out()

    def reset_view(self):
        self.plotter.reset_view()

    def set_legend_ncol(self, ncol: int):
        self.plotter.legend_ncol = ncol

    def set_marker_size(self, size: float):
        self.plotter.exp_marker_size = size

    def set_line_width(self, width: float):
        self.plotter.eval_line_width = width

    def export_plot(self, file_path: str, ext: str):
        self.plotter.export_plot(file_path, ext)
