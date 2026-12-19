# Dataset Dummy UMKM Angga Putra Mandiri — Simulasi Harian & Siklus 3 Hari

Dataset simulasi untuk UMKM penjualan ayam potong, disusun oleh **Anggota 1 (Data Science)**. Dipakai untuk membangun dan menguji model forecasting penjualan, prediksi susut/ayam mati, serta prediksi laba per siklus 3 hari.

> ⚠️ **Penting:** Seluruh isi sheet `Dummy_*` berlabel **simulasi** (`is_dummy = 1`) dan **bukan data aktual UMKM**. Hanya 4 kolom yang berasal dari data riil UMKM: `masuk_kg`, `penjualan_riil_kg`, `harga_beli_per_kg`, `harga_jual_per_kg`. Semua kolom lain adalah hasil aturan/simulasi.

---

## Isi File

File: `Dummy_Dataset_UMKM_Ayam.xlsx`

| Sheet | Ukuran | Fungsi |
|---|---|---|
| `Petunjuk` | – | Aturan simulasi, legenda warna, dan peringatan |
| `Ringkasan` | – | Angka kunci simulasi harian (rumus otomatis) |
| `Parameter` | – | Parameter yang dipakai rumus (kg per ekor, stok awal, parameter susut, dll.) |
| `Dummy_Harian` | 183 baris × 35 kolom | Deret waktu harian, 1 baris = 1 hari (1 Mei – 31 Okt 2026) |
| `Dummy_Siklus` | 1.500 baris × 20 kolom | 1 baris = 1 siklus 3 hari, untuk regresi/klasifikasi |
| `Kamus_Data` | 24 baris | Arti tiap kolom, asal data, dan peran untuk model |

---

## Aturan Simulasi

| Aturan | Sumber |
|---|---|
| Ayam datang hari 1 = umur 1; batas operasional 3 hari | Konfirmasi PIC |
| Hari 1 tidak ada susut (susut hanya untuk batch umur 2 dan 3) | Konfirmasi PIC |
| Susut hari 2 dan 3: ±25–50 kg per 1000 ekor sisa, jarang > 50 kg | Konfirmasi PIC |
| Sisa ayam di akhir hari ke-3 **pasti mati**, tidak ada pendapatan | Konfirmasi PIC |
| Tidak ada obral/diskon; pendapatan = kg terjual × harga jual normal | Konfirmasi PIC |
| Penjualan dilayani dari batch tertua dulu (**FIFO**) | Asumsi tim (belum dikonfirmasi PIC) |
| Satu laju susut yang sama untuk semua batch pada hari yang sama | Asumsi tim (penyederhanaan) |

**Cara kerja susut:** laju susut harian diambil acak dari distribusi normal (rata-rata 37,5; simpangan baku 7; dipotong 15–60 kg per 1000 ekor), lalu dikali jumlah ekor sisa (`sisa kg ÷ 0,91 kg/ekor`). Seed acak = 42 sehingga bisa diulang.

---

## Struktur Data

### `Dummy_Harian` (deret waktu)

Periode 1 Mei – 31 Okt 2026 (183 hari). April tidak dipakai karena stok awal 3.874 kg dan penjualan hampir tidak tercatat.

| Kelompok | Kolom | Asal |
|---|---|---|
| Kalender | `tanggal`, `hari_minggu` (0 = Senin) | Riil / rumus |
| Data riil | `masuk_kg`, `penjualan_riil_kg`, `harga_beli_per_kg`, `harga_jual_per_kg` | **Riil** |
| Parameter susut | `susut_kg_per_1000ekor` | Simulasi (sampling) |
| Stok per umur | `awal_umur2_kg`, `awal_umur3_kg`, `tersedia_umur1/2/3_kg`, `sisa_umur1/2_kg` | Simulasi (rumus) |
| Susut & mati | `susut_umur2_kg`, `susut_umur3_kg`, `susut_kg`, `mati_kg` | Simulasi (rumus) |
| Penjualan simulasi | `jual_umur1/2/3_kg`, `penjualan_kg`, `penjualan_tak_terpenuhi_kg` | Simulasi (rumus) |
| Total stok | `stok_awal_kg`, `stok_akhir_kg` | Simulasi (rumus) |
| Harga bantu (FIFO) | `harga_beli_kemarin`, `harga_beli_2hari_lalu` | Riil (bantu) |
| Keuangan | `pendapatan_rp`, `hpp_terjual_rp`, `nilai_susut_rp`, `nilai_mati_rp`, `laba_harian_rp`, `margin_harian_pct` | Simulasi (rumus) |
| Validasi | `cek_saldo` (harus 0), `is_dummy` (selalu 1) | Rumus / label |

Hari pertama memakai stok awal riil 1 Mei (2.042,8 kg) sebagai batch umur 2 dengan harga beli hari itu (asumsi).

### `Dummy_Siklus` (1 baris = 1 siklus 3 hari)

| Kelompok | Kolom |
|---|---|
| Identitas | `id_siklus` (SIM00001 – SIM01500), `hari_mulai` |
| Input awal | `total_ayam_awal_kg`, `total_ayam_awal_ekor`, `harga_beli_per_kg`, `harga_jual_per_kg` |
| Penjualan | `penjualan_hari1_kg`, `penjualan_hari2_kg`, `penjualan_hari3_kg` |
| Sisa | `sisa_tercatat_hari1_kg`, `sisa_tercatat_hari2_kg` (tanpa susut), `sisa_akhir_kg` |
| Kehilangan | `susut_kg`, `mati_kg` (sama dengan `sisa_akhir_kg`) |
| Keuangan | `total_biaya_rp`, `total_pendapatan_rp`, `profit_rp`, `profit_pct` |
| Label | `status` (Untung / Impas / Rugi, ambang ±0,5% dari biaya), `is_dummy` |

Parameter pembangkitan siklus: ukuran batch dan harga beli di-*bootstrap* dari pembelian riil (±10% dan ±Rp500); rasio harga jual/beli ~ normal(1,155; 0,028); porsi stok terjual per hari ~ normal(0,431; 0,180) dengan skala permintaan 1,15 dan variasi antar siklus lognormal (σ = 0,35). Skala permintaan dikalibrasi agar ayam mati ≈ 3,1% dari ayam awal, mendekati simulasi harian (3,0%).

---

## Legenda Warna di Excel

| Tampilan | Arti |
|---|---|
| Teks biru | Input: data riil atau hasil sampling (boleh diubah) |
| Teks hitam | Rumus otomatis, **jangan ditimpa** |
| Sel kuning (sheet `Parameter`) | Parameter yang dipakai rumus: kg per ekor dan stok awal |
| Header biru muda | Kolom berasal dari data riil UMKM |

---

## Panduan Pemakaian untuk Modeling

Kolom bertanda **BOCOR** tidak boleh dipakai sebagai fitur untuk memprediksi target di hari/siklus yang sama (*data leakage*).

**Dummy_Harian**

| Tujuan | Target | Fitur yang aman |
|---|---|---|
| Forecasting penjualan | `penjualan_riil_kg` | Kalender, `masuk_kg`, harga, dan **hanya nilai lag** (hari-hari sebelumnya) |
| Prediksi susut harian | `susut_kg` | `stok_awal_kg`, `awal_umur2/3_kg` dari hari lalu |
| Risiko kerugian | `mati_kg` | Sama seperti di atas |
| Regresi laba harian | `laba_harian_rp`, `margin_harian_pct` | Hindari komponen keuangan hari yang sama |

Kolom **BOCOR** di `Dummy_Harian`: `tersedia_umur*`, `jual_umur*`, `penjualan_kg`, `sisa_umur*`, `stok_akhir_kg`, serta `pendapatan_rp`, `hpp_terjual_rp`, `nilai_susut_rp`, `nilai_mati_rp` bila target-nya laba.

**Dummy_Siklus**

- Target: `profit_pct` (regresi) atau `status` (klasifikasi).
- Fitur aman: `hari_mulai`, `total_ayam_awal_*`, harga beli/jual, `penjualan_hari1/2_kg` (hanya hari yang sudah berjalan), `sisa_tercatat_hari1/2_kg`.
- **BOCOR:** `sisa_akhir_kg`, `susut_kg`, `mati_kg`, `total_biaya_rp`, `total_pendapatan_rp`, `profit_rp`.

---

## Peringatan & Keterbatasan

1. **Tidak ada data susut/bobot harian yang tercatat di UMKM.** Deret susut dan ayam mati adalah hasil aturan (stok × laju susut). Model yang "meramal" kolom itu hanya menebak ulang aturan, **bukan bukti kemampuan prediksi nyata**.
2. Hanya `masuk_kg`, `penjualan_riil_kg`, `harga_beli`, dan `harga_jual` yang berasal dari data UMKM; kolom lain adalah simulasi.
3. Urutan FIFO dan asumsi bahwa ayam mati di hari ke-3 tidak terjual sama sekali **perlu divalidasi lagi ke PIC**.
4. `penjualan_tak_terpenuhi_kg` > 0 berarti penjualan riil melebihi stok simulasi; ini sejalan dengan stok negatif/penjualan tak tercatat menurut PIC, dan bisa dipakai sebagai indikator kualitas data.
5. Sebagai pembanding, penyesuaian stok riil (susut + mati) Mei–Okt sekitar **6,03%** dari pembelian (dari `dataset_harian_bersih.csv`). Angka ini bukan susut bobot murni, hanya pembanding besaran.

---

## Catatan Teknis

- Sebagian besar kolom berisi **rumus Excel**, jadi buka di Excel/LibreOffice agar nilainya terhitung. Saat dibaca dengan `pandas`/`openpyxl`, pastikan nilai rumus sudah tersimpan (misalnya buka dan simpan ulang di Excel), atau gunakan `data_only=True` di `openpyxl`.
- Sheet `Ringkasan` memuat pengecekan otomatis, termasuk **Cek saldo stok** yang harus bernilai 0 (stok awal + masuk − jual − susut − mati − stok akhir).
- Contoh membaca di Python:

```python
import pandas as pd

path = "Dummy_Dataset_UMKM_Ayam.xlsx"
harian = pd.read_excel(path, sheet_name="Dummy_Harian")
siklus = pd.read_excel(path, sheet_name="Dummy_Siklus")
```

---

## Sumber Data Pendukung

- `penjualan_bersih.csv` — rata-rata kg/ekor (0,91)
- `dataset_harian_bersih.csv` — pembanding penyesuaian stok riil
- Sheet `STOK AYAM` — stok awal 1 Mei 2026 (2.042,8 kg)
- Konfirmasi PIC UMKM — aturan susut, ayam mati, dan tanpa diskon
