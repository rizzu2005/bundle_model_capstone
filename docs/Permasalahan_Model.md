# Permasalahan Model

## Permasalahan yang diselesaikan

APM adalah aplikasi full-stack untuk mencatat dan memantau operasional usaha ayam dalam siklus tiga hari. Pengelola usaha mengalami kesulitan menghitung perkiraan hasil siklus ketika hanya sebagian hari penjualan yang tersedia.

Permasalahan utama yang diselesaikan:

- stok awal, penjualan, susut, kematian, modal, dan harga dapat tercatat tidak konsisten;
- laba/rugi sulit diperkirakan sebelum tiga hari penjualan selesai;
- estimasi dan data aktual perlu dibedakan agar tidak dianggap sebagai fakta;
- hasil historis perlu ditelusuri dan diekspor untuk evaluasi usaha;
- hasil prediksi perlu memperhitungkan ketidakpastian saat data belum lengkap.

## Solusi model

Model memprediksi persentase profit berdasarkan:

- stok awal ayam dalam kilogram;
- modal beli per kilogram;
- harga jual per kilogram;
- hari mulai siklus;
- penjualan kumulatif per hari;
- proporsi penjualan terhadap stok awal.

Input hari yang belum terjadi menggunakan `null`. Sistem menyediakan tiga model, masing-masing untuk prediksi setelah hari 1, hari 2, dan hari 3.

## Rumus status

Hasil prediksi dipetakan menjadi status:

- `profit_pct > 0.5`: Untung
- `profit_pct < -0.5`: Rugi
- nilai lain: Impas

## Hasil model

| Hari | Model terbaik | MAE | RMSE | R2 | Akurasi status |
|---|---|---:|---:|---:|---:|
| 1 | XGBoost | 4.96 | 6.53 | 0.50 | 71.11% |
| 2 | CatBoost | 2.66 | 3.61 | 0.85 | 85.33% |
| 3 | Linear Regression | 1.16 | 1.49 | 0.97 | 93.33% |

Baseline mayoritas pada hasil test adalah 60.44%. Nilai tersebut dan hasil model tersedia pada `evaluasi/ringkasan_akurasi_test.csv`.

## Batas model

- Model dilatih dari data simulasi/dummy, bukan data asli UMKM.
- Akurasi pada operasi nyata belum diverifikasi.
- Prediksi hari 1 paling tidak pasti karena hanya satu hari penjualan yang tersedia.
- Prediksi ditampilkan sebagai estimasi, bukan jaminan laba aktual.

