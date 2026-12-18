# APM - Dashboard Siklus Ayam

APM adalah proyek Capstone ASAH 2026 untuk Angga Putra Mandiri. Aplikasi membantu pemilik dan pengelola usaha ayam mencatat modal pembelian, pesanan, stok, penyusutan bobot, dan ayam mati dalam siklus tiga hari. Ringkasan penjualan, estimasi hasil, dan riwayat membantu pengelola meninjau kondisi usaha.

## Fitur utama

- **Dashboard Status** untuk mengatur siklus, mencatat pesanan, melihat pesanan hari ini, dan memantau stok.
- **Pencatatan Keseluruhan** untuk mencatat susut dan ayam mati, memeriksa modal dan penjualan, serta melihat estimasi hasil siklus.
- **Riwayat Prediksi** untuk membuka detail siklus, mengganti nama, mengarsipkan siklus selesai, dan mengekspor riwayat ke Excel.
- **Grafik & Analisis Siklus** untuk meninjau volume, harga, dan stok historis atau pencatatan siklus aktif.
- **AI Business Advisor** untuk analisis berdasarkan hari, tanggal, dan siklus, perbandingan, saran, serta panduan penggunaan. Riwayat percakapan tersimpan per sesi browser di Neon PostgreSQL.
- **Antarmuka responsif** untuk navigasi, form, grafik, dan tabel pada desktop, tablet, dan ponsel.

## Teknologi

| Bagian | Implementasi |
|---|---|
| Frontend | React, Vite, CSS proyek, dan Lucide React |
| Komunikasi | Fetch dan REST API |
| Backend | Flask dengan Waitress dan Pydantic |
| Database | Neon PostgreSQL melalui psycopg2 |
| Gen AI | Gemini melalui Google Gen AI SDK di Flask |
| Data Science | Artefak joblib dan pustaka model pada requirements_model.txt, serta CSV historis tim |
| Ekspor | openpyxl untuk XLSX, serta CSV melalui API |
| Kolaborasi | Git dan GitHub |

Pada Dashboard Status, Hari 1 mengikuti tanggal mulai siklus. Tanggal Hari 2 dan Hari 3 diisi melalui **Edit Tanggal**. Pesanan dan penyesuaian stok mengikuti tanggal operasional hari pencatatan.

Browser mengakses Flask melalui REST API. Flask menangani transaksi Neon, membentuk input model dari pencatatan, membaca data historis, dan memanggil Gemini saat diperlukan. Lihat [arsitektur sistem](docs/README_FS_ARSITEKTUR.md).

## Menjalankan aplikasi

Contoh berikut menggunakan PowerShell. Setelah clone, gunakan branch yang sudah disepakati tim dan memuat revisi yang diperlukan.

```powershell
git clone https://github.com/rizzu2005/bundle_model_capstone.git
cd bundle_model_capstone
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -r requirements_api.txt
npm ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Gunakan [.env.example](.env.example) sebagai acuan. Isi kredensial di `.env` melalui jalur privat tim. Anggota tim yang memakai Neon tidak perlu memasang PostgreSQL Server lokal. PostgreSQL lokal tetap dapat dipakai untuk pengembangan terpisah melalui `DATABASE_URL`.

| Variabel | Penggunaan |
|---|---|
| `DATABASE_URL` | URL pooled Neon untuk aplikasi, pada branch `development` dan database `neondb`. Pertahankan parameter TLS dari Neon Connect. |
| `DATABASE_MIGRATION_URL` | URL direct opsional untuk maintainer yang menerapkan migrasi pada target yang ditentukan. |
| `GEMINI_API_KEY`, `GEMINI_MODEL` | Kredensial dan ID model yang dibaca Flask. |
| `API_HOST`, `API_PORT` | Alamat Flask, default `127.0.0.1:8000`. |
| `VITE_API_BASE_URL`, `CORS_ORIGINS` | Untuk frontend dan backend yang memakai origin terpisah. Biarkan `VITE_API_BASE_URL` kosong untuk menggunakan proxy Vite lokal. `VITE_API_BASE_URL` berisi URL HTTP Flask. |

Contoh pola URL database dengan placeholder:

```env
DATABASE_URL=postgresql://<username>:<password>@<neon-pooler-host>/<database>?sslmode=require
```

Pada database baru, maintainer menerapkan migrasi yang diperlukan sebelum tim mengakses aplikasi. Rujuk [panduan Neon](docs/IMPLEMENTATION.md#database-bersama-di-neon) dan [skema database](docs/README_FS_DATABASE.md). Jalankan Flask dan Vite di terminal terpisah.

```powershell
.venv/Scripts/python api.py
```

```powershell
npm.cmd run dev
```

Buka alamat yang dicetak Vite. Cek `database: ready` di [health check Flask](http://127.0.0.1:8000/api/v1/health). Build frontend menggunakan `npm run build`. Pada Linux atau macOS, gunakan `python3 -m venv .venv`, interpreter `.venv/bin/python`, dan perintah `npm`.

## Alur data

Pesanan mengurangi stok tercatat dan menjadi dasar rekap penjualan. Harga transaksi dicatat per ekor dan bobot dalam kilogram. **Selesai Input Hari Ini** mengunci hari dan membuka hari berikutnya bila masih dalam siklus. Penutupan siklus tersedia setelah Hari 3 selesai. Data historis grafik terpisah dari transaksi aktif. Lihat [panduan penggunaan](docs/README_FS_UI_UX.md).

Ekspor Excel menggunakan filter riwayat atau siklus yang dipilih. Integrasi dapat mengunduh CSV melalui `POST /api/v1/history/export/csv` dengan `sale_ids` dari dashboard. Rincian ada di [kontrak REST API](docs/README_FS_REST_API.md).

AI Business Advisor mengambil konteks usaha melalui backend. Gemini digunakan untuk analisis dan saran, sedangkan alur panduan yang telah dikenal bisa dijawab dari basis panduan internal. Riwayat kembali saat sesi browser yang sama membuka aplikasi. Lihat [integrasi AI Business Advisor](docs/README_FS_INTEGRASI_GENAI.md).

## Model

Model profit menggunakan sheet `Dummy_Siklus`; model kehilangan harian menggunakan target
`susut_kg` dan `mati_kg` dari sheet `Dummy_Harian`. Sheet harian memuat input penjualan dan harga,
sedangkan label susut/matinya adalah hasil aturan simulasi, bukan catatan kehilangan aktual UMKM.
Estimasi Hari 2 dibuat setelah Hari 1 ditutup; estimasi Hari 3 dibuat setelah Hari 2 ditutup.
Estimasi tidak berubah setiap pesanan karena fitur model tidak menggunakan penjualan pada hari yang
sedang diprediksi. Kematian Hari 2 nol karena belum ada stok umur 3. Akurasi pada kondisi
operasional belum diketahui.

Ekspor sheet harian dan latih ulang model kehilangan dari `dashboard/dash`:

```powershell
py export_dummy_harian.py <path-ke-Dummy_Dataset_UMKM_Ayam.xlsx>
py train_models.py
```

Skrip ekspor membuat `data/dataset_dummy_harian.csv`; model profit tetap memakai artefak terpilih
Hari 1–3 di `dashboard/dash/models/`.

Prediksi operasional memakai input pencatatan siklus. Dataset simulasi dipakai untuk melatih model.

## Struktur repository

| Lokasi | Fungsi |
|---|---|
| `src/` | Dashboard, riwayat, grafik, dan AI Business Advisor pada frontend React |
| `api.py`, `operations.py`, `schemas.py`, `data_contract.py` | REST API, transaksi, validasi, dan kontrak data |
| `chatbot.py`, `chat_history.py`, `advisor_guides.py` | Analisis, panduan, dan penyimpanan percakapan |
| `migrations/` | Skema operasional, arsip dan riwayat percakapan |
| `dashboard/dash/` | Paket model, sumber historis, dan dashboard tim Data Science |
| `tests/` | Pengujian otomatis |
| `docs/` | Dokumentasi teknis dan evaluasi |
| `evaluasi/fullstack/` | Bukti visual dan diagram Full-Stack |

## Dokumentasi

- [Tech Checklist Full-Stack](docs/README_FS_TECH_CHECKLIST.md)
- [UI/UX dan panduan penggunaan](docs/README_FS_UI_UX.md)
- [Responsive design](docs/README_FS_RESPONSIVE.md)
- [Arsitektur dan diagram integrasi](docs/README_FS_ARSITEKTUR.md)
- [Database dan ERD](docs/README_FS_DATABASE.md)
- [REST API, validasi, dan kontrak](docs/README_FS_REST_API.md)
- [Pengujian Full-Stack](docs/README_FS_PENGUJIAN.md)
- [Integrasi Data Science](docs/README_FS_INTEGRASI_DS.md) dan [kontrak model tim](README_integrasi.md)
- [Integrasi Gen AI](docs/README_FS_INTEGRASI_GENAI.md)
- [Git dan GitHub](docs/README_FS_VERSION_CONTROL.md)
- [Catatan skema dan implementasi](docs/IMPLEMENTATION.md), [checklist sebelumnya](docs/FULLSTACK_CHECKLIST.md), dan [laporan QA sebelumnya](docs/FINAL_REPORT.md)

## Status deployment

Frontend dan backend diverifikasi dalam lingkungan pengembangan. URL aplikasi publik belum tersedia dalam dokumentasi. Neon PostgreSQL digunakan sebagai database cloud.
