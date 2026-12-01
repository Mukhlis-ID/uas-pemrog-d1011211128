# -*- coding: utf-8 -*-
"""
modules/database/specification.py
Konstanta material, spesifikasi baja tulangan, dan fungsi faktor reduksi SNI 2847:2019.
"""

from typing import List, Tuple

# Konstanta Dasar Beton & Baja Tulangan (SNI 2847:2019)
EPS_CU: float = 0.003      # Regangan tekan ultimit beton maksimum (Ps. 22.2.2.1)
ES_MPA: float = 200000.0   # Modulus elastisitas baja tulangan (Ps. 20.2.2.2)
PHI_SHEAR: float = 0.75    # Faktor reduksi kekuatan geser (Tabel 21.2.1)
PHI_COMP: float = 0.65     # Faktor reduksi kekuatan tekan sengkang ikat (Tabel 21.2.1)

# Daftar Diameter Baja Tulangan Komersial SNI 2052:2017 (mm)
DIAMETER_ULIR: List[int] = [10, 13, 16, 19, 22, 25, 29, 32, 36]
DIAMETER_POLOS: List[int] = [6, 8, 10, 12, 14, 16]

# Daftar Mutu Baja Tulangan (Label, fy MPa, Kode SNI)
MUTU_BAJA_LIST: List[Tuple[str, float, str]] = [
    ("BJTP 280 (Polos • fy = 280 MPa)", 280.0, "BJTP-280"),
    ("BJTS 420B (Ulir • fy = 420 MPa)", 420.0, "BJTS-420B"),
    ("BJTS 520 (Ulir • fy = 520 MPa)", 520.0, "BJTS-520"),
    ("BJTS 550 (Ulir • fy = 550 MPa)", 550.0, "BJTS-550"),
]

# Kondisi Tumpuan & Panjang Penyaluran / Pengangkuran
SUPPORT_CONDITIONS: List[Tuple[str, str]] = [
    ("Sendi - Rol (Tumpuan Sederhana / Overstek)", "Tumpuan bebas berotasi; momen negatif di tumpuan overstek."),
    ("Jepit Elastis (Balok - Kolom Monolit)", "Dikekang kolom monolit; periksa panjang penyaluran kait standar Ps. 25.4.3."),
    ("Jepit Penuh (Dinding Struktural / Balok Induk Kaku)", "Kekakuan penuh di ujung tumpuan; gunakan tulangan atas penuh."),
]


def beta1_sni(fc: float) -> float:
    """
    Faktor distribusi tegangan persegi ekivalen beta1 (SNI 2847:2019 Tabel 22.2.2.4.3).
    """
    if fc <= 28.0:
        return 0.85
    val = 0.85 - 0.05 * ((fc - 28.0) / 7.0)
    return max(0.65, min(0.85, val))


def phi_flexure_sni(et: float, fy: float = 420.0) -> float:
    """
    Faktor reduksi kekuatan lentur phi berdasarkan regangan tarik neto et
    (SNI 2847:2019 Tabel 21.2.2).
    """
    eps_ty = fy / ES_MPA
    if et <= eps_ty:
        return 0.65
    if et >= 0.005:
        return 0.90
    return 0.65 + 0.25 * ((et - eps_ty) / max(0.005 - eps_ty, 1e-6))