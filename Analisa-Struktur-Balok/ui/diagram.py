# -*- coding: utf-8 -*-
"""
ui/diagram.py
Komponen Visualisasi Struktur Balok Kantilever Ganda (a1 - L - a2),
Diagram Gaya-Gaya Dalam Interaktif (NFD, SFD, BMD), dan Penampang Melintang Tulangan.
"""

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QBrush,
    QColor,
    QFont,
    QLinearGradient,
    QPainter,
    QPen,
    QPolygonF,
    QRadialGradient,
)
from PySide6.QtWidgets import QSizePolicy, QWidget

from modules.analysis.analysis import AnalisaStruktur
from modules.database.data import DesignInput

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
        self.setMinimumSize(360, 420)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def set_data(self, res: AnalisaStruktur | None, design_res: dict, pal: dict, has_data: bool = True):
        self.res = res
        self.design_res = design_res or {}
        self.pal = pal
        self.has_data = bool(has_data)
        self.repaint()

    def set_palette(self, pal: dict):
        self.pal = pal
        self.update()

    def leaveEvent(self, _):
        if self.hover_x is not None:
            self.hover_x = None
            self.hover_pos = None
            self.update()

    def mouseMoveEvent(self, event):
        if not self.has_data or self.res is None or getattr(self.res, "L_total", 0.0) <= 0.0:
            return
        pad_l, pad_r = 48.0, 16.0
        plot_w = max(10.0, self.width() - pad_l - pad_r)
        pos = event.position()
        px = pos.x()
        if pad_l <= px <= pad_l + plot_w:
            self.hover_x = ((px - pad_l) / plot_w) * float(self.res.L_total)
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

    @staticmethod
    def _val_to_py(val: float, y_top: float, sub_h: float, y_lim: float) -> float:
        return y_top + sub_h / 2.0 - (val / y_lim) * (sub_h * 0.43)

    def _fill_signed_regions(
        self,
        qp: QPainter,
        xs: np.ndarray,
        ys: np.ndarray,
        x_to_px,
        y_top: float,
        y_bot: float,
        sub_h: float,
        y_lim: float,
        pos_col: QColor,
        neg_col: QColor,
    ):
        step = max(1, len(xs) // 220)
        xs_s = xs[::step]
        ys_s = ys[::step]
        y_zero = self._val_to_py(0.0, y_top, sub_h, y_lim)

        pos_vals = np.maximum(ys_s, 0.0)
        if float(np.max(pos_vals)) > 1e-6:
            poly_p = QPolygonF([QPointF(x_to_px(xs_s[0]), y_zero)])
            for xv, yv in zip(xs_s, pos_vals):
                poly_p.append(QPointF(x_to_px(xv), self._val_to_py(yv, y_top, sub_h, y_lim)))
            poly_p.append(QPointF(x_to_px(xs_s[-1]), y_zero))

            g_pos = QLinearGradient(0, y_top, 0, y_zero)
            c1, c2 = QColor(pos_col), QColor(pos_col)
            c1.setAlpha(110)
            c2.setAlpha(20)
            g_pos.setColorAt(0.0, c1)
            g_pos.setColorAt(1.0, c2)
            qp.setPen(Qt.NoPen)
            qp.setBrush(QBrush(g_pos))
            qp.drawPolygon(poly_p)

        neg_vals = np.minimum(ys_s, 0.0)
        if float(np.min(neg_vals)) < -1e-6:
            poly_n = QPolygonF([QPointF(x_to_px(xs_s[0]), y_zero)])
            for xv, yv in zip(xs_s, neg_vals):
                poly_n.append(QPointF(x_to_px(xv), self._val_to_py(yv, y_top, sub_h, y_lim)))
            poly_n.append(QPointF(x_to_px(xs_s[-1]), y_zero))

            g_neg = QLinearGradient(0, y_zero, 0, y_bot)
            c1, c2 = QColor(neg_col), QColor(neg_col)
            c1.setAlpha(20)
            c2.setAlpha(110)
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

        x_arr = getattr(self.res, "x_arr", getattr(self.res, "x", np.array([]))) if self.res is not None else np.array([])
        if not self.has_data or self.res is None or len(x_arr) == 0:
            qp.setPen(QPen(QColor(p["brd"]), 1.2, Qt.DashLine))
            qp.drawRoundedRect(QRectF(14, 14, W - 28, H - 28), 10, 10)
            qp.setPen(QColor(p["mute"]))
            qp.setFont(QFont("Segoe UI", 9.0, QFont.Bold))
            qp.drawText(
                QRectF(20, 20, W - 40, H - 40),
                Qt.AlignCenter | Qt.TextWordWrap,
                "Diagram Gaya-Gaya Dalam (NFD, SFD, BMD) & Kapasitas\nKlik tombol '+ Input Parameter' lalu 'Terapkan' untuk menampilkan grafik.",
            )
            return

        res = self.res
        dr = self.design_res

        a1 = float(getattr(res, "a1", 0.0))
        L_span = float(getattr(res, "L", 1.0))
        a2 = float(getattr(res, "a2", 0.0))
        L_tot = max(float(getattr(res, "L_total", a1 + L_span + a2)), 1e-6)

        pad_l, pad_r = 48.0, 16.0
        plot_w = max(20.0, W - pad_l - pad_r)
        x_to_px = lambda xv: pad_l + (float(xv) / L_tot) * plot_w

        x0_px = x_to_px(0.0)
        xa_px = x_to_px(a1)
        xb_px = x_to_px(a1 + L_span)
        xend_px = x_to_px(L_tot)
        xp_px = x_to_px(a1 + 0.5 * L_span)

        # --- 1. SKEMA STRUKTUR BALOK & BEBAN AMPLOP ---
        beam_top_y = 44.0
        beam_h = 6.5

        q_arr = np.nan_to_num(getattr(res, "q_arr", np.zeros_like(x_arr)), nan=0.0)
        q_balok = float(getattr(res, "q_balok", 0.0))
        q_maks = float(getattr(res, "q_maks", np.max(q_arr) if len(q_arr) else 1.0))
        q_max_vis = max(q_maks, 1e-3)

        step_q = max(1, len(x_arr) // 140)
        xq_sub = x_arr[::step_q]
        qq_sub = q_arr[::step_q]

        # Lapisan Beban Hidup (Kuning)
        poly_ql = QPolygonF([QPointF(x_to_px(xq_sub[0]), beam_top_y)])
        for xv, qv in zip(xq_sub, qq_sub):
            h_tot_q = 4.0 + (max(0.0, float(qv)) / q_max_vis) * 16.0
            poly_ql.append(QPointF(x_to_px(xv), beam_top_y - h_tot_q))
        poly_ql.append(QPointF(x_to_px(xq_sub[-1]), beam_top_y))
        qp.setPen(QPen(QColor("#d97706"), 1.0))
        qp.setBrush(QBrush(QColor("#fbbf24")))
        qp.drawPolygon(poly_ql)

        # Lapisan Beban Mati Pelat (Hijau)
        poly_qd = QPolygonF([QPointF(x_to_px(xq_sub[0]), beam_top_y)])
        for xv, qv in zip(xq_sub, qq_sub):
            h_qd = 2.5 + (max(0.0, float(qv)) / q_max_vis) * 9.5
            poly_qd.append(QPointF(x_to_px(xv), beam_top_y - h_qd))
        poly_qd.append(QPointF(x_to_px(xq_sub[-1]), beam_top_y))
        qp.setPen(QPen(QColor("#059669"), 1.0))
        qp.setBrush(QBrush(QColor("#10b981")))
        qp.drawPolygon(poly_qd)

        # Batang Balok Beton Bertulang (Abu-abu)
        qp.setPen(QPen(QColor("#475569"), 1.0))
        qp.setBrush(QBrush(QColor("#64748b")))
        qp.drawRect(QRectF(x0_px, beam_top_y, plot_w, beam_h))

        qp.setFont(QFont("Segoe UI", 7.2, QFont.Bold))
        qp.setPen(QColor(p["acc"]))
        u_terp = getattr(res, "u_terpilih", "U2")
        b_amp = getattr(res, "bentuk_amplop", "Trapesium")
        qp.drawText(
            QRectF(pad_l, 4.0, plot_w, 15.0),
            Qt.AlignLeft,
            f"Kombinasi {u_terp} • Amplop {b_amp} • q_maks={q_maks:.2f} kN/m (q_balok={q_balok:.2f} kN/m)",
        )

        # Beban Terpusat Pu di tengah bentang AB
        p_val = float(getattr(res, "p_terpusat", 0.0))
        if p_val > 0.0:
            qp.setPen(QPen(QColor("#0f4c81") if not self.pal["bg"].startswith("#09") else QColor("#38bdf8"), 2.2))
            arrow_top = beam_top_y - 25.0
            arrow_tip = beam_top_y - 1.0
            qp.drawLine(QPointF(xp_px, arrow_top), QPointF(xp_px, arrow_tip))
            qp.drawLine(QPointF(xp_px, arrow_tip), QPointF(xp_px - 3.8, arrow_tip - 5.5))
            qp.drawLine(QPointF(xp_px, arrow_tip), QPointF(xp_px + 3.8, arrow_tip - 5.5))
            self._draw_pill_tag(qp, xp_px + 38.0, arrow_top - 1.0, f"Pu={p_val:.1f}kN", QColor("#dc2626"), QColor("#ffffff"))

        # Tumpuan A (Sendi di x = a1) & Tumpuan B (Rol di x = a1 + L)
        sup_y = beam_top_y + beam_h
        va_val = float(getattr(res, "va", 0.0))
        vb_val = float(getattr(res, "vb", 0.0))

        qp.setPen(QPen(QColor("#0f4c81"), 1.2))
        qp.setBrush(QBrush(QColor("#1d6fa5")))
        qp.drawPolygon(
            QPolygonF([
                QPointF(xa_px, sup_y),
                QPointF(xa_px - 6.0, sup_y + 9.5),
                QPointF(xa_px + 6.0, sup_y + 9.5),
            ])
        )
        qp.setFont(QFont("Segoe UI", 6.8, QFont.Bold))
        qp.setPen(QColor("#059669"))
        qp.drawText(QPointF(max(4.0, xa_px - 24.0), sup_y + 18.0), f"VA={va_val:.1f}kN")

        qp.setPen(QPen(QColor("#0f4c81"), 1.2))
        qp.setBrush(QBrush(QColor("#1d6fa5")))
        qp.drawPolygon(
            QPolygonF([
                QPointF(xb_px, sup_y),
                QPointF(xb_px - 6.0, sup_y + 6.5),
                QPointF(xb_px + 6.0, sup_y + 6.5),
            ])
        )
        qp.drawEllipse(QPointF(xb_px, sup_y + 9.2), 2.6, 2.6)
        qp.setPen(QColor("#d97706"))
        qp.drawText(QPointF(min(W - 60.0, xb_px - 24.0), sup_y + 18.0), f"VB={vb_val:.1f}kN")

        # Dimensi a1, L, a2
        dim_y = sup_y + 23.0
        qp.setPen(QPen(QColor("#dc2626"), 1.3))
        qp.setFont(QFont("Segoe UI", 6.8, QFont.Bold))
        if a1 > 1e-4:
            qp.drawLine(QPointF(x0_px, dim_y), QPointF(xa_px - 2.0, dim_y))
            qp.drawText(QRectF(x0_px, dim_y + 1.0, max(12.0, xa_px - x0_px), 12.0), Qt.AlignCenter, f"a1={a1:.2f}m")
        qp.drawLine(QPointF(xa_px + 2.0, dim_y), QPointF(xb_px - 2.0, dim_y))
        qp.drawText(QRectF(xa_px, dim_y + 1.0, max(20.0, xb_px - xa_px), 12.0), Qt.AlignCenter, f"L={L_span:.2f}m")
        if a2 > 1e-4:
            qp.drawLine(QPointF(xb_px + 2.0, dim_y), QPointF(xend_px, dim_y))
            qp.drawText(QRectF(xb_px, dim_y + 1.0, max(12.0, xend_px - xb_px), 12.0), Qt.AlignCenter, f"a2={a2:.2f}m")

        # --- 2. TIGA GRAFIK GAYA DALAM (NFD, SFD, BMD) ---
        top_start = 104.0
        gap = 16.0
        bot_pad = 16.0
        sub_h = max(44.0, (H - top_start - bot_pad - 2 * gap) / 3.0)

        phi_pn = float(dr.get("phiPn", 0.0))
        phi_vn = float(dr.get("phiVn", 0.0))
        phi_mn_pos = float(dr.get("phiMn", 0.0))
        phi_mn_neg = float(dr.get("phiMn_neg", phi_mn_pos))

        n_arr = np.nan_to_num(getattr(res, "n_arr", np.zeros_like(x_arr)), nan=0.0)
        v_arr = np.nan_to_num(getattr(res, "v_arr", np.zeros_like(x_arr)), nan=0.0)
        m_arr = np.nan_to_num(getattr(res, "m_arr", np.zeros_like(x_arr)), nan=0.0)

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

            # Garis vertikal bantu pada tumpuan A dan B
            qp.setPen(QPen(QColor(p["brd"]), 1.0, Qt.DotLine))
            if a1 > 1e-4:
                qp.drawLine(QPointF(xa_px, y_top), QPointF(xa_px, y_bot))
            if a2 > 1e-4:
                qp.drawLine(QPointF(xb_px, y_top), QPointF(xb_px, y_bot))

            qp.setPen(QColor(p["mute"]))
            qp.setFont(QFont("Segoe UI", 7.2, QFont.Bold))
            qp.drawText(QRectF(pad_l + 4, y_top - 13, plot_w * 0.55, 13), Qt.AlignLeft, title)

            if cap_pos > 0:
                qp.setPen(QColor(p["ok"]))
                qp.drawText(QRectF(pad_l + plot_w * 0.45, y_top - 13, plot_w * 0.55 - 2, 13), Qt.AlignRight, cap_txt)

            vmax, vmin = float(np.max(arr)), float(np.min(arr))
            y_lim = max(abs(vmax), abs(vmin), abs(cap_pos) * 0.55, 1.0) * 1.25
            y_zero = self._val_to_py(0.0, y_top, sub_h, y_lim)

            self._fill_signed_regions(qp, x_arr, arr, x_to_px, y_top, y_bot, sub_h, y_lim, pos_shade, neg_shade)

            qp.setPen(QPen(QColor(p["brd"]), 1.0))
            qp.drawLine(QPointF(pad_l, y_zero), QPointF(pad_l + plot_w, y_zero))

            qp.setPen(QPen(QColor(p["ok"]), 1.25, Qt.DashLine))
            if 0 < cap_pos <= y_lim:
                yc_p = self._val_to_py(cap_pos, y_top, sub_h, y_lim)
                qp.drawLine(QPointF(pad_l, yc_p), QPointF(pad_l + plot_w, yc_p))
            if -y_lim <= cap_neg < 0:
                yc_n = self._val_to_py(cap_neg, y_top, sub_h, y_lim)
                qp.drawLine(QPointF(pad_l, yc_n), QPointF(pad_l + plot_w, yc_n))

            step = max(1, len(x_arr) // 280)
            xs_sub, ys_sub = x_arr[::step], arr[::step]
            poly_line = QPolygonF(
                [QPointF(x_to_px(xv), self._val_to_py(float(yv), y_top, sub_h, y_lim)) for xv, yv in zip(xs_sub, ys_sub)]
            )

            qp.setPen(QPen(line_col, 2.1, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            qp.setBrush(Qt.NoBrush)
            qp.drawPolyline(poly_line)

            qp.setPen(QColor(p["mute"]))
            qp.setFont(QFont("Segoe UI", 6.6))
            qp.drawText(QRectF(2, y_top - 1, pad_l - 6, 12), Qt.AlignRight, f"{y_lim:.0f}")
            qp.drawText(QRectF(2, y_zero - 6, pad_l - 6, 12), Qt.AlignRight, "0")
            qp.drawText(QRectF(2, y_bot - 11, pad_l - 6, 12), Qt.AlignRight, f"{-y_lim:.0f}")

            qp.setFont(QFont("Segoe UI", 6.6, QFont.Bold))
            if idx == 0:
                n_val_disp = float(getattr(res, "nu_max", vmin))
                self._draw_pill_tag(
                    qp,
                    pad_l + plot_w * 0.5,
                    self._val_to_py(vmin, y_top, sub_h, y_lim) + 2,
                    f"Nu={n_val_disp:.1f}kN",
                    neg_shade,
                    QColor("#ffffff"),
                )
            elif idx == 1:
                idx_max, idx_min = int(np.argmax(arr)), int(np.argmin(arr))
                self._draw_pill_tag(
                    qp,
                    x_to_px(x_arr[idx_max]),
                    self._val_to_py(vmax, y_top, sub_h, y_lim) - 15,
                    f"+{vmax:.1f}kN",
                    pos_shade,
                    QColor("#ffffff"),
                )
                self._draw_pill_tag(
                    qp,
                    x_to_px(x_arr[idx_min]),
                    self._val_to_py(vmin, y_top, sub_h, y_lim) + 2,
                    f"{vmin:.1f}kN",
                    neg_shade,
                    QColor("#ffffff"),
                )
            elif idx == 2:
                idx_max, idx_min = int(np.argmax(arr)), int(np.argmin(arr))
                self._draw_pill_tag(
                    qp,
                    x_to_px(x_arr[idx_max]),
                    self._val_to_py(vmax, y_top, sub_h, y_lim) - 15,
                    f"M+={vmax:.1f}",
                    pos_shade,
                    QColor("#ffffff"),
                )
                if vmin < -0.2:
                    self._draw_pill_tag(
                        qp,
                        x_to_px(x_arr[idx_min]),
                        self._val_to_py(vmin, y_top, sub_h, y_lim) + 2,
                        f"M-={vmin:.1f}",
                        neg_shade,
                        QColor("#ffffff"),
                    )

            if self.hover_x is not None:
                hx_px = x_to_px(self.hover_x)
                v_interp = float(np.interp(self.hover_x, x_arr, arr))
                hy_px = self._val_to_py(v_interp, y_top, sub_h, y_lim)
                qp.setPen(QPen(QColor(p["text"]), 1.0, Qt.DotLine))
                qp.drawLine(QPointF(hx_px, y_top), QPointF(hx_px, y_bot))

                qp.setPen(QPen(QColor("#ffffff"), 1.3))
                qp.setBrush(line_col)
                qp.drawEllipse(QPointF(hx_px, hy_px), 3.6, 3.6)

        y_x = top_start + 3 * sub_h + 2 * gap + 1
        qp.setPen(QColor(p["mute"]))
        qp.setFont(QFont("Segoe UI", 6.8))
        qp.drawText(QPointF(pad_l, y_x + 10), "0m")
        qp.drawText(QPointF(xa_px - 10, y_x + 10), f"A({a1:.2f}m)")
        qp.drawText(QPointF(xb_px - 12, y_x + 10), f"B({a1 + L_span:.2f}m)")
        qp.drawText(QPointF(pad_l + plot_w - 28, y_x + 10), f"{L_tot:.2f}m")

        if self.hover_x is not None and self.hover_pos is not None:
            nv = float(np.interp(self.hover_x, x_arr, n_arr))
            vv = float(np.interp(self.hover_x, x_arr, v_arr))
            mv = float(np.interp(self.hover_x, x_arr, m_arr))

            box_w, box_h = 158.0, 62.0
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


class SectionCrossView(QWidget):
    def __init__(self, zone: str = "lapangan"):
        super().__init__()
        self.zone = zone
        self.inp = DesignInput()
        self.res = {}
        self.has_data = False
        self.pal = PALETTES["light"]
        self.setMinimumSize(160, 175)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def update_data(self, inp: DesignInput, res: dict, pal: dict, has_data: bool = True):
        self.inp, self.res, self.pal, self.has_data = inp, res or {}, pal, bool(has_data)
        self.repaint()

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