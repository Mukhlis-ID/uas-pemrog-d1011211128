# -*- coding: utf-8 -*-
"""
modules/analysis/analysis.py
Analisis Struktur Balok Kantilever Ganda (a1 - L - a2) dengan Metode Beban Amplop
(Trapesium / Segitiga) & Perancangan Tulangan Beton Bertulang (SNI 2847:2019).
"""

import math
from typing import Any, Dict, List, Tuple

import numpy as np

from modules.database.data import DesignInput, PreliminaryInput

# Konstanta untuk sinkronisasi dengan UI & Diagram
DIAMETER_ULIR: List[int] = [10, 13, 16, 19, 22, 25, 29, 32]
DIAMETER_POLOS: List[int] = [6, 8, 10, 12, 16]

MUTU_BAJA_LIST: List[Tuple[str, float, str]] = [
    ("BJTP 280 (Polos 280 MPa)", 280.0, "Polos"),
    ("BJTS 420B (Ulir 420 MPa)", 420.0, "Ulir"),
    ("BJTS 520 (Ulir 520 MPa)", 520.0, "Ulir"),
]

SUPPORT_CONDITIONS: List[Tuple[str, float]] = [
    ("Sendi - Rol (Tumpuan Sederhana + Kantilever)", 1.0),
    ("Portal Menerus (Balok Tepi / Interior)", 0.85),
    ("Jepit - Jepit (Terkekang Penuh)", 0.65),
]


class AnalisaStruktur:
    """
    Solver mekanika teknik balok kantilever ganda:
    - Kantilever kiri: 0 <= x < a1
    - Tumpuan A (Sendi): x = a1
    - Bentang tinjauan AB: a1 <= x <= a1 + L (beban terpusat P di x = a1 + L/2)
    - Tumpuan B (Rol): x = a1 + L
    - Kantilever kanan: a1 + L < x <= a1 + L + a2
    """

    def __init__(self, inp: PreliminaryInput):
        self.inp = inp

        self.a1: float = float(inp.a1)
        self.L: float = float(inp.L)
        self.a2: float = float(inp.a2)
        self.L_pasangan: float = float(inp.L_pasangan)
        self.L_total: float = self.a1 + self.L + self.a2

        # Berat sendiri balok beton bertulang (batang abu-abu) [kN/m]
        gamma_c_knm3 = (float(inp.gb0) * 9.81) / 1000.0
        self.q_balok: float = (float(inp.b) / 1000.0) * (float(inp.h) / 1000.0) * gamma_c_knm3

        # Penentuan bentuk beban amplop sesuai aturan Portal Memanjang / Melintang & Simetri
        is_simetris = abs(self.L - self.L_pasangan) < 1e-3
        if is_simetris:
            self.bentuk_amplop = "Segitiga (Simetris)"
            self.tipe_amplop_kode = "segitiga"
        elif "Melintang" in str(inp.jenis_bentang_tinjauan):
            self.bentuk_amplop = "Segitiga"
            self.tipe_amplop_kode = "segitiga"
        else:
            self.bentuk_amplop = "Trapesium"
            self.tipe_amplop_kode = "trapesium"

        # Dimensi geometris amplop pelat
        self.L_pendek = min(self.L, self.L_pasangan)
        self.L_panjang = max(self.L, self.L_pasangan)
        self.lebar_tributari = 0.5 * self.L_pendek  # Ordinat maksimum amplop = Ly / 2

        if self.tipe_amplop_kode == "segitiga":
            self.x_transisi = 0.5 * self.L
            self.faktor_ekuivalen = 0.50 * self.lebar_tributari
        else:
            self.x_transisi = min(0.5 * self.L_pendek, 0.5 * self.L)
            rasio_bentang = self.L_pendek / max(self.L_panjang, 1e-6)
            self.faktor_ekuivalen = self.lebar_tributari * (1.0 - (rasio_bentang ** 2) / 3.0)

        # Intensitas puncak amplop (kN/m) dan beban merata ekuivalen (kN/m) per jenis beban kerja
        self.qd_puncak = float(inp.qd) * self.lebar_tributari
        self.ql_puncak = float(inp.ql) * self.lebar_tributari
        self.qw_puncak = float(inp.qw) * self.lebar_tributari

        self.qd_ek = float(inp.qd) * self.faktor_ekuivalen
        self.ql_ek = float(inp.ql) * self.faktor_ekuivalen
        self.qw_ek = float(inp.qw) * self.faktor_ekuivalen

        self.hasil_kombinasi: Dict[str, Dict[str, Any]] = {}
        self.u_terpilih: str = "U2"
        self.va: float = 0.0
        self.vb: float = 0.0
        self.ma: float = 0.0
        self.mb: float = 0.0
        self.mu_neg: float = 0.0
        self.mu_lap_ab: float = 0.0
        self.vu_max: float = 0.0
        self.nu_max: float = 0.0
        self.q_maks: float = 0.0
        self.p_terpusat: float = 0.0

        self.x_arr: np.ndarray = np.array([])
        self.q_arr: np.ndarray = np.array([])
        self.n_arr: np.ndarray = np.array([])
        self.v_arr: np.ndarray = np.array([])
        self.m_arr: np.ndarray = np.array([])

        self.hitung()

    def _distribusi_beban_amplop(self, x: np.ndarray, q_balok_u: float, q_pelat_u: float) -> np.ndarray:
        """
        Menghitung intensitas beban terdistribusi q(x) [kN/m] di seluruh panjang balok:
        - Berat sendiri balok (q_balok_u) bekerja merata di seluruh segmen [0, L_total].
        - Beban amplop pelat bekerja di bentang utama [a1, a1 + L] berbentuk segitiga/trapesium,
          serta diteruskan secara proporsional pada kantilever bila ada.
        """
        q_tot = np.full_like(x, q_balok_u, dtype=float)
        q_peak = q_pelat_u * self.lebar_tributari
        xt = max(self.x_transisi, 1e-6)

        for i, xi in enumerate(x):
            if xi < self.a1:
                # Kantilever kiri (0 <= x < a1): beban pelat segitiga mengecil ke ujung bebas
                if self.a1 > 1e-6:
                    q_tot[i] += q_peak * (xi / self.a1)
            elif xi <= self.a1 + self.L:
                # Bentang tinjauan utama AB (a1 <= x <= a1 + L)
                xl = xi - self.a1
                xr = (self.a1 + self.L) - xi
                d_edge = min(xl, xr)
                if d_edge < xt:
                    q_tot[i] += q_peak * (d_edge / xt)
                else:
                    q_tot[i] += q_peak
            else:
                # Kantilever kanan (a1 + L < x <= L_total)
                if self.a2 > 1e-6:
                    sisa = self.L_total - xi
                    q_tot[i] += q_peak * max(0.0, sisa / self.a2)
        return q_tot

    def _selesaikan_satu_kombinasi(self, gd: float, gl: float, gw: float) -> Dict[str, Any]:
        q_balok_u = gd * self.q_balok
        q_pelat_u = gd * float(self.inp.qd) + gl * float(self.inp.ql) + gw * float(self.inp.qw)
        p_u = gd * float(self.inp.pd) + gl * float(self.inp.pl) + gw * float(self.inp.pw)
        n_u = (gd + gl) * float(self.inp.nu) if (gd + gl) > 0 else float(self.inp.nu)

        # Diskritisasi rapat (1600 titik) + penyisipan titik diskontinuitas eksak (a1, a1+L/2, a1+L)
        n_pts = 1601
        x_base = np.linspace(0.0, self.L_total, n_pts)
        titik_kritis = [0.0, self.a1, self.a1 + 0.5 * self.L, self.a1 + self.L, self.L_total]
        x = np.unique(np.round(np.concatenate([x_base, np.array(titik_kritis)]), 8))

        q = self._distribusi_beban_amplop(x, q_balok_u, q_pelat_u)

        # Integrasi numerik trapesium untuk gaya geser beban terdistribusi
        dx = np.diff(x)
        q_mid = 0.5 * (q[:-1] + q[1:])
        dF_q = q_mid * dx
        x_mid = 0.5 * (x[:-1] + x[1:])

        # Kesetimbangan momen terhadap tumpuan A (x = a1): Sigma M_A = 0
        # Gaya ke bawah di kanan A memberi momen searah jarum jam (+), di kiri A berlawanan (-).
        # VB ke atas memberi momen berlawanan jarum jam terhadap A: VB * L = sum(dF_q * (x_mid - a1)) + P_u * (L/2)
        momen_q_terhadap_A = float(np.sum(dF_q * (x_mid - self.a1)))
        momen_P_terhadap_A = p_u * (0.5 * self.L)
        vb = (momen_q_terhadap_A + momen_P_terhadap_A) / max(self.L, 1e-6)

        total_beban_vertikal = float(np.sum(dF_q)) + p_u
        va = total_beban_vertikal - vb

        # Hitung V(x) dan M(x) sepanjang x dari kiri (0) ke kanan (L_total)
        v = np.zeros_like(x)
        m = np.zeros_like(x)

        x_p = self.a1 + 0.5 * self.L
        tol = 1e-7

        for i in range(1, len(x)):
            # Beban terdistribusi pada interval [x[i-1], x[i]]
            v_prev = v[i - 1]
            # Tambahkan gaya terpusat tepat saat melewati x[i-1] (kecuali di x=0)
            if abs(x[i - 1] - self.a1) <= tol and self.a1 > tol:
                v_prev += va
            if abs(x[i - 1] - x_p) <= tol:
                v_prev -= p_u
            if abs(x[i - 1] - (self.a1 + self.L)) <= tol and self.a2 > tol:
                v_prev += vb

            v_curr = v_prev - dF_q[i - 1]
            v[i] = v_curr
            m[i] = m[i - 1] + 0.5 * (v_prev + v_curr) * dx[i - 1]

        # Kondisi khusus bila a1 == 0 (tumpuan A tepat di ujung kiri)
        if self.a1 <= tol:
            v[0] = va
            for i in range(1, len(x)):
                v_prev = v[i - 1]
                if abs(x[i - 1] - x_p) <= tol:
                    v_prev -= p_u
                if abs(x[i - 1] - (self.a1 + self.L)) <= tol and self.a2 > tol:
                    v_prev += vb
                v_curr = v_prev - dF_q[i - 1]
                v[i] = v_curr
                m[i] = m[i - 1] + 0.5 * (v_prev + v_curr) * dx[i - 1]

        # Tutup gaya geser di ujung kanan bebas (x = L_total) jika a2 == 0
        if self.a2 <= tol:
            v[-1] = v[-1] + vb
        m[-1] = 0.0

        # Ekstraksi momen tumpuan A, tumpuan B, dan lapangan AB
        idx_a = int(np.argmin(np.abs(x - self.a1)))
        idx_b = int(np.argmin(np.abs(x - (self.a1 + self.L))))

        ma = float(m[idx_a])
        mb = float(m[idx_b])
        m_span_ab = m[idx_a : idx_b + 1]
        mu_lap_ab = float(max(0.0, np.max(m_span_ab)))
        mu_neg = float(max(0.0, -min(ma, mb, float(np.min(m)))))
        vu_max = float(np.max(np.abs(v)))

        return {
            "va": va,
            "vb": vb,
            "ma": ma,
            "mb": mb,
            "mu_neg": mu_neg,
            "mu_lap_ab": mu_lap_ab,
            "vu_max": vu_max,
            "nu_max": abs(n_u),
            "q_maks": float(np.max(q)),
            "p_u": p_u,
            "q_balok_u": q_balok_u,
            "q_pelat_u": q_pelat_u,
            "x": x,
            "q": q,
            "n": np.full_like(x, n_u),
            "v": v,
            "m": m,
        }

    def hitung(self) -> "AnalisaStruktur":
        kombinasi_defs = {
            "U1": ("1.4D", 1.4, 0.0, 0.0),
            "U2": ("1.2D + 1.6L", 1.2, 1.6, 0.0),
            "U3": ("1.2D + 1.0W + 1.0L", 1.2, 1.0, 1.0),
            "U4": ("0.9D + 1.0W", 0.9, 0.0, 1.0),
        }

        self.hasil_kombinasi.clear()
        skor_tertinggi = -1.0
        kode_terpilih = "U2"

        for kode, (formula, gd, gl, gw) in kombinasi_defs.items():
            res = self._selesaikan_satu_kombinasi(gd, gl, gw)
            res["formula"] = formula
            self.hasil_kombinasi[kode] = res

            indeks_kritis = res["mu_lap_ab"] + res["mu_neg"] + 0.5 * res["vu_max"]
            if indeks_kritis > skor_tertinggi:
                skor_tertinggi = indeks_kritis
                kode_terpilih = kode

        self.u_terpilih = kode_terpilih
        aktif = self.hasil_kombinasi[kode_terpilih]

        self.va = aktif["va"]
        self.vb = aktif["vb"]
        self.ma = aktif["ma"]
        self.mb = aktif["mb"]
        self.mu_neg = aktif["mu_neg"]
        self.mu_lap_ab = aktif["mu_lap_ab"]
        self.vu_max = aktif["vu_max"]
        self.nu_max = aktif["nu_max"]
        self.q_maks = aktif["q_maks"]
        self.p_terpusat = aktif["p_u"]

        self.x_arr = aktif["x"]
        self.q_arr = aktif["q"]
        self.n_arr = aktif["n"]
        self.v_arr = aktif["v"]
        self.m_arr = aktif["m"]
        return self

    # Properti alias untuk kompatibilitas penuh dengan InteractiveDiagramWidget
    @property
    def x(self) -> np.ndarray:
        return self.x_arr

    @property
    def q_dist(self) -> np.ndarray:
        return self.q_arr

    @property
    def N(self) -> np.ndarray:
        return self.n_arr

    @property
    def V(self) -> np.ndarray:
        return self.v_arr

    @property
    def M(self) -> np.ndarray:
        return self.m_arr

    @property
    def wq(self) -> float:
        return self.q_maks

    @property
    def wp(self) -> float:
        return self.p_terpusat

    def to_summary_dict(self) -> Dict[str, Any]:
        return {
            "a1": self.a1,
            "L": self.L,
            "a2": self.a2,
            "L_total": self.L_total,
            "L_pasangan": self.L_pasangan,
            "u_terpilih": self.u_terpilih,
            "bentuk_amplop": self.bentuk_amplop,
            "q_balok": round(self.q_balok, 3),
            "qd_ek": round(self.qd_ek, 3),
            "ql_ek": round(self.ql_ek, 3),
            "q_maks": round(self.q_maks, 3),
            "p_terpusat": round(self.p_terpusat, 3),
            "va": round(self.va, 3),
            "vb": round(self.vb, 3),
            "ma": round(self.ma, 3),
            "mb": round(self.mb, 3),
            "mu_lap_ab": round(self.mu_lap_ab, 3),
            "mu_neg": round(self.mu_neg, 3),
            "vu_max": round(self.vu_max, 3),
            "nu_max": round(self.nu_max, 3),
        }


def _susun_lapis_tulangan(n_bar: int, b: float, cover: float, ds: float, db: float) -> Tuple[List[int], List[float]]:
    """Menyusun jumlah batang per lapis & posisi pusat tulangan dari serat tarik (mm)."""
    if n_bar <= 0:
        return [2], [cover + ds + db / 2.0]

    s_min = max(25.0, db, 4.0 / 3.0 * 20.0)
    b_bersih = b - 2.0 * (cover + ds)
    max_per_lapis = max(2, int(math.floor((b_bersih + s_min) / (db + s_min))))

    layers: List[int] = []
    sisa = n_bar
    while sisa > 0:
        ambil = min(sisa, max_per_lapis)
        layers.append(ambil)
        sisa -= ambil

    ys: List[float] = []
    y0 = cover + ds + db / 2.0
    dy = db + 25.0
    for idx in range(len(layers)):
        ys.append(y0 + idx * dy)

    return layers, ys


def design_beam_rc(inp: DesignInput) -> Dict[str, Any]:
    """
    Perancangan Penampang Balok Beton Bertulang (Lentur Lapangan, Lentur Tumpuan,
    Geser Sengkang, dan Aksial) berdasarkan SNI 2847:2019.
    """
    b = float(inp.b)
    h = float(inp.h)
    cover = float(inp.cover)
    fc = float(inp.fc)
    fy = float(inp.fy)
    fyt = float(inp.fyt)
    db = float(inp.db)
    dbc = float(inp.dbc)
    ds = float(inp.ds)
    nlegs = max(2, int(inp.nlegs))

    mu_pos = abs(float(inp.Mu_pos))
    mu_neg = abs(float(inp.Mu_neg))
    vu = abs(float(inp.Vu))
    nu = abs(float(inp.Nu))

    # Faktor beta1 SNI 2847:2019 Pasal 22.2.2.4.3
    if fc <= 28.0:
        beta1 = 0.85
    elif fc >= 55.0:
        beta1 = 0.65
    else:
        beta1 = 0.85 - 0.05 * ((fc - 28.0) / 7.0)

    # Tinggi efektif penampang (mm)
    d = h - cover - ds - db / 2.0
    d_prime = cover + ds + dbc / 2.0
    d_neg = h - cover - ds - dbc / 2.0

    # Rasio tulangan minimum SNI 2847:2019 Pasal 9.6.1.2
    rho_min = max(0.25 * math.sqrt(fc) / fy, 1.4 / fy)
    As_min = rho_min * b * d

    # --- 1. DESAIN TULANGAN LAPANGAN (Momen Positif Mu+) ---
    phi_f = 0.90
    Rn_pos = (mu_pos * 1e6) / (phi_f * b * (d ** 2)) if mu_pos > 0 else 0.0
    term_pos = 1.0 - (2.0 * Rn_pos) / (0.85 * fc)
    if term_pos <= 0.05:
        return {"error": "Penampang terlalu kecil untuk menahan momen lapangan Mu+"}

    rho_req_pos = (0.85 * fc / fy) * (1.0 - math.sqrt(term_pos))
    As_req_pos = max(rho_req_pos * b * d, As_min)
    Ab_tarik = 0.25 * math.pi * (db ** 2)
    n_lap = max(2, int(math.ceil(As_req_pos / Ab_tarik)))
    As_prov_pos = n_lap * Ab_tarik

    a_pos = (As_prov_pos * fy) / (0.85 * fc * b)
    c_pos = a_pos / beta1
    eps_t_pos = 0.003 * (d - c_pos) / max(c_pos, 1e-6)
    phi_pos = 0.90 if eps_t_pos >= 0.005 else max(0.65, 0.65 + (eps_t_pos - 0.002) * (0.25 / 0.003))
    Mn_pos = As_prov_pos * fy * (d - a_pos / 2.0) / 1e6
    phiMn_pos = phi_pos * Mn_pos

    # --- 2. DESAIN TULANGAN TUMPUAN (Momen Negatif Mu-) ---
    Rn_neg = (mu_neg * 1e6) / (phi_f * b * (d_neg ** 2)) if mu_neg > 0 else 0.0
    term_neg = 1.0 - (2.0 * Rn_neg) / (0.85 * fc)
    if term_neg <= 0.05:
        return {"error": "Penampang terlalu kecil untuk menahan momen tumpuan Mu-"}

    rho_req_neg = (0.85 * fc / fy) * (1.0 - math.sqrt(term_neg))
    As_min_neg = rho_min * b * d_neg
    As_req_neg = max(rho_req_neg * b * d_neg, As_min_neg)
    Ab_tekan = 0.25 * math.pi * (dbc ** 2)
    n_tump = max(2, int(math.ceil(As_req_neg / Ab_tekan)))
    As_prov_neg = n_tump * Ab_tekan

    a_neg = (As_prov_neg * fy) / (0.85 * fc * b)
    c_neg = a_neg / beta1
    Mn_neg = As_prov_neg * fy * (d_neg - a_neg / 2.0) / 1e6
    phiMn_neg = 0.90 * Mn_neg

    # --- 3. DESAIN TULANGAN GESER SENGKANG (SNI 2847:2019 Pasal 22.5) ---
    phi_v = 0.75
    Vc = 0.17 * 1.0 * math.sqrt(fc) * b * d / 1000.0  # kN
    Vs_max = 0.66 * math.sqrt(fc) * b * d / 1000.0     # kN
    Vs_req = max(0.0, (vu / phi_v) - Vc)

    if Vs_req > Vs_max:
        return {"error": "Gaya geser Vu melampaui batas maksimum penampang beton"}

    Av = nlegs * (0.25 * math.pi * (ds ** 2))
    s_max_code = min(d / 2.0, 600.0) if Vs_req <= 0.33 * math.sqrt(fc) * b * d / 1000.0 else min(d / 4.0, 300.0)
    s_min_av = (Av * fyt) / max(0.062 * math.sqrt(fc) * b, 0.35 * b)

    if Vs_req > 0.0:
        s_need = (Av * fyt * d) / (Vs_req * 1000.0)
        s_raw = min(s_need, s_max_code, s_min_av)
    else:
        s_raw = min(s_max_code, s_min_av)

    # Bulatkan spasi sengkang ke bawah kelipatan 10 mm (minimal 50 mm)
    s_final = max(50.0, math.floor(s_raw / 10.0) * 10.0)
    Vs_prov = (Av * fyt * d) / (s_final * 1000.0)
    phiVn = phi_v * (Vc + Vs_prov)

    # --- 4. KAPASITAS AKSIAL NOMINAL (SNI 2847:2019 Pasal 22.4.2) ---
    Ag = b * h
    Ast_total = As_prov_pos + As_prov_neg
    Pn = 0.80 * (0.85 * fc * (Ag - Ast_total) + fy * Ast_total) / 1000.0
    phiPn = 0.65 * Pn

    layers_lap, ys_lap = _susun_lapis_tulangan(n_lap, b, cover, ds, db)
    layers_tump, ys_tump = _susun_lapis_tulangan(n_tump, b, cover, ds, dbc)

    sym_b = "D" if "Ulir" in str(inp.jenis_tarik) else "Ø"
    sym_c = "D" if "Ulir" in str(inp.jenis_tekan) else "Ø"
    sym_s = "Ø" if "Polos" in str(inp.jenis_sengkang) else "D"

    return {
        "d": round(d, 2),
        "d_prime": round(d_prime, 2),
        "beta1": round(beta1, 3),
        "c": round(c_pos, 2),
        "a": round(a_pos, 2),
        "eps_t": round(eps_t_pos, 5),
        "As_min": round(As_min, 2),
        "As_req": round(As_req_pos, 2),
        "As_prov": round(As_prov_pos, 2),
        "As_req_neg": round(As_req_neg, 2),
        "As_prov_neg": round(As_prov_neg, 2),
        "n": n_lap,
        "n_tump": n_tump,
        "layers": layers_lap,
        "ys": ys_lap,
        "layers_tump": layers_tump,
        "ys_tump": ys_tump,
        "s": s_final,
        "Vc": round(Vc, 2),
        "Vs": round(Vs_prov, 2),
        "phiMn": round(phiMn_pos, 2),
        "phiMn_neg": round(phiMn_neg, 2),
        "phiVn": round(phiVn, 2),
        "phiPn": round(phiPn, 2),
        "ratio_m": mu_pos / max(phiMn_pos, 1e-6),
        "ratio_m_neg": mu_neg / max(phiMn_neg, 1e-6),
        "ratio_v": vu / max(phiVn, 1e-6),
        "ratio_n": nu / max(phiPn, 1e-6),
        "sym_b": sym_b,
        "sym_c": sym_c,
        "sym_s": sym_s,
    }