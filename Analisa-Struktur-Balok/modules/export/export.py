# -*- coding: utf-8 -*-
"""
modules/export/export.py
Modul Laporan HTML, Ekspor CSV, dan Ekspor Dokumen PDF Standar Rekayasa Struktur
(SNI 1727:2020 & SNI 2847:2019) — Siklus Presisi 3 Halaman Penuh per Data Balok:
- Halaman 1 Siklus (Hal. 1, 4, 7...): 1. Nama Data, A. Spesifikasi, B. Reaksi & Kombinasi, C. Gaya Dalam + Distribusi Pias
- Halaman 2 Siklus (Hal. 2, 5, 8...): Header Mini + Judul D + Diagram Gaya-Gaya Dalam (1 Halaman Utuh Tanpa Terpisah)
- Halaman 3 Siklus (Hal. 3, 6, 9...): Header Mini + Judul E + Desain Penampang & Detailing SNI (1 Halaman Utuh Presisi)
Lisensi: MIT License
"""

import base64
import csv
import html as html_lib
import math
from datetime import datetime
from types import SimpleNamespace
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PySide6.QtCore import QBuffer, QIODevice, QMarginsF, QPointF, QRectF, QSizeF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QImage,
    QPageLayout,
    QPageSize,
    QPainter,
    QPdfWriter,
    QPen,
    QPolygonF,
    QTextDocument,
)

from modules.database.data import DesignInput, PreliminaryInput


def _esc(val: Any) -> str:
    return html_lib.escape(str(val))


def _qimage_to_base64(img: QImage) -> str:
    buf = QBuffer()
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    return base64.b64encode(bytes(buf.data())).decode("ascii")


def _pt_to_px(pt: float, dpi: float = 300.0) -> int:
    """Konversi eksak poin tipografi (1/72 inci) ke piksel perangkat cetak."""
    return max(1, int(round(pt * dpi / 72.0)))


def _calc_optimal_single_line_pt(
    table_specs: List[Tuple[List[float], List[List[str]]]],
    content_width_px: int,
    cell_pad_px: int,
    pdf_dpi: float = 300.0,
    start_pt: float = 12.0,
    min_pt: float = 6.5,
) -> float:
    """
    Menghitung ukuran font (pt) optimal mulai dari 12.0 pt agar setiap sel pada
    seluruh tabel muat tepat 1 baris teks tanpa wrapping ke baris kedua.
    """
    pt = start_pt
    horizontal_overhead = (2.0 * cell_pad_px) + 12.0

    while pt >= min_pt:
        f = QFont("Segoe UI")
        f.setPixelSize(_pt_to_px(pt, pdf_dpi))
        f.setBold(True)
        fm = QFontMetricsF(f)

        fits_all = True
        for col_ratios, rows in table_specs:
            for row in rows:
                for col_idx, cell_text in enumerate(row):
                    if col_idx >= len(col_ratios):
                        continue
                    col_w_px = content_width_px * col_ratios[col_idx] - horizontal_overhead
                    txt_w_px = fm.horizontalAdvance(str(cell_text))
                    if txt_w_px > col_w_px:
                        fits_all = False
                        break
                if not fits_all:
                    break
            if not fits_all:
                break

        if fits_all:
            return pt
        pt = round(pt - 0.25, 2)

    return min_pt


def _draw_pill_badge(
    qp: QPainter,
    cx: float,
    cy: float,
    text: str,
    bg_hex: str,
    fg_hex: str = "#ffffff",
    font_px: int = 24,
) -> None:
    font = QFont("Segoe UI")
    font.setPixelSize(font_px)
    font.setBold(True)
    qp.setFont(font)

    fm = QFontMetricsF(font)
    tw = fm.horizontalAdvance(text)
    th = fm.height()
    pad_x = 14.0
    pad_y = 6.0
    rect = QRectF(cx - (tw * 0.5 + pad_x), cy - (th * 0.5 + pad_y), tw + 2.0 * pad_x, th + 2.0 * pad_y)

    qp.setPen(Qt.NoPen)
    qp.setBrush(QBrush(QColor(bg_hex)))
    qp.drawRoundedRect(rect, rect.height() * 0.45, rect.height() * 0.45)

    qp.setPen(QColor(fg_hex))
    qp.drawText(rect, Qt.AlignCenter, text)


def _paint_diagrams_canvas(
    qp: QPainter,
    target_rect: QRectF,
    struct_res: Any,
    design_res: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Menggambar Diagram Gaya-Gaya Dalam (Skema Beban, NFD, SFD, BMD) langsung
    ke dalam `target_rect` pada resolusi 300 DPI tanpa terpotong atau terpisah.
    """
    qp.save()
    qp.translate(target_rect.topLeft())
    width = float(target_rect.width())
    height = float(target_rect.height())

    x_arr = np.asarray(getattr(struct_res, "x", getattr(struct_res, "x_arr", [])), dtype=float)
    n_arr = np.asarray(getattr(struct_res, "N", getattr(struct_res, "n_arr", [])), dtype=float)
    v_arr = np.asarray(getattr(struct_res, "V", getattr(struct_res, "v_arr", [])), dtype=float)
    m_arr = np.asarray(getattr(struct_res, "M", getattr(struct_res, "m_arr", [])), dtype=float)
    q_arr = np.asarray(getattr(struct_res, "q_dist", getattr(struct_res, "q_arr", [])), dtype=float)

    qp.setPen(QPen(QColor("#cbd5e1"), 2.4))
    qp.setBrush(QBrush(QColor("#ffffff")))
    qp.drawRoundedRect(QRectF(1, 1, width - 2, height - 2), 12, 12)

    if len(x_arr) < 2:
        qp.setPen(QColor("#475569"))
        f_empty = QFont("Segoe UI")
        f_empty.setPixelSize(34)
        qp.setFont(f_empty)
        qp.drawText(QRectF(0, 0, width, height), Qt.AlignCenter, "Data diagram gaya dalam belum tersedia.")
        qp.restore()
        return

    a1 = float(getattr(struct_res, "a1", 0.0))
    L = float(getattr(struct_res, "L", 6.0))
    a2 = float(getattr(struct_res, "a2", 0.0))
    L_tot = max(0.01, float(getattr(struct_res, "L_total", a1 + L + a2)))
    va = float(getattr(struct_res, "va", 0.0))
    vb = float(getattr(struct_res, "vb", 0.0))
    p_pusat = float(getattr(struct_res, "wp", getattr(struct_res, "p_terpusat", 0.0)))
    q_maks = float(getattr(struct_res, "wq", getattr(struct_res, "q_maks", 0.0)))
    u_terp = str(getattr(struct_res, "u_terpilih", "U2"))
    bentuk_amp = str(getattr(struct_res, "bentuk_amplop", "Trapesium"))

    dr = design_res or {}
    phiPn = float(dr.get("phiPn", 0.0))
    phiVn = float(dr.get("phiVn", 0.0))
    phiMn = float(dr.get("phiMn", 0.0))
    phiMn_neg = float(dr.get("phiMn_neg", 0.0))

    margin_l = 108.0
    margin_r = 42.0
    plot_w = width - margin_l - margin_r

    def x_to_px(xv: float) -> float:
        return margin_l + (xv / L_tot) * plot_w

    xa_px = x_to_px(a1)
    xb_px = x_to_px(a1 + L)

    # 1. SKEMA BEBAN & PERLETAKAN
    y_beam = height * 0.115
    f_top = QFont("Segoe UI")
    f_top.setPixelSize(27)
    f_top.setBold(True)
    qp.setFont(f_top)
    qp.setPen(QColor("#1e3a8a"))
    qp.drawText(
        QRectF(margin_l, 16, plot_w, 36),
        Qt.AlignLeft | Qt.AlignVCenter,
        f"Skema Pembebanan & Perletakan • Kombinasi {u_terp} • Amplop {bentuk_amp} • q_maks = {q_maks:.2f} kN/m",
    )

    if len(q_arr) == len(x_arr) and np.max(np.abs(q_arr)) > 1e-6:
        q_peak = float(np.max(np.abs(q_arr)))
        max_q_h = height * 0.052
        poly = QPolygonF()
        poly.append(QPointF(x_to_px(float(x_arr[0])), y_beam))
        for xi, qi in zip(x_arr, q_arr):
            h_q = (abs(float(qi)) / q_peak) * max_q_h
            poly.append(QPointF(x_to_px(float(xi)), y_beam - h_q))
        poly.append(QPointF(x_to_px(float(x_arr[-1])), y_beam))
        qp.setPen(QPen(QColor("#1d4ed8"), 3.0))
        qp.setBrush(QBrush(QColor(29, 78, 216, 36)))
        qp.drawPolygon(poly)

    if abs(p_pusat) > 1e-6:
        xm_px = (xa_px + xb_px) * 0.5
        qp.setPen(QPen(QColor("#dc2626"), 4.5))
        qp.drawLine(QPointF(xm_px, y_beam - 88), QPointF(xm_px, y_beam - 8))
        qp.drawLine(QPointF(xm_px, y_beam - 8), QPointF(xm_px - 12, y_beam - 26))
        qp.drawLine(QPointF(xm_px, y_beam - 8), QPointF(xm_px + 12, y_beam - 26))
        _draw_pill_badge(qp, xm_px + 108, y_beam - 72, f"Pu = {p_pusat:.2f} kN", "#dc2626", "#ffffff", 24)

    qp.setPen(QPen(QColor("#0f172a"), 7.0))
    qp.drawLine(QPointF(x_to_px(0.0), y_beam), QPointF(x_to_px(L_tot), y_beam))

    f_sup = QFont("Segoe UI")
    f_sup.setPixelSize(24)
    f_sup.setBold(True)
    qp.setFont(f_sup)

    tri_a = QPolygonF([QPointF(xa_px, y_beam + 6), QPointF(xa_px - 15, y_beam + 28), QPointF(xa_px + 15, y_beam + 28)])
    qp.setPen(QPen(QColor("#047857"), 2.4))
    qp.setBrush(QBrush(QColor("#10b981")))
    qp.drawPolygon(tri_a)
    qp.setPen(QColor("#047857"))
    qp.drawText(QRectF(xa_px - 125, y_beam + 32, 250, 28), Qt.AlignCenter, f"VA = {va:.2f} kN")

    tri_b = QPolygonF([QPointF(xb_px, y_beam + 6), QPointF(xb_px - 15, y_beam + 26), QPointF(xb_px + 15, y_beam + 26)])
    qp.setPen(QPen(QColor("#b45309"), 2.4))
    qp.setBrush(QBrush(QColor("#f59e0b")))
    qp.drawPolygon(tri_b)
    qp.drawEllipse(QPointF(xb_px - 8, y_beam + 30), 3.8, 3.8)
    qp.drawEllipse(QPointF(xb_px + 8, y_beam + 30), 3.8, 3.8)
    qp.setPen(QColor("#b45309"))
    qp.drawText(QRectF(xb_px - 125, y_beam + 36, 250, 28), Qt.AlignCenter, f"VB = {vb:.2f} kN")

    # 2. TIGA PANEL GAYA DALAM (NFD, SFD, BMD)
    panels = [
        {
            "title": "NFD • Bidang Gaya Normal (kN)",
            "cap_txt": f"Kapasitas Desain ±φPn = {phiPn:.2f} kN" if phiPn > 0 else "",
            "arr": n_arr,
            "y_top": height * 0.205,
            "y_bot": height * 0.415,
            "stroke": "#7c3aed",
            "fill_pos": QColor(124, 58, 237, 42),
            "fill_neg": QColor(124, 58, 237, 42),
            "badge_pos": "#7c3aed",
            "badge_neg": "#7c3aed",
            "unit_sfx": " kN",
            "prefix_mode": "N",
            "invert_y": False,
            "limit_pos": phiPn if phiPn > 0 else None,
            "limit_neg": -phiPn if phiPn > 0 else None,
        },
        {
            "title": "SFD • Bidang Gaya Geser (kN)",
            "cap_txt": f"Kapasitas Geser ±φVn = {phiVn:.2f} kN" if phiVn > 0 else "",
            "arr": v_arr,
            "y_top": height * 0.465,
            "y_bot": height * 0.685,
            "stroke": "#1d4ed8",
            "fill_pos": QColor(29, 78, 216, 46),
            "fill_neg": QColor(217, 119, 6, 46),
            "badge_pos": "#1d4ed8",
            "badge_neg": "#d97706",
            "unit_sfx": " kN",
            "prefix_mode": "V",
            "invert_y": False,
            "limit_pos": phiVn if phiVn > 0 else None,
            "limit_neg": -phiVn if phiVn > 0 else None,
        },
        {
            "title": "BMD • Bidang Momen Lentur (kN.m)",
            "cap_txt": f"Kapasitas Lentur +φMn = {phiMn:.2f} / -φMn = {phiMn_neg:.2f} kNm" if phiMn > 0 else "",
            "arr": m_arr,
            "y_top": height * 0.735,
            "y_bot": height * 0.952,
            "stroke": "#dc2626",
            "fill_pos": QColor(5, 150, 105, 46),
            "fill_neg": QColor(220, 38, 38, 42),
            "badge_pos": "#059669",
            "badge_neg": "#dc2626",
            "unit_sfx": " kNm",
            "prefix_mode": "M",
            "invert_y": True,
            "limit_pos": phiMn if phiMn > 0 else None,
            "limit_neg": -phiMn_neg if phiMn_neg > 0 else None,
        },
    ]

    f_sec = QFont("Segoe UI")
    f_sec.setPixelSize(26)
    f_sec.setBold(True)
    f_axis = QFont("Segoe UI")
    f_axis.setPixelSize(21)
    f_axis.setBold(True)

    for p in panels:
        y1 = p["y_top"]
        y2 = p["y_bot"]
        yc = (y1 + y2) * 0.5
        half_h = (y2 - y1) * 0.43

        qp.setPen(QPen(QColor("#cbd5e1"), 2.0))
        qp.setBrush(QBrush(QColor("#f8fafc")))
        qp.drawRoundedRect(QRectF(margin_l, y1, plot_w, y2 - y1), 10, 10)

        qp.setPen(QPen(QColor("#e2e8f0"), 1.8, Qt.DotLine))
        qp.drawLine(QPointF(xa_px, y1), QPointF(xa_px, y2))
        qp.drawLine(QPointF(xb_px, y1), QPointF(xb_px, y2))

        qp.setFont(f_sec)
        qp.setPen(QColor("#1e293b"))
        qp.drawText(QRectF(margin_l + 8, y1 - 38, plot_w * 0.48, 32), Qt.AlignLeft | Qt.AlignVCenter, p["title"])
        if p["cap_txt"]:
            qp.setPen(QColor("#047857"))
            qp.drawText(QRectF(margin_l + plot_w * 0.38, y1 - 38, plot_w * 0.62 - 8, 32), Qt.AlignRight | Qt.AlignVCenter, p["cap_txt"])

        arr = p["arr"]
        data_max = float(np.max(np.abs(arr))) if len(arr) > 0 else 0.0
        scale_ref = max(data_max, 1e-6)
        if p["prefix_mode"] == "M" and p["limit_pos"]:
            scale_ref = max(data_max, float(p["limit_pos"]) * 1.15)
        elif p["prefix_mode"] == "V" and p["limit_pos"]:
            scale_ref = max(data_max * 1.35, 1e-6)

        axis_val = int(round(scale_ref * 1.12)) if scale_ref > 1.0 else 10
        qp.setFont(f_axis)
        qp.setPen(QColor("#475569"))
        qp.drawText(QRectF(8, y1 - 4, margin_l - 20, 26), Qt.AlignRight | Qt.AlignVCenter, f"{axis_val}")
        qp.drawText(QRectF(8, yc - 13, margin_l - 20, 26), Qt.AlignRight | Qt.AlignVCenter, "0")
        qp.drawText(QRectF(8, y2 - 22, margin_l - 20, 26), Qt.AlignRight | Qt.AlignVCenter, f"-{axis_val}")

        qp.setPen(QPen(QColor("#94a3b8"), 2.0))
        qp.drawLine(QPointF(margin_l, yc), QPointF(margin_l + plot_w, yc))

        sign = 1.0 if p["invert_y"] else -1.0

        if p["prefix_mode"] == "M":
            qp.setPen(QPen(QColor("#059669"), 2.6, Qt.DashLine))
            if p["limit_pos"] is not None:
                py_lp = yc + sign * (float(p["limit_pos"]) / scale_ref) * half_h
                if y1 + 4 <= py_lp <= y2 - 4:
                    qp.drawLine(QPointF(margin_l, py_lp), QPointF(margin_l + plot_w, py_lp))
            if p["limit_neg"] is not None:
                py_ln = yc + sign * (float(p["limit_neg"]) / scale_ref) * half_h
                if y1 + 4 <= py_ln <= y2 - 4:
                    qp.drawLine(QPointF(margin_l, py_ln), QPointF(margin_l + plot_w, py_ln))

        if data_max < 1e-6:
            qp.setPen(QPen(QColor(p["stroke"]), 4.0))
            qp.drawLine(QPointF(margin_l, yc), QPointF(margin_l + plot_w, yc))
            _draw_pill_badge(qp, margin_l + plot_w * 0.5, yc + 32, "Nu = 0.00 kN", p["badge_pos"], "#ffffff", 23)
            continue

        poly_pos = QPolygonF([QPointF(x_to_px(float(x_arr[0])), yc)])
        poly_neg = QPolygonF([QPointF(x_to_px(float(x_arr[0])), yc)])
        pts_line: List[QPointF] = []

        for xi, vi in zip(x_arr, arr):
            px = x_to_px(float(xi))
            v_f = float(vi)
            py = yc + sign * (v_f / scale_ref) * half_h
            pts_line.append(QPointF(px, py))
            poly_pos.append(QPointF(px, py if v_f >= 0 else yc))
            poly_neg.append(QPointF(px, py if v_f <= 0 else yc))

        poly_pos.append(QPointF(x_to_px(float(x_arr[-1])), yc))
        poly_neg.append(QPointF(x_to_px(float(x_arr[-1])), yc))

        qp.setPen(Qt.NoPen)
        qp.setBrush(QBrush(p["fill_pos"]))
        qp.drawPolygon(poly_pos)
        qp.setBrush(QBrush(p["fill_neg"]))
        qp.drawPolygon(poly_neg)

        qp.setPen(QPen(QColor(p["stroke"]), 4.0))
        for i in range(len(pts_line) - 1):
            qp.drawLine(pts_line[i], pts_line[i + 1])

        idx_max = int(np.argmax(arr))
        idx_min = int(np.argmin(arr))
        val_max = float(arr[idx_max])
        val_min = float(arr[idx_min])

        if abs(val_max) > 1e-3:
            px_max = x_to_px(float(x_arr[idx_max]))
            py_max = yc + sign * (val_max / scale_ref) * half_h
            lbl_max = f"M+ = {val_max:.2f} kNm" if p["prefix_mode"] == "M" else f"+{val_max:.2f}{p['unit_sfx']}"
            off_y = -30.0 if py_max <= yc else 30.0
            _draw_pill_badge(qp, px_max, py_max + off_y, lbl_max, p["badge_pos"], "#ffffff", 23)

        if abs(val_min) > 1e-3 and idx_min != idx_max:
            px_min = x_to_px(float(x_arr[idx_min]))
            py_min = yc + sign * (val_min / scale_ref) * half_h
            lbl_min = f"M- = {val_min:.2f} kNm" if p["prefix_mode"] == "M" else f"{val_min:.2f}{p['unit_sfx']}"
            off_y = 30.0 if py_min >= yc else -30.0
            _draw_pill_badge(qp, px_min, py_min + off_y, lbl_min, p["badge_neg"], "#ffffff", 23)

    qp.setFont(f_axis)
    qp.setPen(QColor("#1e293b"))
    y_lbl_x = height * 0.960
    qp.drawText(QRectF(margin_l - 10, y_lbl_x, 150, 28), Qt.AlignLeft | Qt.AlignVCenter, "x = 0.00 m")
    qp.drawText(QRectF(xa_px - 110, y_lbl_x, 220, 28), Qt.AlignCenter, f"Tumpuan A ({a1:.2f} m)")
    qp.drawText(QRectF(xb_px - 110, y_lbl_x, 220, 28), Qt.AlignCenter, f"Tumpuan B ({a1+L:.2f} m)")
    qp.drawText(QRectF(margin_l + plot_w - 170, y_lbl_x, 175, 28), Qt.AlignRight | Qt.AlignVCenter, f"Ltot = {L_tot:.2f} m")

    qp.restore()


def _paint_section_pair_canvas(
    qp: QPainter,
    target_rect: QRectF,
    design_in: DesignInput,
    design_res: Dict[str, Any],
) -> None:
    """
    Menggambar Visualisasi Desain Penampang Tulangan (Tumpuan & Lapangan)
    langsung ke `target_rect` dengan posisi penampang dan teks sisi kanan yang
    seimbang sehingga seluruh label terbaca jelas tanpa terpotong sedikit pun.
    """
    qp.save()
    qp.translate(target_rect.topLeft())
    width = float(target_rect.width())
    height = float(target_rect.height())

    qp.setPen(QPen(QColor("#cbd5e1"), 2.4))
    qp.setBrush(QBrush(QColor("#f8fafc")))
    qp.drawRoundedRect(QRectF(1, 1, width - 2, height - 2), 12, 12)

    dr = design_res or {}
    sym_b = str(dr.get("sym_b", "D"))
    sym_c = str(dr.get("sym_c", "D"))
    sym_s = str(dr.get("sym_s", "Ø"))
    n_lap = max(2, int(dr.get("n", 2)))
    n_tump = max(2, int(dr.get("n_tump", 2)))
    s_seng = float(dr.get("s", 150.0))

    b = float(design_in.b)
    h = float(design_in.h)
    cover = float(design_in.cover)
    ds = float(design_in.ds)
    db_lap = float(design_in.db)
    db_tump = float(design_in.dbc)
    As_prov = float(dr.get("As_prov", 0.0))
    As_prov_neg = float(dr.get("As_prov_neg", 0.0))
    phiMn = float(dr.get("phiMn", 0.0))
    phiMn_neg = float(dr.get("phiMn_neg", 0.0))
    rm = float(dr.get("ratio_m", 0.0))
    rm_neg = float(dr.get("ratio_m_neg", 0.0))

    def draw_one_cross_section(
        col_left: float,
        col_w: float,
        badge_title: str,
        badge_col: str,
        is_tumpuan: bool,
    ):
        pad_card = 18.0
        inner_card = QRectF(col_left + pad_card, 16.0, col_w - 2.0 * pad_card, height - 32.0)
        cx_center = inner_card.center().x()

        qp.setPen(QPen(QColor("#cbd5e1"), 2.0))
        qp.setBrush(QBrush(QColor("#ffffff")))
        qp.drawRoundedRect(inner_card, 12, 12)

        # Header pill badge potongan
        _draw_pill_badge(qp, cx_center, inner_card.top() + 38.0, badge_title, badge_col, "#ffffff", 27)

        # Ruang vertikal untuk penampang beton & kartu spesifikasi bawah
        spec_box_h = 186.0
        draw_area_top = inner_card.top() + 92.0
        draw_area_bot = inner_card.bottom() - spec_box_h - 66.0
        avail_h = max(260.0, draw_area_bot - draw_area_top)
        # Sisakan ruang seimbang di kiri (untuk dimensi h) dan kanan (untuk label tulangan)
        avail_w = inner_card.width() * 0.40

        scale = min(avail_w / max(120.0, b), avail_h / max(180.0, h))
        bw = b * scale
        bh = h * scale
        # Posisikan penampang sedikit ke kiri dari titik tengah kartu agar label kanan punya ruang luas
        x0 = inner_card.left() + inner_card.width() * 0.25
        y0 = draw_area_top + (avail_h - bh) * 0.5

        # Penampang beton
        qp.setPen(QPen(QColor("#0f172a"), 4.2))
        qp.setBrush(QBrush(QColor("#e2e8f0")))
        qp.drawRoundedRect(QRectF(x0, y0, bw, bh), 12, 12)

        # Sengkang & kait 135 derajat
        c_px = max(16.0, cover * scale)
        s_px = max(7.0, ds * scale * 1.2)
        st_rect = QRectF(x0 + c_px, y0 + c_px, bw - 2.0 * c_px, bh - 2.0 * c_px)
        qp.setPen(QPen(QColor("#d97706"), s_px))
        qp.setBrush(Qt.NoBrush)
        qp.drawRoundedRect(st_rect, 9, 9)

        hk = 24.0
        qp.drawLine(
            QPointF(st_rect.right() - 5.0, st_rect.top() + 5.0),
            QPointF(st_rect.right() - 5.0 - hk, st_rect.top() + 5.0 + hk),
        )

        def draw_layered_bars(n_total: int, d_bar: float, is_top: bool, bar_color: str):
            r_px = max(10.0, (d_bar * scale) * 0.55)
            inner_l = st_rect.left() + s_px * 0.5 + r_px + 4.0
            inner_r = st_rect.right() - s_px * 0.5 - r_px - 4.0
            avail_bar_w = max(28.0, inner_r - inner_l)

            max_per_row = max(2, min(4, int(avail_bar_w // (r_px * 2.85)) + 1))
            rows: List[int] = []
            rem = n_total
            while rem > 0:
                take = min(rem, max_per_row)
                rows.append(take)
                rem -= take

            qp.setPen(QPen(QColor("#ffffff"), 1.8))
            qp.setBrush(QBrush(QColor(bar_color)))

            row_gap = r_px * 2.85
            for r_idx, count_in_row in enumerate(rows):
                if is_top:
                    cy = st_rect.top() + s_px * 0.5 + r_px + 5.0 + r_idx * row_gap
                else:
                    cy = st_rect.bottom() - s_px * 0.5 - r_px - 5.0 - r_idx * row_gap

                if count_in_row == 1:
                    xs = [(inner_l + inner_r) * 0.5]
                else:
                    step = (inner_r - inner_l) / (count_in_row - 1)
                    xs = [inner_l + i * step for i in range(count_in_row)]

                for bx in xs:
                    qp.drawEllipse(QPointF(bx, cy), r_px, r_px)

        n_bawah_tump = max(2, min(3, n_lap))
        if is_tumpuan:
            draw_layered_bars(n_tump, db_tump, is_top=True, bar_color="#dc2626")
            draw_layered_bars(n_bawah_tump, db_lap, is_top=False, bar_color="#2563eb")
            na_y = y0 + bh - c_px - 38.0
            top_lbl = f"{n_tump}{sym_c}{db_tump:g} (Tarik)"
            bot_lbl = f"{n_bawah_tump}{sym_b}{db_lap:g} (Tekan)"
            top_col = "#dc2626"
            bot_col = "#1d4ed8"
        else:
            draw_layered_bars(n_tump, db_tump, is_top=True, bar_color="#16a34a")
            draw_layered_bars(n_lap, db_lap, is_top=False, bar_color="#2563eb")
            na_y = y0 + c_px + 40.0
            top_lbl = f"{n_tump}{sym_c}{db_tump:g} (Tekan)"
            bot_lbl = f"{n_lap}{sym_b}{db_lap:g} (Tarik)"
            top_col = "#15803d"
            bot_col = "#1d4ed8"

        # Garis sumbu netral
        qp.setPen(QPen(QColor("#ef4444"), 2.4, Qt.DashLine))
        qp.drawLine(QPointF(x0 - 16.0, na_y), QPointF(x0 + bw + 16.0, na_y))

        # Anotasi sisi kanan penampang (dijamin masuk sepenuhnya di dalam inner_card)
        f_call = QFont("Segoe UI")
        f_call.setPixelSize(24)
        f_call.setBold(True)
        qp.setFont(f_call)

        rx = x0 + bw + 20.0
        rw = max(120.0, inner_card.right() - rx - 14.0)

        qp.setPen(QColor(top_col))
        qp.drawText(QRectF(rx, y0 + 6.0, rw, 34.0), Qt.AlignLeft | Qt.AlignVCenter, top_lbl)

        qp.setPen(QColor("#b45309"))
        qp.drawText(QRectF(rx, y0 + bh * 0.5 - 17.0, rw, 34.0), Qt.AlignLeft | Qt.AlignVCenter, f"{sym_s}{ds:g}-{s_seng:.0f}")

        qp.setPen(QColor("#dc2626"))
        qp.drawText(QRectF(rx, na_y - 17.0, rw, 34.0), Qt.AlignLeft | Qt.AlignVCenter, "Garis Netral")

        qp.setPen(QColor(bot_col))
        qp.drawText(QRectF(rx, y0 + bh - 40.0, rw, 34.0), Qt.AlignLeft | Qt.AlignVCenter, bot_lbl)

        # Dimensi h (sisi kiri penampang)
        f_dim = QFont("Segoe UI")
        f_dim.setPixelSize(27)
        f_dim.setBold(True)
        qp.setFont(f_dim)

        dim_x = x0 - 26.0
        qp.setPen(QPen(QColor("#475569"), 2.2))
        qp.drawLine(QPointF(dim_x, y0), QPointF(dim_x, y0 + bh))
        qp.drawLine(QPointF(dim_x - 8, y0), QPointF(dim_x + 8, y0))
        qp.drawLine(QPointF(dim_x - 8, y0 + bh), QPointF(dim_x + 8, y0 + bh))

        qp.save()
        qp.translate(dim_x - 24.0, y0 + bh * 0.5)
        qp.rotate(-90)
        qp.setPen(QColor("#0f172a"))
        qp.drawText(QRectF(-130, -18, 260, 36), Qt.AlignCenter, f"h = {h:.0f} mm")
        qp.restore()

        # Dimensi b (bawah penampang)
        dim_y = y0 + bh + 22.0
        qp.setPen(QPen(QColor("#475569"), 2.2))
        qp.drawLine(QPointF(x0, dim_y), QPointF(x0 + bw, dim_y))
        qp.drawLine(QPointF(x0, dim_y - 8), QPointF(x0, dim_y + 8))
        qp.drawLine(QPointF(x0 + bw, dim_y - 8), QPointF(x0 + bw, dim_y + 8))
        qp.setPen(QColor("#0f172a"))
        qp.drawText(
            QRectF(inner_card.left() + 12.0, dim_y + 8.0, inner_card.width() - 24.0, 34.0),
            Qt.AlignCenter,
            f"b = {b:.0f} mm  •  Selimut c = {cover:.0f} mm",
        )

        # Kartu Ringkasan Spesifikasi Penulangan di Bawah Potongan
        box_rect = QRectF(
            inner_card.left() + 18.0,
            inner_card.bottom() - spec_box_h - 16.0,
            inner_card.width() - 36.0,
            spec_box_h,
        )
        qp.setPen(QPen(QColor("#cbd5e1"), 2.0))
        qp.setBrush(QBrush(QColor("#f1f5f9")))
        qp.drawRoundedRect(box_rect, 10, 10)

        f_card_main = QFont("Segoe UI")
        f_card_main.setPixelSize(26)
        f_card_main.setBold(True)
        f_card_sub = QFont("Segoe UI")
        f_card_sub.setPixelSize(24)
        f_card_sub.setBold(False)

        if is_tumpuan:
            line1 = f"Tulangan Tarik Atas : {n_tump}{sym_c}{db_tump:g}  |  Tekan Bawah : {n_bawah_tump}{sym_b}{db_lap:g}"
            line2 = f"Sengkang Geser      : {design_in.nlegs} Kaki {sym_s}{ds:g}-{s_seng:.0f} mm"
            line3 = f"As Terpasang = {As_prov_neg:.0f} mm²  •  φMn- = {phiMn_neg:.2f} kNm ({rm_neg*100:.1f}%)"
        else:
            line1 = f"Tulangan Tarik Bawah: {n_lap}{sym_b}{db_lap:g}  |  Tekan Atas  : {n_tump}{sym_c}{db_tump:g}"
            line2 = f"Sengkang Geser      : {design_in.nlegs} Kaki {sym_s}{ds:g}-{s_seng:.0f} mm"
            line3 = f"As Terpasang = {As_prov:.0f} mm²  •  φMn+ = {phiMn:.2f} kNm ({rm*100:.1f}%)"

        qp.setFont(f_card_main)
        qp.setPen(QColor("#0f172a"))
        qp.drawText(QRectF(box_rect.left() + 18, box_rect.top() + 14, box_rect.width() - 36, 48), Qt.AlignLeft | Qt.AlignVCenter, line1)

        qp.setFont(f_card_sub)
        qp.setPen(QColor("#334155"))
        qp.drawText(QRectF(box_rect.left() + 18, box_rect.top() + 68, box_rect.width() - 36, 46), Qt.AlignLeft | Qt.AlignVCenter, line2)

        qp.setFont(f_card_main)
        qp.setPen(QColor("#047857"))
        qp.drawText(QRectF(box_rect.left() + 18, box_rect.top() + 122, box_rect.width() - 36, 50), Qt.AlignLeft | Qt.AlignVCenter, line3)

    draw_one_cross_section(0.0, width * 0.5, "POTONGAN PENAMPANG TUMPUAN", "#dc2626", is_tumpuan=True)
    draw_one_cross_section(width * 0.5, width * 0.5, "POTONGAN PENAMPANG LAPANGAN", "#1d4ed8", is_tumpuan=False)

    qp.restore()


def _extract_segment_table_rows(struct_res: Any) -> List[List[str]]:
    """
    Menyusun tabel distribusi gaya dalam pada titik-titik kritis bentang
    untuk melengkapi Halaman 1 Siklus agar penuh dan informatif.
    """
    a1 = float(getattr(struct_res, "a1", 0.0))
    L = float(getattr(struct_res, "L", 6.0))
    a2 = float(getattr(struct_res, "a2", 0.0))
    L_tot = max(0.01, float(getattr(struct_res, "L_total", a1 + L + a2)))

    x_arr = np.asarray(getattr(struct_res, "x", getattr(struct_res, "x_arr", [])), dtype=float)
    n_arr = np.asarray(getattr(struct_res, "N", getattr(struct_res, "n_arr", [])), dtype=float)
    v_arr = np.asarray(getattr(struct_res, "V", getattr(struct_res, "v_arr", [])), dtype=float)
    m_arr = np.asarray(getattr(struct_res, "M", getattr(struct_res, "m_arr", [])), dtype=float)

    stations: List[Tuple[str, float]] = []
    if a1 > 1e-4:
        stations.append(("Ujung Kantilever Kiri", 0.0))
    stations.extend([
        ("Tumpuan Sendi (A)", a1),
        ("Seperempat Bentang (0.25 L)", a1 + 0.25 * L),
        ("Tengah Bentang (0.50 L)", a1 + 0.50 * L),
        ("Tiga Perempat Bentang (0.75 L)", a1 + 0.75 * L),
        ("Tumpuan Rol (B)", a1 + L),
    ])
    if a2 > 1e-4:
        stations.append(("Ujung Kantilever Kanan", L_tot))

    rows: List[List[str]] = [
        ["Lokasi / Pias Tinjauan", "Absis x (m)", "Gaya Normal N (kN)", "Gaya Geser V (kN)", "Momen Lentur M (kNm)"],
    ]

    if len(x_arr) < 2:
        for lbl, x_pos in stations:
            rows.append([lbl, f"{x_pos:.2f}", "0.00", "0.00", "0.00"])
        return rows

    for lbl, x_pos in stations:
        idx = int(np.argmin(np.abs(x_arr - x_pos)))
        n_val = float(n_arr[idx]) if idx < len(n_arr) else 0.0
        v_val = float(v_arr[idx]) if idx < len(v_arr) else 0.0
        m_val = float(m_arr[idx]) if idx < len(m_arr) else 0.0
        rows.append([lbl, f"{x_pos:.2f}", f"{n_val:.2f}", f"{v_val:.2f}", f"{m_val:.2f}"])

    return rows


def _build_detail_e_rows(design_in: DesignInput, design_res: Dict[str, Any]) -> List[List[str]]:
    dr = design_res or {}
    sym_b_raw = str(dr.get("sym_b", "D"))
    sym_c_raw = str(dr.get("sym_c", "D"))
    sym_s_raw = str(dr.get("sym_s", "Ø"))
    n_lap = int(dr.get("n", 2))
    n_tump = int(dr.get("n_tump", 2))
    s_seng = float(dr.get("s", 150.0))

    d_eff = float(dr.get("d", 0.0))
    As_min = float(dr.get("As_min", 0.0))
    As_req = float(dr.get("As_req", 0.0))
    As_prov = float(dr.get("As_prov", 0.0))
    As_req_neg = float(dr.get("As_req_neg", 0.0))
    As_prov_neg = float(dr.get("As_prov_neg", 0.0))
    Vc = float(dr.get("Vc", 0.0))
    Vs = float(dr.get("Vs", 0.0))

    bw_eff = max(1.0, float(design_in.b))
    d_val = max(1.0, d_eff if d_eff > 0 else float(design_in.h) - float(design_in.cover) - 20.0)
    rho_lap = As_prov / (bw_eff * d_val)
    rho_tump = As_prov_neg / (bw_eff * d_val)
    rho_min = As_min / (bw_eff * d_val)
    s_bersih_lap = (bw_eff - 2.0 * float(design_in.cover) - 2.0 * float(design_in.ds) - n_lap * float(design_in.db)) / max(1, n_lap - 1)
    s_bersih_tump = (bw_eff - 2.0 * float(design_in.cover) - 2.0 * float(design_in.ds) - n_tump * float(design_in.dbc)) / max(1, n_tump - 1)
    ld_lap_mm = max(300.0, (float(design_in.fy) / (1.1 * math.sqrt(max(15.0, float(design_in.fc))))) * float(design_in.db) * 0.45)
    ld_tump_mm = max(300.0, (float(design_in.fy) / (1.1 * math.sqrt(max(15.0, float(design_in.fc))))) * float(design_in.dbc) * 0.45)

    return [
        ["Parameter Detailing SNI 2847:2019", "Daerah Tumpuan (Momen Negatif)", "Daerah Lapangan (Momen Positif)", "Keterangan / Batas SNI"],
        ["Tulangan Utama Terpasang", f"{n_tump}{sym_c_raw}{design_in.dbc:g} (Atas)", f"{n_lap}{sym_b_raw}{design_in.db:g} (Bawah)", f"Tulangan ulir fy = {design_in.fy:g} MPa"],
        ["Luas Tulangan (As,prov / As,perlu)", f"{As_prov_neg:.0f} mm² / {As_req_neg:.0f} mm²", f"{As_prov:.0f} mm² / {As_req:.0f} mm²", f"As,min = {As_min:.0f} mm²"],
        ["Rasio Penulangan (ρ vs ρ,min)", f"ρ = {rho_tump*100:.2f}% (≥ {rho_min*100:.2f}%)", f"ρ = {rho_lap*100:.2f}% (≥ {rho_min*100:.2f}%)", "Pasal 9.6.1.2 SNI 2847:2019"],
        ["Spasi Bersih Tulangan (s_bersih)", f"{max(25.0, s_bersih_tump):.1f} mm", f"{max(25.0, s_bersih_lap):.1f} mm", "Min. 25 mm atau db (Pasal 25.2)"],
        ["Panjang Penyaluran Tarik (ld)", f"{ld_tump_mm:.0f} mm (Kait 90°/135°)", f"{ld_lap_mm:.0f} mm (Lurus / Kait)", "Pasal 25.4.2 SNI 2847:2019"],
        ["Tulangan Transversal (Sengkang)", f"{design_in.nlegs} Kaki {sym_s_raw}{design_in.ds:g}-{s_seng:.0f} mm", f"{design_in.nlegs} Kaki {sym_s_raw}{design_in.ds:g}-{s_seng:.0f} mm", f"Vc={Vc:.1f} kN • Vs={Vs:.1f} kN"],
    ]


def _build_beam_cycle_entries(
    prelim: PreliminaryInput,
    struct_res: Any,
    design_in: DesignInput,
    design_res: Dict[str, Any],
    records: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Menyiapkan daftar siklus balok dari self.repo.records.
    Setiap record membentuk siklus 3 halaman penuh:
    - Halaman 1: 1. Nama Data, A. Spesifikasi, B. Reaksi & Kombinasi, C. Gaya Dalam
    - Halaman 2: D. Diagram Gaya-Gaya Dalam (1 Halaman Penuh)
    - Halaman 3: E. Desain Tulangan Balok Beton Bertulang + Detailing SNI (1 Halaman Penuh)
    """
    active_entry = {
        "prelim": prelim,
        "struct_res": struct_res,
        "design_in": design_in,
        "design_res": design_res,
    }

    if not records:
        return [active_entry]

    entries: List[Dict[str, Any]] = []
    for idx, rec in enumerate(records):
        rec_nama = str(rec.get("nama", ""))
        rec_panel = str(rec.get("panel", ""))

        if rec_nama == str(prelim.nama_balok) and rec_panel == str(prelim.nama_panel):
            entries.append(active_entry)
            continue

        raw_p = rec.get("raw_prelim") or {}
        raw_d = rec.get("raw_design") or {}

        p_clone = SimpleNamespace(**vars(prelim))
        for k, v in raw_p.items():
            setattr(p_clone, k, v)
        p_clone.nama_balok = raw_p.get("nama_balok", rec_nama or f"Balok-{idx + 1}")
        p_clone.nama_panel = raw_p.get("nama_panel", rec_panel or prelim.nama_panel)
        p_clone.jumlah_balok = int(raw_p.get("jumlah_balok", rec.get("jumlah", 1)))

        d_clone = SimpleNamespace(**vars(design_in))
        for k, v in raw_d.items():
            setattr(d_clone, k, v)

        if not raw_d:
            dim_str = str(rec.get("dimensi", f"{design_in.b:.0f}x{design_in.h:.0f}"))
            parts = dim_str.lower().replace("mm", "").replace(" ", "").split("x")
            if len(parts) >= 2:
                try:
                    d_clone.b = float(parts[0])
                    d_clone.h = float(parts[1])
                except ValueError:
                    pass
            d_clone.Mu_pos = float(rec.get("mu_pos", design_in.Mu_pos))
            d_clone.Mu_neg = float(rec.get("mu_neg", design_in.Mu_neg))
            d_clone.Vu = float(rec.get("vu", design_in.Vu))
            d_clone.Nu = float(rec.get("nu", design_in.Nu))

        s_clone = struct_res
        dr_clone = dict(design_res or {})
        try:
            from modules.analysis.analysis import AnalisaStruktur, design_beam_rc

            s_clone = AnalisaStruktur(p_clone, d_clone).run()
            d_clone.Mu_pos = float(getattr(s_clone, "mu_lap_ab", d_clone.Mu_pos))
            d_clone.Mu_neg = float(getattr(s_clone, "mu_neg", d_clone.Mu_neg))
            d_clone.Vu = float(getattr(s_clone, "vu_max", d_clone.Vu))
            d_clone.Nu = float(getattr(s_clone, "nu_max", d_clone.Nu))
            dr_clone = design_beam_rc(d_clone)
        except Exception:
            pass

        entries.append(
            {
                "prelim": p_clone,
                "struct_res": s_clone,
                "design_in": d_clone,
                "design_res": dr_clone,
            }
        )

    return entries


def _render_page1_html_for_beam(
    prelim: PreliminaryInput,
    struct_res: Any,
    design_in: DesignInput,
    design_res: Dict[str, Any],
    beam_idx: int,
    total_beams: int,
    dark_mode: bool = False,
    for_pdf: bool = False,
    content_width_px: int = 1654,
    pdf_dpi: float = 300.0,
) -> str:
    """
    Merender HTML Halaman 1 Siklus (Header + 1. Nama Data + A. Spesifikasi + B. Reaksi & Kombinasi + C. Gaya Dalam + Distribusi Pias).
    """
    a1 = float(getattr(struct_res, "a1", prelim.a1))
    L = float(getattr(struct_res, "L", prelim.L))
    a2 = float(getattr(struct_res, "a2", prelim.a2))
    L_tot = float(getattr(struct_res, "L_total", a1 + L + a2))
    L_pas = float(getattr(struct_res, "L_pasangan", prelim.L_pasangan))
    bentuk_amplop_raw = str(getattr(struct_res, "bentuk_amplop", "Trapesium"))
    u_terp_raw = str(getattr(struct_res, "u_terpilih", "U2"))

    q_balok = float(getattr(struct_res, "q_balok", 0.0))
    qd_ek = float(getattr(struct_res, "qd_ek", 0.0))
    ql_ek = float(getattr(struct_res, "ql_ek", 0.0))
    q_maks = float(getattr(struct_res, "wq", getattr(struct_res, "q_maks", 0.0)))
    p_pusat = float(getattr(struct_res, "wp", getattr(struct_res, "p_terpusat", 0.0)))

    va = float(getattr(struct_res, "va", 0.0))
    vb = float(getattr(struct_res, "vb", 0.0))
    ma = float(getattr(struct_res, "ma", 0.0))
    mb = float(getattr(struct_res, "mb", 0.0))
    mu_lap = float(getattr(struct_res, "mu_lap_ab", 0.0))
    mu_neg = float(getattr(struct_res, "mu_neg", 0.0))
    vu_max = float(getattr(struct_res, "vu_max", 0.0))
    nu_max = float(getattr(struct_res, "nu_max", 0.0))

    dr = design_res or {}
    sym_b_raw = str(dr.get("sym_b", "D"))
    sym_c_raw = str(dr.get("sym_c", "D"))
    sym_s_raw = str(dr.get("sym_s", "Ø"))
    n_lap = int(dr.get("n", 2))
    n_tump = int(dr.get("n_tump", 2))
    s_seng = float(dr.get("s", 150.0))

    d_eff = float(dr.get("d", 0.0))
    beta1 = float(dr.get("beta1", 0.85))
    As_min = float(dr.get("As_min", 0.0))
    As_req = float(dr.get("As_req", 0.0))
    As_prov = float(dr.get("As_prov", 0.0))
    As_req_neg = float(dr.get("As_req_neg", 0.0))
    As_prov_neg = float(dr.get("As_prov_neg", 0.0))

    phiMn = float(dr.get("phiMn", 0.0))
    phiMn_neg = float(dr.get("phiMn_neg", 0.0))
    Vc = float(dr.get("Vc", 0.0))
    Vs = float(dr.get("Vs", 0.0))
    phiVn = float(dr.get("phiVn", 0.0))
    phiPn = float(dr.get("phiPn", 0.0))

    rm = float(dr.get("ratio_m", 0.0))
    rm_neg = float(dr.get("ratio_m_neg", 0.0))
    rv = float(dr.get("ratio_v", 0.0))
    rn = float(dr.get("ratio_n", 0.0))

    st_lap = "AMAN" if rm <= 1.0 else "OVER"
    st_tump = "AMAN" if rm_neg <= 1.0 else "OVER"
    st_geser = "AMAN" if rv <= 1.0 else "OVER"
    st_aksial = "AMAN" if rn <= 1.0 else "OVER"
    overall_ok = all(r <= 1.0 for r in (rm, rm_neg, rv, rn))
    status_badge_txt = "AMAN (MEMENUHI SNI 2847:2019)" if overall_ok else "PERINGATAN / OVER KAPASITAS"

    fys_val = float(getattr(design_in, "fys", getattr(design_in, "fyt", design_in.fy)))
    hasil_komb = getattr(struct_res, "hasil_kombinasi", {})

    nama_rows_raw = [
        ["Nama Balok", str(prelim.nama_balok), "Panel Struktur", str(prelim.nama_panel)],
        ["Jumlah Unit", f"{prelim.jumlah_balok} Unit Balok", "Identitas / NIM", f"{prelim.nim} (n1={prelim.n1}, n2={prelim.n2}, n12={prelim.n12})"],
        ["Amplop & Kombinasi", f"{bentuk_amplop_raw} • {u_terp_raw}", "Status Kelayakan", status_badge_txt],
    ]

    spec_rows_raw = [
        ["Parameter Dimensi & Bentang", "Nilai / Ukuran", "Parameter Material & Beban", "Nilai / Mutu"],
        ["Bentang Utama & Total", f"L = {L:.2f} m (Ltot = {L_tot:.2f} m)", "Kantilever Kiri / Kanan", f"a1 = {a1:.2f} m / a2 = {a2:.2f} m"],
        ["Bentang Pasangan (Lp)", f"Lp = {L_pas:.2f} m ({bentuk_amplop_raw})", "Penampang Beton (b × h)", f"{design_in.b:.0f} × {design_in.h:.0f} mm (d = {d_eff:.1f} mm)"],
        ["Selimut Beton (c) & β1", f"c = {design_in.cover:.0f} mm • β1 = {beta1:.3f}", "Mutu Beton & Baja", f"fc'={design_in.fc:g} MPa • fy={design_in.fy:g} / fys={fys_val:g} MPa"],
        ["Beban Sendiri / Mati / Hidup", f"{q_balok:.2f} / {qd_ek:.2f} / {ql_ek:.2f} kN/m", f"Beban Rencana ({u_terp_raw})", f"qmaks = {q_maks:.2f} kN/m • Pu = {p_pusat:.2f} kN"],
    ]

    tul_rows_raw = [
        ["Kontrol Penulangan", "Gaya Perlu", "Konfigurasi Terpasang", "Kapasitas Desain", "Rasio", "Status"],
        ["Tulangan Tumpuan (Mu-)", f"{design_in.Mu_neg:.2f} kNm", f"{n_tump}{sym_c_raw}{design_in.dbc:g} ({As_prov_neg:.0f}/{As_req_neg:.0f} mm²)", f"φMn- = {phiMn_neg:.2f} kNm", f"{rm_neg*100:.1f}%", st_tump],
        ["Tulangan Lapangan (Mu+)", f"{design_in.Mu_pos:.2f} kNm", f"{n_lap}{sym_b_raw}{design_in.db:g} ({As_prov:.0f}/{As_req:.0f} mm²)", f"φMn+ = {phiMn:.2f} kNm", f"{rm*100:.1f}%", st_lap],
        ["Sengkang Geser (Vu)", f"{design_in.Vu:.2f} kN", f"{design_in.nlegs} Kaki {sym_s_raw}{design_in.ds:g}-{s_seng:.0f} (Vc={Vc:.1f}, Vs={Vs:.1f})", f"φVn = {phiVn:.2f} kN", f"{rv*100:.1f}%", st_geser],
        ["Kapasitas Aksial (Nu)", f"{design_in.Nu:.2f} kN", f"As,min = {As_min:.0f} mm²", f"φPn = {phiPn:.2f} kN", f"{rn*100:.1f}%", st_aksial],
    ]

    reaksi_rows_raw = [
        ["Reaksi Tumpuan Sendi (A)", f"VA = {va:.2f} kN (↑)", "Reaksi Tumpuan Rol (B)", f"VB = {vb:.2f} kN (↑)"],
    ]

    komb_rows_raw = [
        ["Komb.", "Kombinasi SNI 1727:2020", "VA (kN)", "VB (kN)", "Mu+ AB", "Mu- Tump", "Vu Maks"],
    ]
    for k_code in ("U1", "U2", "U3", "U4"):
        kd = hasil_komb.get(k_code)
        if not kd:
            continue
        mark = " ★" if k_code == u_terp_raw else ""
        komb_rows_raw.append([
            f"{k_code}{mark}",
            str(kd.get("formula", "-")),
            f"{float(kd.get('va', 0.0)):.2f}",
            f"{float(kd.get('vb', 0.0)):.2f}",
            f"{float(kd.get('mu_lap_ab', 0.0)):.2f}",
            f"{float(kd.get('mu_neg', 0.0)):.2f}",
            f"{float(kd.get('vu_max', 0.0)):.2f}",
        ])

    gd_rows_raw = [
        ["Bidang Gaya Normal (NFD)", f"Nu,maks = {nu_max:.2f} kN", "Bidang Gaya Geser (SFD)", f"Vu,maks = {vu_max:.2f} kN"],
        ["Momen Tumpuan A & B", f"MA = {ma:.2f} • MB = {mb:.2f} kNm", "Momen Lapangan AB", f"Mu+ = {mu_lap:.2f} kNm (Mu- = {mu_neg:.2f})"],
    ]

    seg_rows_raw = _extract_segment_table_rows(struct_res)

    if for_pdf:
        bg, fg, mute, brd = "#ffffff", "#0f172a", "#475569", "#cbd5e1"
        hdr_bg, card_bg, acc = "#f1f5f9", "#f8fafc", "#1e3a8a"
        ok_col, bad_col = "#047857", "#b91c1c"
        status_badge_col = ok_col if overall_ok else bad_col

        # Gunakan satuan pt (96 DPI QTextDocument) yang terkalibrasi presisi agar 100% pas lebar margin
        doc_w_96 = int(round(content_width_px * 96.0 / pdf_dpi))
        cpad_int = 4
        cpad = str(cpad_int)
        optimal_table_pt = _calc_optimal_single_line_pt(
            table_specs=[
                ([0.22, 0.28, 0.22, 0.28], nama_rows_raw),
                ([0.24, 0.26, 0.23, 0.27], spec_rows_raw),
                ([0.23, 0.13, 0.30, 0.17, 0.08, 0.09], tul_rows_raw),
                ([0.28, 0.22, 0.28, 0.22], reaksi_rows_raw),
                ([0.10, 0.25, 0.13, 0.13, 0.13, 0.13, 0.13], komb_rows_raw),
                ([0.26, 0.24, 0.24, 0.26], gd_rows_raw),
                ([0.32, 0.14, 0.18, 0.18, 0.18], seg_rows_raw),
            ],
            content_width_px=doc_w_96,
            cell_pad_px=cpad_int,
            pdf_dpi=96.0,
            start_pt=12.0,
            min_pt=6.5,
        )

        title_main_sz = "13pt"
        header_sub_sz = "8.8pt"
        sec_title_sz = "10.2pt"
        sub_title_sz = "9.5pt"
        body_sz = f"{optimal_table_pt}pt"
        sec_pad_top = "10px"
        sec_pad_bot = "4px"
        border_w = "1px"
    elif dark_mode:
        bg, fg, mute, brd = "#111827", "#f1f5f9", "#94a3b8", "#24324a"
        hdr_bg, card_bg, acc = "#182234", "#0e1525", "#60a5fa"
        ok_col, bad_col = "#10b981", "#ef4444"
        status_badge_col = ok_col if overall_ok else bad_col
        title_main_sz, header_sub_sz, sec_title_sz, sub_title_sz, body_sz = "11.5pt", "8.5pt", "10pt", "9pt", "8.6pt"
        cpad, sec_pad_top, sec_pad_bot, border_w = "4", "14px", "6px", "1px"
    else:
        bg, fg, mute, brd = "#ffffff", "#0f172a", "#475569", "#cbd5e1"
        hdr_bg, card_bg, acc = "#f1f5f9", "#f8fafc", "#1d4ed8"
        ok_col, bad_col = "#059669", "#dc2626"
        status_badge_col = ok_col if overall_ok else bad_col
        title_main_sz, header_sub_sz, sec_title_sz, sub_title_sz, body_sz = "11.5pt", "8.5pt", "10pt", "9pt", "8.6pt"
        cpad, sec_pad_top, sec_pad_bot, border_w = "4", "14px", "6px", "1px"

    td_nowrap = f"border:{border_w} solid {brd}; white-space:nowrap;"
    th_nowrap = f"border:{border_w} solid {brd}; white-space:nowrap;"
    sec_hdr_style = (
        f"font-size:{sec_title_sz}; font-weight:bold; color:{acc}; "
        f"padding:{sec_pad_top} 0 {sec_pad_bot} 0; margin:0;"
    )
    sec_bar_style = f"border-bottom:2px solid {acc}; padding-bottom:2px;"

    komb_rows_html = ""
    for k_code in ("U1", "U2", "U3", "U4"):
        kd = hasil_komb.get(k_code)
        if not kd:
            continue
        is_sel = k_code == u_terp_raw
        weight = "bold" if is_sel else "normal"
        row_bg = hdr_bg if is_sel else bg
        mark = " ★" if is_sel else ""
        komb_rows_html += f"""
        <tr style="font-weight:{weight}; background-color:{row_bg}; font-size:{body_sz};">
            <td bgcolor="{row_bg}" style="{td_nowrap}">{_esc(k_code)}{mark}</td>
            <td bgcolor="{row_bg}" style="{td_nowrap}">{_esc(kd.get('formula', '-'))}</td>
            <td bgcolor="{row_bg}" align="right" style="{td_nowrap}">{float(kd.get('va', 0.0)):.2f}</td>
            <td bgcolor="{row_bg}" align="right" style="{td_nowrap}">{float(kd.get('vb', 0.0)):.2f}</td>
            <td bgcolor="{row_bg}" align="right" style="{td_nowrap}">{float(kd.get('mu_lap_ab', 0.0)):.2f}</td>
            <td bgcolor="{row_bg}" align="right" style="{td_nowrap}">{float(kd.get('mu_neg', 0.0)):.2f}</td>
            <td bgcolor="{row_bg}" align="right" style="{td_nowrap}">{float(kd.get('vu_max', 0.0)):.2f}</td>
        </tr>
        """

    seg_rows_html = ""
    for s_idx, s_row in enumerate(seg_rows_raw[1:]):
        r_bg = card_bg if (s_idx % 2 == 1) else bg
        seg_rows_html += f"""
        <tr style="background-color:{r_bg}; font-size:{body_sz};">
            <td bgcolor="{r_bg}" style="{td_nowrap}">{_esc(s_row[0])}</td>
            <td bgcolor="{r_bg}" align="right" style="{td_nowrap}">{_esc(s_row[1])}</td>
            <td bgcolor="{r_bg}" align="right" style="{td_nowrap}">{_esc(s_row[2])}</td>
            <td bgcolor="{r_bg}" align="right" style="{td_nowrap}">{_esc(s_row[3])}</td>
            <td bgcolor="{r_bg}" align="right" style="{td_nowrap}"><b>{_esc(s_row[4])}</b></td>
        </tr>
        """

    tgl_cetak = datetime.now().strftime("%d-%m-%Y")

    return f"""
    <html>
    <body style="background-color:{bg}; color:{fg}; font-family:'Segoe UI', Arial, sans-serif; line-height:1.18; margin:0; padding:0;">
    <!-- HEADER DOKUMEN WHITE-PAPER HALAMAN 1 SIKLUS -->
    <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse; margin:0 0 2px 0;">
        <tr>
            <td align="left" style="padding:0 0 4px 0; border-bottom:3px solid {acc};">
                <div style="font-size:{title_main_sz}; font-weight:bold; color:{acc}; letter-spacing:0.2px;">
                    DOKUMEN ANALISIS STRUKTUR &amp; DESAIN BALOK BETON BERTULANG
                </div>
                <div style="font-size:{sub_title_sz}; font-weight:bold; color:{fg}; margin-top:1px;">
                    Pedoman Analisa Pembebanan SNI 1727:2020 &amp; Perencanaan Beton Struktural SNI 2847:2019
                </div>
                <div style="font-size:{header_sub_sz}; color:{mute}; margin-top:2px;">
                    Tanggal Laporan: <b>{tgl_cetak}</b> &nbsp;|&nbsp;
                    Siklus Data: <b>Balok {beam_idx} dari {total_beams}</b> ({_esc(prelim.nama_balok)}) &nbsp;|&nbsp;
                    Kelayakan: <span style="color:{status_badge_col};"><b>{status_badge_txt}</b></span>
                </div>
            </td>
        </tr>
    </table>

    <!-- 1. NAMA DATA -->
    <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;">
        <tr>
            <td style="{sec_hdr_style}">
                <div style="{sec_bar_style}">1. NAMA DATA</div>
            </td>
        </tr>
        <tr>
            <td style="padding:0;">
                <table width="100%" cellpadding="{cpad}" cellspacing="0" style="border-collapse:collapse; font-size:{body_sz};">
                    <tr>
                        <td bgcolor="{card_bg}" width="22%" style="{td_nowrap}"><b>Nama Balok</b></td>
                        <td width="28%" align="right" style="{td_nowrap}"><b>{_esc(prelim.nama_balok)}</b></td>
                        <td bgcolor="{card_bg}" width="22%" style="{td_nowrap}"><b>Panel Struktur</b></td>
                        <td width="28%" align="right" style="{td_nowrap}"><b>{_esc(prelim.nama_panel)}</b></td>
                    </tr>
                    <tr>
                        <td bgcolor="{card_bg}" style="{td_nowrap}"><b>Jumlah Unit</b></td>
                        <td align="right" style="{td_nowrap}">{prelim.jumlah_balok} Unit Balok</td>
                        <td bgcolor="{card_bg}" style="{td_nowrap}"><b>Identitas / NIM</b></td>
                        <td align="right" style="{td_nowrap}">{_esc(prelim.nim)} (n1={prelim.n1}, n2={prelim.n2}, n12={prelim.n12})</td>
                    </tr>
                    <tr>
                        <td bgcolor="{card_bg}" style="{td_nowrap}"><b>Amplop &amp; Kombinasi</b></td>
                        <td align="right" style="{td_nowrap}">{_esc(bentuk_amplop_raw)} • {_esc(u_terp_raw)}</td>
                        <td bgcolor="{card_bg}" style="{td_nowrap}"><b>Status Kelayakan</b></td>
                        <td align="right" style="{td_nowrap} color:{status_badge_col};"><b>{status_badge_txt}</b></td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>

    <!-- A. DATA SPESIFIKASI DESAIN BALOK BETON BERTULANG -->
    <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;">
        <tr>
            <td style="{sec_hdr_style}">
                <div style="{sec_bar_style}">A. DATA SPESIFIKASI DESAIN BALOK BETON BERTULANG</div>
            </td>
        </tr>
        <tr>
            <td style="padding:0 0 4px 0;">
                <table width="100%" cellpadding="{cpad}" cellspacing="0" style="border-collapse:collapse; font-size:{body_sz};">
                    <tr style="background-color:{hdr_bg};">
                        <th bgcolor="{hdr_bg}" width="24%" align="left" style="{th_nowrap}">Parameter Dimensi &amp; Bentang</th>
                        <th bgcolor="{hdr_bg}" width="26%" align="right" style="{th_nowrap}">Nilai / Ukuran</th>
                        <th bgcolor="{hdr_bg}" width="23%" align="left" style="{th_nowrap}">Parameter Material &amp; Beban</th>
                        <th bgcolor="{hdr_bg}" width="27%" align="right" style="{th_nowrap}">Nilai / Mutu</th>
                    </tr>
                    <tr>
                        <td bgcolor="{card_bg}" style="{td_nowrap}">Bentang Utama &amp; Total</td>
                        <td align="right" style="{td_nowrap}">L = {L:.2f} m (Ltot = {L_tot:.2f} m)</td>
                        <td bgcolor="{card_bg}" style="{td_nowrap}">Kantilever Kiri / Kanan</td>
                        <td align="right" style="{td_nowrap}">a1 = {a1:.2f} m / a2 = {a2:.2f} m</td>
                    </tr>
                    <tr>
                        <td bgcolor="{card_bg}" style="{td_nowrap}">Bentang Pasangan (Lp)</td>
                        <td align="right" style="{td_nowrap}">Lp = {L_pas:.2f} m ({_esc(bentuk_amplop_raw)})</td>
                        <td bgcolor="{card_bg}" style="{td_nowrap}">Penampang Beton (b × h)</td>
                        <td align="right" style="{td_nowrap}"><b>{design_in.b:.0f} × {design_in.h:.0f} mm</b> (d = {d_eff:.1f} mm)</td>
                    </tr>
                    <tr>
                        <td bgcolor="{card_bg}" style="{td_nowrap}">Selimut Beton (c) &amp; β1</td>
                        <td align="right" style="{td_nowrap}">c = {design_in.cover:.0f} mm • β1 = {beta1:.3f}</td>
                        <td bgcolor="{card_bg}" style="{td_nowrap}">Mutu Beton &amp; Baja</td>
                        <td align="right" style="{td_nowrap}"><b>fc'={design_in.fc:g} MPa</b> • fy={design_in.fy:g} / fys={fys_val:g} MPa</td>
                    </tr>
                    <tr>
                        <td bgcolor="{card_bg}" style="{td_nowrap}">Beban Sendiri / Mati / Hidup</td>
                        <td align="right" style="{td_nowrap}">{q_balok:.2f} / {qd_ek:.2f} / {ql_ek:.2f} kN/m</td>
                        <td bgcolor="{card_bg}" style="{td_nowrap}">Beban Rencana ({_esc(u_terp_raw)})</td>
                        <td align="right" style="{td_nowrap}"><b>qmaks = {q_maks:.2f} kN/m</b> • Pu = {p_pusat:.2f} kN</td>
                    </tr>
                </table>
            </td>
        </tr>
        <tr>
            <td style="padding:0;">
                <table width="100%" cellpadding="{cpad}" cellspacing="0" style="border-collapse:collapse; font-size:{body_sz};">
                    <tr style="background-color:{hdr_bg};">
                        <th bgcolor="{hdr_bg}" width="23%" align="left" style="{th_nowrap}">Kontrol Penulangan</th>
                        <th bgcolor="{hdr_bg}" width="13%" align="right" style="{th_nowrap}">Gaya Perlu</th>
                        <th bgcolor="{hdr_bg}" width="30%" align="center" style="{th_nowrap}">Konfigurasi Terpasang</th>
                        <th bgcolor="{hdr_bg}" width="17%" align="right" style="{th_nowrap}">Kapasitas Desain</th>
                        <th bgcolor="{hdr_bg}" width="8%" align="right" style="{th_nowrap}">Rasio</th>
                        <th bgcolor="{hdr_bg}" width="9%" align="center" style="{th_nowrap}">Status</th>
                    </tr>
                    <tr>
                        <td style="{td_nowrap}"><b>Tulangan Tumpuan (Mu-)</b></td>
                        <td align="right" style="{td_nowrap}">{design_in.Mu_neg:.2f} kNm</td>
                        <td align="center" style="{td_nowrap}"><b>{n_tump}{_esc(sym_c_raw)}{design_in.dbc:g}</b> ({As_prov_neg:.0f}/{As_req_neg:.0f} mm²)</td>
                        <td align="right" style="{td_nowrap}">φMn- = {phiMn_neg:.2f} kNm</td>
                        <td align="right" style="{td_nowrap}">{rm_neg*100:.1f}%</td>
                        <td align="center" style="{td_nowrap} color:{ok_col if rm_neg<=1.0 else bad_col};"><b>{st_tump}</b></td>
                    </tr>
                    <tr>
                        <td style="{td_nowrap}"><b>Tulangan Lapangan (Mu+)</b></td>
                        <td align="right" style="{td_nowrap}">{design_in.Mu_pos:.2f} kNm</td>
                        <td align="center" style="{td_nowrap}"><b>{n_lap}{_esc(sym_b_raw)}{design_in.db:g}</b> ({As_prov:.0f}/{As_req:.0f} mm²)</td>
                        <td align="right" style="{td_nowrap}">φMn+ = {phiMn:.2f} kNm</td>
                        <td align="right" style="{td_nowrap}">{rm*100:.1f}%</td>
                        <td align="center" style="{td_nowrap} color:{ok_col if rm<=1.0 else bad_col};"><b>{st_lap}</b></td>
                    </tr>
                    <tr>
                        <td style="{td_nowrap}"><b>Sengkang Geser (Vu)</b></td>
                        <td align="right" style="{td_nowrap}">{design_in.Vu:.2f} kN</td>
                        <td align="center" style="{td_nowrap}"><b>{design_in.nlegs} Kaki {_esc(sym_s_raw)}{design_in.ds:g}-{s_seng:.0f}</b> (Vc={Vc:.1f}, Vs={Vs:.1f})</td>
                        <td align="right" style="{td_nowrap}">φVn = {phiVn:.2f} kN</td>
                        <td align="right" style="{td_nowrap}">{rv*100:.1f}%</td>
                        <td align="center" style="{td_nowrap} color:{ok_col if rv<=1.0 else bad_col};"><b>{st_geser}</b></td>
                    </tr>
                    <tr>
                        <td style="{td_nowrap}"><b>Kapasitas Aksial (Nu)</b></td>
                        <td align="right" style="{td_nowrap}">{design_in.Nu:.2f} kN</td>
                        <td align="center" style="{td_nowrap}">As,min = {As_min:.0f} mm²</td>
                        <td align="right" style="{td_nowrap}">φPn = {phiPn:.2f} kN</td>
                        <td align="right" style="{td_nowrap}">{rn*100:.1f}%</td>
                        <td align="center" style="{td_nowrap} color:{ok_col if rn<=1.0 else bad_col};"><b>{st_aksial}</b></td>
                    </tr>
                </table>
            </td>
        </tr>
    </table>

    <!-- B. HASIL ANALISA PERHITUNGAN REAKSI PERLETAKAN TUMPUAN DAN BEBAN KOMBINASI -->
    <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;">
        <tr>
            <td style="{sec_hdr_style}">
                <div style="{sec_bar_style}">B. HASIL ANALISA PERHITUNGAN REAKSI PERLETAKAN TUMPUAN DAN BEBAN KOMBINASI</div>
            </td>
        </tr>
        <tr>
            <td style="padding:0 0 4px 0;">
                <table width="100%" cellpadding="{cpad}" cellspacing="0" style="border-collapse:collapse; font-size:{body_sz};">
                    <tr>
                        <td bgcolor="{card_bg}" width="28%" style="{td_nowrap}"><b>Reaksi Tumpuan Sendi (A)</b></td>
                        <td width="22%" align="right" style="{td_nowrap}"><b>VA = {va:.2f} kN</b> (↑)</td>
                        <td bgcolor="{card_bg}" width="28%" style="{td_nowrap}"><b>Reaksi Tumpuan Rol (B)</b></td>
                        <td width="22%" align="right" style="{td_nowrap}"><b>VB = {vb:.2f} kN</b> (↑)</td>
                    </tr>
                </table>
            </td>
        </tr>
        <tr>
            <td style="padding:0;">
                <table width="100%" cellpadding="{cpad}" cellspacing="0" style="border-collapse:collapse; font-size:{body_sz};">
                    <tr style="background-color:{hdr_bg};">
                        <th bgcolor="{hdr_bg}" width="10%" align="left" style="{th_nowrap}">Komb.</th>
                        <th bgcolor="{hdr_bg}" width="25%" align="left" style="{th_nowrap}">Kombinasi SNI 1727:2020</th>
                        <th bgcolor="{hdr_bg}" width="13%" align="right" style="{th_nowrap}">VA (kN)</th>
                        <th bgcolor="{hdr_bg}" width="13%" align="right" style="{th_nowrap}">VB (kN)</th>
                        <th bgcolor="{hdr_bg}" width="13%" align="right" style="{th_nowrap}">Mu+ AB</th>
                        <th bgcolor="{hdr_bg}" width="13%" align="right" style="{th_nowrap}">Mu- Tump</th>
                        <th bgcolor="{hdr_bg}" width="13%" align="right" style="{th_nowrap}">Vu Maks</th>
                    </tr>
                    {komb_rows_html}
                </table>
            </td>
        </tr>
    </table>

    <!-- C. HASIL ANALISA PERHITUNGAN GAYA-GAYA DALAM -->
    <table width="100%" cellpadding="0" cellspacing="0" style="border-collapse:collapse;">
        <tr>
            <td style="{sec_hdr_style}">
                <div style="{sec_bar_style}">C. HASIL ANALISA PERHITUNGAN GAYA-GAYA DALAM</div>
            </td>
        </tr>
        <tr>
            <td style="padding:0 0 4px 0;">
                <table width="100%" cellpadding="{cpad}" cellspacing="0" style="border-collapse:collapse; font-size:{body_sz};">
                    <tr>
                        <td bgcolor="{card_bg}" width="26%" style="{td_nowrap}"><b>Bidang Gaya Normal (NFD)</b></td>
                        <td width="24%" align="right" style="{td_nowrap}">Nu,maks = <b>{nu_max:.2f} kN</b></td>
                        <td bgcolor="{card_bg}" width="24%" style="{td_nowrap}"><b>Bidang Gaya Geser (SFD)</b></td>
                        <td width="26%" align="right" style="{td_nowrap}">Vu,maks = <b>{vu_max:.2f} kN</b></td>
                    </tr>
                    <tr>
                        <td bgcolor="{card_bg}" style="{td_nowrap}"><b>Momen Tumpuan A &amp; B</b></td>
                        <td align="right" style="{td_nowrap}">MA = <b>{ma:.2f}</b> • MB = <b>{mb:.2f} kNm</b></td>
                        <td bgcolor="{card_bg}" style="{td_nowrap}"><b>Momen Lapangan AB</b></td>
                        <td align="right" style="{td_nowrap}">Mu+ = <b>{mu_lap:.2f}</b> kNm (Mu- = {mu_neg:.2f})</td>
                    </tr>
                </table>
            </td>
        </tr>
        <tr>
            <td style="padding:0;">
                <table width="100%" cellpadding="{cpad}" cellspacing="0" style="border-collapse:collapse; font-size:{body_sz};">
                    <tr style="background-color:{hdr_bg};">
                        <th bgcolor="{hdr_bg}" width="32%" align="left" style="{th_nowrap}">Lokasi / Pias Tinjauan</th>
                        <th bgcolor="{hdr_bg}" width="14%" align="right" style="{th_nowrap}">Absis x (m)</th>
                        <th bgcolor="{hdr_bg}" width="18%" align="right" style="{th_nowrap}">Gaya Normal N (kN)</th>
                        <th bgcolor="{hdr_bg}" width="18%" align="right" style="{th_nowrap}">Gaya Geser V (kN)</th>
                        <th bgcolor="{hdr_bg}" width="18%" align="right" style="{th_nowrap}">Momen Lentur M (kNm)</th>
                    </tr>
                    {seg_rows_html}
                </table>
            </td>
        </tr>
    </table>
    </body>
    </html>
    """


def generate_report_html(
    prelim: PreliminaryInput,
    struct_res: Any,
    design_in: DesignInput,
    design_res: Dict[str, Any],
    records: List[Dict[str, Any]],
    dark_mode: bool = False,
    for_pdf: bool = False,
    content_width_px: int = 1654,
    body_height_px: int = 2680,
    pdf_dpi: float = 300.0,
) -> str:
    """Menghasilkan HTML laporan untuk pratinjau aplikasi."""
    return _render_page1_html_for_beam(
        prelim=prelim,
        struct_res=struct_res,
        design_in=design_in,
        design_res=design_res,
        beam_idx=1,
        total_beams=max(1, len(records) if records else 1),
        dark_mode=dark_mode,
        for_pdf=False,
        content_width_px=content_width_px,
        pdf_dpi=pdf_dpi,
    )


def export_to_csv(
    path: str,
    prelim: PreliminaryInput,
    struct_res: Any,
    design_in: DesignInput,
    design_res: Dict[str, Any],
    records: List[Dict[str, Any]],
) -> None:
    """Mengekspor ringkasan perhitungan dan rekapitulasi balok ke file CSV."""
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["LAPORAN REKAYASA STRUKTUR - BALOK BETON BERTULANG (SNI 1727:2020 & SNI 2847:2019)"])
        writer.writerow(["Balok Aktif", prelim.nama_balok, "Panel", prelim.nama_panel, "Jumlah Unit", prelim.jumlah_balok])
        writer.writerow(["Dimensi (mm)", f"{design_in.b:.0f}x{design_in.h:.0f}", "fc' (MPa)", design_in.fc, "fy (MPa)", design_in.fy])
        writer.writerow([
            "VA (kN)", f"{float(getattr(struct_res, 'va', 0.0)):.2f}",
            "VB (kN)", f"{float(getattr(struct_res, 'vb', 0.0)):.2f}",
            "Mu+ AB (kNm)", f"{float(getattr(struct_res, 'mu_lap_ab', 0.0)):.2f}",
            "Mu- Tump (kNm)", f"{float(getattr(struct_res, 'mu_neg', 0.0)):.2f}",
            "Vu Maks (kN)", f"{float(getattr(struct_res, 'vu_max', 0.0)):.2f}",
        ])
        writer.writerow([])
        writer.writerow([
            "No", "Nama Balok", "Panel", "Jumlah", "Amplop", "Dimensi",
            "Kombinasi", "Mu+ (kNm)", "Mu- (kNm)", "Vu (kN)", "Nu (kN)",
            "Tulangan Lapangan", "Tulangan Tumpuan", "Sengkang", "Status",
        ])
        for idx, r in enumerate(records, 1):
            writer.writerow([
                idx,
                r.get("nama", "-"),
                r.get("panel", "-"),
                r.get("jumlah", 1),
                r.get("tipe_amplop", "-"),
                r.get("dimensi", "-"),
                r.get("kombinasi", "-"),
                f"{float(r.get('mu_pos', 0.0)):.2f}",
                f"{float(r.get('mu_neg', 0.0)):.2f}",
                f"{float(r.get('vu', 0.0)):.2f}",
                f"{float(r.get('nu', 0.0)):.2f}",
                r.get("tul_tarik", "-"),
                r.get("tul_tekan", "-"),
                r.get("sengkang", "-"),
                r.get("status", "-"),
            ])


def _draw_page_footer(
    painter: QPainter,
    content_w_px: float,
    body_h_px: float,
    page_num: int,
    total_pages: int,
    pdf_dpi: float = 300.0,
) -> None:
    """Menggambar footer resmi presisi di dalam batas margin kertas."""
    f_foot = QFont("Segoe UI")
    f_foot.setPixelSize(_pt_to_px(8.5, pdf_dpi))

    foot_y = float(body_h_px + 8.0)
    painter.setPen(QPen(QColor("#cbd5e1"), 1.6))
    painter.drawLine(QPointF(0.0, foot_y), QPointF(float(content_w_px), foot_y))

    painter.setFont(f_foot)
    painter.setPen(QColor("#64748b"))
    painter.drawText(
        QRectF(0.0, foot_y + 8.0, float(content_w_px) * 0.78, 34.0),
        Qt.AlignLeft | Qt.AlignVCenter,
        "DOKUMEN ANALISIS & DESAIN BALOK BETON BERTULANG (SNI 1727:2020 & SNI 2847:2019)",
    )
    painter.drawText(
        QRectF(float(content_w_px) * 0.78, foot_y + 8.0, float(content_w_px) * 0.22, 34.0),
        Qt.AlignRight | Qt.AlignVCenter,
        f"Halaman {page_num} dari {total_pages}",
    )


def _draw_subpage_header_and_section(
    painter: QPainter,
    content_w_px: float,
    prelim: PreliminaryInput,
    beam_idx: int,
    total_beams: int,
    part_label: str,
    section_title: str,
    pdf_dpi: float = 300.0,
) -> float:
    """
    Menggambar Header Mini + Judul Bagian (D atau E) secara langsung di 300 DPI
    dan mengembalikan koordinat Y tempat konten di bawahnya dimulai.
    """
    acc = QColor("#1e3a8a")
    mute = QColor("#475569")

    f_mini = QFont("Segoe UI")
    f_mini.setPixelSize(_pt_to_px(9.2, pdf_dpi))
    f_mini.setBold(True)
    painter.setFont(f_mini)
    painter.setPen(acc)

    left_txt = f"DOKUMEN ANALISIS & DESAIN BALOK BETON BERTULANG — {prelim.nama_balok} ({prelim.nama_panel})"
    right_txt = f"Siklus {beam_idx}/{total_beams} • {part_label}"

    painter.drawText(QRectF(0.0, 0.0, content_w_px * 0.72, 34.0), Qt.AlignLeft | Qt.AlignVCenter, left_txt)
    painter.setPen(mute)
    painter.drawText(QRectF(content_w_px * 0.72, 0.0, content_w_px * 0.28, 34.0), Qt.AlignRight | Qt.AlignVCenter, right_txt)

    painter.setPen(QPen(acc, 3.0))
    painter.drawLine(QPointF(0.0, 38.0), QPointF(content_w_px, 38.0))

    f_sec = QFont("Segoe UI")
    f_sec.setPixelSize(_pt_to_px(11.5, pdf_dpi))
    f_sec.setBold(True)
    painter.setFont(f_sec)
    painter.setPen(acc)
    painter.drawText(QRectF(0.0, 50.0, content_w_px, 42.0), Qt.AlignLeft | Qt.AlignVCenter, section_title)

    painter.setPen(QPen(acc, 3.0))
    painter.drawLine(QPointF(0.0, 94.0), QPointF(content_w_px, 94.0))

    return 108.0


def _draw_detail_table_native(
    painter: QPainter,
    target_rect: QRectF,
    rows: List[List[str]],
    pdf_dpi: float = 300.0,
) -> None:
    """
    Menggambar tabel Detailing SNI 2847:2019 langsung dengan QPainter di bagian bawah
    Halaman 3 Siklus sehingga 100% pas lebar & tinggi area margin tanpa terpotong.
    """
    if not rows:
        return

    col_ratios = [0.28, 0.24, 0.24, 0.24]
    n_rows = len(rows)
    row_h = target_rect.height() / float(n_rows)
    x0 = target_rect.left()
    y0 = target_rect.top()
    w_tot = target_rect.width()

    font_pt = _calc_optimal_single_line_pt(
        table_specs=[(col_ratios, rows)],
        content_width_px=int(w_tot),
        cell_pad_px=12,
        pdf_dpi=pdf_dpi,
        start_pt=11.0,
        min_pt=7.0,
    )

    f_hdr = QFont("Segoe UI")
    f_hdr.setPixelSize(_pt_to_px(font_pt, pdf_dpi))
    f_hdr.setBold(True)

    f_bold = QFont("Segoe UI")
    f_bold.setPixelSize(_pt_to_px(font_pt, pdf_dpi))
    f_bold.setBold(True)

    f_reg = QFont("Segoe UI")
    f_reg.setPixelSize(_pt_to_px(font_pt, pdf_dpi))
    f_reg.setBold(False)

    brd_pen = QPen(QColor("#cbd5e1"), 2.0)

    for r_idx, row in enumerate(rows):
        ry = y0 + r_idx * row_h
        is_hdr = r_idx == 0
        bg_col = QColor("#e2e8f0") if is_hdr else (QColor("#f8fafc") if r_idx % 2 == 0 else QColor("#ffffff"))

        cx = x0
        for c_idx, cell_txt in enumerate(row):
            cw = w_tot * col_ratios[c_idx]
            cell_rect = QRectF(cx, ry, cw, row_h)

            painter.setPen(brd_pen)
            painter.setBrush(QBrush(bg_col))
            painter.drawRect(cell_rect)

            if is_hdr:
                painter.setFont(f_hdr)
                painter.setPen(QColor("#0f172a"))
            elif c_idx == 0:
                painter.setFont(f_bold)
                painter.setPen(QColor("#0f172a"))
            else:
                painter.setFont(f_reg)
                painter.setPen(QColor("#1e293b"))

            align = Qt.AlignLeft if c_idx == 0 else (Qt.AlignRight if c_idx == 3 else Qt.AlignCenter)
            text_rect = QRectF(cx + 12.0, ry, cw - 24.0, row_h)
            painter.drawText(text_rect, align | Qt.AlignVCenter, str(cell_txt))
            cx += cw


def export_to_pdf(
    path: str,
    prelim: PreliminaryInput,
    struct_res: Any,
    design_in: DesignInput,
    design_res: Dict[str, Any],
    records: List[Dict[str, Any]],
    pdf_opts: Optional[Dict[str, Any]] = None,
) -> None:
    """
    Mengekspor dokumen PDF pada 300 DPI dengan siklus 3 halaman penuh per data balok:
    - Halaman 1 Siklus: 1. Nama Data, A. Spesifikasi, B. Reaksi & Kombinasi, C. Gaya Dalam + Distribusi Pias
    - Halaman 2 Siklus: Header Mini + D. Diagram Gaya-Gaya Dalam (1 Halaman Penuh Tanpa Terpisah)
    - Halaman 3 Siklus: Header Mini + E. Desain Tulangan Balok Beton Bertulang + Tabel Detailing SNI (1 Halaman Penuh)
    """
    opts = pdf_opts or {}
    paper_name = str(opts.get("paper", "A4"))
    m_left = float(opts.get("margin_left", 40.0))
    m_top = float(opts.get("margin_top", 30.0))
    m_right = float(opts.get("margin_right", 30.0))
    m_bottom = float(opts.get("margin_bottom", 30.0))

    pdf_dpi = 300.0
    writer = QPdfWriter(path)
    writer.setResolution(int(pdf_dpi))

    if "F4" in paper_name or "Folio" in paper_name:
        page_sz = QPageSize(QSizeF(215.0, 330.0), QPageSize.Millimeter, "F4")
    elif "Letter" in paper_name:
        page_sz = QPageSize(QPageSize.Letter)
    elif "Legal" in paper_name:
        page_sz = QPageSize(QPageSize.Legal)
    else:
        page_sz = QPageSize(QPageSize.A4)

    layout = QPageLayout(
        page_sz,
        QPageLayout.Portrait,
        QMarginsF(m_left, m_top, m_right, m_bottom),
        QPageLayout.Millimeter,
    )
    writer.setPageLayout(layout)

    paint_px = writer.pageLayout().paintRectPixels(int(pdf_dpi))
    content_w_px = float(max(800, int(paint_px.width())))
    total_h_px = float(max(1000, int(paint_px.height())))
    footer_h_px = 54.0
    body_h_px = total_h_px - footer_h_px

    entries = _build_beam_cycle_entries(prelim, struct_res, design_in, design_res, records)
    total_beams = len(entries)
    total_pages = total_beams * 3

    # Skala konversi 300 DPI <-> 96 DPI (QTextDocument) agar Halaman 1 juga pas sudut ke sudut margin
    scale_300_to_96 = pdf_dpi / 96.0
    doc_w_96 = content_w_px / scale_300_to_96
    doc_h_96 = body_h_px / scale_300_to_96

    painter = QPainter(writer)
    painter.setRenderHint(QPainter.Antialiasing)

    current_page = 0
    for beam_idx, ent in enumerate(entries, start=1):
        p_obj = ent["prelim"]
        s_obj = ent["struct_res"]
        d_in = ent["design_in"]
        d_res = ent["design_res"]

        # ==================== HALAMAN 1 SIKLUS: 1, A, B, C ====================
        current_page += 1
        if current_page > 1:
            writer.newPage()

        p1_html = _render_page1_html_for_beam(
            prelim=p_obj,
            struct_res=s_obj,
            design_in=d_in,
            design_res=d_res,
            beam_idx=beam_idx,
            total_beams=total_beams,
            dark_mode=False,
            for_pdf=True,
            content_width_px=int(content_w_px),
            pdf_dpi=pdf_dpi,
        )

        doc = QTextDocument()
        base_font = QFont("Segoe UI")
        base_font.setPointSizeF(10.0)
        doc.setDefaultFont(base_font)
        doc.setDocumentMargin(0.0)
        doc.setPageSize(QSizeF(doc_w_96, doc_h_96))
        doc.setHtml(p1_html)

        painter.save()
        painter.scale(scale_300_to_96, scale_300_to_96)
        doc.drawContents(painter, QRectF(0.0, 0.0, doc_w_96, doc_h_96))
        painter.restore()

        _draw_page_footer(painter, content_w_px, body_h_px, current_page, total_pages, pdf_dpi)

        # ==================== HALAMAN 2 SIKLUS: D (1 HALAMAN PENUH) ====================
        current_page += 1
        writer.newPage()

        y_start_d = _draw_subpage_header_and_section(
            painter=painter,
            content_w_px=content_w_px,
            prelim=p_obj,
            beam_idx=beam_idx,
            total_beams=total_beams,
            part_label="Bagian D: Diagram Gaya-Gaya Dalam",
            section_title="D. DIAGRAM GAYA-GAYA DALAM (SKEMA BEBAN, NFD, SFD & BMD)",
            pdf_dpi=pdf_dpi,
        )
        diag_rect = QRectF(0.0, y_start_d, content_w_px, max(400.0, body_h_px - y_start_d - 10.0))
        _paint_diagrams_canvas(painter, diag_rect, s_obj, design_res=d_res)

        _draw_page_footer(painter, content_w_px, body_h_px, current_page, total_pages, pdf_dpi)

        # ==================== HALAMAN 3 SIKLUS: E (1 HALAMAN PENUH) ====================
        current_page += 1
        writer.newPage()

        y_start_e = _draw_subpage_header_and_section(
            painter=painter,
            content_w_px=content_w_px,
            prelim=p_obj,
            beam_idx=beam_idx,
            total_beams=total_beams,
            part_label="Bagian E: Desain Penampang & Penulangan",
            section_title="E. DESAIN TULANGAN BALOK BETON BERTULANG (TUMPUAN & LAPANGAN)",
            pdf_dpi=pdf_dpi,
        )
        avail_e_h = max(600.0, body_h_px - y_start_e - 10.0)
        detail_tbl_h = min(430.0, avail_e_h * 0.25)
        gap_e = 18.0
        sec_canvas_h = avail_e_h - detail_tbl_h - gap_e

        sec_rect = QRectF(0.0, y_start_e, content_w_px, sec_canvas_h)
        _paint_section_pair_canvas(painter, sec_rect, d_in, d_res)

        tbl_rect = QRectF(0.0, y_start_e + sec_canvas_h + gap_e, content_w_px, detail_tbl_h)
        detail_rows = _build_detail_e_rows(d_in, d_res)
        _draw_detail_table_native(painter, tbl_rect, detail_rows, pdf_dpi=pdf_dpi)

        _draw_page_footer(painter, content_w_px, body_h_px, current_page, total_pages, pdf_dpi)

    painter.end()