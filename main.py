"""
NEXUS - Nuclear EXFOR/ENDF Xplorer Unified Suite
Main entry point
"""
import sys
import os

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from app.application import Application


def main():
    if 'QT_QPA_PLATFORM' not in os.environ:
        if not os.environ.get('DISPLAY', '') and not os.environ.get('WAYLAND_DISPLAY', ''):
            os.environ['QT_QPA_PLATFORM'] = 'offscreen'

    # High DPI support
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = Application(sys.argv)
    app.run()


if __name__ == '__main__':
    main()
