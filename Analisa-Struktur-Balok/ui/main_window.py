# -*- coding: utf-8 -*-
"""
ui/main_window.py
Rekayasa Struktur — Analisis & Desain Balok Beton Bertulang (SNI 1727:2020 & SNI 2847:2019)
- Modal Dialog Input fleksibel, dapat digeser (draggable), dapat diubah ukurannya (resizable), dan dinamis
- Tombol aksi modal dengan ikon vektor internal bebas hak cipta: "Tambahkan" & "Terapkan"
- Tombol Export CSV (Hijau) & Export PDF (Merah)
- Pemisahan ketat antara state kosong awal (empty state) dan state aktif setelah klik Terapkan/Tambahkan
Lisensi: MIT License
"""

import inspect
import json
import os
import tempfile
from typing import Any, Optional
import copy
import traceback
from dataclasses import asdict
from PySide6.QtWidgets import QMessageBox

import numpy as np
from PySide6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QRect,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QVariantAnimation,
    QUrl,
)
from PySide6.QtGui import (
    QBrush,
    QColor,
    QDesktopServices,
    QFont,
    QIcon,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPalette,
    QPen,
    QPixmap,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtSvg import QSvgRenderer
from PySide6.QtWidgets import (
    QAbstractItemView,
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGraphicsOpacityEffect,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLayout,
    QLineEdit,
    QListView,
    QMainWindow,
    QProgressBar,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QSizeGrip,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QSplitterHandle,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

import os
import sys

_ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _ROOT_DIR not in sys.path:
    sys.path.insert(0, _ROOT_DIR)

from modules.analysis.analysis import AnalisaStruktur, design_beam_rc
from modules.database.data import (
    BeamRepository,
    DesignInput,
    PreliminaryInput,
    parse_nim_parameters,
)
from modules.database.specification import (
    DIAMETER_POLOS,
    DIAMETER_ULIR,
    MUTU_BAJA_LIST,
    SUPPORT_CONDITIONS,
)
from modules.export.export import export_to_csv, export_to_pdf, generate_report_html

# ==============================================================================
# PALET WARNA MODERN CLEAN-SURFACE (LIGHT & DARK MODE)
# ==============================================================================
PALETTES = {
    "light": {
        "bg": "#eef2f7",
        "card": "#ffffff",
        "card_alt": "#f8fafc",
        "text": "#0f172a",
        "mute": "#64748b",
        "acc": "#2563eb",
        "acc_hover": "#1d4ed8",
        "acc_soft": "#dbeafe",
        "brd": "#dbe3ee",
        "brd_soft": "#edf2f7",
        "ok": "#059669",
        "ok_hover": "#047857",
        "ok_bg": "#d1fae5",
        "warn": "#d97706",
        "warn_bg": "#fef3c7",
        "bad": "#dc2626",
        "bad_hover": "#b91c1c",
        "bad_bg": "#fee2e2",
        "inp": "#f8fafc",
        "inp_dis": "#f1f5f9",
        "conc": "#cbd5e1",
        "conc_hi": "#e2e8f0",
        "steel": "#2563eb",
        "grid": "#e2e8f0",
        "tbl_alt": "#f8fafc",
    },
    "dark": {
        "bg": "#090e1a",
        "card": "#111827",
        "card_alt": "#182234",
        "text": "#f1f5f9",
        "mute": "#94a3b8",
        "acc": "#3b82f6",
        "acc_hover": "#2563eb",
        "acc_soft": "#1e3a8a",
        "brd": "#1f2b40",
        "brd_soft": "#162032",
        "ok": "#10b981",
        "ok_hover": "#059669",
        "ok_bg": "#064e3b",
        "warn": "#f59e0b",
        "warn_bg": "#451a03",
        "bad": "#ef4444",
        "bad_hover": "#dc2626",
        "bad_bg": "#450a0a",
        "inp": "#0d1424",
        "inp_dis": "#131c30",
        "conc": "#334155",
        "conc_hi": "#475569",
        "steel": "#38bdf8",
        "grid": "#1e293b",
        "tbl_alt": "#141e30",
    },
}

# ==============================================================================
# IKON VEKTOR GEOMETRIS INTERNAL 100% BEBAS HAK CIPTA + CACHE RINGAN
# ==============================================================================
VECTOR_SVGS = {
    "theme_sun": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>',
    "theme_moon": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>',
    "file_plus": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="12" y1="18" x2="12" y2="12"/><line x1="9" y1="15" x2="15" y2="15"/></svg>',
    "save": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><path d="M19 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h11l5 5v11a2 2 0 0 1-2 2z"/><polyline points="17 21 17 13 7 13 7 21"/><polyline points="7 3 7 8 15 8"/></svg>',
    "table": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><rect x="3" y="3" width="18" height="18" rx="3"/><path d="M3 9h18M3 15h18M9 3v18"/></svg>',
    "file_text": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><polyline points="14 2 14 8 20 8"/><line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="13" y2="17"/></svg>',
    "plus": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.4" stroke-linecap="round"><line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/></svg>',
    "check": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.4" stroke-linecap="round"><polyline points="20 6 9 17 4 12"/></svg>',
    "edit": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.1" stroke-linecap="round"><path d="M11 4H4a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h14a2 2 0 0 0 2-2v-7"/><path d="M18.5 2.5a2.121 2.121 0 0 1 3 3L12 15l-4 1 1-4 9.5-9.5z"/></svg>',
    "trash": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><polyline points="3 6 5 6 21 6"/><path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/></svg>',
    "undo": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.1" stroke-linecap="round"><polyline points="9 14 4 9 9 4"/><path d="M20 20v-7a4 4 0 0 0-4-4H4"/></svg>',
    "redo": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2.1" stroke-linecap="round"><polyline points="15 14 20 9 15 4"/><path d="M4 20v-7a4 4 0 0 1 4-4h12"/></svg>',
    "layout_top": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><rect x="3" y="4" width="18" height="16" rx="3"/><line x1="3" y1="14" x2="21" y2="14"/></svg>',
    "layout_split": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><rect x="3" y="4" width="18" height="16" rx="3"/><line x1="3" y1="11" x2="21" y2="11"/></svg>',
    "layout_table": '<svg viewBox="0 0 24 24" fill="none" stroke="{c}" stroke-width="2" stroke-linecap="round"><rect x="3" y="4" width="18" height="16" rx="3"/><line x1="3" y1="8" x2="21" y2="8"/><line x1="9" y1="8" x2="9" y2="20"/></svg>',
    "folder_open": '<path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"/><line x1="2" y1="10" x2="22" y2="10"/>',
}

_SVG_ICON_CACHE: dict[tuple[str, str, int], QIcon] = {}
_FORM_ICON_CACHE: dict[str, dict[str, str]] = {}


def make_svg_icon(icon_key: str, color_hex: str, size: int = 14) -> QIcon:
    cache_key = (icon_key, color_hex, size)
    cached = _SVG_ICON_CACHE.get(cache_key)
    if cached is not None:
        return cached
    svg_template = VECTOR_SVGS.get(icon_key, VECTOR_SVGS["file_text"])
    renderer = QSvgRenderer(svg_template.format(c=color_hex).encode("utf-8"))
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    qp = QPainter(pm)
    renderer.render(qp)
    qp.end()
    icon = QIcon(pm)
    _SVG_ICON_CACHE[cache_key] = icon
    return icon


def _get_form_icons(mode: str, p: dict) -> dict[str, str]:
    if mode in _FORM_ICON_CACHE:
        return _FORM_ICON_CACHE[mode]
    tmp_dir = os.path.join(tempfile.gettempdir(), "rekayasa_struktur_icons_v10")
    os.makedirs(tmp_dir, exist_ok=True)
    icons = {
        "chevron_down": f'<svg xmlns="http://www.w3.org/2000/svg" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="{p["mute"]}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"/></svg>',
        "chevron_up": f'<svg xmlns="http://www.w3.org/2000/svg" width="10" height="10" viewBox="0 0 24 24" fill="none" stroke="{p["mute"]}" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"/></svg>',
        "check_white": '<svg xmlns="http://www.w3.org/2000/svg" width="11" height="11" viewBox="0 0 24 24" fill="none" stroke="#ffffff" stroke-width="3.4" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg>',
    }
    paths = {}
    for name, svg in icons.items():
        fp = os.path.join(tmp_dir, f"{mode}_{name}.svg")
        with open(fp, "w", encoding="utf-8") as f:
            f.write(svg)
        paths[name] = fp.replace("\\", "/")
    _FORM_ICON_CACHE[mode] = paths
    return paths


def _strip_parentheses(text: str) -> str:
    return text.split("(", 1)[0].strip() if "(" in text else text.strip()


# ==============================================================================
# PEMBATAS ANTAR LAYOUT BERSIH & PRESISI
# ==============================================================================
class CleanSplitterHandle(QSplitterHandle):
    def __init__(self, orientation: Qt.Orientation, parent: QSplitter):
        super().__init__(orientation, parent)
        self.pal = PALETTES["light"]
        self._hovered = False
        self.setMouseTracking(True)

    def set_palette(self, pal: dict):
        self.pal = pal
        self.update()

    def enterEvent(self, event):
        self._hovered = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hovered = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, _):
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        p = self.pal

        line_col = QColor(p["acc"] if self._hovered else p["brd"])
        pill_col = QColor(p["acc"] if self._hovered else p["mute"])
        pill_col.setAlpha(220 if self._hovered else 110)

        if self.orientation() == Qt.Horizontal:
            cx = w / 2.0
            qp.setPen(QPen(line_col, 1.0))
            qp.drawLine(QPointF(cx, 5), QPointF(cx, h - 5))
            qp.setPen(Qt.NoPen)
            qp.setBrush(pill_col)
            qp.drawRoundedRect(QRectF(cx - 1.5, h / 2.0 - 15, 3.0, 30.0), 1.5, 1.5)
        else:
            cy = h / 2.0
            qp.setPen(QPen(line_col, 1.0))
            qp.drawLine(QPointF(5, cy), QPointF(w - 5, cy))
            qp.setPen(Qt.NoPen)
            qp.setBrush(pill_col)
            qp.drawRoundedRect(QRectF(w / 2.0 - 15, cy - 1.5, 30.0, 3.0), 1.5, 1.5)


class CleanSplitter(QSplitter):
    def __init__(self, orientation: Qt.Orientation, parent=None):
        super().__init__(orientation, parent)
        self.pal = PALETTES["light"]
        self.setHandleWidth(6)
        self.setOpaqueResize(True)
        self.setChildrenCollapsible(False)

    def createHandle(self) -> QSplitterHandle:
        h = CleanSplitterHandle(self.orientation(), self)
        h.set_palette(self.pal)
        return h

    def set_palette(self, pal: dict):
        self.pal = pal
        for idx in range(self.count()):
            h = self.handle(idx)
            if isinstance(h, CleanSplitterHandle):
                h.set_palette(pal)


# ==============================================================================
# TOMBOL MODERN INTERAKTIF DENGAN IKON VEKTOR INTERNAL BEBAS HAK CIPTA
# ==============================================================================
class ModernButton(QPushButton):
    def __init__(self, text: str = "", icon_key: str | None = None, variant: str = "neutral", icon_only: bool = False):
        super().__init__(text)
        self._icon_key = icon_key
        self._variant = variant
        self._icon_only = icon_only
        self._pal = PALETTES["light"]
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.NoFocus)
        if icon_only:
            self.setFixedSize(30, 30)
        else:
            self.setMinimumHeight(31)

    def set_icon_key(self, key: str | None):
        self._icon_key = key
        self.set_palette(self._pal)

    def set_variant(self, variant: str):
        self._variant = variant
        self.set_palette(self._pal)

    def set_palette(self, pal: dict):
        self._pal = pal
        p = pal
        variants = {
            "primary": (p["acc"], "#ffffff", p["acc"], p["acc_hover"]),
            "indigo": ("#4f46e5", "#ffffff", "#4f46e5", "#4338ca"),
            "teal": ("#0d9488", "#ffffff", "#0d9488", "#0f766e"),
            "success": (p["ok"], "#ffffff", p["ok"], p["ok_hover"]),
            "danger": (p["bad"], "#ffffff", p["bad"], p["bad_hover"]),
            "amber": ("#d97706", "#ffffff", "#d97706", "#b45309"),
            "neutral": (p["card_alt"], p["text"], p["brd"], p["acc"]),
        }
        bg, fg, brd, hov = variants.get(self._variant, variants["neutral"])
        pad = "0px" if self._icon_only else "5px 12px"
        if self._icon_key:
            self.setIcon(make_svg_icon(self._icon_key, fg, 14))
            self.setIconSize(QSize(14, 14))

        self.setStyleSheet(
            f"""
            QPushButton {{
                background-color: {bg};
                color: {fg};
                border: 1px solid {brd};
                border-radius: 7px;
                padding: {pad};
                font-size: 8.7pt;
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {hov};
                color: #ffffff;
                border-color: {hov};
            }}
            QPushButton:pressed {{
                padding-top: 6px;
            }}
            QPushButton:disabled {{
                background-color: {p['card_alt']};
                color: {p['mute']};
                border-color: {p['brd_soft']};
            }}
            """
        )


# ==============================================================================
# MODAL DIALOG BUAT / BUKA PROJECT (DRAGGABLE)
# ==============================================================================
class ProjectModalDialog(QDialog):
    def __init__(self, parent: QWidget, pal: dict | None = None):
        super().__init__(parent)
        self.pal = pal or PALETTES["light"]
        self.selected_action: str | None = None
        self._drag_offset: QPoint | None = None
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)

        box = QFrame()
        box.setObjectName("proj_modal_box")
        box.setStyleSheet(
            f"""
            QFrame#proj_modal_box {{
                background-color: {self.pal['card']};
                border: 1.5px solid {self.pal['brd']};
                border-radius: 14px;
            }}
            QPushButton.modal_opt_btn {{
                background-color: {self.pal['card_alt']};
                color: {self.pal['text']};
                border: 1px solid {self.pal['brd']};
                border-radius: 8px;
                padding: 10px 14px;
                font-size: 9.2pt;
                font-weight: 600;
                text-align: left;
            }}
            QPushButton.modal_opt_btn:hover {{
                background-color: {self.pal['acc']};
                color: #ffffff;
                border-color: {self.pal['acc']};
            }}
            """
        )

        lay = QVBoxLayout(box)
        lay.setContentsMargins(16, 14, 16, 16)
        lay.setSpacing(10)

        hdr = QHBoxLayout()
        lbl_title = QLabel("Buat / Buka Project")
        lbl_title.setStyleSheet(f"font-size: 11pt; font-weight: 700; color: {self.pal['text']};")
        hdr.addWidget(lbl_title, 1)

        btn_x = QPushButton("✕")
        btn_x.setFixedSize(26, 26)
        btn_x.setCursor(Qt.PointingHandCursor)
        btn_x.setStyleSheet(
            f"background: transparent; color: {self.pal['mute']}; border: 1px solid {self.pal['brd']}; border-radius: 6px; font-weight: bold;"
        )
        btn_x.clicked.connect(self.reject)
        hdr.addWidget(btn_x)
        lay.addLayout(hdr)

        lbl_desc = QLabel("Pilih tindakan untuk memulai lembar kerja baru atau membuka file tersimpan:")
        lbl_desc.setStyleSheet(f"font-size: 8.6pt; color: {self.pal['mute']};")
        lbl_desc.setWordWrap(True)
        lay.addWidget(lbl_desc)

        btn_new = QPushButton("  Buat Project Baru (Reset Seluruh Data Kosong)")
        btn_new.setIcon(make_svg_icon("file_plus", self.pal["acc"], 15))
        btn_new.setProperty("class", "modal_opt_btn")
        btn_new.setCursor(Qt.PointingHandCursor)
        btn_new.clicked.connect(lambda: self._choose("new_project"))

        btn_open = QPushButton("  Buka File Project (.json)")
        btn_open.setIcon(make_svg_icon("file_text", self.pal["acc"], 15))
        btn_open.setProperty("class", "modal_opt_btn")
        btn_open.setCursor(Qt.PointingHandCursor)
        btn_open.clicked.connect(lambda: self._choose("open_json"))

        lay.addWidget(btn_new)
        lay.addWidget(btn_open)

        root.addWidget(box)
        self.resize(410, 215)
        if parent is not None:
            top_left = parent.mapToGlobal(QPoint(0, 0))
            self.move(
                top_left.x() + (parent.width() - self.width()) // 2,
                top_left.y() + (parent.height() - self.height()) // 2,
            )

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and event.position().y() <= 48:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and (event.buttons() & Qt.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def _choose(self, action_key: str):
        self.selected_action = action_key
        self.accept()


# ==============================================================================
# MODAL PENGATURAN EXPORT PDF (UKURAN KERTAS & MARGIN STANDAR)
# ==============================================================================
class PdfExportSettingsDialog(QDialog):
    def __init__(self, parent: QWidget, pal: dict | None = None):
        super().__init__(parent)
        self.pal = pal or PALETTES["light"]
        self._drag_offset: QPoint | None = None
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)

        root = QVBoxLayout(self)
        root.setContentsMargins(10, 10, 10, 10)

        box = QFrame()
        box.setObjectName("pdf_modal_box")
        box.setStyleSheet(
            f"""
            QFrame#pdf_modal_box {{
                background-color: {self.pal['card']};
                border: 1.5px solid {self.pal['brd']};
                border-radius: 14px;
            }}
            """
        )

        lay = QVBoxLayout(box)
        lay.setContentsMargins(16, 14, 16, 16)
        lay.setSpacing(10)

        hdr = QHBoxLayout()
        lbl_t = QLabel("Pengaturan Halaman Laporan PDF")
        lbl_t.setStyleSheet(f"font-size: 11pt; font-weight: 700; color: {self.pal['text']};")
        hdr.addWidget(lbl_t, 1)

        btn_x = QPushButton("✕")
        btn_x.setFixedSize(26, 26)
        btn_x.setCursor(Qt.PointingHandCursor)
        btn_x.setStyleSheet(
            f"background: transparent; color: {self.pal['mute']}; border: 1px solid {self.pal['brd']}; border-radius: 6px; font-weight: bold;"
        )
        btn_x.clicked.connect(self.reject)
        hdr.addWidget(btn_x)
        lay.addLayout(hdr)

        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(7)

        self.cb_paper = QComboBox()
        self.cb_paper.addItems(["A4", "F4 / Folio", "Letter", "Legal"])

        self.sp_m_left = QDoubleSpinBox()
        self.sp_m_left.setRange(10.0, 60.0)
        self.sp_m_left.setSuffix(" mm")
        self.sp_m_left.setValue(40.0)

        self.sp_m_top = QDoubleSpinBox()
        self.sp_m_top.setRange(10.0, 60.0)
        self.sp_m_top.setSuffix(" mm")
        self.sp_m_top.setValue(30.0)

        self.sp_m_right = QDoubleSpinBox()
        self.sp_m_right.setRange(10.0, 60.0)
        self.sp_m_right.setSuffix(" mm")
        self.sp_m_right.setValue(30.0)

        self.sp_m_bottom = QDoubleSpinBox()
        self.sp_m_bottom.setRange(10.0, 60.0)
        self.sp_m_bottom.setSuffix(" mm")
        self.sp_m_bottom.setValue(30.0)

        rows = [
            ("Ukuran Kertas", self.cb_paper),
            ("Margin Kiri (Jilid)", self.sp_m_left),
            ("Margin Atas", self.sp_m_top),
            ("Margin Kanan", self.sp_m_right),
            ("Margin Bawah", self.sp_m_bottom),
        ]
        for r_idx, (lbl_str, wid) in enumerate(rows):
            lbl = QLabel(lbl_str)
            lbl.setStyleSheet(f"font-size: 8.6pt; font-weight: 600; color: {self.pal['mute']};")
            grid.addWidget(lbl, r_idx, 0)
            grid.addWidget(wid, r_idx, 1)

        grid.setColumnStretch(0, 4)
        grid.setColumnStretch(1, 5)
        lay.addLayout(grid)

        ftr = QHBoxLayout()
        ftr.setSpacing(8)
        btn_cancel = QPushButton("Batal")
        btn_cancel.setCursor(Qt.PointingHandCursor)
        btn_cancel.setStyleSheet(
            f"background-color: {self.pal['card_alt']}; color: {self.pal['text']}; border: 1px solid {self.pal['brd']}; border-radius: 7px; padding: 7px 12px; font-weight: 600;"
        )
        btn_cancel.clicked.connect(self.reject)

        btn_ok = QPushButton("  Lanjut Simpan PDF")
        btn_ok.setIcon(make_svg_icon("file_text", "#ffffff", 14))
        btn_ok.setCursor(Qt.PointingHandCursor)
        btn_ok.setStyleSheet(
            f"background-color: {self.pal['bad']}; color: #ffffff; border: none; border-radius: 7px; padding: 7px 14px; font-weight: 700;"
        )
        btn_ok.clicked.connect(self.accept)

        ftr.addWidget(btn_cancel, 1)
        ftr.addWidget(btn_ok, 1)
        lay.addLayout(ftr)

        root.addWidget(box)
        self.resize(390, 285)
        if parent is not None:
            top_left = parent.mapToGlobal(QPoint(0, 0))
            self.move(
                top_left.x() + (parent.width() - self.width()) // 2,
                top_left.y() + (parent.height() - self.height()) // 2,
            )

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and event.position().y() <= 48:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and (event.buttons() & Qt.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def get_options(self) -> dict:
        return {
            "paper": self.cb_paper.currentText(),
            "margin_left": self.sp_m_left.value(),
            "margin_top": self.sp_m_top.value(),
            "margin_right": self.sp_m_right.value(),
            "margin_bottom": self.sp_m_bottom.value(),
            "font_size": 12.0,
        }


# ==============================================================================
# MODAL DIALOG INPUT PARAMETER (FLEKSIBEL, BISA DIGESER & RESIZABLE)
# ==============================================================================
class InputParameterModal(QDialog):
    def __init__(self, main_win: "MainWindow", pal: dict):
        super().__init__(main_win)
        self.main_win = main_win
        self.pal = pal
        self._drag_offset: QPoint | None = None
        self._user_moved_or_resized = False

        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self.setMinimumSize(360, 420)

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)

        self.box = QFrame()
        self.box.setObjectName("input_modal_box")

        box_lay = QVBoxLayout(self.box)
        box_lay.setContentsMargins(14, 11, 14, 10)
        box_lay.setSpacing(8)

        # Header Modal (Area Drag untuk menggeser dialog)
        self.hdr_widget = QWidget()
        self.hdr_widget.setCursor(Qt.SizeAllCursor)
        hdr = QHBoxLayout(self.hdr_widget)
        hdr.setContentsMargins(0, 0, 0, 0)
        hdr.setSpacing(8)

        title_col = QVBoxLayout()
        title_col.setSpacing(1)
        self.lbl_t = QLabel("Input Parameter & Desain Tulangan")
        self.lbl_s = QLabel("Seret judul untuk menggeser • Tarik sudut kanan bawah untuk ubah ukuran")
        title_col.addWidget(self.lbl_t)
        title_col.addWidget(self.lbl_s)
        hdr.addLayout(title_col, 1)

        self.btn_close = QPushButton("✕")
        self.btn_close.setObjectName("btn_in_close")
        self.btn_close.setCursor(Qt.PointingHandCursor)
        self.btn_close.setFocusPolicy(Qt.NoFocus)
        self.btn_close.setToolTip("Tutup Form Input")
        self.btn_close.clicked.connect(self.reject)
        hdr.addWidget(self.btn_close)
        box_lay.addWidget(self.hdr_widget)

        # Navigasi Tab Tahap 1 / Tahap 2
        nav = QHBoxLayout()
        nav.setSpacing(6)
        self.btn_tab1 = QPushButton("Tahap 1 • Struktur & Beban")
        self.btn_tab2 = QPushButton("Tahap 2 • Penampang & Tulangan")
        self.btn_tab1.setCursor(Qt.PointingHandCursor)
        self.btn_tab2.setCursor(Qt.PointingHandCursor)
        self.btn_tab1.setFocusPolicy(Qt.NoFocus)
        self.btn_tab2.setFocusPolicy(Qt.NoFocus)
        self.btn_tab1.clicked.connect(lambda: self._switch_tab(0))
        self.btn_tab2.clicked.connect(lambda: self._switch_tab(1))
        nav.addWidget(self.btn_tab1, 1)
        nav.addWidget(self.btn_tab2, 1)
        box_lay.addLayout(nav)

        # Konten Form Tahap 1 & Tahap 2
        self.stack = QStackedWidget()
        self.stack.addWidget(main_win.page_stage1)
        self.stack.addWidget(main_win.page_stage2)
        box_lay.addWidget(self.stack, 1)

        # Footer Tombol Aksi dengan Ikon Vektor Geometris Internal: "Tambahkan" & "Terapkan"
        ftr = QHBoxLayout()
        ftr.setContentsMargins(0, 2, 0, 0)
        ftr.setSpacing(8)

        self.btn_modal_add = ModernButton("Tambahkan", "plus", "success")
        self.btn_modal_add.setMinimumHeight(35)
        self.btn_modal_add.setToolTip("Hitung dan simpan balok ini ke Tabel Rekapitulasi")
        self.btn_modal_add.clicked.connect(self._on_add_or_save_clicked)

        self.btn_done = ModernButton("Terapkan", "check", "primary")
        self.btn_done.setMinimumHeight(35)
        self.btn_done.setToolTip("Hitung dan terapkan parameter ini pada tampilan utama")
        self.btn_done.clicked.connect(self._on_done_clicked)

        self.size_grip = QSizeGrip(self.box)
        self.size_grip.setFixedSize(14, 14)
        self.size_grip.setToolTip("Tarik untuk mengubah ukuran dialog")

        ftr.addWidget(self.btn_modal_add, 1)
        ftr.addWidget(self.btn_done, 1)
        ftr.addWidget(self.size_grip, 0, Qt.AlignBottom | Qt.AlignRight)
        box_lay.addLayout(ftr)

        root.addWidget(self.box)
        self._active_tab = 0
        self.apply_palette(pal)
        self.sync_crud_button_label()
        self._fit_to_parent()

    def _commit_active_input(self):
        fw = QApplication.focusWidget()
        if fw is not None and isinstance(fw, (QDoubleSpinBox, QSpinBox, QLineEdit)):
            if isinstance(fw, (QDoubleSpinBox, QSpinBox)):
                try:
                    fw.interpretText()
                except Exception:
                    pass
            fw.clearFocus()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and event.position().y() <= 56:
            self._drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            self._user_moved_or_resized = True
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._drag_offset is not None and (event.buttons() & Qt.LeftButton):
            self.move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._drag_offset = None
        super().mouseReleaseEvent(event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.isVisible():
            self._user_moved_or_resized = True

    def apply_palette(self, pal: dict):
        self.pal = pal
        self.box.setStyleSheet(
            f"""
            QFrame#input_modal_box {{
                background-color: {pal['card']};
                border: 1.5px solid {pal['brd']};
                border-radius: 14px;
            }}
            QPushButton#btn_in_close {{
                background-color: {pal['card_alt']};
                color: {pal['mute']};
                border: 1px solid {pal['brd']};
                border-radius: 7px;
                font-weight: bold;
                min-width: 28px;
                max-width: 28px;
                min-height: 28px;
                max-height: 28px;
            }}
            QPushButton#btn_in_close:hover {{
                background-color: {pal['bad']};
                color: #ffffff;
                border-color: {pal['bad']};
            }}
            """
        )
        self.lbl_t.setStyleSheet(f"font-size: 10.8pt; font-weight: 800; color: {pal['text']}; background: transparent;")
        self.lbl_s.setStyleSheet(f"font-size: 7.9pt; color: {pal['mute']}; background: transparent;")
        self._refresh_tab_styles()
        self.btn_modal_add.set_palette(pal)
        self.btn_done.set_palette(pal)
        self.sync_crud_button_label()

    def _refresh_tab_styles(self):
        p = self.pal
        for idx, btn in enumerate((self.btn_tab1, self.btn_tab2)):
            if idx == self._active_tab:
                btn.setStyleSheet(
                    f"background-color: {p['acc']}; color: #ffffff; border: none; border-radius: 7px; padding: 7px 10px; font-weight: 700;"
                )
            else:
                btn.setStyleSheet(
                    f"background-color: {p['card_alt']}; color: {p['text']}; border: 1px solid {p['brd']}; border-radius: 7px; padding: 7px 10px; font-weight: 600;"
                )

    def sync_crud_button_label(self):
        if self.main_win.editing_record_idx is not None:
            self.btn_modal_add.setText("Simpan")
            self.btn_modal_add.set_icon_key("save")
            self.btn_modal_add.set_variant("primary")
        else:
            self.btn_modal_add.setText("Tambahkan")
            self.btn_modal_add.set_icon_key("plus")
            self.btn_modal_add.set_variant("success")

    def _on_add_or_save_clicked(self):
        try:
            self._commit_active_input()
            self.main_win._defer_live_preview = False
            res = self.main_win._add_beam_to_table()
            if res is not False:
                self.accept()
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Gagal Menyimpan ke Tabel",
                f"Terjadi kesalahan saat menyimpan data:\n{exc}\n\n{traceback.format_exc()}",
            )

    def _on_done_clicked(self):
        try:
            self._commit_active_input()
            self.main_win._defer_live_preview = False
            ok = self.main_win.activate_and_calculate()
            if ok:
                self.main_win._notify("Parameter balok diterapkan (dialog tetap terbuka)", "success")
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Menerapkan Data", f"Terjadi kesalahan:\n{exc}\n\n{traceback.format_exc()}")

    def _switch_tab(self, idx: int):
        self._active_tab = idx
        self.stack.setCurrentIndex(idx)
        self._refresh_tab_styles()

    def _fit_to_parent(self, force_center: bool = False):
        if self._user_moved_or_resized and not force_center:
            return
        pw = max(480, self.main_win.width())
        ph = max(540, self.main_win.height())
        mw = max(400, min(650, int(pw * 0.84)))
        mh = max(480, min(760, int(ph * 0.86)))
        self.resize(mw, mh)
        top_left = self.main_win.mapToGlobal(QPoint(0, 0))
        self.move(top_left.x() + (pw - mw) // 2, top_left.y() + (ph - mh) // 2)
        if force_center:
            self._user_moved_or_resized = False

    def showEvent(self, event):
        super().showEvent(event)
        self.sync_crud_button_label()
        self._fit_to_parent()


def build_qss(mode: str, p: dict) -> str:
    ic = _get_form_icons(mode, p)
    return f"""
    QMainWindow, QWidget#root {{
        background-color: {p['bg']};
    }}
    QWidget {{
        color: {p['text']};
        font-family: 'Segoe UI', 'Inter', Arial, sans-serif;
        font-size: 8.7pt;
    }}

    QFrame#card, QFrame#toolbar {{
        background-color: {p['card']};
        border: 1px solid {p['brd']};
        border-radius: 10px;
    }}
    QFrame#sub_box {{
        background-color: {p['card_alt']};
        border: 1px solid {p['brd_soft']};
        border-radius: 7px;
    }}
    QFrame#pill_group {{
        background-color: {p['card_alt']};
        border: 1px solid {p['brd_soft']};
        border-radius: 8px;
    }}

    QLabel#title {{ font-size: 11.2pt; font-weight: 800; color: {p['text']}; background: transparent; }}
    QLabel#subtitle {{ font-size: 7.9pt; font-weight: 600; color: {p['mute']}; background: transparent; }}
    QLabel#sec_head {{ font-size: 8.9pt; font-weight: 700; color: {p['text']}; background: transparent; }}
    QLabel#field_lbl {{ font-size: 8.3pt; font-weight: 600; color: {p['mute']}; background: transparent; }}
    QLabel#mute {{ font-size: 7.8pt; color: {p['mute']}; background: transparent; }}
    QLabel#kpi_val {{ font-size: 10.0pt; font-weight: 800; color: {p['text']}; background: transparent; }}

    QDoubleSpinBox, QSpinBox, QComboBox, QLineEdit {{
        background-color: {p['inp']};
        color: {p['text']};
        border: 1px solid {p['brd']};
        border-radius: 7px;
        padding: 2px 8px;
        min-height: 22px;
        font-weight: 600;
        font-size: 8.4pt;
        selection-background-color: {p['acc']};
        selection-color: #ffffff;
    }}
    QDoubleSpinBox:hover, QSpinBox:hover, QComboBox:hover, QLineEdit:hover {{
        background-color: {p['card']};
        border: 1px solid {p['mute']};
    }}
    QDoubleSpinBox:focus, QSpinBox:focus, QComboBox:focus, QLineEdit:focus {{
        background-color: {p['card']};
        border: 1.4px solid {p['acc']};
    }}
    QDoubleSpinBox:disabled, QSpinBox:disabled, QLineEdit:disabled, QComboBox:disabled {{
        background-color: {p['inp_dis']};
        color: {p['mute']};
        border: 1px solid {p['brd_soft']};
    }}

    QDoubleSpinBox::up-button, QSpinBox::up-button {{
        subcontrol-origin: border;
        subcontrol-position: top right;
        width: 18px;
        border: none;
        background: transparent;
    }}
    QDoubleSpinBox::down-button, QSpinBox::down-button {{
        subcontrol-origin: border;
        subcontrol-position: bottom right;
        width: 18px;
        border: none;
        background: transparent;
    }}
    QDoubleSpinBox::up-arrow, QSpinBox::up-arrow {{
        image: url("{ic['chevron_up']}");
        width: 9px; height: 9px;
    }}
    QDoubleSpinBox::down-arrow, QSpinBox::down-arrow {{
        image: url("{ic['chevron_down']}");
        width: 9px; height: 9px;
    }}

    QComboBox {{ padding-right: 20px; }}
    QComboBox::drop-down {{
        subcontrol-origin: border;
        subcontrol-position: top right;
        width: 20px;
        border: none;
        background: transparent;
    }}
    QComboBox::down-arrow {{
        image: url("{ic['chevron_down']}");
        width: 11px; height: 11px;
    }}
    QComboBox QAbstractItemView {{
        background-color: {p['card']};
        color: {p['text']};
        border: 1px solid {p['brd']};
        outline: 0;
        selection-background-color: {p['acc']};
        selection-color: #ffffff;
    }}
    QComboBox QAbstractItemView::item {{
        min-height: 24px;
        padding: 2px 9px;
        color: {p['text']};
        background-color: {p['card']};
    }}
    QComboBox QAbstractItemView::item:selected,
    QComboBox QAbstractItemView::item:hover {{
        background-color: {p['acc']};
        color: #ffffff;
    }}

    QRadioButton, QCheckBox {{
        spacing: 6px;
        font-weight: 600;
        font-size: 8.3pt;
        color: {p['text']};
        background: transparent;
    }}
    QRadioButton::indicator {{
        width: 14px; height: 14px;
        border-radius: 7px;
        border: 1.5px solid {p['mute']};
        background-color: {p['inp']};
    }}
    QRadioButton::indicator:checked {{
        border: 1.5px solid {p['acc']};
        background-color: {p['acc']};
        image: url("{ic['check_white']}");
    }}
    QCheckBox::indicator {{
        width: 14px; height: 14px;
        border-radius: 4px;
        border: 1.5px solid {p['mute']};
        background-color: {p['inp']};
    }}
    QCheckBox::indicator:checked {{
        border: 1.5px solid {p['acc']};
        background-color: {p['acc']};
        image: url("{ic['check_white']}");
    }}

    QTableWidget {{
        background-color: {p['card']};
        alternate-background-color: {p['tbl_alt']};
        color: {p['text']};
        gridline-color: {p['grid']};
        border: 1px solid {p['brd_soft']};
        border-radius: 7px;
        font-size: 8.1pt;
        selection-background-color: {p['acc_soft']};
        selection-color: {p['text']};
    }}
    QHeaderView::section {{
        background-color: {p['card_alt']};
        color: {p['mute']};
        font-weight: 700;
        border: none;
        border-bottom: 1px solid {p['brd']};
        padding: 3px 5px;
        font-size: 7.8pt;
    }}

    QScrollArea, QScrollArea > QWidget > QWidget {{
        background-color: transparent;
        border: none;
    }}
    QScrollBar:vertical {{
        width: 6px;
        background: transparent;
    }}
    QScrollBar::handle:vertical {{
        background: {p['brd']};
        border-radius: 3px;
        min-height: 24px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {p['acc']};
    }}
    QScrollBar:horizontal {{
        height: 6px;
        background: transparent;
    }}
    QScrollBar::handle:horizontal {{
        background: {p['brd']};
        border-radius: 3px;
        min-width: 24px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background: {p['acc']};
    }}
    QScrollBar::add-line, QScrollBar::sub-line,
    QScrollBar::add-page, QScrollBar::sub-page {{
        background: none;
        border: none;
        width: 0px;
        height: 0px;
    }}

    QTextBrowser#report_view {{
        background-color: transparent;
        border: none;
        color: {p['text']};
        padding: 0px;
        margin: 0px;
    }}
    QProgressBar {{
        background-color: {p['card_alt']};
        color: {p['text']};
        border: 1px solid {p['brd_soft']};
        border-radius: 5px;
        min-height: 15px;
        text-align: center;
        font-size: 7.4pt;
        font-weight: 700;
    }}
    QToolTip {{
        background-color: #0f172a;
        color: #f8fafc;
        border: 1px solid #334155;
        border-radius: 6px;
        padding: 4px 8px;
        font-family: "Segoe UI", sans-serif;
        font-size: 8pt;
    }}
    """


# ==============================================================================
# TOAST NOTIFICATION DENGAN SMOOTH MOTION GRAPHIC & NON-BLOCKING MOUSE
# ==============================================================================
class ToastNotification(QFrame):
    """
    Notifikasi Toast Modern (60 FPS QPainter):
    - Hierarki tipografi 3 tingkat: Kicker Status -> Judul Utama -> Deskripsi Detail
    - Lencana ikon berlapis + bilah aksen vertikal + progress bar hitung mundur
    - Auto-pause saat kursor hover + tombol aksi langsung (Buka CSV / Buka PDF)
    """

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("toast_popup")
        self.setMouseTracking(True)
        self._action_path: str = ""
        self._alpha: float = 0.0
        self._progress: float = 1.0
        self._is_closing: bool = False

        self._bg_color = QColor("#ffffff")
        self._border_color = QColor("#cbd5e1")
        self._accent_color = QColor("#2563eb")
        self._badge_bg = QColor("#dbeafe")
        self._text_color = QColor("#0f172a")
        self._sub_color = QColor("#475569")

        lay = QHBoxLayout(self)
        lay.setContentsMargins(14, 10, 10, 14)
        lay.setSpacing(11)

        self.badge_lbl = QLabel("✓")
        self.badge_lbl.setFixedSize(30, 30)
        self.badge_lbl.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.badge_lbl, 0, Qt.AlignVCenter)

        text_col = QVBoxLayout()
        text_col.setContentsMargins(0, 0, 0, 0)
        text_col.setSpacing(2)

        top_meta = QHBoxLayout()
        top_meta.setContentsMargins(0, 0, 0, 0)
        top_meta.setSpacing(6)

        self.lbl_kicker = QLabel("SISTEM STRUKTUR")
        self.lbl_time = QLabel("Baru saja")
        top_meta.addWidget(self.lbl_kicker)
        top_meta.addStretch(1)
        top_meta.addWidget(self.lbl_time)

        self.lbl_title = QLabel("Operasi Berhasil")
        self.lbl = QLabel("")
        self.lbl.setWordWrap(True)

        text_col.addLayout(top_meta)
        text_col.addWidget(self.lbl_title)
        text_col.addWidget(self.lbl)
        lay.addLayout(text_col, 1)

        self.btn_action = QPushButton("Buka File")
        self.btn_action.setCursor(Qt.PointingHandCursor)
        self.btn_action.setFocusPolicy(Qt.NoFocus)
        self.btn_action.setFixedHeight(28)
        self.btn_action.hide()
        self.btn_action.clicked.connect(self._on_action_clicked)
        lay.addWidget(self.btn_action, 0, Qt.AlignVCenter)

        self.btn_close = QPushButton("✕")
        self.btn_close.setCursor(Qt.PointingHandCursor)
        self.btn_close.setFocusPolicy(Qt.NoFocus)
        self.btn_close.setFixedSize(22, 22)
        self.btn_close.setToolTip("Tutup notifikasi")
        self.btn_close.clicked.connect(self._start_close)
        lay.addWidget(self.btn_close, 0, Qt.AlignTop)

        self._anim_pos = QPropertyAnimation(self, b"pos", self)
        self._anim_alpha = QVariantAnimation(self)
        self._anim_alpha.valueChanged.connect(self._on_alpha_changed)
        self._anim_alpha.finished.connect(self._on_alpha_finished)

        self._anim_progress = QVariantAnimation(self)
        self._anim_progress.setEasingCurve(QEasingCurve.Linear)
        self._anim_progress.valueChanged.connect(self._on_progress_changed)
        self._anim_progress.finished.connect(self._start_close)

        self.hide()

    def _on_alpha_changed(self, val):
        self._alpha = float(val)
        self.update()

    def _on_alpha_finished(self):
        if self._is_closing and self._alpha <= 0.01:
            self._is_closing = False
            self.hide()

    def _on_progress_changed(self, val):
        self._progress = float(val)
        self.update()

    def enterEvent(self, event):
        if self._anim_progress.state() == QVariantAnimation.Running:
            self._anim_progress.pause()
        self.lbl_time.setText("Dijeda")
        super().enterEvent(event)

    def leaveEvent(self, event):
        if not self._is_closing and self._anim_progress.state() == QVariantAnimation.Paused:
            self._anim_progress.resume()
        self.lbl_time.setText("Aktif")
        super().leaveEvent(event)

    def _on_action_clicked(self):
        if self._action_path:
            QDesktopServices.openUrl(QUrl.fromLocalFile(self._action_path))
        self._start_close()

    def paintEvent(self, _):
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)
        qp.setOpacity(max(0.0, min(1.0, self._alpha)))

        rect = QRectF(self.rect()).adjusted(1.0, 1.0, -1.0, -1.0)

        qp.setPen(QPen(self._border_color, 1.3))
        qp.setBrush(QBrush(self._bg_color))
        qp.drawRoundedRect(rect, 12.0, 12.0)

        # Bilah aksen kiri
        accent_bar = QRectF(rect.left() + 4.5, rect.top() + 9.0, 3.5, rect.height() - 21.0)
        qp.setPen(Qt.NoPen)
        qp.setBrush(QBrush(self._accent_color))
        qp.drawRoundedRect(accent_bar, 1.75, 1.75)

        # Progress bar hitung mundur di bawah
        bar_margin = 12.0
        track_w = max(10.0, rect.width() - 2.0 * bar_margin)
        track_y = rect.bottom() - 4.8
        track_bg = QColor(self._accent_color)
        track_bg.setAlpha(40)
        qp.setBrush(QBrush(track_bg))
        qp.drawRoundedRect(QRectF(rect.left() + bar_margin, track_y, track_w, 2.8), 1.4, 1.4)

        fill_w = max(0.0, track_w * max(0.0, min(1.0, self._progress)))
        if fill_w > 0.5:
            qp.setBrush(QBrush(self._accent_color))
            qp.drawRoundedRect(QRectF(rect.left() + bar_margin, track_y, fill_w, 2.8), 1.4, 1.4)

    def show_message(
        self,
        text: str,
        kind: str = "info",
        dark: bool = False,
        action_label: str = "",
        action_path: str = "",
        duration_ms: int = 6500,
    ):
        self._anim_pos.stop()
        self._anim_alpha.stop()
        self._anim_progress.stop()
        self._is_closing = False
        self._progress = 1.0

        self._action_path = action_path or ""
        if action_label and self._action_path:
            self.btn_action.setText(action_label)
            self.btn_action.show()
        else:
            self.btn_action.hide()

        themes = {
            "success": ("SUKSES", "Proses Berhasil", "✓", "#10b981", "#d1fae5" if not dark else "#064e3b"),
            "warning": ("PERHATIAN", "Perlu Pemeriksaan", "!", "#f59e0b", "#fef3c7" if not dark else "#451a03"),
            "danger":  ("KESALAHAN", "Tindakan Gagal", "✕", "#ef4444", "#fee2e2" if not dark else "#450a0a"),
            "info":    ("INFORMASI", "Pembaruan Sistem", "i", "#3b82f6", "#dbeafe" if not dark else "#172554"),
        }
        kicker_txt, title_txt, glyph, acc_hex, badge_hex = themes.get(kind, themes["info"])

        self._accent_color = QColor(acc_hex)
        self._badge_bg = QColor(badge_hex)
        if dark:
            self._bg_color = QColor("#111827")
            self._border_color = QColor("#2a3b55")
            self._text_color = QColor("#f8fafc")
            self._sub_color = QColor("#94a3b8")
        else:
            self._bg_color = QColor("#ffffff")
            self._border_color = QColor("#cbd5e1")
            self._text_color = QColor("#0f172a")
            self._sub_color = QColor("#475569")

        # Tingkat 1: Kicker & Timestamp (9.5px bold uppercase)
        self.lbl_kicker.setText(kicker_txt)
        self.lbl_kicker.setStyleSheet(
            f"color: {acc_hex}; font-weight: 800; font-size: 9.5px; letter-spacing: 0.7px; border: none; background: transparent;"
        )
        self.lbl_time.setText("Baru saja")
        self.lbl_time.setStyleSheet(
            f"color: {self._sub_color.name()}; font-weight: 600; font-size: 9.5px; border: none; background: transparent;"
        )

        # Tingkat 2: Judul Utama (12.5px bold kontras tinggi)
        self.lbl_title.setText(title_txt)
        self.lbl_title.setStyleSheet(
            f"color: {self._text_color.name()}; font-weight: 700; font-size: 12.5px; border: none; background: transparent;"
        )

        # Tingkat 3: Deskripsi Detail (11.2px regular-medium)
        self.lbl.setText(text)
        self.lbl.setStyleSheet(
            f"color: {self._sub_color.name()}; font-weight: 500; font-size: 11.2px; border: none; background: transparent;"
        )

        self.badge_lbl.setText(glyph)
        self.badge_lbl.setStyleSheet(
            f"background-color: {badge_hex}; color: {acc_hex}; border-radius: 15px; "
            f"font-weight: 800; font-size: 12px; border: none;"
        )
        self.btn_action.setStyleSheet(
            f"QPushButton {{ background-color: {acc_hex}; color: #ffffff; border: none; "
            f"border-radius: 7px; padding: 4px 12px; font-weight: 700; font-size: 11px; }}"
            f"QPushButton:hover {{ background-color: {QColor(acc_hex).darker(112).name()}; }}"
        )
        self.btn_close.setStyleSheet(
            f"QPushButton {{ background: transparent; color: {self._sub_color.name()}; border: none; "
            f"border-radius: 6px; font-weight: 700; font-size: 11px; }}"
            f"QPushButton:hover {{ background-color: {badge_hex}; color: {acc_hex}; }}"
        )

        pw = self.parentWidget().width() if self.parentWidget() else 900
        ph = self.parentWidget().height() if self.parentWidget() else 600
        target_w = min(max(370, self.sizeHint().width() + 28), max(390, pw - 36))
        self.setFixedWidth(target_w)
        self.adjustSize()

        end_x = max(16, pw - self.width() - 18)
        end_y = max(16, ph - self.height() - 18)
        start_x = end_x + 48

        self.move(start_x, end_y)
        self._alpha = 0.0
        self.show()
        self.raise_()

        self._anim_pos.setDuration(440)
        self._anim_pos.setEasingCurve(QEasingCurve.OutBack)
        self._anim_pos.setStartValue(QPoint(start_x, end_y))
        self._anim_pos.setEndValue(QPoint(end_x, end_y))

        self._anim_alpha.setDuration(320)
        self._anim_alpha.setEasingCurve(QEasingCurve.OutCubic)
        self._anim_alpha.setStartValue(0.0)
        self._anim_alpha.setEndValue(1.0)

        hold_ms = max(duration_ms, 9500) if self._action_path else max(duration_ms, 6500)
        self._anim_progress.setDuration(hold_ms)
        self._anim_progress.setStartValue(1.0)
        self._anim_progress.setEndValue(0.0)

        self._anim_pos.start()
        self._anim_alpha.start()
        self._anim_progress.start()

    def _start_close(self):
        if self._is_closing or not self.isVisible():
            return
        self._is_closing = True
        self._anim_progress.stop()
        self._anim_pos.stop()
        self._anim_alpha.stop()

        cur_pos = self.pos()
        self._anim_pos.setDuration(320)
        self._anim_pos.setEasingCurve(QEasingCurve.InCubic)
        self._anim_pos.setStartValue(cur_pos)
        self._anim_pos.setEndValue(QPoint(cur_pos.x() + 42, cur_pos.y()))

        self._anim_alpha.setDuration(300)
        self._anim_alpha.setEasingCurve(QEasingCurve.InCubic)
        self._anim_alpha.setStartValue(self._alpha)
        self._anim_alpha.setEndValue(0.0)

        self._anim_pos.start()
        self._anim_alpha.start()

    def reposition(self):
        if not self.isVisible() or not self.parentWidget():
            return
        pw = self.parentWidget().width()
        ph = self.parentWidget().height()
        self.move(max(16, pw - self.width() - 18), max(16, ph - self.height() - 18))
        

# ==============================================================================
# FLOW LAYOUT OTOMATIS (RINGAN & ADAPTIF)
# ==============================================================================
class FlowLayout(QLayout):
    def __init__(self, parent=None, margin=0, h_spacing=5, v_spacing=4):
        super().__init__(parent)
        self.setContentsMargins(margin, margin, margin, margin)
        self._h_space = h_spacing
        self._v_space = v_spacing
        self._items = []

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, index):
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index):
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientations(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._do_layout(QRect(0, 0, width, 0), test_only=True)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._do_layout(rect, test_only=False)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        m = self.contentsMargins()
        size += QSize(m.left() + m.right(), m.top() + m.bottom())
        return size

    def _do_layout(self, rect, test_only):
        m = self.contentsMargins()
        eff = rect.adjusted(m.left(), m.top(), -m.right(), -m.bottom())
        x, y, line_h = eff.x(), eff.y(), 0

        for item in self._items:
            wid = item.widget()
            if wid and not wid.isVisible():
                continue
            sz = item.sizeHint()
            next_x = x + sz.width() + self._h_space
            if next_x - self._h_space > eff.right() and line_h > 0:
                x = eff.x()
                y += line_h + self._v_space
                next_x = x + sz.width() + self._h_space
                line_h = 0
            if not test_only:
                item.setGeometry(QRect(QPoint(x, y), sz))
            x = next_x
            line_h = max(line_h, sz.height())

        return y + line_h - rect.y() + m.bottom()


# ==============================================================================
# WIDGET DIAGRAM GAYA DALAM INTERAKTIF (TEROPTIMASI & RINGAN)
# ==============================================================================
class InteractiveDiagramWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.res: AnalisaStruktur | None = None
        self.design_res: dict = {}
        self.has_data: bool = False
        self.pal = PALETTES["light"]
        self.hover_x: float | None = None
        self.hover_pos: QPointF | None = None
        self.setMouseTracking(True)
        self.setMinimumSize(280, 290)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_data(self, res: AnalisaStruktur | None, design_res: dict, pal: dict, has_data: bool = True):
        self.res = res
        self.design_res = design_res or {}
        self.pal = pal
        self.has_data = bool(has_data)
        self.update()

    def set_palette(self, pal: dict):
        self.pal = pal
        self.update()

    def leaveEvent(self, _):
        if self.hover_x is not None:
            self.hover_x = None
            self.hover_pos = None
            self.update()

    def mouseMoveEvent(self, event):
        if not self.has_data or self.res is None or getattr(self.res, "L_total", 0) <= 0:
            return
        pad_l, pad_r = 46, 14
        plot_w = max(10, self.width() - pad_l - pad_r)
        pos = event.position()
        px = pos.x()
        if pad_l <= px <= pad_l + plot_w:
            self.hover_x = ((px - pad_l) / plot_w) * self.res.L_total
            self.hover_pos = pos
        else:
            self.hover_x = None
            self.hover_pos = None
        self.update()

    def _draw_pill_tag(self, qp: QPainter, cx: float, top_y: float, text: str, bg: QColor, fg: QColor):
        fm = qp.fontMetrics()
        tw = fm.horizontalAdvance(text) + 10
        th = fm.height() + 2
        rx = max(4.0, min(cx - tw / 2.0, self.width() - tw - 4.0))
        rect = QRectF(rx, top_y, tw, th)
        qp.setPen(Qt.NoPen)
        qp.setBrush(QBrush(bg))
        qp.drawRoundedRect(rect, 5.0, 5.0)
        qp.setPen(fg)
        qp.drawText(rect, Qt.AlignCenter, text)

    def _fill_signed_regions(
        self,
        qp: QPainter,
        xs: np.ndarray,
        ys: np.ndarray,
        x_to_px,
        val_to_py,
        y_top: float,
        y_bot: float,
        y_zero: float,
        pos_col: QColor,
        neg_col: QColor,
    ):
        step = max(1, len(xs) // 180)
        xs_s = xs[::step]
        ys_s = ys[::step]

        pos_vals = np.maximum(ys_s, 0.0)
        if float(np.max(pos_vals)) > 1e-6:
            poly_p = QPolygonF([QPointF(x_to_px(xs_s[0]), y_zero)])
            for xv, yv in zip(xs_s, pos_vals):
                poly_p.append(QPointF(x_to_px(xv), val_to_py(yv)))
            poly_p.append(QPointF(x_to_px(xs_s[-1]), y_zero))

            g_pos = QLinearGradient(0, y_top, 0, y_zero)
            c1, c2 = QColor(pos_col), QColor(pos_col)
            c1.setAlpha(105)
            c2.setAlpha(18)
            g_pos.setColorAt(0.0, c1)
            g_pos.setColorAt(1.0, c2)
            qp.setPen(Qt.NoPen)
            qp.setBrush(QBrush(g_pos))
            qp.drawPolygon(poly_p)

        neg_vals = np.minimum(ys_s, 0.0)
        if float(np.min(neg_vals)) < -1e-6:
            poly_n = QPolygonF([QPointF(x_to_px(xs_s[0]), y_zero)])
            for xv, yv in zip(xs_s, neg_vals):
                poly_n.append(QPointF(x_to_px(xv), val_to_py(yv)))
            poly_n.append(QPointF(x_to_px(xs_s[-1]), y_zero))

            g_neg = QLinearGradient(0, y_zero, 0, y_bot)
            c1, c2 = QColor(neg_col), QColor(neg_col)
            c1.setAlpha(18)
            c2.setAlpha(105)
            g_neg.setColorAt(0.0, c1)
            g_neg.setColorAt(1.0, c2)
            qp.setPen(Qt.NoPen)
            qp.setBrush(QBrush(g_neg))
            qp.drawPolygon(poly_n)

    def paintEvent(self, _):
        p = self.pal
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)
        W, H = self.width(), self.height()
        qp.fillRect(0, 0, W, H, QColor(p["card"]))

        if not self.has_data or self.res is None or len(getattr(self.res, "x", [])) == 0:
            qp.setPen(QPen(QColor(p["brd"]), 1.2, Qt.DashLine))
            qp.drawRoundedRect(QRectF(14, 14, W - 28, H - 28), 10, 10)
            qp.setPen(QColor(p["mute"]))
            qp.setFont(QFont("Segoe UI", 9.0, QFont.Bold))
            qp.drawText(
                QRectF(20, 20, W - 40, H - 40),
                Qt.AlignCenter | Qt.TextWordWrap,
                "Diagram Gaya-Gaya Dalam (NFD, SFD, BMD) & Kapasitas\nKlik tombol 'Input' pada tabel rekapitulasi untuk memulai.",
            )
            return

        res = self.res
        dr = self.design_res
        L_tot = max(float(getattr(res, "L_total", 1.0)), 1e-6)
        pad_l, pad_r = 46, 14
        plot_w = max(20.0, W - pad_l - pad_r)
        x_to_px = lambda xv: pad_l + (xv / L_tot) * plot_w
        xa_px = x_to_px(float(getattr(res, "a1", 0.0)))
        xb_px = x_to_px(float(getattr(res, "a1", 0.0)) + float(getattr(res, "L", L_tot)))
        xp_px = x_to_px(float(getattr(res, "a1", 0.0)) + float(getattr(res, "L", L_tot)) / 2.0)

        beam_y = 40.0
        wq_val = float(getattr(res, "wq", 0.0))
        q_dist = getattr(res, "q_dist", None)
        q_arr = q_dist if (q_dist is not None and len(q_dist) == len(res.x)) else np.full_like(res.x, wq_val)
        q_max_vis = max(float(np.max(q_arr)), 1e-3)
        step_q = max(1, len(res.x) // 110)
        xq_sub = res.x[::step_q]
        qq_sub = q_arr[::step_q]

        env_poly = QPolygonF([QPointF(x_to_px(xq_sub[0]), beam_y - 3)])
        for xv, qv in zip(xq_sub, qq_sub):
            env_poly.append(QPointF(x_to_px(xv), beam_y - 3 - (4.0 + (qv / q_max_vis) * 14.0)))
        env_poly.append(QPointF(x_to_px(xq_sub[-1]), beam_y - 3))

        qp.setPen(QPen(QColor("#0284c7"), 1.2))
        qp.setBrush(QBrush(QColor(2, 132, 199, 36)))
        qp.drawPolygon(env_poly)

        qp.setFont(QFont("Segoe UI", 7.2, QFont.Bold))
        qp.setPen(QColor("#0284c7"))
        u_terp = getattr(res, "u_terpilih", "U2")
        b_amp = getattr(res, "bentuk_amplop", "Trapesium")
        qp.drawText(
            QRectF(pad_l, beam_y - 32, plot_w, 13),
            Qt.AlignLeft,
            f"Kombinasi {u_terp} • {b_amp} • q_maks={wq_val:.2f} kN/m",
        )

        wp_val = float(getattr(res, "wp", 0.0))
        if wp_val > 0:
            qp.setPen(QPen(QColor("#dc2626"), 2.0))
            qp.drawLine(QPointF(xp_px, beam_y - 30), QPointF(xp_px, beam_y - 4))
            qp.drawLine(QPointF(xp_px, beam_y - 4), QPointF(xp_px - 3.5, beam_y - 9.5))
            qp.drawLine(QPointF(xp_px, beam_y - 4), QPointF(xp_px + 3.5, beam_y - 9.5))
            self._draw_pill_tag(qp, xp_px + 34, beam_y - 30, f"P={wp_val:.1f}kN", QColor("#dc2626"), QColor("#ffffff"))

        qp.setPen(QPen(QColor(p["text"]), 3.2, Qt.SolidLine, Qt.RoundCap))
        qp.drawLine(QPointF(pad_l, beam_y), QPointF(pad_l + plot_w, beam_y))

        va_val = float(getattr(res, "va", 0.0))
        vb_val = float(getattr(res, "vb", 0.0))
        qp.setPen(QPen(QColor("#059669"), 1.3))
        qp.setBrush(QBrush(QColor("#10b981")))
        qp.drawPolygon(QPolygonF([QPointF(xa_px, beam_y + 2), QPointF(xa_px - 5.5, beam_y + 10.5), QPointF(xa_px + 5.5, beam_y + 10.5)]))
        qp.setFont(QFont("Segoe UI", 6.8, QFont.Bold))
        qp.drawText(QPointF(max(4.0, xa_px - 22), beam_y + 19), f"VA={va_val:.1f}")

        qp.setPen(QPen(QColor("#d97706"), 1.3))
        qp.setBrush(QBrush(QColor("#f59e0b")))
        qp.drawPolygon(QPolygonF([QPointF(xb_px, beam_y + 2), QPointF(xb_px - 5.5, beam_y + 7.5), QPointF(xb_px + 5.5, beam_y + 7.5)]))
        qp.drawEllipse(QPointF(xb_px - 3, beam_y + 10), 1.9, 1.9)
        qp.drawEllipse(QPointF(xb_px + 3, beam_y + 10), 1.9, 1.9)
        qp.drawText(QPointF(min(W - 54.0, xb_px - 22), beam_y + 19), f"VB={vb_val:.1f}")

        top_start = 68.0
        gap = 14.0
        bot_pad = 15.0
        sub_h = max(26.0, (H - top_start - bot_pad - 2 * gap) / 3.0)

        phi_pn = float(dr.get("phiPn", 0.0))
        phi_vn = float(dr.get("phiVn", 0.0))
        phi_mn_pos = float(dr.get("phiMn", 0.0))
        phi_mn_neg = float(dr.get("phiMn_neg", phi_mn_pos))

        n_arr = getattr(res, "N", np.zeros_like(res.x))
        v_arr = getattr(res, "V", np.zeros_like(res.x))
        m_arr = getattr(res, "M", np.zeros_like(res.x))

        tracks = [
            ("NFD • Gaya Normal (kN)", n_arr, QColor("#7c3aed"), QColor("#8b5cf6"), QColor("#a855f7"), phi_pn, -phi_pn, f"±φPn={phi_pn:.0f}kN"),
            ("SFD • Gaya Geser (kN)", v_arr, QColor("#2563eb"), QColor("#0284c7"), QColor("#f59e0b"), phi_vn, -phi_vn, f"±φVn={phi_vn:.1f}kN"),
            ("BMD • Momen Lentur (kN.m)", m_arr, QColor("#e11d48"), QColor("#059669"), QColor("#e11d48"), phi_mn_pos, -phi_mn_neg, f"+φMn={phi_mn_pos:.1f} / -φMn={phi_mn_neg:.1f}"),
        ]

        for idx, (title, arr, line_col, pos_shade, neg_shade, cap_pos, cap_neg, cap_txt) in enumerate(tracks):
            y_top = top_start + idx * (sub_h + gap)
            y_bot = y_top + sub_h

            qp.setPen(QPen(QColor(p["brd_soft"]), 1.0))
            qp.setBrush(QBrush(QColor(p["card_alt"])))
            qp.drawRoundedRect(QRectF(pad_l, y_top, plot_w, sub_h), 7, 7)

            qp.setPen(QColor(p["mute"]))
            qp.setFont(QFont("Segoe UI", 7.1, QFont.Bold))
            qp.drawText(QRectF(pad_l + 4, y_top - 12, plot_w * 0.55, 12), Qt.AlignLeft, title)

            if cap_pos > 0:
                qp.setPen(QColor(p["ok"]))
                qp.drawText(QRectF(pad_l + plot_w * 0.45, y_top - 12, plot_w * 0.55 - 2, 12), Qt.AlignRight, cap_txt)

            vmax, vmin = float(np.max(arr)), float(np.min(arr))
            y_lim = max(abs(vmax), abs(vmin), abs(cap_pos) * 0.55, 1.0) * 1.25
            val_to_py = lambda v: y_top + sub_h / 2.0 - (v / y_lim) * (sub_h * 0.43)
            y_zero = val_to_py(0.0)

            self._fill_signed_regions(qp, res.x, arr, x_to_px, val_to_py, y_top, y_bot, y_zero, pos_shade, neg_shade)

            qp.setPen(QPen(QColor(p["brd"]), 1.0))
            qp.drawLine(QPointF(pad_l, y_zero), QPointF(pad_l + plot_w, y_zero))

            qp.setPen(QPen(QColor(p["ok"]), 1.25, Qt.DashLine))
            if 0 < cap_pos <= y_lim:
                yc_p = val_to_py(cap_pos)
                qp.drawLine(QPointF(pad_l, yc_p), QPointF(pad_l + plot_w, yc_p))
            if -y_lim <= cap_neg < 0:
                yc_n = val_to_py(cap_neg)
                qp.drawLine(QPointF(pad_l, yc_n), QPointF(pad_l + plot_w, yc_n))

            step = max(1, len(res.x) // 220)
            xs_sub, ys_sub = res.x[::step], arr[::step]
            poly_line = QPolygonF([QPointF(x_to_px(xv), val_to_py(yv)) for xv, yv in zip(xs_sub, ys_sub)])

            qp.setPen(QPen(line_col, 2.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            qp.setBrush(Qt.NoBrush)
            qp.drawPolyline(poly_line)

            qp.setPen(QColor(p["mute"]))
            qp.setFont(QFont("Segoe UI", 6.5))
            qp.drawText(QRectF(2, y_top - 1, pad_l - 6, 12), Qt.AlignRight, f"{y_lim:.0f}")
            qp.drawText(QRectF(2, y_zero - 6, pad_l - 6, 12), Qt.AlignRight, "0")
            qp.drawText(QRectF(2, y_bot - 11, pad_l - 6, 12), Qt.AlignRight, f"{-y_lim:.0f}")

            qp.setFont(QFont("Segoe UI", 6.5, QFont.Bold))
            if idx == 0:
                n_label = f"Nu={vmin:.1f}kN" if abs(vmin) > 0.05 else "Nu=0.0kN"
                self._draw_pill_tag(qp, pad_l + plot_w * 0.5, val_to_py(vmin) + 2, n_label, neg_shade, QColor("#ffffff"))
            elif idx == 1:
                idx_max, idx_min = int(np.argmax(arr)), int(np.argmin(arr))
                self._draw_pill_tag(qp, x_to_px(res.x[idx_max]), val_to_py(vmax) - 15, f"+{vmax:.1f}kN", pos_shade, QColor("#ffffff"))
                self._draw_pill_tag(qp, x_to_px(res.x[idx_min]), val_to_py(vmin) + 2, f"{vmin:.1f}kN", neg_shade, QColor("#ffffff"))
            elif idx == 2:
                idx_max, idx_min = int(np.argmax(arr)), int(np.argmin(arr))
                self._draw_pill_tag(qp, x_to_px(res.x[idx_max]), val_to_py(vmax) - 15, f"M+={vmax:.1f}", pos_shade, QColor("#ffffff"))
                if vmin < -0.5:
                    self._draw_pill_tag(qp, x_to_px(res.x[idx_min]), val_to_py(vmin) + 2, f"M-={vmin:.1f}", neg_shade, QColor("#ffffff"))

            if self.hover_x is not None:
                hx_px = x_to_px(self.hover_x)
                v_interp = float(np.interp(self.hover_x, res.x, arr))
                hy_px = val_to_py(v_interp)
                qp.setPen(QPen(QColor(p["text"]), 1.0, Qt.DotLine))
                qp.drawLine(QPointF(hx_px, y_top), QPointF(hx_px, y_bot))

                qp.setPen(QPen(QColor("#ffffff"), 1.3))
                qp.setBrush(line_col)
                qp.drawEllipse(QPointF(hx_px, hy_px), 3.6, 3.6)

        y_x = top_start + 3 * sub_h + 2 * gap + 1
        qp.setPen(QColor(p["mute"]))
        qp.setFont(QFont("Segoe UI", 6.9))
        qp.drawText(QPointF(pad_l, y_x + 10), "0m")
        qp.drawText(QPointF(xa_px - 8, y_x + 10), "A")
        qp.drawText(QPointF(xb_px - 8, y_x + 10), "B")
        qp.drawText(QPointF(pad_l + plot_w - 26, y_x + 10), f"{L_tot:.1f}m")

        if self.hover_x is not None and self.hover_pos is not None:
            nv = float(np.interp(self.hover_x, res.x, n_arr))
            vv = float(np.interp(self.hover_x, res.x, v_arr))
            mv = float(np.interp(self.hover_x, res.x, m_arr))

            box_w, box_h = 152.0, 62.0
            cx = self.hover_pos.x()
            cy = self.hover_pos.y()

            tx = cx + 14.0 if (cx + 14.0 + box_w <= W - 6.0) else (cx - box_w - 14.0)
            ty = max(6.0, min(cy - box_h / 2.0, H - box_h - 6.0))
            tx = max(pad_l, min(tx, W - box_w - 6.0))

            tip_rect = QRectF(tx, ty, box_w, box_h)
            card_bg = QColor(p["card"])
            card_bg.setAlpha(245)
            qp.setPen(QPen(QColor(p["acc"]), 1.2))
            qp.setBrush(QBrush(card_bg))
            qp.drawRoundedRect(tip_rect, 8, 8)

            qp.setFont(QFont("Segoe UI", 7.1, QFont.Bold))
            qp.setPen(QColor(p["text"]))
            qp.drawText(QRectF(tx + 9, ty + 4, box_w - 18, 14), Qt.AlignLeft, f"Posisi x = {self.hover_x:.2f} m")
            qp.setPen(QColor("#8b5cf6"))
            qp.drawText(QRectF(tx + 9, ty + 18, box_w - 18, 14), Qt.AlignLeft, f"N = {nv:.2f} kN (φPn={phi_pn:.0f})")
            qp.setPen(QColor("#2563eb"))
            qp.drawText(QRectF(tx + 9, ty + 32, box_w - 18, 14), Qt.AlignLeft, f"V = {vv:.2f} kN (φVn={phi_vn:.1f})")
            qp.setPen(QColor("#e11d48"))
            qp.drawText(QRectF(tx + 9, ty + 46, box_w - 18, 14), Qt.AlignLeft, f"M = {mv:.2f} kNm (φMn={phi_mn_pos:.1f})")


# ==============================================================================
# WIDGET PENAMPANG MELINTANG MODERN
# ==============================================================================
class SectionCrossView(QWidget):
    def __init__(self, zone: str = "lapangan"):
        super().__init__()
        self.zone = zone
        self.inp = DesignInput()
        self.res = {}
        self.has_data = False
        self.pal = PALETTES["light"]
        self.setMinimumSize(150, 165)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def update_data(self, inp: DesignInput, res: dict, pal: dict, has_data: bool = True):
        self.inp, self.res, self.pal, self.has_data = inp, res or {}, pal, bool(has_data)
        self.update()

    def _draw_dim_line_h(self, qp: QPainter, x1: float, x2: float, y: float, label: str, col: QColor):
        qp.setPen(QPen(col, 1.0))
        qp.drawLine(QPointF(x1, y), QPointF(x2, y))
        qp.drawLine(QPointF(x1, y - 3.5), QPointF(x1, y + 3.5))
        qp.drawLine(QPointF(x2, y - 3.5), QPointF(x2, y + 3.5))
        qp.setFont(QFont("Segoe UI", 7.0, QFont.Bold))
        qp.drawText(QRectF(x1, y + 2, x2 - x1, 13), Qt.AlignCenter, label)

    def _draw_dim_line_v(self, qp: QPainter, x: float, y1: float, y2: float, label: str, col: QColor):
        qp.setPen(QPen(col, 1.0))
        qp.drawLine(QPointF(x, y1), QPointF(x, y2))
        qp.drawLine(QPointF(x - 3.5, y1), QPointF(x + 3.5, y1))
        qp.drawLine(QPointF(x - 3.5, y2), QPointF(x + 3.5, y2))
        qp.save()
        qp.translate(x - 9, (y1 + y2) / 2.0)
        qp.rotate(-90)
        qp.setFont(QFont("Segoe UI", 7.0, QFont.Bold))
        qp.drawText(QRectF(-50, -7, 100, 13), Qt.AlignCenter, label)
        qp.restore()

    def paintEvent(self, _):
        i, r, p = self.inp, self.res, self.pal
        qp = QPainter(self)
        qp.setRenderHint(QPainter.Antialiasing)
        W, H = self.width(), self.height()
        qp.fillRect(0, 0, W, H, QColor(p["card"]))

        if not self.has_data:
            qp.setPen(QPen(QColor(p["brd"]), 1.1, Qt.DashLine))
            qp.drawRoundedRect(QRectF(8, 8, W - 16, H - 16), 8, 8)
            qp.setPen(QColor(p["mute"]))
            qp.setFont(QFont("Segoe UI", 8.0, QFont.Bold))
            zone_lbl = "Penampang Tumpuan" if self.zone == "tumpuan" else "Penampang Lapangan"
            qp.drawText(QRectF(12, 12, W - 24, H - 24), Qt.AlignCenter | Qt.TextWordWrap, f"{zone_lbl}\n(Menunggu Input)")
            return

        margin_x, margin_y = 36, 36
        sc = max(0.05, min((W - 2 * margin_x) / max(i.b, 1), (H - 2 * margin_y) / max(i.h, 1)))
        bw, bh = i.b * sc, i.h * sc
        x0, y0 = (W - bw) / 2.0, (H - bh) / 2.0

        conc_grad = QLinearGradient(x0, y0, x0 + bw, y0 + bh)
        conc_grad.setColorAt(0.0, QColor(p["conc_hi"]))
        conc_grad.setColorAt(1.0, QColor(p["conc"]))
        qp.setPen(QPen(QColor(p["mute"]), 1.5))
        qp.setBrush(QBrush(conc_grad))
        qp.drawRoundedRect(QRectF(x0, y0, bw, bh), 7, 7)

        if "n" in r:
            off = i.cover * sc + (i.ds * sc) / 2.0
            sx, sy = x0 + off, y0 + off
            sw, sh = max(4.0, bw - 2 * off), max(4.0, bh - 2 * off)
            st_pen = QPen(QColor(p["warn"]), max(i.ds * sc, 2.2), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
            qp.setPen(st_pen)
            qp.setBrush(Qt.NoBrush)
            qp.drawRoundedRect(QRectF(sx, sy, sw, sh), 6, 6)

            hook_len = min(11.0, sw * 0.18)
            qp.drawLine(QPointF(sx + sw - 3, sy + 3), QPointF(sx + sw - 3 - hook_len * 0.7, sy + 3 + hook_len * 0.7))

            def draw_bars(cnt: int, y_from_bot: float, dia: float, col_hex: str):
                xl = i.cover + i.ds + dia / 2.0
                xr = i.b - i.cover - i.ds - dia / 2.0
                rad = max((dia * sc) / 2.0, 3.0)
                base_c = QColor(col_hex)
                for k in range(cnt):
                    xm = (xl + xr) / 2.0 if cnt == 1 else xl + k * (xr - xl) / (cnt - 1)
                    cx = x0 + xm * sc
                    cy = y0 + (i.h - y_from_bot) * sc
                    rg = QRadialGradient(cx - rad * 0.35, cy - rad * 0.35, rad * 1.35)
                    rg.setColorAt(0.0, base_c.lighter(145))
                    rg.setColorAt(0.7, base_c)
                    rg.setColorAt(1.0, base_c.darker(120))
                    qp.setPen(QPen(QColor("#ffffff"), 0.85))
                    qp.setBrush(QBrush(rg))
                    qp.drawEllipse(QPointF(cx, cy), rad, rad)

            is_tumpuan = self.zone == "tumpuan"
            n_val = int(r.get("n", 2))
            n_tump_val = int(r.get("n_tump", n_val))
            s_val = float(r.get("s", 150.0))
            sym_b = r.get("sym_b", "D")
            sym_c = r.get("sym_c", "D")
            sym_s = r.get("sym_s", "Ø")
            c_val = float(r.get("c", 0.0))

            if is_tumpuan:
                for cnt, y_top_dist in zip(
                    r.get("layers_tump", [n_tump_val]), r.get("ys_tump", [i.cover + i.ds + i.dbc / 2.0])
                ):
                    draw_bars(cnt, i.h - y_top_dist, i.dbc, p["bad"])
                draw_bars(max(2, min(n_val, 3)), i.cover + i.ds + i.db / 2.0, i.db, p["steel"])

                c_tump = float(r.get("c_tump", c_val))
                if 0 < c_tump < i.h:
                    yc = y0 + (i.h - c_tump) * sc
                    qp.setPen(QPen(QColor(p["bad"]), 1.0, Qt.DashLine))
                    qp.drawLine(QPointF(x0 - 6, yc), QPointF(x0 + bw + 6, yc))

                title_txt = f"TUMPUAN • {n_tump_val}{sym_c}{i.dbc:g} • {sym_s}{i.ds:g}-{s_val:.0f}"
            else:
                for cnt, ym in zip(r.get("layers", [n_val]), r.get("ys", [i.cover + i.ds + i.db / 2.0])):
                    draw_bars(cnt, ym, i.db, p["steel"])
                draw_bars(n_tump_val, i.h - i.cover - i.ds - i.dbc / 2.0, i.dbc, p["ok"])

                if 0 < c_val < i.h:
                    yc = y0 + c_val * sc
                    qp.setPen(QPen(QColor(p["bad"]), 1.0, Qt.DashLine))
                    qp.drawLine(QPointF(x0 - 6, yc), QPointF(x0 + bw + 6, yc))

                title_txt = f"LAPANGAN • {n_val}{sym_b}{i.db:g}-{s_val:.0f} • {sym_s}{i.ds:g}-{s_val:.0f}"

            qp.setPen(QColor(p["text"]))
            qp.setFont(QFont("Segoe UI", 7.0, QFont.Bold))
            qp.drawText(QRectF(4, 3, W - 8, 16), Qt.AlignCenter, title_txt)

        dim_col = QColor(p["mute"])
        self._draw_dim_line_h(qp, x0, x0 + bw, y0 + bh + 9, f"b={i.b:.0f}", dim_col)
        self._draw_dim_line_v(qp, x0 - 9, y0, y0 + bh, f"h={i.h:.0f}", dim_col)


# ==============================================================================
# KOMPONEN KARTU KPI ADAPTIF
# ==============================================================================
class KpiCard(QFrame):
    def __init__(self, title: str):
        super().__init__()
        self.setObjectName("card")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self._pal = PALETTES["light"]
        self._status = "ok"

        lay = QVBoxLayout(self)
        lay.setContentsMargins(9, 5, 9, 5)
        lay.setSpacing(1)

        top = QHBoxLayout()
        top.setSpacing(4)
        self.lbl_title = QLabel(title)
        self.lbl_title.setObjectName("mute")
        self.lbl_badge = QLabel("SIAP")
        top.addWidget(self.lbl_title)
        top.addStretch()
        top.addWidget(self.lbl_badge)

        self.lbl_val = QLabel("-")
        self.lbl_val.setObjectName("kpi_val")
        self.lbl_sub = QLabel("")
        self.lbl_sub.setObjectName("mute")

        lay.addLayout(top)
        lay.addWidget(self.lbl_val)
        lay.addWidget(self.lbl_sub)
        self._apply_badge_style()

    def set_palette(self, pal: dict):
        self._pal = pal
        self._apply_badge_style()

    def _apply_badge_style(self):
        p = self._pal
        colors = {
            "ok": (p["ok_bg"], p["ok"]),
            "warn": (p["warn_bg"], p["warn"]),
            "bad": (p["bad_bg"], p["bad"]),
        }
        bg, fg = colors.get(self._status, colors["ok"])
        self.lbl_badge.setStyleSheet(
            f"background-color: {bg}; color: {fg}; border-radius: 5px; padding: 1px 6px; font-weight: 700; font-size: 7.0pt;"
        )

    def set_data(self, val: str, sub: str, badge_txt: str = "AMAN", status: str = "ok"):
        self.lbl_val.setText(val)
        self.lbl_sub.setText(sub)
        self.lbl_badge.setText(badge_txt)
        if self._status != status:
            self._status = status
            self._apply_badge_style()


class ModernToastBanner(QFrame):
    """Banner notifikasi modern dengan hierarki tipografi, tombol aksi opsional, dan animasi smooth."""

    def __init__(self, parent: QWidget):
        super().__init__(parent)
        self.setObjectName("ModernToastBanner")
        self.setFixedWidth(410)
        self._action_cb = None
        self.hide()

        self._fx = QGraphicsOpacityEffect(self)
        self._fx.setOpacity(0.0)
        self.setGraphicsEffect(self._fx)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(14, 11, 12, 9)
        lay.setSpacing(6)

        top_row = QHBoxLayout()
        top_row.setSpacing(10)

        self.lbl_icon = QLabel("✓")
        self.lbl_icon.setFixedSize(28, 28)
        self.lbl_icon.setAlignment(Qt.AlignCenter)

        txt_col = QVBoxLayout()
        txt_col.setSpacing(2)
        self.lbl_title = QLabel("Berhasil")
        self.lbl_msg = QLabel("")
        self.lbl_msg.setWordWrap(True)

        self.btn_action = QPushButton("Buka File")
        self.btn_action.setCursor(Qt.PointingHandCursor)
        self.btn_action.clicked.connect(self._on_action_clicked)
        self.btn_action.hide()

        txt_col.addWidget(self.lbl_title)
        txt_col.addWidget(self.lbl_msg)
        txt_col.addWidget(self.btn_action, 0, Qt.AlignLeft)

        self.btn_close = QPushButton("✕")
        self.btn_close.setFixedSize(22, 22)
        self.btn_close.setCursor(Qt.PointingHandCursor)
        self.btn_close.clicked.connect(self.dismiss)

        top_row.addWidget(self.lbl_icon, 0, Qt.AlignTop)
        top_row.addLayout(txt_col, 1)
        top_row.addWidget(self.btn_close, 0, Qt.AlignTop)
        lay.addLayout(top_row)

        self.prog_bar = QFrame()
        self.prog_bar.setFixedHeight(3)
        lay.addWidget(self.prog_bar)

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.dismiss)

    def _on_action_clicked(self):
        cb = self._action_cb
        self.dismiss()
        if callable(cb):
            cb()

    def show_toast(
        self,
        title: str,
        message: str,
        kind: str = "info",
        dark_mode: bool = False,
        duration_ms: int = 4200,
        action_label: Optional[str] = None,
        action_callback: Optional[Any] = None,
    ):
        palette_map = {
            "success": ("#10b981", "#ecfdf5", "#065f46", "#052e16", "#34d399", "✓"),
            "warning": ("#f59e0b", "#fffbeb", "#92400e", "#2e1a05", "#fbbf24", "!"),
            "error":   ("#ef4444", "#fef2f2", "#991b1b", "#2f0a0a", "#f87171", "✕"),
            "info":    ("#2563eb", "#eff6ff", "#1e40af", "#0f1e3d", "#60a5fa", "i"),
        }
        acc, l_badge, l_fg, d_badge, d_fg, ico = palette_map.get(kind, palette_map["info"])

        if dark_mode:
            bg, brd, t_col, m_col = "#131c2e", "#2b3b59", "#f8fafc", "#cbd5e1"
            badge_bg, badge_fg = d_badge, d_fg
        else:
            bg, brd, t_col, m_col = "#ffffff", "#cbd5e1", "#0f172a", "#475569"
            badge_bg, badge_fg = l_badge, l_fg

        self.setStyleSheet(f"""
            QFrame#ModernToastBanner {{
                background-color: {bg};
                border: 1.2px solid {brd};
                border-left: 4.5px solid {acc};
                border-radius: 10px;
            }}
        """)
        self.lbl_icon.setText(ico)
        self.lbl_icon.setStyleSheet(f"""
            background-color: {badge_bg}; color: {badge_fg};
            border-radius: 7px; font-size: 13px; font-weight: 800;
        """)
        self.lbl_title.setText(title)
        self.lbl_title.setStyleSheet(f"color: {t_col}; font-size: 12.5px; font-weight: 700; border: none;")
        self.lbl_msg.setText(message)
        self.lbl_msg.setStyleSheet(f"color: {m_col}; font-size: 11.5px; font-weight: 400; border: none;")

        self._action_cb = action_callback
        if action_label:
            self.btn_action.setText(action_label)
            self.btn_action.setStyleSheet(f"""
                QPushButton {{
                    background-color: {badge_bg}; color: {badge_fg};
                    border: 1px solid {acc}; border-radius: 5px;
                    padding: 3px 10px; margin-top: 4px;
                    font-size: 11px; font-weight: 700;
                }}
                QPushButton:hover {{ background-color: {acc}; color: #ffffff; }}
            """)
            self.btn_action.show()
        else:
            self.btn_action.hide()

        self.btn_close.setStyleSheet(f"""
            QPushButton {{ background: transparent; color: {m_col}; border: none; font-size: 11px; font-weight: bold; border-radius: 4px; }}
            QPushButton:hover {{ color: {t_col}; background-color: {badge_bg}; }}
        """)
        self.prog_bar.setStyleSheet(f"background-color: {acc}; border-radius: 1.5px;")

        self.adjustSize()
        pw = self.parentWidget().width() if self.parentWidget() else 1200
        target_x = max(16, pw - self.width() - 22)
        target_y = 64

        self.move(target_x + 28, target_y)
        self.show()
        self.raise_()

        self._anim_slide = QPropertyAnimation(self, b"pos", self)
        self._anim_slide.setDuration(240)
        self._anim_slide.setStartValue(QPoint(target_x + 28, target_y))
        self._anim_slide.setEndValue(QPoint(target_x, target_y))
        self._anim_slide.setEasingCurve(QEasingCurve.OutCubic)
        self._anim_slide.start()

        self._anim_fade = QPropertyAnimation(self._fx, b"opacity", self)
        self._anim_fade.setDuration(240)
        self._anim_fade.setStartValue(0.0)
        self._anim_fade.setEndValue(1.0)
        self._anim_fade.setEasingCurve(QEasingCurve.OutCubic)
        self._anim_fade.start()

        self._hide_timer.start(duration_ms)

    def dismiss(self):
        self._hide_timer.stop()
        if not self.isVisible():
            return
        cur_p = self.pos()
        self._anim_out_pos = QPropertyAnimation(self, b"pos", self)
        self._anim_out_pos.setDuration(180)
        self._anim_out_pos.setStartValue(cur_p)
        self._anim_out_pos.setEndValue(QPoint(cur_p.x() + 24, cur_p.y()))
        self._anim_out_pos.setEasingCurve(QEasingCurve.InCubic)
        self._anim_out_pos.start()

        self._anim_out_op = QPropertyAnimation(self._fx, b"opacity", self)
        self._anim_out_op.setDuration(180)
        self._anim_out_op.setStartValue(self._fx.opacity())
        self._anim_out_op.setEndValue(0.0)
        self._anim_out_op.setEasingCurve(QEasingCurve.InCubic)
        self._anim_out_op.finished.connect(self.hide)
        self._anim_out_op.start()

# ==============================================================================
# JENDELA UTAMA: 4 KPI CARD + EMPTY STATE AWAL + 4-KUADRAN ADAPTIF
# ==============================================================================
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Rekayasa Struktur — Analisis & Desain Balok Beton Bertulang (SNI 2847:2019)")
        self.setMinimumSize(420, 600)
        self.resize(1380, 860)

        self.dark_mode = False
        self.pal = PALETTES["light"]
        self.has_active_data = False
        self.editing_record_idx: int | None = None
        self.all_modern_buttons: list[ModernButton] = []
        self.all_combos: list[QComboBox] = []
        self.all_splitters: list[CleanSplitter] = []
        self.input_modal: InputParameterModal | None = None

        self.prelim_inp = PreliminaryInput()
        self.struct_res = AnalisaStruktur(self.prelim_inp)
        self.design_inp = DesignInput()
        self.design_res = {}
        self.repo = BeamRepository()

        self._anim_n = QVariantAnimation(self, duration=200, easingCurve=QEasingCurve.OutCubic)
        self._anim_n.valueChanged.connect(lambda v: self.bar_n.setValue(int(v)))
        self._anim_m = QVariantAnimation(self, duration=200, easingCurve=QEasingCurve.OutCubic)
        self._anim_m.valueChanged.connect(lambda v: self.bar_m.setValue(int(v)))
        self._anim_v = QVariantAnimation(self, duration=200, easingCurve=QEasingCurve.OutCubic)
        self._anim_v.valueChanged.connect(lambda v: self.bar_v.setValue(int(v)))

        self._anim_hsplit = QVariantAnimation(self, duration=220, easingCurve=QEasingCurve.InOutCubic)
        self._anim_hsplit.valueChanged.connect(self._on_hsplit_anim_step)

        self._build_ui()
        self.toast = ToastNotification(self)
        self._apply_theme(notify=False)

        self._sync_stage1_lock_state()
        self._apply_nim_to_widgets()
        self.has_active_data = False
        self._render_empty_state()
        self._update_crud_buttons_state()
        self.toast_banner = ModernToastBanner(self)
        QTimer.singleShot(0, self._update_responsive_layout)

    def _make_btn(self, text: str = "", icon_key: str | None = None, variant: str = "neutral", icon_only: bool = False) -> ModernButton:
        btn = ModernButton(text, icon_key, variant, icon_only)
        self.all_modern_buttons.append(btn)
        return btn

    def _make_splitter(self, orientation: Qt.Orientation) -> CleanSplitter:
        sp = CleanSplitter(orientation)
        self.all_splitters.append(sp)
        return sp

    def _notify(
        self,
        text: str,
        level: str = "info",
        action_label: Optional[str] = None,
        action_callback: Optional[Any] = None,
        action_path: Optional[str] = None,
        title: Optional[str] = None,
        duration_ms: int = 4400,
        **kwargs: Any,
    ):
        title_map = {
            "success": "Operasi Berhasil",
            "warning": "Perhatian Parameter",
            "error": "Terjadi Kesalahan",
            "info": "Informasi Sistem",
        }

        if action_path and action_callback is None:
            from PySide6.QtCore import QUrl
            from PySide6.QtGui import QDesktopServices

            target_path = str(action_path)
            action_callback = lambda p=target_path: QDesktopServices.openUrl(QUrl.fromLocalFile(p))
            if not action_label:
                action_label = "Buka File"

        self.toast_banner.show_toast(
            title=title or title_map.get(level, "Informasi Sistem"),
            message=text,
            kind=level,
            dark_mode=self.dark_mode,
            duration_ms=duration_ms,
            action_label=action_label,
            action_callback=action_callback,
        )

    def _style_combo(self, cb: QComboBox):
        lv = QListView()
        lv.setFrameShape(QFrame.NoFrame)
        lv.setSpacing(0)
        lv.setUniformItemSizes(True)
        cb.setView(lv)
        cb.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        cb.setMinimumContentsLength(8)
        self.all_combos.append(cb)
        self._sync_combo_popup_palette(cb)

    def _sync_combo_popup_palette(self, cb: QComboBox):
        bg = QColor(self.pal["card"])
        fg = QColor(self.pal["text"])
        hi = QColor(self.pal["acc"])

        pal = cb.view().palette()
        pal.setColor(QPalette.Base, bg)
        pal.setColor(QPalette.Window, bg)
        pal.setColor(QPalette.Text, fg)
        pal.setColor(QPalette.Highlight, hi)
        pal.setColor(QPalette.HighlightedText, QColor("#ffffff"))
        cb.view().setPalette(pal)

        popup_win = cb.view().window()
        if popup_win is not None:
            popup_win.setPalette(pal)
            popup_win.setStyleSheet(f"background-color: {self.pal['card']}; border: 1px solid {self.pal['brd']};")

    def _make_clean_scroll(self, content_widget: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidget(content_widget)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.viewport().setAutoFillBackground(False)
        content_widget.setAutoFillBackground(False)
        return scroll

    def _build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        root_lay = QVBoxLayout(root)
        root_lay.setContentsMargins(8, 7, 8, 7)
        root_lay.setSpacing(6)

        header = QFrame()
        header.setObjectName("toolbar")
        header_lay = QHBoxLayout(header)
        header_lay.setContentsMargins(10, 6, 10, 6)
        header_lay.setSpacing(7)

        t_lbl = QLabel("Rekayasa Struktur")
        t_lbl.setObjectName("title")
        sub_lbl = QLabel("SNI 2847:2019")
        sub_lbl.setObjectName("subtitle")
        header_lay.addWidget(t_lbl)
        header_lay.addWidget(sub_lbl)

        self.btn_create_proj = self._make_btn("Buat Project", "file_plus", "indigo")
        self.btn_create_proj.setToolTip("Buat project baru (reset kosong) atau buka file JSON")
        self.btn_create_proj.clicked.connect(self._open_create_project_modal)

        self.btn_open_proj = self._make_btn("Buka Project", "file_text", "teal")
        self.btn_open_proj.setToolTip("Buka file project tersimpan (.json)")
        self.btn_open_proj.clicked.connect(self._load_json)

        self.btn_save_proj = self._make_btn("Simpan Project", "save", "primary")
        self.btn_save_proj.setToolTip("Simpan data project ke file .json")
        self.btn_save_proj.clicked.connect(self._save_json)

        # Export CSV = Hijau ("success"), Export PDF = Merah ("danger")
        self.btn_export_csv = self._make_btn("Export CSV", "table", "success")
        self.btn_export_csv.setToolTip("Ekspor rekapitulasi balok ke file .csv")
        self.btn_export_csv.clicked.connect(self._handle_export_csv)

        self.btn_export_pdf = self._make_btn("Export PDF", "file_text", "danger")
        self.btn_export_pdf.setToolTip("Ekspor laporan desain ke .pdf")
        self.btn_export_pdf.clicked.connect(self._handle_export_pdf)

        header_lay.addWidget(self.btn_create_proj)
        header_lay.addWidget(self.btn_open_proj)
        header_lay.addWidget(self.btn_save_proj)
        header_lay.addWidget(self.btn_export_csv)
        header_lay.addWidget(self.btn_export_pdf)
        header_lay.addStretch(1)

        self.layout_pill = QFrame()
        self.layout_pill.setObjectName("pill_group")
        lp_lay = QHBoxLayout(self.layout_pill)
        lp_lay.setContentsMargins(3, 2, 3, 2)
        lp_lay.setSpacing(3)

        presets = [
            ("layout_top", "Fokus Visual Kanan", 0.36, "Fokus Visual"),
            ("layout_split", "Tampilan Seimbang 50:50", 0.50, "Seimbang"),
            ("layout_table", "Fokus Tabel & Laporan Kiri", 0.64, "Fokus Laporan"),
        ]
        for icon_k, tip, ratio_left, label in presets:
            pb = self._make_btn("", icon_k, "neutral", icon_only=True)
            pb.setToolTip(tip)
            pb.clicked.connect(lambda _, r=ratio_left, lb=label: self._animate_hsplit_ratio(r, lb))
            lp_lay.addWidget(pb)
        header_lay.addWidget(self.layout_pill)

        self.btn_theme = self._make_btn("", "theme_moon", "neutral", icon_only=True)
        self.btn_theme.setToolTip("Ubah Tema Terang / Gelap")
        self.btn_theme.clicked.connect(self._toggle_theme)
        header_lay.addWidget(self.btn_theme)

        root_lay.addWidget(header)

        self.page_stage1 = self._build_stage1_panel()
        self.page_stage2 = self._build_stage2_panel()

        self.kpi_grid = QGridLayout()
        self.kpi_grid.setSpacing(6)
        self.kpi1 = KpiCard("KOMBINASI BEBAN U (U1-U4)")
        self.kpi2 = KpiCard("BIDANG GAYA NORMAL (NFD)")
        self.kpi3 = KpiCard("BIDANG GAYA GESER (SFD)")
        self.kpi4 = KpiCard("BIDANG GAYA MOMEN LENTUR (BMD)")
        self.kpi_cards = [self.kpi1, self.kpi2, self.kpi3, self.kpi4]
        for idx, k in enumerate(self.kpi_cards):
            self.kpi_grid.addWidget(k, 0, idx)
        root_lay.addLayout(self.kpi_grid)

        ratio_card = QFrame()
        ratio_card.setObjectName("card")
        self.ratio_grid = QGridLayout(ratio_card)
        self.ratio_grid.setContentsMargins(9, 4, 9, 4)
        self.ratio_grid.setHorizontalSpacing(8)
        self.ratio_grid.setVerticalSpacing(3)

        self.bar_n = QProgressBar()
        self.bar_n.setRange(0, 100)
        self.bar_m = QProgressBar()
        self.bar_m.setRange(0, 100)
        self.bar_v = QProgressBar()
        self.bar_v.setRange(0, 100)

        self.lbl_bn = QLabel("Normal (Nu/φPn):")
        self.lbl_bm = QLabel("Lentur (Mu+/φMn+):")
        self.lbl_bv = QLabel("Geser (Vu/φVn):")
        self.ratio_grid.addWidget(self.lbl_bn, 0, 0)
        self.ratio_grid.addWidget(self.bar_n, 0, 1)
        self.ratio_grid.addWidget(self.lbl_bm, 0, 2)
        self.ratio_grid.addWidget(self.bar_m, 0, 3)
        self.ratio_grid.addWidget(self.lbl_bv, 0, 4)
        self.ratio_grid.addWidget(self.bar_v, 0, 5)
        self.ratio_grid.setColumnStretch(1, 1)
        self.ratio_grid.setColumnStretch(3, 1)
        self.ratio_grid.setColumnStretch(5, 1)
        root_lay.addWidget(ratio_card)

        self.main_hsplit = self._make_splitter(Qt.Horizontal)

        self.left_vsplit = self._make_splitter(Qt.Vertical)
        self.records_card = self._build_records_table_card()

        report_card = QFrame()
        report_card.setObjectName("card")
        rep_lay = QVBoxLayout(report_card)
        rep_lay.setContentsMargins(6, 5, 6, 5)
        rep_lay.setSpacing(3)
        rep_hdr = QLabel("Laporan Perhitungan SNI 2847:2019")
        rep_hdr.setObjectName("sec_head")
        rep_lay.addWidget(rep_hdr)

        self.report_browser = QTextBrowser()
        self.report_browser.setObjectName("report_view")
        self.report_browser.setOpenExternalLinks(False)
        self.report_browser.setFocusPolicy(Qt.StrongFocus)
        self.report_browser.setLineWrapMode(QTextBrowser.WidgetWidth)
        self.report_browser.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.report_browser.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.report_browser.document().setDocumentMargin(0.0)
        rep_lay.addWidget(self.report_browser, 1)

        self.left_vsplit.addWidget(self.records_card)
        self.left_vsplit.addWidget(report_card)
        self.left_vsplit.setSizes([265, 375])

        self.right_vsplit = self._make_splitter(Qt.Vertical)

        diag_card = QFrame()
        diag_card.setObjectName("card")
        diag_lay = QVBoxLayout(diag_card)
        diag_lay.setContentsMargins(8, 6, 8, 6)
        diag_lay.setSpacing(2)
        self.diagram_view = InteractiveDiagramWidget()
        diag_lay.addWidget(self.diagram_view, 1)

        sec_card = QFrame()
        sec_card.setObjectName("card")
        sec_lay = QVBoxLayout(sec_card)
        sec_lay.setContentsMargins(8, 6, 8, 6)
        sec_lay.setSpacing(4)
        sec_hdr = QLabel("Visualisasi Desain Penampang Tulangan (Tumpuan & Lapangan)")
        sec_hdr.setObjectName("sec_head")
        sec_lay.addWidget(sec_hdr)

        sec_pair_lay = QHBoxLayout()
        sec_pair_lay.setSpacing(8)
        self.section_tumpuan_view = SectionCrossView(zone="tumpuan")
        self.section_lapangan_view = SectionCrossView(zone="lapangan")
        sec_pair_lay.addWidget(self.section_tumpuan_view, 1)
        sec_pair_lay.addWidget(self.section_lapangan_view, 1)
        sec_lay.addLayout(sec_pair_lay, 1)

        self.right_vsplit.addWidget(diag_card)
        self.right_vsplit.addWidget(sec_card)
        self.right_vsplit.setSizes([410, 230])

        self.main_hsplit.addWidget(self.left_vsplit)
        self.main_hsplit.addWidget(self.right_vsplit)
        self.main_hsplit.setSizes([660, 680])

        root_lay.addWidget(self.main_hsplit, 1)

    def _open_input_modal(self):
        try:
            if self.input_modal is None:
                self.input_modal = InputParameterModal(self, self.pal)
            else:
                self.input_modal.apply_palette(self.pal)
            self.input_modal._fit_to_parent(force_center=True)
            self.input_modal.exec()
        except Exception as exc:
            self._notify(f"Gagal membuka form input: {exc}", "danger")

    def _build_stage1_panel(self) -> QScrollArea:
        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(0, 0, 2, 4)
        lay.setSpacing(6)

        c_mode = QFrame()
        c_mode.setObjectName("card")
        gm = QGridLayout(c_mode)
        gm.setContentsMargins(10, 8, 10, 8)
        gm.setVerticalSpacing(5)
        gm.setHorizontalSpacing(7)

        hl = QLabel("Identitas Balok, Panel & Sumber Parameter")
        hl.setObjectName("sec_head")
        gm.addWidget(hl, 0, 0, 1, 2)

        lbl_nama = QLabel("Nama / Kode Balok")
        lbl_nama.setObjectName("field_lbl")
        self.ed_nama_balok = QLineEdit("B1 - Balok Utama")
        gm.addWidget(lbl_nama, 1, 0)
        gm.addWidget(self.ed_nama_balok, 1, 1)

        lbl_panel = QLabel("Nama Panel")
        lbl_panel.setObjectName("field_lbl")
        self.ed_nama_panel = QLineEdit("Panel P1 (Lantai 2)")
        gm.addWidget(lbl_panel, 2, 0)
        gm.addWidget(self.ed_nama_panel, 2, 1)

        lbl_jml = QLabel("Jumlah Balok")
        lbl_jml.setObjectName("field_lbl")
        self.sp_jumlah_balok = QSpinBox()
        self.sp_jumlah_balok.setRange(1, 500)
        self.sp_jumlah_balok.setSuffix(" unit")
        self.sp_jumlah_balok.setValue(1)
        gm.addWidget(lbl_jml, 3, 0)
        gm.addWidget(self.sp_jumlah_balok, 3, 1)

        mode_box = QFrame()
        mode_box.setObjectName("sub_box")
        mb_lay = QHBoxLayout(mode_box)
        mb_lay.setContentsMargins(8, 3, 8, 3)
        self.rb_nim = QRadioButton("Otomatis NIM (Data Tugas Terkunci)")
        self.rb_man = QRadioButton("Input Manual")
        self.rb_nim.setChecked(True)
        self.rb_nim.toggled.connect(self._on_mode_toggled)
        mb_lay.addWidget(self.rb_nim)
        mb_lay.addWidget(self.rb_man)
        gm.addWidget(mode_box, 4, 0, 1, 2)

        lbl_nim = QLabel("Nomor Induk (NIM)")
        lbl_nim.setObjectName("field_lbl")
        self.ed_nim = QLineEdit("D1011211128")
        self.ed_nim.textChanged.connect(lambda *_: self._apply_nim_to_widgets())
        gm.addWidget(lbl_nim, 5, 0)
        gm.addWidget(self.ed_nim, 5, 1)

        self.lbl_nim_info = QLabel("Digit Aktif:  N1 = 8  •  N2 = 2  •  N12 = 28")
        self.lbl_nim_info.setObjectName("mute")
        gm.addWidget(self.lbl_nim_info, 6, 0, 1, 2)
        gm.setColumnStretch(0, 4)
        gm.setColumnStretch(1, 5)
        lay.addWidget(c_mode)

        c_geo = QFrame()
        c_geo.setObjectName("card")
        gg = QGridLayout(c_geo)
        gg.setContentsMargins(10, 8, 10, 8)
        gg.setVerticalSpacing(5)
        gg.setHorizontalSpacing(7)

        hl2 = QLabel("Konfigurasi Bentang Amplop & Mutu Material")
        hl2.setObjectName("sec_head")
        gg.addWidget(hl2, 0, 0, 1, 2)

        lbl_jbt = QLabel("Jenis Bentang Tinjauan")
        lbl_jbt.setObjectName("field_lbl")
        self.cb_jenis_tinjauan = QComboBox()
        self._style_combo(self.cb_jenis_tinjauan)
        self.cb_jenis_tinjauan.addItems(["Portal Memanjang", "Portal Melintang"])
        gg.addWidget(lbl_jbt, 1, 0)
        gg.addWidget(self.cb_jenis_tinjauan, 1, 1)

        lbl_jbp = QLabel("Jenis Bentang Pasangan")
        lbl_jbp.setObjectName("field_lbl")
        self.cb_jenis_pasangan = QComboBox()
        self._style_combo(self.cb_jenis_pasangan)
        self.cb_jenis_pasangan.addItems(["Portal Melintang", "Portal Memanjang"])
        gg.addWidget(lbl_jbp, 2, 0)
        gg.addWidget(self.cb_jenis_pasangan, 2, 1)

        self.s1_widgets = {}
        specs = [
            ("L", "Bentang Tinjauan (A-B)", "m", 1.0, 40.0, 0.2, 2, 8.90),
            ("L_pasangan", "Bentang Pasangan", "m", 1.0, 40.0, 0.2, 2, 5.00),
            ("a1", "Kantilever Kiri (a1)", "m", 0.0, 20.0, 0.1, 2, 1.50),
            ("a2", "Kantilever Kanan (a2)", "m", 0.0, 20.0, 0.1, 2, 2.10),
            ("b", "Lebar Balok (b)", "mm", 150.0, 2000.0, 25.0, 0, 300.0),
            ("h", "Tinggi Balok (h)", "mm", 200.0, 3000.0, 25.0, 0, 500.0),
            ("fc", "Mutu Beton (fc')", "MPa", 17.0, 70.0, 5.0, 1, 35.0),
            ("fy", "Mutu Baja Awal (fy)", "MPa", 240.0, 550.0, 20.0, 0, 420.0),
            ("gb0", "Berat Jenis Beton", "kg/m³", 1800.0, 2600.0, 50.0, 0, 2400.0),
        ]
        for r_idx, (key, label, unit, lo, hi, step, dec, val) in enumerate(specs, 3):
            lbl = QLabel(label)
            lbl.setObjectName("field_lbl")
            sp = QDoubleSpinBox()
            sp.setRange(lo, hi)
            sp.setSingleStep(step)
            sp.setDecimals(dec)
            sp.setSuffix(f" {unit}")
            sp.setValue(val)
            sp.setKeyboardTracking(False)
            gg.addWidget(lbl, r_idx, 0)
            gg.addWidget(sp, r_idx, 1)
            self.s1_widgets[key] = sp
        gg.setColumnStretch(0, 4)
        gg.setColumnStretch(1, 5)
        lay.addWidget(c_geo)

        c_load = QFrame()
        c_load.setObjectName("card")
        gl = QGridLayout(c_load)
        gl.setContentsMargins(10, 8, 10, 8)
        gl.setVerticalSpacing(5)
        gl.setHorizontalSpacing(7)

        hl3 = QLabel("Beban Pelat (Metode Amplop), Terpusat & Aksial Normal")
        hl3.setObjectName("sec_head")
        gl.addWidget(hl3, 0, 0, 1, 2)

        loads = [
            ("qd", "Beban Mati Pelat (QD)", "kN/m²", 0.0, 500.0, 0.1, 2, 1.08),
            ("ql", "Beban Hidup Pelat (QL)", "kN/m²", 0.0, 500.0, 0.1, 2, 1.02),
            ("qw", "Beban Angin Pelat (QW)", "kN/m²", 0.0, 500.0, 0.1, 2, 0.00),
            ("pd", "Beban Mati Terpusat (PD)", "kN", 0.0, 5000.0, 2.0, 2, 36.00),
            ("pl", "Beban Hidup Terpusat (PL)", "kN", 0.0, 5000.0, 2.0, 2, 28.00),
            ("pw", "Beban Angin Terpusat (PW)", "kN", 0.0, 5000.0, 2.0, 2, 0.00),
            ("nu", "Gaya Aksial Normal (Nu)", "kN", 0.0, 5000.0, 2.0, 2, 0.00),
        ]
        for r_idx, (key, label, unit, lo, hi, step, dec, val) in enumerate(loads, 1):
            lbl = QLabel(label)
            lbl.setObjectName("field_lbl")
            sp = QDoubleSpinBox()
            sp.setRange(lo, hi)
            sp.setSingleStep(step)
            sp.setDecimals(dec)
            sp.setSuffix(f" {unit}")
            sp.setValue(val)
            sp.setKeyboardTracking(False)
            gl.addWidget(lbl, r_idx, 0)
            gl.addWidget(sp, r_idx, 1)
            self.s1_widgets[key] = sp
        gl.setColumnStretch(0, 4)
        gl.setColumnStretch(1, 5)
        lay.addWidget(c_load)
        lay.addStretch()

        return self._make_clean_scroll(container)

    def _build_stage2_panel(self) -> QScrollArea:
        container = QWidget()
        lay = QVBoxLayout(container)
        lay.setContentsMargins(0, 0, 2, 4)
        lay.setSpacing(6)

        c_sync = QFrame()
        c_sync.setObjectName("card")
        gs = QGridLayout(c_sync)
        gs.setContentsMargins(10, 8, 10, 8)
        gs.setVerticalSpacing(5)
        gs.setHorizontalSpacing(7)

        hl = QLabel("Isi Penampang & Gaya Dalam Desain")
        hl.setObjectName("sec_head")
        gs.addWidget(hl, 0, 0, 1, 2)

        sync_box = QFrame()
        sync_box.setObjectName("sub_box")
        sb_lay = QHBoxLayout(sync_box)
        sb_lay.setContentsMargins(8, 3, 8, 3)
        self.chk_sync_s1 = QCheckBox("Sinkron otomatis dari hasil Tahap 1")
        self.chk_sync_s1.setChecked(True)
        self.chk_sync_s1.toggled.connect(self._on_sync_toggled)
        sb_lay.addWidget(self.chk_sync_s1)
        gs.addWidget(sync_box, 1, 0, 1, 2)

        self.s2_widgets = {}
        sec_fields = [
            ("b", "Lebar Balok (b)", "mm", 150.0, 2000.0, 25.0, 0, 300.0),
            ("h", "Tinggi Balok (h)", "mm", 200.0, 3000.0, 25.0, 0, 500.0),
            ("cover", "Selimut Beton", "mm", 20.0, 100.0, 5.0, 0, 40.0),
            ("fc", "Mutu Beton (fc')", "MPa", 17.0, 70.0, 5.0, 1, 35.0),
            ("Mu_pos", "Momen Lapangan (Mu+)", "kN.m", 0.0, 20000.0, 5.0, 2, 250.0),
            ("Mu_neg", "Momen Tumpuan (Mu-)", "kN.m", 0.0, 20000.0, 5.0, 2, 35.0),
            ("Vu", "Gaya Geser Maks (Vu)", "kN", 0.0, 10000.0, 5.0, 2, 85.0),
            ("Nu", "Gaya Normal Aksial (Nu)", "kN", 0.0, 10000.0, 5.0, 2, 0.0),
        ]
        for r_idx, (key, lab, unit, lo, hi, step, dec, val) in enumerate(sec_fields, 2):
            lbl = QLabel(lab)
            lbl.setObjectName("field_lbl")
            sp = QDoubleSpinBox()
            sp.setRange(lo, hi)
            sp.setSingleStep(step)
            sp.setDecimals(dec)
            sp.setSuffix(f" {unit}")
            sp.setValue(val)
            sp.setKeyboardTracking(False)
            gs.addWidget(lbl, r_idx, 0)
            gs.addWidget(sp, r_idx, 1)
            self.s2_widgets[key] = sp

        lbl_sup = QLabel("Kondisi Tumpuan")
        lbl_sup.setObjectName("field_lbl")
        self.cb_support = QComboBox()
        self._style_combo(self.cb_support)
        self.cb_support.addItems([_strip_parentheses(label) for label, _ in SUPPORT_CONDITIONS])
        gs.addWidget(lbl_sup, len(sec_fields) + 2, 0)
        gs.addWidget(self.cb_support, len(sec_fields) + 2, 1)
        gs.setColumnStretch(0, 4)
        gs.setColumnStretch(1, 5)
        lay.addWidget(c_sync)

        c_rebar = QFrame()
        c_rebar.setObjectName("card")
        gr = QGridLayout(c_rebar)
        gr.setContentsMargins(10, 8, 10, 8)
        gr.setVerticalSpacing(5)
        gr.setHorizontalSpacing(7)

        hl2 = QLabel("Isi Spesifikasi Baja Tulangan")
        hl2.setObjectName("sec_head")
        gr.addWidget(hl2, 0, 0, 1, 2)

        self.cb_mutu_baja = QComboBox()
        self._style_combo(self.cb_mutu_baja)
        self.cb_mutu_baja.addItem("Ikuti Mutu Tahap 1", None)
        for label_m, val_m, _ in MUTU_BAJA_LIST:
            self.cb_mutu_baja.addItem(_strip_parentheses(label_m), val_m)
        self.cb_mutu_baja.addItem("Input Mutu Kustom", "custom")
        self.cb_mutu_baja.currentIndexChanged.connect(self._on_mutu_baja_changed)

        self.sp_fy_custom = QDoubleSpinBox()
        self.sp_fy_custom.setRange(200.0, 600.0)
        self.sp_fy_custom.setSuffix(" MPa")
        self.sp_fy_custom.setValue(420.0)
        self.sp_fy_custom.setEnabled(False)

        self.cb_jenis_tarik = QComboBox()
        self._style_combo(self.cb_jenis_tarik)
        self.cb_jenis_tarik.addItems(["Ulir", "Polos"])
        self.cb_jenis_tarik.currentIndexChanged.connect(lambda: self._populate_diameters("tarik"))

        self.cb_db_tarik = QComboBox()
        self._style_combo(self.cb_db_tarik)

        self.cb_jenis_tekan = QComboBox()
        self._style_combo(self.cb_jenis_tekan)
        self.cb_jenis_tekan.addItems(["Ulir", "Polos"])
        self.cb_jenis_tekan.currentIndexChanged.connect(lambda: self._populate_diameters("tekan"))

        self.cb_db_tekan = QComboBox()
        self._style_combo(self.cb_db_tekan)

        self.cb_jenis_sengkang = QComboBox()
        self._style_combo(self.cb_jenis_sengkang)
        self.cb_jenis_sengkang.addItems(["Polos", "Ulir"])
        self.cb_jenis_sengkang.currentIndexChanged.connect(lambda: self._populate_diameters("sengkang"))

        self.cb_ds_sengkang = QComboBox()
        self._style_combo(self.cb_ds_sengkang)

        self.sp_fyt = QDoubleSpinBox()
        self.sp_fyt.setRange(240.0, 420.0)
        self.sp_fyt.setSingleStep(20.0)
        self.sp_fyt.setSuffix(" MPa")
        self.sp_fyt.setValue(280.0)

        self.sp_nlegs = QSpinBox()
        self.sp_nlegs.setRange(2, 6)
        self.sp_nlegs.setSuffix(" kaki")
        self.sp_nlegs.setValue(2)

        rows_rebar = [
            ("Mutu Baja (fy)", self.cb_mutu_baja),
            ("Nilai fy", self.sp_fy_custom),
            ("Jenis Tulangan Lapangan", self.cb_jenis_tarik),
            ("Diameter Tulangan Lapangan", self.cb_db_tarik),
            ("Jenis Tulangan Tumpuan", self.cb_jenis_tekan),
            ("Diameter Tulangan Tumpuan", self.cb_db_tekan),
            ("Jenis Sengkang", self.cb_jenis_sengkang),
            ("Diameter Sengkang", self.cb_ds_sengkang),
            ("Mutu Sengkang (fyt)", self.sp_fyt),
            ("Jumlah Kaki", self.sp_nlegs),
        ]
        for idx, (lbl_txt, widget) in enumerate(rows_rebar, 1):
            lbl = QLabel(lbl_txt)
            lbl.setObjectName("field_lbl")
            gr.addWidget(lbl, idx, 0)
            gr.addWidget(widget, idx, 1)

        gr.setColumnStretch(0, 4)
        gr.setColumnStretch(1, 5)
        lay.addWidget(c_rebar)

        self._populate_diameters("tarik", default_d=19)
        self._populate_diameters("tekan", default_d=19)
        self._populate_diameters("sengkang", default_d=10)
        lay.addStretch()

        return self._make_clean_scroll(container)

    def _build_records_table_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        card.setMinimumHeight(180)
        lay = QVBoxLayout(card)
        lay.setContentsMargins(9, 7, 9, 7)
        lay.setSpacing(5)

        hdr_row = QHBoxLayout()
        hdr_row.setContentsMargins(0, 0, 0, 0)
        hdr_row.setSpacing(6)
        lbl = QLabel("Rekapitulasi Desain Balok")
        lbl.setObjectName("sec_head")
        hdr_row.addWidget(lbl)
        self.lbl_rec_count = QLabel("(0 tipe • 0 unit)")
        self.lbl_rec_count.setObjectName("mute")
        hdr_row.addWidget(self.lbl_rec_count)
        hdr_row.addStretch(1)
        lay.addLayout(hdr_row)

        ctrl_w = QWidget()
        ctrl_w.setStyleSheet("background: transparent;")
        ctrl_flow = FlowLayout(ctrl_w, margin=0, h_spacing=5, v_spacing=4)

        self.ed_search = QLineEdit()
        self.ed_search.setPlaceholderText("Cari balok / panel...")
        self.ed_search.setMinimumWidth(105)
        self.ed_search.setMaximumWidth(140)
        self.ed_search.textChanged.connect(self._refresh_records_table)
        ctrl_flow.addWidget(self.ed_search)

        self.cb_filter_status = QComboBox()
        self._style_combo(self.cb_filter_status)
        self.cb_filter_status.addItems(["Semua Status", "AMAN", "PERINGATAN", "OVER"])
        self.cb_filter_status.currentIndexChanged.connect(self._refresh_records_table)
        ctrl_flow.addWidget(self.cb_filter_status)

        self.cb_sort_by = QComboBox()
        self._style_combo(self.cb_sort_by)
        self.cb_sort_by.addItems([
            "Urutan Input",
            "Nama Balok A-Z",
            "Jumlah Unit Terbanyak",
            "Momen Mu+ Terbesar",
            "Status Desain",
        ])
        self.cb_sort_by.currentIndexChanged.connect(self._refresh_records_table)
        ctrl_flow.addWidget(self.cb_sort_by)

        self.btn_open_input = self._make_btn("Input", "plus", "success")
        self.btn_open_input.setToolTip("Buka Form Input Data Parameter Balok")
        self.btn_open_input.clicked.connect(self._open_input_modal)

        self.btn_tbl_edit = self._make_btn("Edit", "edit", "indigo")
        self.btn_tbl_edit.setToolTip("Edit parameter balok terpilih")
        self.btn_tbl_edit.clicked.connect(self._begin_edit_selected_record)

        self.btn_tbl_del = self._make_btn("Hapus", "trash", "danger")
        self.btn_tbl_del.setToolTip("Hapus baris balok terpilih")
        self.btn_tbl_del.clicked.connect(self._delete_selected_record)

        self.btn_tbl_undo = self._make_btn("Undo", "undo", "neutral")
        self.btn_tbl_undo.setToolTip("Batalkan perubahan daftar terakhir")
        self.btn_tbl_undo.clicked.connect(self._undo_records)

        self.btn_tbl_redo = self._make_btn("Redo", "redo", "neutral")
        self.btn_tbl_redo.setToolTip("Ulangi perubahan daftar yang dibatalkan")
        self.btn_tbl_redo.clicked.connect(self._redo_records)

        for b in (self.btn_open_input, self.btn_tbl_edit, self.btn_tbl_del, self.btn_tbl_undo, self.btn_tbl_redo):
            ctrl_flow.addWidget(b)
        lay.addWidget(ctrl_w)

        self.tbl_records = QTableWidget(0, 14)
        self.tbl_records.setMinimumHeight(85)
        self.tbl_records.setHorizontalHeaderLabels([
            "No",
            "Nama Balok",
            "Panel",
            "Jml",
            "Amplop",
            "b×h",
            "Komb.",
            "Mu+/Mu-",
            "Vu",
            "Nu",
            "Tul. Lapangan",
            "Tul. Tumpuan",
            "Sengkang",
            "Status",
        ])
        self.tbl_records.setAlternatingRowColors(True)
        self.tbl_records.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tbl_records.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tbl_records.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.tbl_records.setVerticalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.tbl_records.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.tbl_records.verticalHeader().setVisible(False)
        self.tbl_records.verticalHeader().setDefaultSectionSize(23)
        self.tbl_records.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.tbl_records.horizontalHeader().setStretchLastSection(True)
        self.tbl_records.cellDoubleClicked.connect(lambda *_: self._begin_edit_selected_record())
        lay.addWidget(self.tbl_records, 1)

        return card

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_responsive_layout()
        if hasattr(self, "toast_banner") and self.toast_banner.isVisible():
            self.toast_banner.move(max(16, self.width() - self.toast_banner.width() - 22), 64)

    def _update_responsive_layout(self):
        w = self.width()
        while self.kpi_grid.count():
            self.kpi_grid.takeAt(0)

        if w >= 960:
            for idx, card in enumerate(self.kpi_cards):
                self.kpi_grid.addWidget(card, 0, idx)
                self.kpi_grid.setColumnStretch(idx, 1)
        elif w >= 560:
            for idx, card in enumerate(self.kpi_cards):
                self.kpi_grid.addWidget(card, idx // 2, idx % 2)
                self.kpi_grid.setColumnStretch(idx % 2, 1)
        else:
            for idx, card in enumerate(self.kpi_cards):
                self.kpi_grid.addWidget(card, idx, 0)
                self.kpi_grid.setColumnStretch(0, 1)

        for widget in (self.lbl_bn, self.bar_n, self.lbl_bm, self.bar_m, self.lbl_bv, self.bar_v):
            self.ratio_grid.removeWidget(widget)

        if w >= 860:
            self.ratio_grid.addWidget(self.lbl_bn, 0, 0)
            self.ratio_grid.addWidget(self.bar_n, 0, 1)
            self.ratio_grid.addWidget(self.lbl_bm, 0, 2)
            self.ratio_grid.addWidget(self.bar_m, 0, 3)
            self.ratio_grid.addWidget(self.lbl_bv, 0, 4)
            self.ratio_grid.addWidget(self.bar_v, 0, 5)
            for c in range(6):
                self.ratio_grid.setColumnStretch(c, 1 if c in (1, 3, 5) else 0)
        else:
            self.ratio_grid.addWidget(self.lbl_bn, 0, 0)
            self.ratio_grid.addWidget(self.bar_n, 0, 1)
            self.ratio_grid.addWidget(self.lbl_bm, 1, 0)
            self.ratio_grid.addWidget(self.bar_m, 1, 1)
            self.ratio_grid.addWidget(self.lbl_bv, 2, 0)
            self.ratio_grid.addWidget(self.bar_v, 2, 1)
            self.ratio_grid.setColumnStretch(1, 1)
            for c in (2, 3, 4, 5):
                self.ratio_grid.setColumnStretch(c, 0)

        if w >= 820:
            self.main_hsplit.setOrientation(Qt.Horizontal)
        else:
            self.main_hsplit.setOrientation(Qt.Vertical)

    def _animate_hsplit_ratio(self, target_left_ratio: float, label: str):
        sizes = self.main_hsplit.sizes()
        tot_w = max(sum(sizes), self.main_hsplit.width(), 600)
        start_lw = sizes[0] if sizes[0] > 0 else int(tot_w * 0.50)
        end_lw = max(260, int(tot_w * target_left_ratio))

        self._anim_hsplit.stop()
        self._anim_hsplit.setStartValue(start_lw)
        self._anim_hsplit.setEndValue(end_lw)
        self._anim_hsplit.start()
        self._notify(f"Tata letak: {label}", "info")

    def _on_hsplit_anim_step(self, val):
        lw = int(val)
        tot_w = max(self.main_hsplit.width(), 600)
        rw = max(260, tot_w - lw)
        self.main_hsplit.setSizes([lw, rw])

    def _update_report_view(self, preserve_scroll: bool = True):
        vbar = self.report_browser.verticalScrollBar()
        old_pos = vbar.value() if preserve_scroll else 0
        if not self.has_active_data:
            fg = self.pal["text"]
            mute = self.pal["mute"]
            brd = self.pal["brd"]
            card_bg = self.pal["card_alt"]
            page_bg = self.pal["card"]
            acc = self.pal["acc"]
            html = f"""
            <html><body style="background-color: {page_bg}; font-family: 'Segoe UI', sans-serif; color: {fg}; padding: 10px; margin: 0;">
            <div style="border: 1px dashed {brd}; border-radius: 8px; padding: 14px; background-color: {card_bg}; text-align: center;">
                <div style="font-size: 11pt; font-weight: 700; color: {acc}; margin-bottom: 5px;">Laporan Perhitungan SNI 2847:2019</div>
                <div style="font-size: 8.8pt; color: {mute};">
                    Belum ada parameter balok aktif. Klik tombol <b>Input</b> pada panel Rekapitulasi Desain Balok untuk memulai analisis dan perancangan penampang.
                </div>
            </div>
            </body></html>
            """
        else:
            html = generate_report_html(
                self.prelim_inp,
                self.struct_res,
                self.design_inp,
                self.design_res,
                self.repo.records,
                self.dark_mode,
            )
        self.report_browser.setHtml(html)
        if preserve_scroll:
            vbar.setValue(min(old_pos, vbar.maximum()))

    def _populate_diameters(self, target: str, default_d: int | None = None):
        if target == "tarik":
            cb_type, cb_dia = self.cb_jenis_tarik, self.cb_db_tarik
        elif target == "tekan":
            cb_type, cb_dia = self.cb_jenis_tekan, self.cb_db_tekan
        else:
            cb_type, cb_dia = self.cb_jenis_sengkang, self.cb_ds_sengkang

        is_ulir = cb_type.currentText().startswith("Ulir")
        dias = DIAMETER_ULIR if is_ulir else DIAMETER_POLOS
        prefix = "D" if is_ulir else "Ø"

        cb_dia.blockSignals(True)
        cb_dia.clear()
        for d in dias:
            cb_dia.addItem(f"{prefix}{d} mm", float(d))

        if default_d and default_d in dias:
            cb_dia.setCurrentIndex(dias.index(default_d))
        else:
            cb_dia.setCurrentIndex(min(2, len(dias) - 1))
        cb_dia.blockSignals(False)

    def _sync_stage1_lock_state(self):
        is_nim = self.rb_nim.isChecked()
        self.ed_nim.setEnabled(is_nim)
        for w in self.s1_widgets.values():
            w.setEnabled(not is_nim)

    def _on_mode_toggled(self):
        self._sync_stage1_lock_state()
        if self.rb_nim.isChecked():
            self._apply_nim_to_widgets()
            self._notify("Mode Otomatis NIM aktif (Parameter data tugas terkunci)", "info")
        else:
            self._notify("Mode Input Manual aktif (Seluruh parameter terbuka)", "info")

    def _apply_nim_to_widgets(self):
        if not self.rb_nim.isChecked():
            return
        nim_str = self.ed_nim.text().strip()
        raw_parsed = parse_nim_parameters(nim_str)
        parsed = {str(k).lower(): v for k, v in raw_parsed.items()} if isinstance(raw_parsed, dict) else {}

        digits = "".join(ch for ch in nim_str if ch.isdigit())
        n1_fb = int(digits[-1]) if len(digits) >= 1 else 0
        n2_fb = int(digits[-2]) if len(digits) >= 2 else 0
        n12_fb = int(digits[-2:]) if len(digits) >= 2 else n1_fb

        n1 = int(parsed.get("n1", n1_fb))
        n2 = int(parsed.get("n2", n2_fb))
        n12 = int(parsed.get("n12", n12_fb))

        self.prelim_inp.n1 = n1
        self.prelim_inp.n2 = n2
        self.prelim_inp.n12 = n12
        self.lbl_nim_info.setText(f"Digit Aktif:  N1 = {n1}  •  N2 = {n2}  •  N12 = {n12}")

        for key in ("a1", "L", "a2", "L_pasangan", "b", "h", "fc", "fy", "qd", "ql", "qw", "pd", "pl", "pw", "nu"):
            w = self.s1_widgets[key]
            val = parsed.get(key.lower())
            if val is not None:
                w.blockSignals(True)
                w.setValue(float(val))
                w.blockSignals(False)

    def _on_sync_toggled(self, checked: bool):
        for key in ("b", "h", "fc", "Mu_pos", "Mu_neg", "Vu", "Nu"):
            self.s2_widgets[key].setEnabled(not checked)

    def _on_mutu_baja_changed(self):
        data = self.cb_mutu_baja.currentData()
        if data is None:
            self.sp_fy_custom.setEnabled(False)
            self.sp_fy_custom.setValue(self.s1_widgets["fy"].value())
        elif data == "custom":
            self.sp_fy_custom.setEnabled(True)
        else:
            self.sp_fy_custom.setEnabled(False)
            self.sp_fy_custom.setValue(float(data))

    def activate_and_calculate(self) -> bool:
        return self.run_all_calculations(force_activate=True)

    def _run_structural_solver(self, prelim_obj: PreliminaryInput) -> AnalisaStruktur:
        solver = AnalisaStruktur(prelim_obj)
        for m_name in ("hitung", "analyze", "run", "solve", "calculate"):
            fn = getattr(solver, m_name, None)
            if callable(fn):
                res = fn()
                return res if res is not None else solver
        return solver

    def _build_design_input(self) -> DesignInput:
        L_m = float(getattr(self.struct_res, "L", self.prelim_inp.L))
        candidates = {
            "b": self.s2_widgets["b"].value(),
            "h": self.s2_widgets["h"].value(),
            "cover": self.s2_widgets["cover"].value(),
            "selimut": self.s2_widgets["cover"].value(),
            "L": L_m,
            "L_m": L_m,
            "L_mm": L_m * 1000.0,
            "fc": self.s2_widgets["fc"].value(),
            "jenis_tarik": f"{self.cb_jenis_tarik.currentText()} (D)" if self.cb_jenis_tarik.currentText() == "Ulir" else "Polos (Ø)",
            "db": float(self.cb_db_tarik.currentData() or 19.0),
            "fy": self.sp_fy_custom.value(),
            "jenis_tekan": f"{self.cb_jenis_tekan.currentText()} (D)" if self.cb_jenis_tekan.currentText() == "Ulir" else "Polos (Ø)",
            "dbc": float(self.cb_db_tekan.currentData() or 19.0),
            "jenis_sengkang": "Polos (Ø)" if self.cb_jenis_sengkang.currentText() == "Polos" else "Ulir (D)",
            "ds": float(self.cb_ds_sengkang.currentData() or 10.0),
            "fyt": self.sp_fyt.value(),
            "nlegs": self.sp_nlegs.value(),
            "Mu_pos": self.s2_widgets["Mu_pos"].value(),
            "Mu_neg": self.s2_widgets["Mu_neg"].value(),
            "Vu": self.s2_widgets["Vu"].value(),
            "Nu": self.s2_widgets["Nu"].value(),
            "support_idx": self.cb_support.currentIndex(),
        }
        sig = inspect.signature(DesignInput)
        valid_kwargs = {k: v for k, v in candidates.items() if k in sig.parameters}
        return DesignInput(**valid_kwargs)

    @staticmethod
    def _normalize_design_result(raw_dr: dict, dinp: DesignInput) -> dict:
        if not isinstance(raw_dr, dict):
            return {}
        dr = dict(raw_dr)

        if "phiMn" not in dr:
            for k in ("phi_Mn", "phiMn_pos", "phi_mn_pos", "phi_mn"):
                if k in dr:
                    dr["phiMn"] = dr[k]
                    break
        if "phiMn_neg" not in dr:
            for k in ("phi_Mn_neg", "phi_mn_neg"):
                if k in dr:
                    dr["phiMn_neg"] = dr[k]
                    break
            else:
                dr["phiMn_neg"] = dr.get("phiMn", 0.0)

        if "phiVn" not in dr:
            for k in ("phi_Vn", "phi_vn"):
                if k in dr:
                    dr["phiVn"] = dr[k]
                    break
        if "phiPn" not in dr:
            for k in ("phi_Pn", "phi_pn"):
                if k in dr:
                    dr["phiPn"] = dr[k]
                    break

        nu_val = float(getattr(dinp, "Nu", 0.0))
        mu_pos_val = float(getattr(dinp, "Mu_pos", 0.0))
        mu_neg_val = float(getattr(dinp, "Mu_neg", 0.0))
        vu_val = float(getattr(dinp, "Vu", 0.0))
        cover_val = float(getattr(dinp, "cover", getattr(dinp, "selimut", 40.0)))
        ds_val = float(getattr(dinp, "ds", 10.0))
        db_val = float(getattr(dinp, "db", 19.0))
        dbc_val = float(getattr(dinp, "dbc", db_val))

        phi_pn = max(float(dr.get("phiPn", 0.0)), 1e-6)
        phi_mn = max(float(dr.get("phiMn", 0.0)), 1e-6)
        phi_mn_neg = max(float(dr.get("phiMn_neg", phi_mn)), 1e-6)
        phi_vn = max(float(dr.get("phiVn", 0.0)), 1e-6)

        dr.setdefault("ratio_n", abs(nu_val) / phi_pn if dr.get("phiPn", 0) > 0 else 0.0)
        dr.setdefault("ratio_m", abs(mu_pos_val) / phi_mn if dr.get("phiMn", 0) > 0 else 0.0)
        dr.setdefault("ratio_m_neg", abs(mu_neg_val) / phi_mn_neg if dr.get("phiMn_neg", 0) > 0 else 0.0)
        dr.setdefault("ratio_v", abs(vu_val) / phi_vn if dr.get("phiVn", 0) > 0 else 0.0)

        j_tarik = str(getattr(dinp, "jenis_tarik", "Ulir (D)"))
        j_tekan = str(getattr(dinp, "jenis_tekan", "Ulir (D)"))
        j_sengkang = str(getattr(dinp, "jenis_sengkang", "Polos (Ø)"))

        dr.setdefault("sym_b", "D" if "Ulir" in j_tarik else "Ø")
        dr.setdefault("sym_c", "D" if "Ulir" in j_tekan else "Ø")
        dr.setdefault("sym_s", "Ø" if "Polos" in j_sengkang else "D")

        if "n" not in dr:
            for k in ("n_tarik", "n_lap", "jumlah_tarik"):
                if k in dr:
                    dr["n"] = dr[k]
                    break
        if "n" in dr:
            dr.setdefault("n_tump", dr.get("n_tekan", dr["n"]))
            dr.setdefault("s", dr.get("spasi", dr.get("s_sengkang", 150.0)))
            dr.setdefault("c", dr.get("c_lap", 0.0))
            dr.setdefault("layers", [int(dr["n"])])
            dr.setdefault("ys", [cover_val + ds_val + db_val / 2.0])
            dr.setdefault("layers_tump", [int(dr["n_tump"])])
            dr.setdefault("ys_tump", [cover_val + ds_val + dbc_val / 2.0])
        return dr

    def run_all_calculations(self, force_activate: bool = False) -> bool:
        if not force_activate and not self.has_active_data:
            self._render_empty_state()
            return False

        try:
            self.prelim_inp.nama_balok = self.ed_nama_balok.text().strip() or "B1 - Balok"
            self.prelim_inp.nama_panel = self.ed_nama_panel.text().strip() or "Panel P1"
            self.prelim_inp.jumlah_balok = int(self.sp_jumlah_balok.value())
            self.prelim_inp.mode_nim = self.rb_nim.isChecked()
            self.prelim_inp.nim = self.ed_nim.text().strip() or "D1011211128"
            self.prelim_inp.jenis_bentang_tinjauan = self.cb_jenis_tinjauan.currentText()
            self.prelim_inp.jenis_bentang_pasangan = self.cb_jenis_pasangan.currentText()
            for k, w in self.s1_widgets.items():
                if hasattr(self.prelim_inp, k):
                    setattr(self.prelim_inp, k, w.value())

            self.struct_res = self._run_structural_solver(self.prelim_inp)

            self.cb_mutu_baja.setItemText(0, f"Ikuti Tahap 1 • {self.prelim_inp.fy:g} MPa")
            if self.cb_mutu_baja.currentData() is None:
                self.sp_fy_custom.blockSignals(True)
                self.sp_fy_custom.setValue(self.prelim_inp.fy)
                self.sp_fy_custom.blockSignals(False)

            if self.chk_sync_s1.isChecked():
                sync_map = {
                    "b": self.prelim_inp.b,
                    "h": self.prelim_inp.h,
                    "fc": self.prelim_inp.fc,
                    "Mu_pos": round(float(getattr(self.struct_res, "mu_lap_ab", 0.0)), 3),
                    "Mu_neg": round(float(getattr(self.struct_res, "mu_neg", 0.0)), 3),
                    "Vu": round(float(getattr(self.struct_res, "vu_max", 0.0)), 3),
                    "Nu": round(float(getattr(self.struct_res, "nu_max", 0.0)), 3),
                }
                for k, val in sync_map.items():
                    w = self.s2_widgets[k]
                    w.blockSignals(True)
                    w.setValue(val)
                    w.blockSignals(False)
                for key in ("b", "h", "fc", "Mu_pos", "Mu_neg", "Vu", "Nu"):
                    self.s2_widgets[key].setEnabled(False)

            self.design_inp = self._build_design_input()
            raw_design = design_beam_rc(self.design_inp)
            self.design_res = self._normalize_design_result(raw_design, self.design_inp)

            self.has_active_data = True
            self._render_outputs()
            return True
        except Exception as exc:
                    err_detail = traceback.format_exc()
                    print(err_detail)
                    parent_w = self.input_modal if (self.input_modal and self.input_modal.isVisible()) else self
                    QMessageBox.critical(
                        parent_w,
                        "Kesalahan Perhitungan",
                        f"Terjadi kesalahan pada proses analisis/desain:\n{type(exc).__name__}: {exc}\n\n{err_detail}",
                    )
                    return False

    def _animate_bar(self, anim: QVariantAnimation, bar: QProgressBar, target_val: int):
        anim.stop()
        anim.setStartValue(bar.value())
        anim.setEndValue(target_val)
        anim.start()

    def _render_empty_state(self):
        p = self.pal
        self.kpi1.set_data("-", "Klik Input Data Parameter", "KOSONG", "ok")
        self.kpi2.set_data("-", "Belum ada gaya normal", "NFD", "ok")
        self.kpi3.set_data("-", "Belum ada gaya geser", "SFD", "ok")
        self.kpi4.set_data("-", "Belum ada momen lentur", "BMD", "ok")

        for bar in (self.bar_n, self.bar_m, self.bar_v):
            bar.setValue(0)
            bar.setFormat("0.0% (SIAP)")
            bar.setStyleSheet(f"QProgressBar::chunk {{ background-color: {p['acc']}; border-radius: 5px; }}")

        self.diagram_view.set_data(None, {}, p, has_data=False)
        self.section_tumpuan_view.update_data(self.design_inp, {}, p, has_data=False)
        self.section_lapangan_view.update_data(self.design_inp, {}, p, has_data=False)
        self._update_report_view(preserve_scroll=False)

    def _render_outputs(self):
        if not self.has_active_data:
            self._render_empty_state()
            return

        sr, dr, di, p = self.struct_res, self.design_res, self.design_inp, self.pal
        u_raw = str(getattr(sr, "u_terpilih", "U2"))
        u_code = u_raw if u_raw.startswith("U") else u_raw.replace("WQ", "U")
        hasil_komb = getattr(sr, "hasil_kombinasi", {})
        combo_formula = hasil_komb.get(u_raw, {}).get("formula", "1.2D + 1.6L")

        va_v = float(getattr(sr, "va", 0.0))
        vb_v = float(getattr(sr, "vb", 0.0))
        b_amp = str(getattr(sr, "bentuk_amplop", "Trapesium")).split()[0]

        self.kpi1.set_data(
            f"{u_code} ({combo_formula})",
            f"VA={va_v:.1f} kN | VB={vb_v:.1f} kN ({b_amp})",
            u_code,
            "ok",
        )

        nu_m = float(getattr(sr, "nu_max", 0.0))
        vu_m = float(getattr(sr, "vu_max", 0.0))
        mu_p = float(getattr(sr, "mu_lap_ab", 0.0))
        mu_n = float(getattr(sr, "mu_neg", 0.0))

        if "n" in dr:
            ratio_n = float(dr.get("ratio_n", 0.0))
            ratio_v = float(dr.get("ratio_v", 0.0))
            ratio_m = float(dr.get("ratio_m", 0.0))
            ratio_m_neg = float(dr.get("ratio_m_neg", 0.0))

            st_n = "ok" if ratio_n <= 1.0 else "bad"
            self.kpi2.set_data(
                f"Nu = {nu_m:.2f} kN",
                f"Kapasitas φPn = {float(dr.get('phiPn', 0.0)):.1f} kN",
                "AMAN" if st_n == "ok" else "OVER",
                st_n,
            )

            st_v = "ok" if ratio_v <= 1.0 else "bad"
            self.kpi3.set_data(
                f"Vu = {vu_m:.2f} kN",
                f"Sengkang {dr['sym_s']}{di.ds:g}-{float(dr['s']):.0f} • φVn={float(dr.get('phiVn', 0.0)):.1f} kN",
                "AMAN" if st_v == "ok" else "OVER",
                st_v,
            )

            st_m = "ok" if (ratio_m <= 1.0 and ratio_m_neg <= 1.0) else "bad"
            lap_code = f"{dr['n']}{dr['sym_b']}{di.db:g}-{float(dr['s']):.0f}"
            tump_code = f"{dr['n_tump']}{dr['sym_c']}{di.dbc:g}"
            self.kpi4.set_data(
                f"M+={mu_p:.1f} | M-={mu_n:.1f} kNm",
                f"Lap: {lap_code} | Tump: {tump_code}",
                "AMAN" if st_m == "ok" else "OVER",
                st_m,
            )

            for anim, bar, ratio in (
                (self._anim_n, self.bar_n, ratio_n),
                (self._anim_m, self.bar_m, ratio_m),
                (self._anim_v, self.bar_v, ratio_v),
            ):
                col = p["ok"] if ratio <= 0.85 else (p["warn"] if ratio <= 1.0 else p["bad"])
                pct_real = min(int(round(ratio * 100.0)), 100)
                self._animate_bar(anim, bar, pct_real)
                bar.setFormat(f"{ratio * 100:.1f}% ({'AMAN' if ratio <= 1.0 else 'OVER'})")
                bar.setStyleSheet(f"QProgressBar::chunk {{ background-color: {col}; border-radius: 5px; }}")
        else:
            self.kpi2.set_data(f"Nu = {nu_m:.2f} kN", "-", "GAGAL", "bad")
            self.kpi3.set_data(f"Vu = {vu_m:.2f} kN", "-", "GAGAL", "bad")
            self.kpi4.set_data(f"M+={mu_p:.1f} | M-={mu_n:.1f}", "Perbesar penampang", "OVER", "bad")
            self.bar_n.setValue(0)
            self.bar_m.setValue(0)
            self.bar_v.setValue(0)

        self.diagram_view.set_data(sr, dr, p, has_data=True)
        self.section_tumpuan_view.update_data(di, dr, p, has_data=True)
        self.section_lapangan_view.update_data(di, dr, p, has_data=True)
        self._update_report_view(preserve_scroll=True)

    def _struct_summary_payload(self) -> dict:
        fn = getattr(self.struct_res, "to_summary_dict", None)
        if callable(fn):
            return fn()
        return {
            "L": getattr(self.struct_res, "L", self.prelim_inp.L),
            "u_terpilih": getattr(self.struct_res, "u_terpilih", "U2"),
            "bentuk_amplop": getattr(self.struct_res, "bentuk_amplop", "Trapesium"),
            "mu_lap_ab": getattr(self.struct_res, "mu_lap_ab", 0.0),
            "mu_neg": getattr(self.struct_res, "mu_neg", 0.0),
            "vu_max": getattr(self.struct_res, "vu_max", 0.0),
            "nu_max": getattr(self.struct_res, "nu_max", 0.0),
        }

    # --- CRUD REKAPITULASI ---
    def _update_crud_buttons_state(self):
        self.btn_tbl_undo.setEnabled(self.repo.can_undo())
        self.btn_tbl_redo.setEnabled(self.repo.can_redo())

    def _set_edit_mode(self, idx: int | None):
        self.editing_record_idx = idx if (idx is not None and 0 <= idx < len(self.repo.records)) else None
        if self.input_modal is not None:
            self.input_modal.sync_crud_button_label()

    def _add_beam_to_table(self) -> bool:
        try:
            if not self.has_active_data or self.struct_res is None or not self.design_res:
                if not self.activate_and_calculate():
                    return False

            dr = self.design_res or {}
            if "n" not in dr:
                QMessageBox.warning(
                    self,
                    "Penampang Tidak Memenuhi",
                    dr.get("error", "Penampang belum memenuhi syarat batas SNI 2847:2019."),
                )
                return False

            if self.editing_record_idx is not None and 0 <= self.editing_record_idx < len(self.repo.records):
                updated = self.repo.update_record(
                    self.editing_record_idx,
                    self.prelim_inp,
                    self._struct_summary_payload(),
                    self.design_inp,
                    self.design_res,
                )
                self._set_edit_mode(None)
                self._refresh_records_table()
                self._update_crud_buttons_state()
                self._update_report_view(preserve_scroll=True)
                self._notify(f"Perubahan '{updated['nama']}' berhasil disimpan.", "success")
                return True

            added = self.repo.add_record(
                self.prelim_inp,
                self._struct_summary_payload(),
                self.design_inp,
                self.design_res,
            )
            self._refresh_records_table()
            self._update_crud_buttons_state()
            self._update_report_view(preserve_scroll=True)
            self._notify(
                f"Balok '{added['nama']}' berhasil ditambahkan ke tabel rekapitulasi.",
                "success",
            )
            return True

        except Exception as exc:
            QMessageBox.critical(
                self,
                "Gagal Menambahkan Data",
                f"Terjadi kesalahan saat menambah data balok:\n{exc}\n\n{traceback.format_exc()}",
            )
            return False

    def _begin_edit_selected_record(self):
        row = self.tbl_records.currentRow()
        if row < 0:
            self._notify("Pilih baris balok pada tabel untuk diedit", "warning")
            return
        orig_idx = self.tbl_records.item(row, 0).data(Qt.UserRole)
        rec = self.repo.records[orig_idx]
        p_data = rec.get("raw_prelim", {})
        self.ed_nama_balok.setText(p_data.get("nama_balok", rec["nama"]))
        self.ed_nama_panel.setText(p_data.get("nama_panel", rec.get("panel", "Panel P1")))
        self.sp_jumlah_balok.setValue(int(p_data.get("jumlah_balok", rec.get("jumlah", 1))))
        self.rb_nim.setChecked(bool(p_data.get("mode_nim", True)))
        self.ed_nim.setText(str(p_data.get("nim", "D1011211128")))
        self.cb_jenis_tinjauan.setCurrentText(p_data.get("jenis_bentang_tinjauan", "Portal Memanjang"))
        self.cb_jenis_pasangan.setCurrentText(p_data.get("jenis_bentang_pasangan", "Portal Melintang"))
        for k, w in self.s1_widgets.items():
            if k in p_data:
                w.setValue(float(p_data[k]))
        self._sync_stage1_lock_state()
        self._set_edit_mode(orig_idx)
        self._open_input_modal()

    def _toggle_edit_selected_record(self):
        if self.editing_record_idx is not None and 0 <= self.editing_record_idx < len(self.repo.records):
            updated = self.repo.update_record(
                self.editing_record_idx,
                self.prelim_inp,
                self._struct_summary_payload(),
                self.design_inp,
                self.design_res,
            )
            self._set_edit_mode(None)
            self._refresh_records_table()
            self._update_crud_buttons_state()
            self._update_report_view(preserve_scroll=True)
            self._notify(f"Perubahan '{updated['nama']}' disimpan", "success")

    def _delete_selected_record(self):
        row = self.tbl_records.currentRow()
        if row < 0:
            self._notify("Pilih baris balok yang ingin dihapus", "warning")
            return
        orig_idx = self.tbl_records.item(row, 0).data(Qt.UserRole)
        nama = self.repo.records[orig_idx]["nama"]
        self.repo.remove_record(orig_idx)
        if self.editing_record_idx == orig_idx:
            self._set_edit_mode(None)
        elif self.editing_record_idx is not None and self.editing_record_idx > orig_idx:
            self._set_edit_mode(self.editing_record_idx - 1)
        self._refresh_records_table()
        self._update_crud_buttons_state()
        self._update_report_view(preserve_scroll=True)
        self._notify(f"Data '{nama}' dihapus", "danger")

    def _undo_records(self):
        if self.repo.undo():
            self._set_edit_mode(None)
            self._refresh_records_table()
            self._update_crud_buttons_state()
            self._update_report_view(preserve_scroll=True)
            self._notify("Undo berhasil diterapkan", "info")

    def _redo_records(self):
        if self.repo.redo():
            self._set_edit_mode(None)
            self._refresh_records_table()
            self._update_crud_buttons_state()
            self._update_report_view(preserve_scroll=True)
            self._notify("Redo berhasil diterapkan", "info")

    def _refresh_records_table(self):
        query = self.ed_search.text().strip().lower()
        status_filter = self.cb_filter_status.currentText()
        sort_idx = self.cb_sort_by.currentIndex()

        indexed = list(enumerate(self.repo.records))
        filtered = []
        for idx, r in indexed:
            if status_filter != "Semua Status" and r["status"] != status_filter:
                continue
            if query:
                haystack = f"{r['nama']} {r.get('panel', '')} {r['tul_tarik']} {r['sengkang']} {r['status']}".lower()
                if query not in haystack:
                    continue
            filtered.append((idx, r))

        if sort_idx == 1:
            filtered.sort(key=lambda item: item[1]["nama"].lower())
        elif sort_idx == 2:
            filtered.sort(key=lambda item: item[1].get("jumlah", 1), reverse=True)
        elif sort_idx == 3:
            filtered.sort(key=lambda item: item[1]["mu_pos"], reverse=True)
        elif sort_idx == 4:
            order = {"AMAN": 0, "PERINGATAN": 1, "OVER": 2}
            filtered.sort(key=lambda item: order.get(item[1]["status"], 9))

        total_unit = sum(max(1, int(r.get("jumlah", 1))) for _, r in filtered)
        self.tbl_records.setRowCount(len(filtered))
        if len(filtered) == len(self.repo.records):
            self.lbl_rec_count.setText(f"({len(self.repo.records)} tipe • {total_unit} unit)")
        else:
            self.lbl_rec_count.setText(f"({len(filtered)}/{len(self.repo.records)} tipe)")

        for row_idx, (orig_idx, r) in enumerate(filtered):
            vals = [
                str(orig_idx + 1),
                r["nama"],
                r.get("panel", "-"),
                f"{r.get('jumlah', 1)}",
                r.get("tipe_amplop", "-"),
                r["dimensi"],
                r["kombinasi"],
                f"{r['mu_pos']:.1f}/{r['mu_neg']:.1f}",
                f"{r['vu']:.1f}",
                f"{r.get('nu', 0.0):.1f}",
                r["tul_tarik"],
                r["tul_tekan"],
                r["sengkang"],
                r["status"],
            ]
            for col_idx, text in enumerate(vals):
                item = QTableWidgetItem(text)
                item.setData(Qt.UserRole, orig_idx)
                if col_idx in (0, 3, 4, 5, 6, 10, 11, 12, 13):
                    item.setTextAlignment(Qt.AlignCenter)
                if col_idx == 13:
                    col_hex = self.pal["ok"] if r["status"] == "AMAN" else (self.pal["warn"] if r["status"] == "PERINGATAN" else self.pal["bad"])
                    item.setForeground(QColor(col_hex))
                    f = item.font()
                    f.setBold(True)
                    item.setFont(f)
                self.tbl_records.setItem(row_idx, col_idx, item)

    def _apply_theme(self, notify: bool = True):
        mode = "dark" if self.dark_mode else "light"
        self.pal = PALETTES[mode]

        self.btn_theme.set_icon_key("theme_sun" if self.dark_mode else "theme_moon")

        for mb in self.all_modern_buttons:
            mb.set_palette(self.pal)
        for sp in self.all_splitters:
            sp.set_palette(self.pal)
        for kc in self.kpi_cards:
            kc.set_palette(self.pal)

        self.setStyleSheet(build_qss(mode, self.pal))
        for cb in self.all_combos:
            self._sync_combo_popup_palette(cb)

        self.diagram_view.set_palette(self.pal)
        self.section_tumpuan_view.pal = self.pal
        self.section_tumpuan_view.update()
        self.section_lapangan_view.pal = self.pal
        self.section_lapangan_view.update()
        self.report_browser.setStyleSheet(
            f"QTextBrowser#report_view {{ background-color: {self.pal['card']}; color: {self.pal['text']}; border: none; padding: 0px; margin: 0px; }}"
        )
        self.report_browser.viewport().setStyleSheet(f"background-color: {self.pal['card']};")

        self._refresh_records_table()
        if notify:
            self._notify(f"Tema diubah ke {'Mode Gelap' if self.dark_mode else 'Mode Terang'}", "info")

    def _toggle_theme(self):
        self.dark_mode = not self.dark_mode
        self._apply_theme(notify=True)
        if self.has_active_data:
            self._render_outputs()
        else:
            self._render_empty_state()

    def _open_create_project_modal(self):
        try:
            dlg = ProjectModalDialog(self, pal=self.pal)
            if dlg.exec() == QDialog.Accepted:
                if dlg.selected_action == "new_project":
                    self._reset_new_project()
                elif dlg.selected_action == "open_json":
                    self._load_json()
        except Exception as exc:
            self._notify(f"Gagal membuka dialog project: {exc}", "danger")

    def _reset_new_project(self):
        self.repo.records.clear()
        self.repo._undo_stack.clear()
        self.repo._redo_stack.clear()
        self._set_edit_mode(None)
        self._refresh_records_table()
        self._update_crud_buttons_state()

        self.ed_nama_balok.blockSignals(True)
        self.ed_nama_balok.setText("B1 - Balok Utama")
        self.ed_nama_balok.blockSignals(False)

        self.ed_nama_panel.blockSignals(True)
        self.ed_nama_panel.setText("Panel P1 (Lantai 2)")
        self.ed_nama_panel.blockSignals(False)

        self.sp_jumlah_balok.blockSignals(True)
        self.sp_jumlah_balok.setValue(1)
        self.sp_jumlah_balok.blockSignals(False)

        self.rb_nim.blockSignals(True)
        self.rb_nim.setChecked(True)
        self.rb_nim.blockSignals(False)

        self.ed_nim.blockSignals(True)
        self.ed_nim.setText("D1011211128")
        self.ed_nim.blockSignals(False)

        self._sync_stage1_lock_state()
        self._apply_nim_to_widgets()

        self.has_active_data = False
        self._render_empty_state()
        self._notify("Project baru dibuat — seluruh data direset kosong", "success")

    def _save_json(self) -> bool:
        path, _ = QFileDialog.getSaveFileName(
            self, "Simpan File Project JSON", "project_rekayasa_struktur.json", "File Project JSON (*.json)"
        )
        if not path:
            return False
        try:
            payload = {
                "preliminary": asdict(self.prelim_inp),
                "design": asdict(self.design_inp),
                "records": self.repo.records,
            }
            with open(path, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
            self._notify(f"Project disimpan ke {os.path.basename(path)}", "success")
            return True
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Menyimpan", f"Tidak dapat menyimpan project:\n{exc}")
            return False

    def _load_json(self):
        path, _ = QFileDialog.getOpenFileName(self, "Buka File Project JSON", "", "File Project JSON (*.json)")
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            p_data = data.get("preliminary", {})
            self.ed_nama_balok.setText(p_data.get("nama_balok", "B1 - Balok Utama"))
            self.ed_nama_panel.setText(p_data.get("nama_panel", "Panel P1 (Lantai 2)"))
            self.sp_jumlah_balok.setValue(int(p_data.get("jumlah_balok", 1)))
            self.rb_nim.setChecked(bool(p_data.get("mode_nim", True)))
            self.ed_nim.setText(str(p_data.get("nim", "D1011211128")))
            self.cb_jenis_tinjauan.setCurrentText(p_data.get("jenis_bentang_tinjauan", "Portal Memanjang"))
            self.cb_jenis_pasangan.setCurrentText(p_data.get("jenis_bentang_pasangan", "Portal Melintang"))
            for k, w in self.s1_widgets.items():
                if k in p_data:
                    w.setValue(float(p_data[k]))
            self._sync_stage1_lock_state()
            self.repo.records = data.get("records", [])
            self.repo._undo_stack.clear()
            self.repo._redo_stack.clear()
            self._set_edit_mode(None)
            self._refresh_records_table()
            self._update_crud_buttons_state()
            self.activate_and_calculate()
            self._notify("File Project JSON berhasil dibuka", "success")
        except Exception as exc:
            self._notify(f"Gagal membuka file project: {exc}", "danger")

    def _handle_export_csv(self):
        if not self.has_active_data and not self.repo.records:
            self.activate_and_calculate()
        path, _ = QFileDialog.getSaveFileName(
            self, "Simpan Laporan CSV", "laporan_rekayasa_struktur.csv", "File Tabel CSV (*.csv)"
        )
        if not path:
            return
        try:
            export_to_csv(
                path,
                self.prelim_inp,
                self.struct_res,
                self.design_inp,
                self.design_res,
                self.repo.records,
            )
            self._notify(
                f"CSV berhasil diekspor: {os.path.basename(path)}",
                "success",
                action_label="Buka CSV",
                action_path=path,
                duration_ms=6000,
            )
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Ekspor CSV", f"Terjadi kesalahan saat ekspor CSV:\n{exc}")

    def _handle_export_pdf(self):
        if not self.has_active_data and not self.repo.records:
            self.activate_and_calculate()
        opt_dlg = PdfExportSettingsDialog(self, pal=self.pal)
        if opt_dlg.exec() != QDialog.Accepted:
            return
        pdf_opts = opt_dlg.get_options()
        path, _ = QFileDialog.getSaveFileName(
            self,
            "Simpan Laporan PDF",
            "laporan_rekayasa_struktur.pdf",
            "Dokumen Laporan PDF (*.pdf)",
        )
        if not path:
            return
        try:
            sig = inspect.signature(export_to_pdf)
            if "pdf_opts" in sig.parameters:
                export_to_pdf(
                    path,
                    self.prelim_inp,
                    self.struct_res,
                    self.design_inp,
                    self.design_res,
                    self.repo.records,
                    pdf_opts=pdf_opts,
                )
            else:
                export_to_pdf(
                    path,
                    self.prelim_inp,
                    self.struct_res,
                    self.design_inp,
                    self.design_res,
                    self.repo.records,
                )
            self._notify(
                f"PDF berhasil diekspor: {os.path.basename(path)}",
                "success",
                action_label="Buka PDF",
                action_path=path,
                duration_ms=6000,
            )
        except Exception as exc:
            QMessageBox.critical(self, "Gagal Ekspor PDF", f"Terjadi kesalahan saat ekspor PDF:\n{exc}")

    def closeEvent(self, event):
        if self.repo.records:
            dlg = ExitConfirmDialog(self, len(self.repo.records), dark_mode=self.dark_mode)
            dlg.exec()
            if dlg.choice == "save":
                if self._save_json():
                    event.accept()
                else:
                    event.ignore()
            elif dlg.choice == "discard":
                event.accept()
            else:
                event.ignore()
            return

        event.accept()



class ExitConfirmDialog(QDialog):
    """Dialog modern konfirmasi simpan sebelum keluar dengan animasi fade-in & slide-up."""

    def __init__(self, parent: QWidget, record_count: int, dark_mode: bool = False):
        super().__init__(parent)
        self.choice = "cancel"  # "save" | "discard" | "cancel"
        self.setWindowFlags(Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setModal(True)
        self.setFixedWidth(450)

        if dark_mode:
            card_bg = "#131c2e"
            card_brd = "#2b3b59"
            title_col = "#f8fafc"
            body_col = "#cbd5e1"
            badge_bg = "#1e293b"
            badge_fg = "#60a5fa"
            cancel_bg = "#1e293b"
            cancel_fg = "#cbd5e1"
            cancel_hov = "#334155"
            discard_bg = "#3f1d24"
            discard_fg = "#fca5a5"
            discard_brd = "#7f1d1d"
            discard_hov = "#7f1d1d"
        else:
            card_bg = "#ffffff"
            card_brd = "#cbd5e1"
            title_col = "#0f172a"
            body_col = "#475569"
            badge_bg = "#eff6ff"
            badge_fg = "#1d4ed8"
            cancel_bg = "#f1f5f9"
            cancel_fg = "#334155"
            cancel_hov = "#e2e8f0"
            discard_bg = "#fef2f2"
            discard_fg = "#dc2626"
            discard_brd = "#fecaca"
            discard_hov = "#fee2e2"

        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)

        self.card = QFrame()
        self.card.setObjectName("ExitCard")
        self.card.setStyleSheet(f"""
            QFrame#ExitCard {{
                background-color: {card_bg};
                border: 1.5px solid {card_brd};
                border-radius: 14px;
            }}
        """)
        card_lay = QVBoxLayout(self.card)
        card_lay.setContentsMargins(22, 20, 22, 20)
        card_lay.setSpacing(14)

        # Header Row
        hdr_row = QHBoxLayout()
        hdr_row.setSpacing(12)

        icon_lbl = QLabel("💾")
        icon_lbl.setFixedSize(42, 42)
        icon_lbl.setAlignment(Qt.AlignCenter)
        icon_lbl.setStyleSheet(f"""
            background-color: {badge_bg};
            color: {badge_fg};
            border-radius: 10px;
            font-size: 18px;
        """)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        lbl_title = QLabel("Simpan Project Sebelum Keluar?")
        lbl_title.setStyleSheet(f"color: {title_col}; font-size: 14px; font-weight: 700; border: none;")
        lbl_sub = QLabel(f"{record_count} data balok tercatat pada tabel rekapitulasi")
        lbl_sub.setStyleSheet(f"color: {badge_fg}; font-size: 11px; font-weight: 600; border: none;")
        title_box.addWidget(lbl_title)
        title_box.addWidget(lbl_sub)

        btn_x = QPushButton("✕")
        btn_x.setFixedSize(28, 28)
        btn_x.setCursor(Qt.PointingHandCursor)
        btn_x.setStyleSheet(f"""
            QPushButton {{
                background: transparent; color: {body_col}; border: none;
                border-radius: 6px; font-size: 13px; font-weight: bold;
            }}
            QPushButton:hover {{ background-color: {cancel_hov}; color: {title_col}; }}
        """)
        btn_x.clicked.connect(lambda: self._close_with_choice("cancel"))

        hdr_row.addWidget(icon_lbl)
        hdr_row.addLayout(title_box, 1)
        hdr_row.addWidget(btn_x, 0, Qt.AlignTop)
        card_lay.addLayout(hdr_row)

        # Body Message
        lbl_msg = QLabel(
            "Perubahan data balok dan hasil analisis struktur belum disimpan ke file project (.json). "
            "Pilih tindakan sebelum menutup aplikasi:"
        )
        lbl_msg.setWordWrap(True)
        lbl_msg.setStyleSheet(f"color: {body_col}; font-size: 12px; line-height: 1.4; border: none;")
        card_lay.addWidget(lbl_msg)

        # Action Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        btn_cancel = QPushButton("Batal")
        btn_cancel.setCursor(Qt.PointingHandCursor)
        btn_cancel.setFixedHeight(36)
        btn_cancel.setStyleSheet(f"""
            QPushButton {{
                background-color: {cancel_bg}; color: {cancel_fg};
                border: 1px solid {card_brd}; border-radius: 8px;
                padding: 0 14px; font-size: 12px; font-weight: 600;
            }}
            QPushButton:hover {{ background-color: {cancel_hov}; }}
        """)
        btn_cancel.clicked.connect(lambda: self._close_with_choice("cancel"))

        btn_discard = QPushButton("Keluar Tanpa Simpan")
        btn_discard.setCursor(Qt.PointingHandCursor)
        btn_discard.setFixedHeight(36)
        btn_discard.setStyleSheet(f"""
            QPushButton {{
                background-color: {discard_bg}; color: {discard_fg};
                border: 1px solid {discard_brd}; border-radius: 8px;
                padding: 0 14px; font-size: 12px; font-weight: 600;
            }}
            QPushButton:hover {{ background-color: {discard_hov}; }}
        """)
        btn_discard.clicked.connect(lambda: self._close_with_choice("discard"))

        btn_save = QPushButton("Simpan Project")
        btn_save.setCursor(Qt.PointingHandCursor)
        btn_save.setFixedHeight(36)
        btn_save.setStyleSheet("""
            QPushButton {
                background-color: #2563eb; color: #ffffff;
                border: none; border-radius: 8px;
                padding: 0 16px; font-size: 12px; font-weight: 700;
            }
            QPushButton:hover { background-color: #1d4ed8; }
        """)
        btn_save.clicked.connect(lambda: self._close_with_choice("save"))

        btn_row.addWidget(btn_cancel)
        btn_row.addStretch(1)
        btn_row.addWidget(btn_discard)
        btn_row.addWidget(btn_save)
        card_lay.addLayout(btn_row)

        outer.addWidget(self.card)

        # Opacity Effect untuk Animasi Smooth
        self._fx = QGraphicsOpacityEffect(self.card)
        self._fx.setOpacity(0.0)
        self.card.setGraphicsEffect(self._fx)

    def showEvent(self, event):
        super().showEvent(event)
        if self.parentWidget():
            p_geo = self.parentWidget().geometry()
            tx = p_geo.center().x() - self.width() // 2
            ty = p_geo.center().y() - self.height() // 2
            self.move(tx, ty + 14)

            self._anim_pos = QPropertyAnimation(self, b"pos", self)
            self._anim_pos.setDuration(220)
            self._anim_pos.setStartValue(QPoint(tx, ty + 14))
            self._anim_pos.setEndValue(QPoint(tx, ty))
            self._anim_pos.setEasingCurve(QEasingCurve.OutCubic)
            self._anim_pos.start()

        self._anim_op = QPropertyAnimation(self._fx, b"opacity", self)
        self._anim_op.setDuration(220)
        self._anim_op.setStartValue(0.0)
        self._anim_op.setEndValue(1.0)
        self._anim_op.setEasingCurve(QEasingCurve.OutCubic)
        self._anim_op.start()

    def _close_with_choice(self, choice: str):
        self.choice = choice
        self._anim_out = QPropertyAnimation(self._fx, b"opacity", self)
        self._anim_out.setDuration(140)
        self._anim_out.setStartValue(self._fx.opacity())
        self._anim_out.setEndValue(0.0)
        self._anim_out.setEasingCurve(QEasingCurve.InCubic)
        self._anim_out.finished.connect(self.accept if choice != "cancel" else self.reject)
        self._anim_out.start()