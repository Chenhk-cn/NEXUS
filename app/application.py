"""Application class - manages QMainWindow, navigation, and theming."""

import os

from PySide6.QtWidgets import QApplication, QMainWindow, QStackedWidget
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont


class Application(QApplication):
    """Main application with window management and theming."""

    def __init__(self, argv):
        super().__init__(argv)
        self.setStyle('Fusion')

        # Load theme
        self._load_theme()

        # Create main window
        self._window = QMainWindow()
        self._window.setWindowTitle("NEXUS - Nuclear EXFOR/ENDF Xplorer Unified Suite")
        self._window.setMinimumSize(600, 400)
        self._window.resize(700, 420)

        # Stacked widget for page navigation
        self._stack = QStackedWidget()
        self._window.setCentralWidget(self._stack)

        # Page name → index mapping
        self._pages = {}
        self._page_sizes = {
            'mode_select':   (700, 420),
            'single_search': (500, 300),
            'multi_search':  (500, 520),
            'single_result': (960, 660),
            'multi_result':  (960, 660),
        }

        # Create static pages
        self._create_static_pages()

        self._window.show()

    def _load_theme(self):
        theme_path = os.path.join(os.path.dirname(__file__), 'styles', 'theme.qss')
        if os.path.exists(theme_path):
            with open(theme_path, 'r', encoding='utf-8') as f:
                self.setStyleSheet(f.read())

    def _create_static_pages(self):
        """Create pages that persist throughout the app lifetime."""
        from ui.pages.mode_select import ModeSelectPage
        from ui.pages.single_search import SingleSearchPage
        from ui.pages.multi_search import MultiSearchPage

        # Mode select
        mode_select = ModeSelectPage()
        mode_select.single_search_requested.connect(self._go_single_search)
        mode_select.multi_search_requested.connect(self._go_multi_search)
        self._add_page('mode_select', mode_select)

        # Single search
        single_search = SingleSearchPage()
        single_search.back_requested.connect(self._go_mode_select)
        single_search.search_requested.connect(self._go_single_result)
        single_search.ai_enabled_changed.connect(self._on_ai_enabled_changed)
        self._ai_enabled = single_search.ai_checkbox.isChecked()
        self._add_page('single_search', single_search)

        # Multi search
        multi_search = MultiSearchPage()
        multi_search.back_requested.connect(self._go_mode_select)
        multi_search.search_requested.connect(self._go_multi_result)
        self._add_page('multi_search', multi_search)

        # Start at mode select
        self._go_mode_select()

    def _add_page(self, name: str, widget):
        widget.setProperty('_page_name', name)
        index = self._stack.addWidget(widget)
        self._pages[name] = index

    def _remove_page(self, name: str):
        """Remove and delete a page from the stack."""
        if name not in self._pages:
            return
        index = self._pages.pop(name)
        widget = self._stack.widget(index)
        if widget:
            self._stack.removeWidget(widget)
            widget.deleteLater()
        # Re-index: QStackedWidget shifts indices after removal
        self._pages.clear()
        for i in range(self._stack.count()):
            w = self._stack.widget(i)
            page_name = w.property('_page_name')
            if page_name:
                self._pages[page_name] = i

    def _navigate(self, name: str):
        if name in self._pages:
            self._stack.setCurrentIndex(self._pages[name])
            if name in self._page_sizes:
                self._window.resize(*self._page_sizes[name])
            widget = self._stack.currentWidget()
            QTimer.singleShot(0, lambda: self._restore_splitters(widget))

    @staticmethod
    def _restore_splitters(widget):
        """Re-apply splitter sizes after window resize to maintain proportions."""
        from PySide6.QtWidgets import QSplitter
        for splitter in widget.findChildren(QSplitter):
            total = sum(splitter.sizes())
            if total > 0 and splitter.count() == 2:
                splitter.setSizes([int(total * 0.35), int(total * 0.65)])

    def _go_mode_select(self):
        self._navigate('mode_select')

    def _go_single_search(self):
        self._navigate('single_search')

    def _on_ai_enabled_changed(self, enabled: bool):
        self._ai_enabled = enabled

    def _go_single_result(self, target: str, reaction: str, quantity: str):
        # Destroy old result page and create a fresh one
        self._remove_page('single_result')

        from ui.pages.single_result import SingleResultPage
        page = SingleResultPage()
        page.back_requested.connect(self._go_single_search)
        self._add_page('single_result', page)

        page.start_search(target, reaction, quantity, ai_enabled=self._ai_enabled)
        self._navigate('single_result')

    def _go_multi_search(self):
        self._navigate('multi_search')

    def _go_multi_result(self, search_data: dict):
        # Destroy old result page and create a fresh one
        self._remove_page('multi_result')

        from ui.pages.multi_result import MultiResultPage
        page = MultiResultPage()
        page.back_requested.connect(self._go_multi_search)
        self._add_page('multi_result', page)

        page.start_search(search_data)
        self._navigate('multi_result')

    def run(self):
        self.exec()
