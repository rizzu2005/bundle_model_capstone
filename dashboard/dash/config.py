"""Konstanta bersama dasbor. Sinkronkan dengan parameter_simulasi.csv bila dummy dibuat ulang."""

KG_PER_EKOR = 0.910  # dari data riil penjualan (README_dataset.md)

# Susut bobot per malam pada ayam yang belum terjual.
# PIC: ~25-50 kg per 1.000 ekor per malam (hari 2 dan hari 3 sama, jarang >50 kg).
# 0.025-0.05 kg/ekor -> tengah 0.0375 kg/ekor -> ~4.1% dari bobot pada 0.91 kg/ekor.
SUSUT_PER_EKOR_MIN, SUSUT_PER_EKOR_MAX = 0.025, 0.050
SUSUT_PERSEN_MALAM = (SUSUT_PER_EKOR_MIN + SUSUT_PER_EKOR_MAX) / 2 / KG_PER_EKOR

# ASUMSI TIM (belum divalidasi PIC) - dipakai hanya oleh estimator sementara
DISKON_HARGA = {1: 0.00, 2: 0.01, 3: 0.04}  # harga turun karena bobot turun
HARGA_SISA_OBRAL = 0.70                      # sisa akhir hari 3 dijual 70% harga

KOLOM_WAJIB = [
    "tanggal", "kg_terjual", "pendapatan", "kg_beli", "modal_beli",
    "kg_beli_lokal", "kg_beli_poultry", "stok_akhir_kg", "susut_kg", "mati_kg",
    "flag_stok_negatif", "harga_jual_rata", "harga_beli_rata", "hari_minggu",
]
NAMA_HARI = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
