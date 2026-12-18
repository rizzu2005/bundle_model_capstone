# Perbandingan dan Pemilihan Model

## Tujuan

Dokumen ini merangkum perbandingan model untuk memperkirakan `profit_pct` pada
siklus tiga hari. Perbandingan memakai metrik yang sama, yaitu RMSE dan MAE
hasil Repeated K-Fold 5x5 pada data non-uji.

## Tabel perbandingan

Nilai berikut berasal dari `cv_semua_kandidat.csv` dan
`LAPORAN_RINGKAS.txt` pada `hasil_seleksi_final.zip`.

| Hari | Model / konfigurasi | RMSE CV rata-rata | Std RMSE | MAE CV rata-rata |
|---|---|---:|---:|---:|
| 1 | Model Time Series (GRU), terpisah | 9.68 | 1.02 | 5.92 |
| 1 | Ridge, terpisah | 10.02 | 1.06 | 6.69 |
| 1 | Linear Regression, terpisah | 10.03 | 1.06 | 6.70 |
| 1 | Random Forest, gabungan | 10.03 | 0.99 | 5.93 |
| 2 | Random Forest, terpisah | 6.83 | 0.59 | 3.96 |
| 2 | CatBoost, terpisah | 6.93 | 0.68 | 3.91 |
| 2 | Model Time Series (GRU), terpisah | 7.07 | 0.92 | 4.24 |
| 2 | XGBoost, terpisah | 7.14 | 0.65 | 4.00 |
| 3 | Rumus langsung, pembanding | 1.64 | 0.07 | 1.28 |
| 3 | Ridge, terpisah | 1.66 | 0.07 | 1.29 |
| 3 | Linear Regression, terpisah | 1.66 | 0.07 | 1.29 |
| 3 | Random Forest, terpisah | 1.83 | 0.11 | 1.41 |

## Model terbaik yang dipilih

| Hari | Model terpilih | Alasan pemilihan |
|---|---|---|
| 1 | Linear Regression, terpisah | GRU mempunyai RMSE terendah, tetapi Linear Regression lebih sederhana dan RMSE-nya masih berada dalam satu simpangan baku dari GRU. |
| 2 | Random Forest, terpisah | Memiliki RMSE CV terendah dan MAE yang sangat kompetitif. |
| 3 | Linear Regression, terpisah | Lebih sederhana daripada model nonlinear dan RMSE-nya hampir sama dengan Ridge serta pembanding rumus langsung. |

## Aturan pemilihan

Pemilihan mengikuti aturan satu simpangan baku:

1. Cari model dengan RMSE rata-rata terendah.
2. Tentukan batas `RMSE terbaik + satu simpangan baku`.
3. Pilih model paling sederhana yang masih berada dalam batas tersebut.

Rumus langsung diperlakukan sebagai pembanding, bukan model terlatih yang
dipilih untuk solusi utama. Model terpilih kemudian dilatih ulang pada seluruh
data non-uji sebelum dievaluasi pada data uji.

## Kesimpulan

Tidak ada satu model yang terbaik untuk semua hari. Model terpilih adalah
Linear Regression untuk Hari 1 dan Hari 3, serta Random Forest untuk Hari 2.
Pilihan ini menyeimbangkan akurasi, kesederhanaan, dan stabilitas konfigurasi.
