"""Background page mixin - uses QPalette for background image."""

import os

from PySide6.QtWidgets import QGroupBox, QFrame, QLineEdit, QComboBox, QListWidget
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap, QPalette, QBrush


_BG_IMAGE_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    'resources', 'NEXUS.jpg'
)


class BgPageMixin:
    """Mixin that adds a background image via QPalette.

    Usage:
        class MyPage(BgPageMixin, QWidget):
            def __init__(self):
                super().__init__()
                self._init_bg()
                # ... add child widgets ...
                self._apply_child_transparency()
    """

    def _init_bg(self):
        """Call this in __init__ BEFORE adding child widgets."""
        pixmap = QPixmap(_BG_IMAGE_PATH) if os.path.exists(_BG_IMAGE_PATH) else None
        if pixmap and not pixmap.isNull():
            self.setAutoFillBackground(True)
            palette = self.palette()
            palette.setBrush(QPalette.ColorRole.Window, QBrush(pixmap))
            self.setPalette(palette)
            self._has_bg = True
        else:
            self._has_bg = False

    def _apply_child_transparency(self):
        """Call this AFTER all child widgets are added.

        Makes child widgets have semi-transparent backgrounds so the
        background image shows through.
        """
        if not self._has_bg:
            return
        for child in self.findChildren(object):
            if not hasattr(child, 'setAutoFillBackground') or not hasattr(child, 'styleSheet'):
                continue
            child.setAutoFillBackground(False)
            # QGroupBox: semi-transparent white background
            if isinstance(child, QGroupBox):
                child.setStyleSheet(
                    "QGroupBox { background-color: rgba(255,255,255,210); "
                    "border: 1px solid #ddd; border-radius: 4px; "
                    "font-weight: bold; margin-top: 8px; padding-top: 8px; }"
                    "QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px; }")
            # modeCard: semi-transparent with border
            elif isinstance(child, QFrame) and child.objectName() == 'modeCard':
                child.setStyleSheet(
                    "QFrame#modeCard { background-color: rgba(255,255,255,200); "
                    "border: 2px solid #e0e0e0; border-radius: 8px; }"
                    "QFrame#modeCard:hover { border-color: #2196F3; "
                    "background-color: rgba(240,247,255,220); }")
            # Input widgets: slightly opaque for readability
            elif isinstance(child, (QLineEdit, QComboBox)):
                child.setStyleSheet(
                    "background-color: rgba(255,255,255,230); "
                    "border: 1px solid #ccc; border-radius: 3px; padding: 4px 6px;")
            elif isinstance(child, QListWidget):
                child.setStyleSheet(
                    "background-color: rgba(255,255,255,220); "
                    "border: 1px solid #ccc; border-radius: 3px;")
            # Other widgets: fully transparent
            elif not child.styleSheet():
                child.setStyleSheet("background: transparent;")

    def resizeEvent(self, event):
        """Re-apply scaled background on resize (like CSS background-size: cover)."""
        if self._has_bg:
            pixmap = QPixmap(_BG_IMAGE_PATH)
            if not pixmap.isNull():
                w, h = self.width(), self.height()
                pw, ph = pixmap.width(), pixmap.height()
                if pw > 0 and ph > 0 and w > 0 and h > 0:
                    scale = max(w / pw, h / ph)
                    sw, sh = int(pw * scale), int(ph * scale)
                    scaled = pixmap.scaled(
                        sw, sh, Qt.AspectRatioMode.IgnoreAspectRatio,
                        Qt.TransformationMode.SmoothTransformation)
                    x = (sw - w) // 2
                    y = (sh - h) // 4
                    cropped = scaled.copy(x, y, w, h)
                    palette = self.palette()
                    palette.setBrush(QPalette.ColorRole.Window, QBrush(cropped))
                    self.setPalette(palette)
        super().resizeEvent(event)
