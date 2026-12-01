# UAS - Aplikasi Analisis Struktur & Desain Balok Beton Bertulang (SNI 1727:2020 & SNI 2847:2019)

## Identitas
- Nama Lengkap        : [Mukhlis]
- NIM                 : [D1011211128]
- Prodi               : Teknik Sipil, Universitas Tanjungpura
- Repo                : uas-pemrog-d1011211128
- Tema Pilihan        : [Tema A]
- Sub-Varian Kasus    : [A1]
- Nilai Modulasi NIM  : N1= 8, N2= 2, N12= 28

## Ringkasan Proyek
Aplikasi desktop rekayasa struktur berbasis **Python** dan **PySide6** untuk pemodelan pembebanan pelat ke balok, analisis statika gaya-gaya dalam, perancangan penulangan lentur, geser, dan aksial balok beton bertulang, serta pembuatan laporan teknis profesional dalam format **PDF (300 DPI)** dan **CSV**.

---

## Fitur Utama

1. **Pemodelan Pembebanan & Amplop Pelat (`SNI 1727:2020`)**
   * Perhitungan otomatis beban sendiri balok, beban mati tambahan (*superimposed dead load*), dan beban hidup ekivalen dari panel pelat lantai.
   * Mendukung distribusi beban amplop **Trapesium** maupun **Segitiga** berdasarkan perbandingan bentang utama ($L$) dan bentang pasangan ($L_p$).
   * Dukungan konfigurasi bentang utama dengan kantilever kiri ($a_1$) dan kantilever kanan ($a_2$), serta mode variasi parameter berbasis identitas proyek/NIM ($n_1, n_2, n_{12}$).
   * Evaluasi otomatis seluruh kombinasi pembebanan terfaktor (`U1` hingga `U4`) untuk menentukan kombinasi dominan.

2. **Analisis Gaya-Gaya Dalam (`NFD`, `SFD`, `BMD`)**
   * Perhitungan reaksi perletakan sendi ($V_A$) dan rol ($V_B$).
   * Pembuatan kurva distribusi gaya normal (**NFD**), gaya geser (**SFD**), dan momen lentur (**BMD**) sepanjang bentang total ($L_{\text{total}}$) beserta identifikasi nilai ekstrem ($M_u^+$, $M_u^-$, $V_{u,\text{maks}}$, $N_{u,\text{maks}}$) dan pias-pias kritis bentang.

3. **Desain Penulangan Balok Beton Bertulang (`SNI 2847:2019`)**
   * Perhitungan tinggi efektif ($d$), faktor distribusi tegangan persegi ekivalen ($\beta_1$), luas tulangan minimum ($A_{s,\min}$), dan luas tulangan perlu ($A_{s,\text{perlu}}$).
   * Kontrol kapasitas lentur positif lapangan ($\phi M_n^+$), lentur negatif tumpuan ($\phi M_n^-$), kapasitas geser beton dan sengkang ($\phi V_n = \phi(V_c + V_s)$), serta kapasitas aksial ($\phi P_n$).
   * Pemeriksaan rasio penulangan ($\rho \ge \rho_{\min}$), spasi bersih antar tulangan ($s_{\text{bersih}}$), dan panjang penyaluran tarik ($l_d$).

4. **Manajemen Multi-Data Balok (CRUD & Undo)**
   * Penyimpanan, penyuntingan, penghapusan, pencarian, penyaringan status (`AMAN`, `PERINGATAN`, `OVER`), dan pengurutan multi-elemen balok dalam tabel rekapitulasi.

5. **Ekspor Laporan Rekayasa PDF & CSV**
   * **Ekspor PDF 300 DPI** dengan tata letak formal (margin standar laporan teknik dan dukungan ukuran kertas `A4`, `F4/Folio`, `Letter`, `Legal`) serta siklus **3 halaman penuh per data balok**:
     * **Halaman 1:** Identitas data, spesifikasi desain & kontrol penulangan, reaksi tumpuan & matriks kombinasi beban, serta ringkasan gaya dalam dan distribusi gaya per pias bentang.
     * **Halaman 2:** Skema pembebanan dan diagram gaya-gaya dalam (**NFD**, **SFD**, dan **BMD**) penuh satu halaman.
     * **Halaman 3:** Visualisasi potongan penampang melintang **Tumpuan** dan **Lapangan** beserta tabel detailing penulangan sesuai `SNI 2847:2019`.
   * **Ekspor CSV** dengan *encoding* `UTF-8 BOM` untuk pengolahan lanjutan di spreadsheet.

---

## Struktur Direktori Proyek

```text
Data/                              # Data masukan untuk perancangan balok beton bertulang & penulangannya
Analisa-Struktur-Balok/
├── main.py                        # Titik masuk utama (entry point) aplikasi
├── modules/
│   ├── analysis/
│   │   └── analysis.py            # Mesin analisis struktur
│   ├── database/
│   │   └── data.py                # Struktur data (PreliminaryInput, DesignInput, termasuk N1, N2, dan N12) & repositori rekaman
│   └── export/
│       └── export.py              # Generator laporan HTML, ekspor CSV, dan renderer PDF 300 DPI
├── ui/
│   └── main_window.py             # Antarmuka pengguna utama PySide6 (tema terang/gelap & tabel CRUD)
├── requirements.txt               # Daftar pustaka Python yang dibutuhkan
├── LICENSE.md                     # Lisensi proyek (MIT License)
└── README.md                      # Dokumentasi proyek
Output/                            # berisi Laporan Desain Balok Beton Bertulang & Penulangannya
```

---

## Prasyarat & Instalasi

### 1. Prasyarat Sistem
* **Python 3.10** atau versi lebih baru
* Sistem operasi Windows, Linux, atau macOS

### 2. Langkah Instalasi (Windows PowerShell)

Proyek ini telah dilengkapi dengan berkas `requirements.txt` untuk memudahkan instalasi seluruh pustaka yang diperlukan (`PySide6` dan `numpy`). Ikuti langkah berikut di terminal:

```powershell
# 1. Masuk ke direktori utama proyek
cd ..\Analisa-Struktur-Balok

# 2. Buat virtual environment (.venv)
python -m venv .venv

# 3. Aktifkan virtual environment
.\.venv\Scripts\Activate.ps1

# 4. Perbarui pip dan instal seluruh dependensi dari requirements.txt
python -m pip install --upgrade pip
pip install -r requirements.txt
```

---

## Cara Menjalankan Aplikasi

Pastikan *virtual environment* dalam keadaan aktif, lalu jalankan perintah berikut dari direktori utama proyek:

```powershell
python main.py
```

---

## Alur Penggunaan Singkat

1. **Input Parameter Geometri & Pembebanan:** Masukkan nama balok, panel struktur, jumlah unit, bentang utama ($L$), kantilever ($a_1, a_2$), bentang pasangan ($L_p$), serta parameter beban mati dan beban hidup.
2. **Input Dimensi & Mutu Material:** Tentukan lebar ($b$), tinggi ($h$), selimut beton ($c$), mutu beton ($f'_c$), mutu baja tulangan utama ($f_y$) dan sengkang ($f_{ys}$), serta diameter tulangan.
3. **Verifikasi Hasil & Diagram:** Periksa rasio keamanan lentur, geser, dan aksial pada panel hasil serta tinjau pratinjau diagram gaya dalam dan potongan penampang melintang.
4. **Simpan ke Tabel Rekapitulasi:** Klik tombol **Tambahkan** untuk menyimpan elemen balok ke daftar rekapitulasi proyek (ulangi langkah ini untuk menambahkan elemen balok kedua, ketiga, dan seterusnya).
5. **Ekspor Dokumen Laporan:** Klik **Export PDF** untuk menghasilkan laporan rekayasa multi-siklus dalam format PDF 300 DPI atau **Export CSV** untuk data rekapitulasi tabular.

---

## Standar Acuan Perhitungan

* **SNI 1727:2020** — *Beban Desain Minimum dan Kriteria Terkait untuk Bangunan Gedung dan Struktur Lain*
* **SNI 2847:2019** — *Persyaratan Beton Struktural untuk Bangunan Gedung dan Penjelasan*

---

## Lisensi

Proyek ini dirilis dan didistribusikan di bawah ketentuan **MIT License**. Informasi lengkap mengenai hak cipta dan ketentuan penggunaan dapat dilihat pada berkas [`LICENSE`](./LICENSE).
