"""Matplotlib canvas widget for embedding in Qt."""

import matplotlib
matplotlib.use('QtAgg')
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib import rcParams

rcParams['figure.max_open_warning'] = 0
rcParams['font.family'] = 'serif'
rcParams['font.serif'] = ['Times New Roman', 'DejaVu Serif', 'Georgia']
rcParams['axes.unicode_minus'] = False


class MplCanvas(FigureCanvasQTAgg):
    """Matplotlib canvas widget for Qt embedding."""

    def __init__(self, parent=None, width=6, height=4, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.axes = self.fig.add_subplot(111)
        super().__init__(self.fig)
        self.setParent(parent)
