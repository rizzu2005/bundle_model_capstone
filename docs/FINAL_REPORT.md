# Laporan akhir APM — A26-CS085

## Implementasi lokal

React dan Vite memakai Fetch melalui `src/api.js`, dengan Flask dan Waitress pada `api.py`. PostgreSQL menyimpan siklus, hari, pesanan, kehilangan stok, daftar harga dan prediksi. Operasi tulis memakai transaksi dan pengecekan stok di backend. Rekap penjualan berasal dari pesanan. Penutupan hari tanpa pesanan menghasilkan rekap nol. Uji hari yang belum diisi menunjukkan bahwa prediksi ditolak sebelum data tersedia.

Input operasional prediksi berasal dari database. Flask memanggil ketiga artefak model tim dan menyimpan hasil serta inputnya. Model dilatih dari data simulasi. Grafik historis berasal dari CSV asli tim Data Science. Pilihan Siklus aktif menampilkan penjualan, omzet dan stok dari PostgreSQL. Dashboard Data Science, model, dataset dan hasil evaluasi tim tidak diedit.

Importer `import_legacy.py` menerima ekspor JSON private dari browser lama, menyimpan arsip di PostgreSQL, dan meneruskan siklus aktif jika totalnya dapat direkonsiliasi. Uji memakai cadangan contoh. Data browser pengguna belum diimpor.

## File

- UI dan HTTP: `src/App.jsx`, `src/api.js`.
- API, validasi, dan PostgreSQL: `api.py`, `schemas.py`, `operations.py`, `migrations/001_operations.sql`, `migrations/002_legacy_import.sql`, `import_legacy.py`.
- Konfigurasi dan QA: `requirements_api.txt`, `.env.example`, `.gitignore`, `tests/test_api.py`.
- Dokumentasi: `README.md`, `docs/IMPLEMENTATION.md`, `docs/PROGRESS.md`, `docs/FULLSTACK_CHECKLIST.md`, laporan ini dan screenshot QA.

Skema, ERD, daftar endpoint, konfigurasi dan cara menjalankan tersedia di [Dokumentasi implementasi](IMPLEMENTATION.md). Status per kriteria dan kebutuhan konfirmasi mentor tersedia di [Checklist Full-Stack](FULLSTACK_CHECKLIST.md).

## Hasil pengujian

| Pemeriksaan | Hasil |
| --- | --- |
| API dan PostgreSQL 16 lokal | 6 tes lulus, termasuk payload invalid, tiga model, CSV tim, database tidak tersedia, transaksi siklus dan impor cadangan. |
| Alur browser Edge | Siklus baru, input stok awal dan pesanan, buka modal pesanan, refresh, filter grafik, penutupan tiga hari dan riwayat. |
| Viewport browser | 1440, 1280, 1024, 768, 390 dan 360 px terukur tanpa overflow horizontal pada dashboard. |
| Build produksi | `npm run build` berhasil. |
| Memori model | Proses Flask lokal sekitar 271 MiB working set setelah tiga prediksi. Pengukuran ini tidak mewakili beban produksi. |

XGBoost menampilkan peringatan serialisasi artefak lama dan berhasil menghasilkan prediksi hari pertama dengan versi tim. PostgreSQL pengujian berjalan pada localhost. Verifikasi API menggunakan skema uji terisolasi. Uji browser memakai data sintetis.

- [Dashboard desktop 1440 px](screenshots/dashboard-1440.png)
- [Dashboard ponsel 390 px](screenshots/dashboard-390.png)

## Status yang masih terbuka

- Figma MCP menolak akses file revisi ketua untuk akun yang terhubung, dengan pesan bahwa akun tidak memiliki akses edit. Tampilan lama dipakai untuk integrasi fungsional. Pemeriksaan seluruh frame, perbandingan pixel-perfect dan visual QA terhadap desain menunggu akses.
- Pencatatan susut dan ayam mati aktual tersedia di REST API. Tampilan yang ada menyediakan estimasi susut dan kematian. Form aktual menunggu verifikasi desain dan aturan tim.
- Deployment publik, PostgreSQL cloud, dan kontrol akses produksi belum diverifikasi. Dokumentasi mencakup perintah build/start dan kandidat free tier. Kelayakan deployment perlu uji RAM dan cold start di hosting pilihan.
- Express, Axios dan ekuivalensi Joi menunggu konfirmasi mentor. Integrasi Gen AI ditunda sesuai lingkup.
