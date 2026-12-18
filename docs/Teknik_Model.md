# Teknik Model

Dokumen ini menjelaskan teknik peningkatan performa, eksperimen model, dan pengaruhnya terhadap hasil.

## Feature engineering

Notebook tim menambahkan fitur kumulatif dan rasio agar pola penjualan antar-hari lebih informatif:

- kumulatif penjualan per hari;
- proporsi kumulatif terhadap stok awal;
- sisa stok estimasi;
- proporsi penjualan tiap hari;
- margin harga jual terhadap harga beli;
- hari mulai siklus.

## Pengaruh feature engineering

Sumber hasil:

- `evaluasi/pengaruh_feature_engineering.csv`
- `evaluasi/eval_validasi_24_eksperimen.csv`
- `evaluasi/ringkasan_akurasi_test.csv`

### Hasil test model yang dipilih

| Hari | Model | RMSE dasar | RMSE fitur lengkap | R2 dasar | R2 fitur lengkap |
|---|---|---:|---:|---:|---:|
| 1 | XGBoost | 6.326 | 5.993 | 0.551 | 0.597 |
| 2 | CatBoost | 3.670 | 3.533 | 0.849 | 0.860 |
| 3 | Linear Regression | 1.826 | 1.463 | 0.963 | 0.976 |

Pengaruh perubahan RMSE:

| Hari | Model | Perubahan RMSE |
|---|---|---:|
| 1 | XGBoost | -5.3% |
| 2 | CatBoost | -3.7% |
| 3 | Linear Regression | -19.9% |

Nilai negatif menunjukkan RMSE menurun dan performa meningkat. Dampak paling besar terlihat pada hari 3.

## Pemilihan model

Tahap validasi menguji 24 kombinasi:

- 3 target hari;
- 2 set fitur: dasar dan lengkap;
- 4 algoritma: Linear Regression, Random Forest, XGBoost, dan CatBoost.

Model dievaluasi dengan validasi silang 5-fold. Model terbaik dipilih per hari berdasarkan kombinasi metrik MAE, RMSE, R2, dan akurasi status.

| Hari | Model terbaik pada test | MAE | RMSE | R2 | Akurasi status |
|---|---|---:|---:|---:|---:|
| 1 | XGBoost | 4.96 | 6.53 | 0.50 | 71.11% |
| 2 | CatBoost | 2.66 | 3.61 | 0.85 | 85.33% |
| 3 | Linear Regression | 1.16 | 1.49 | 0.97 | 93.33% |

## Hyperparameter

Project membandingkan beberapa algoritma dan konfigurasi melalui eksperimen evaluasi yang tersimpan pada:

- `evaluasi/eval_validasi_24_eksperimen.csv`
- `evaluasi/cross_validation_5fold.csv`
- `evaluasi/eval_test_semua_model.csv`

Notebook pelatihan tidak disimpan sebagai source file di repository, sehingga nilai GridSearch yang spesifik tidak dapat diverifikasi dari source code saat ini. Parameter final yang dapat dibaca tetap tersimpan pada artefak `.joblib`.

## Augmentasi data

Augmentasi sintetis tambahan tidak diterapkan pada dataset utama. Dataset `dataset_dummy_siklus3hari.csv` sudah merupakan data simulasi yang berisi 1.500 baris.

Menambah data sintetik tanpa generator yang terdokumentasi dapat menambah bias dan mengaburkan sumber data dummy. Pembatasan ini dicatat agar model tidak dinyatakan memiliki data UMKM asli.

## Validasi silang 5-fold

Akurasi status rata-rata pada validasi silang:

| Hari | Model | Akurasi status rata-rata |
|---|---|---:|
| 1 | CatBoost | 72.87% |
| 2 | CatBoost | 85.80% |
| 3 | Linear Regression | 95.00% |

Sumber lengkap tersedia pada `evaluasi/cross_validation_5fold.csv`.

## Efisiensi model

Sumber ukuran dan waktu pelatihan tersedia pada `evaluasi/waktu_latih_ukuran_model.csv`.

- Linear Regression berukuran sekitar 0.0008–0.0009 MB.
- CatBoost berukuran sekitar 0.164 MB.
- XGBoost berukuran sekitar 0.478 MB.
- Random Forest berukuran sekitar 27.2 MB.

