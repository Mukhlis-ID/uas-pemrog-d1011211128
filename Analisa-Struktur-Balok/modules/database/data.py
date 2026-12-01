# -*- coding: utf-8 -*-
"""
modules/database/data.py
Struktur data input/output dengan parameter Beban Amplop (Portal Memanjang/Melintang),
Bentang Tinjauan & Bentang Pasangan, serta manajemen daftar hasil balok (CRUD + Undo/Redo).
"""

import copy
from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List


def parse_nim_to_params(nim_str: str) -> Dict[str, Any]:
    digits = [int(ch) for ch in str(nim_str) if ch.isdigit()]
    if len(digits) < 2:
        digits = [1, 0, 1, 1, 2, 1, 1, 1, 2, 8]
    n1 = digits[-1] if digits[-1] > 0 else 5
    n2 = digits[-2] if digits[-2] > 0 else 4
    n12 = digits[-2] * 10 + digits[-1] if digits[-2] * 10 + digits[-1] >= 10 else digits[-2] * 10 + digits[-1] + 10

    a1 = round(1.2 + (n2 * 0.15), 2)
    L = round(6.5 + (n2 * 0.3), 2)
    a2 = round(1.5 + ((n12 % 5) * 0.2), 2)
    L_pasangan = round(L - 1.0, 2)
    fc = 25.0 + ((n1 % 3) * 5.0)
    qd = round(1.0 * (1.0 + n1 / 100.0), 2)
    ql = round(1.0 * (1.0 + n2 / 100.0), 2)
    qw = 0.00
    pd = round(20.0 + (n1 * 2.0), 2)
    pl = round(25.0 + (n2 * 1.5), 2)
    pw = 0.00
    nu = 0.00

    return {
        "n1": n1,
        "n2": n2,
        "n12": n12,
        "a1": a1,
        "L": L,
        "a2": a2,
        "L_pasangan": L_pasangan,
        "b": 300.0,
        "h": 500.0,
        "fc": fc,
        "fy": 420.0,
        "gb0": 2400.0,
        "qd": qd,
        "ql": ql,
        "qw": qw,
        "pd": pd,
        "pl": pl,
        "pw": pw,
        "nu": nu,
    }


# Alias untuk menjaga kompatibilitas pemanggilan dari UI
parse_nim_parameters = parse_nim_to_params


@dataclass
class PreliminaryInput:
    nama_balok: str = "B1 - Balok Utama"
    nama_panel: str = "Panel P1 (Lantai 2)"
    jumlah_balok: int = 1
    mode_nim: bool = True
    nim: str = "D1011211128"
    n1: int = 8
    n2: int = 2
    n12: int = 28

    # Parameter Bentang Tinjauan & Pasangan (Metode Beban Amplop)
    jenis_bentang_tinjauan: str = "Portal Memanjang"
    a1: float = 1.50
    L: float = 7.10  # Bentang Tinjauan (A-B)
    a2: float = 2.10
    jenis_bentang_pasangan: str = "Portal Melintang"
    L_pasangan: float = 6.10  # Bentang Pasangan

    # Dimensi & Mutu Material
    b: float = 300.0
    h: float = 500.0
    fc: float = 35.0
    fy: float = 420.0
    gb0: float = 2400.0

    # Beban Kerja Pelat (kN/m2) & Beban Terpusat/Aksial (kN)
    qd: float = 1.08  # Beban Mati Pelat (kN/m²)
    ql: float = 1.02  # Beban Hidup Pelat (kN/m²)
    qw: float = 0.00  # Beban Angin Pelat (kN/m²)
    pd: float = 36.00  # Beban Mati Terpusat (kN)
    pl: float = 28.00  # Beban Hidup Terpusat (kN)
    pw: float = 0.00   # Beban Angin Terpusat (kN)
    nu: float = 0.00   # Gaya Aksial Normal Kerja (kN)


@dataclass
class DesignInput:
    b: float = 300.0
    h: float = 500.0
    cover: float = 40.0
    L_mm: float = 7100.0
    fc: float = 35.0
    jenis_tarik: str = "Ulir (D)"
    db: float = 19.0
    fy: float = 420.0
    jenis_tekan: str = "Ulir (D)"
    dbc: float = 16.0
    jenis_sengkang: str = "Polos (Ø)"
    ds: float = 10.0
    fyt: float = 280.0
    nlegs: int = 2
    Mu_pos: float = 250.0
    Mu_neg: float = 35.0
    Vu: float = 85.0
    Nu: float = 0.0
    support_idx: int = 0


@dataclass
class BeamRepository:
    records: List[Dict[str, Any]] = field(default_factory=list)
    _undo_stack: List[List[Dict[str, Any]]] = field(default_factory=list)
    _redo_stack: List[List[Dict[str, Any]]] = field(default_factory=list)

    def _snapshot(self):
        self._undo_stack.append(copy.deepcopy(self.records))
        if len(self._undo_stack) > 40:
            self._undo_stack.pop(0)
        self._redo_stack.clear()

    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0

    def undo(self) -> bool:
        if not self._undo_stack:
            return False
        self._redo_stack.append(copy.deepcopy(self.records))
        self.records = self._undo_stack.pop()
        return True

    def redo(self) -> bool:
        if not self._redo_stack:
            return False
        self._undo_stack.append(copy.deepcopy(self.records))
        self.records = self._redo_stack.pop()
        return True

    def _build_entry(
        self,
        prelim: PreliminaryInput,
        struct_sum: Dict[str, Any],
        design_in: DesignInput,
        design_out: Dict[str, Any],
    ) -> Dict[str, Any]:
        if "n" in design_out:
            rm = float(design_out.get("ratio_m", 0.0))
            rv = float(design_out.get("ratio_v", 0.0))
            rm_neg = float(design_out.get("ratio_m_neg", 0.0))
            max_r = max(rm, rv, rm_neg)
            status = "AMAN" if max_r <= 1.0 else "OVER"
            if status == "AMAN" and max_r > 0.90:
                status = "PERINGATAN"
            tul_lap = f"{design_out['n']}{design_out['sym_b']}{design_in.db:g}"
            tul_tump = f"{design_out['n_tump']}{design_out['sym_c']}{design_in.dbc:g}"
            sengkang = f"{design_out['sym_s']}{design_in.ds:g}-{design_out['s']:.0f}"
            phiMn = round(design_out["phiMn"], 2)
            phiVn = round(design_out["phiVn"], 2)
        else:
            status = "OVER"
            tul_lap = "-"
            tul_tump = "-"
            sengkang = "-"
            phiMn = 0.0
            phiVn = 0.0

        return {
            "nama": prelim.nama_balok,
            "panel": prelim.nama_panel,
            "jumlah": max(1, int(prelim.jumlah_balok)),
            "identitas": f"NIM {prelim.nim}" if prelim.mode_nim else "Manual",
            "tipe_amplop": f"{struct_sum.get('bentuk_amplop', 'Trapesium')}",
            "dimensi": f"{design_in.b:.0f}×{design_in.h:.0f}",
            "bentang": f"{prelim.L:.2f}m / {prelim.L_pasangan:.2f}m",
            "mutu": f"fc'{design_in.fc:g}/fy{design_in.fy:g}",
            "kombinasi": struct_sum.get("u_terpilih", "U2"),
            "mu_pos": round(design_in.Mu_pos, 2),
            "mu_neg": round(design_in.Mu_neg, 2),
            "vu": round(design_in.Vu, 2),
            "nu": round(design_in.Nu, 2),
            "tul_tarik": tul_lap,
            "tul_tekan": tul_tump,
            "sengkang": sengkang,
            "phiMn": phiMn,
            "phiVn": phiVn,
            "status": status,
            "raw_prelim": asdict(prelim),
            "raw_design": asdict(design_in),
        }

    def add_record(
        self,
        prelim: PreliminaryInput,
        struct_sum: Dict[str, Any],
        design_in: DesignInput,
        design_out: Dict[str, Any],
    ) -> Dict[str, Any]:
        self._snapshot()
        entry = self._build_entry(prelim, struct_sum, design_in, design_out)
        self.records.append(entry)
        return entry

    def update_record(
        self,
        index: int,
        prelim: PreliminaryInput,
        struct_sum: Dict[str, Any],
        design_in: DesignInput,
        design_out: Dict[str, Any],
    ) -> Dict[str, Any]:
        self._snapshot()
        entry = self._build_entry(prelim, struct_sum, design_in, design_out)
        self.records[index] = entry
        return entry

    def remove_record(self, index: int):
        if 0 <= index < len(self.records):
            self._snapshot()
            self.records.pop(index)