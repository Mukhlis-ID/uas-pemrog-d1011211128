# -*- coding: utf-8 -*-
"""
main.py
Entry point aplikasi Perancangan & Analisis Struktur Balok Beton Bertulang (SNI 2847:2019 & SNI 1727:2020).
"""

import os
import sys
import traceback

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QMessageBox


def _ensure_project_path():
    root_dir = os.path.dirname(os.path.abspath(__file__))
    if root_dir not in sys.path:
        sys.path.insert(0, root_dir)


def main():
    _ensure_project_path()

    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )
    app = QApplication(sys.argv)
    app.setApplicationName("Rekayasa Struktur Balok Beton Bertulang SNI 2847:2019")
    app.setStyle("Fusion")

    base_font = QFont("Segoe UI", 9)
    app.setFont(base_font)

    try:
        from ui.main_window import MainWindow

        win = MainWindow()
        win.showMaximized()
        sys.exit(app.exec())
    except Exception as exc:
        err_text = traceback.format_exc()
        print(err_text, file=sys.stderr)
        QMessageBox.critical(
            None,
            "Gagal Memulai Aplikasi",
            f"Terjadi kesalahan saat inisialisasi antarmuka:\n{type(exc).__name__}: {exc}\n\n{err_text}",
        )
        sys.exit(1)


if __name__ == "__main__":
    main()