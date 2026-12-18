# Sumber Item

Dokumen ini mencantumkan sumber data, artefak model, API, dan library yang digunakan project.

## Sumber data

| Item | Sumber | Status penggunaan |
|---|---|---|
| Dataset 1.500 siklus simulasi | `dashboard/dash/data/dataset_dummy_siklus3hari.csv` | Data dummy milik tim, bukan data asli UMKM |
| Dataset harian bersih | `dashboard/dash/data/dataset_harian_bersih.csv` | Data historis tim untuk grafik; periode 3 April–30 Oktober 2026 |
| Data pembelian bersih | `dashboard/dash/data/pembelian_bersih.csv` | Data historis tim untuk grafik pembelian |
| Parameter model | `parameter_data.json` | Parameter dari data dummy: kg per ekor, laju susut/mati, dan rentang input |
| Hasil evaluasi | `evaluasi/ringkasan_akurasi_test.csv` dan file CSV/XLSX lain pada `evaluasi/` | Hasil validasi dan pengujian tim |
| Transaksi aplikasi | PostgreSQL | Data operasional pribadi/UMKM; tidak dipublikasikan sebagai dataset publik |
| Cadangan browser lama | `legacy_import.py` menerima JSON cadangan privat | Arsip privat, bukan data publik |

## API dan layanan eksternal

| Item | Sumber | Status penggunaan |
|---|---|---|
| Gemini API | Google Gen AI SDK `google-genai` | Digunakan chatbot untuk menghasilkan jawaban dalam konteks data terpilih |
| Neon PostgreSQL | Layanan database cloud dan koneksi PostgreSQL project | Kandidat/infrastruktur development yang ditandai pada dokumentasi project |

Dokumentasi layanan:

- [Google Gen AI API](https://ai.google.dev/gemini-api/docs)
- [PostgreSQL 16](https://www.postgresql.org/docs/16/)
- [Neon PostgreSQL](https://neon.com/docs/introduction)

## Library dan framework

| Kelompok | Library | Sumber manifest |
|---|---|---|
| Data dan model | Pandas, NumPy, Scikit-learn, Joblib | `requirements_model.txt` |
| Model machine learning | XGBoost 2.1.4 dan CatBoost 1.2.10 | `requirements_model.txt` |
| Backend | Flask, Waitress, psycopg2-binary, Pydantic, python-dotenv | `requirements_api.txt` |
| Gen AI | google-genai | `requirements_api.txt` |
| Frontend | React 18, Vite 6, Lucide React | `package.json` |

## Artefak model

| Item | Sumber |
|---|---|
| Model hari 1 | `model_hari1.joblib` |
| Model hari 2 | `model_hari2.joblib` |
| Model hari 3 | `model_hari3.joblib` |
| Loader dan prediksi | `model_siklus.py` |
| Kontrak model | `README_integrasi.md` |

Kredensial, cadangan database, dan URL Neon tidak disimpan pada repository. Data asli UMKM belum dikonfirmasi sebagai sumber pelatihan model.

