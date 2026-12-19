# Checklist A26-CS085

| Kriteria | Status | Bukti, tes, atau kendala |
| --- | --- | --- |
| Main · Masalah UMKM dan pengguna spesifik | Completed | README dan dashboard mendokumentasikan pencatatan ayam tiga hari untuk pengelola APM. |
| Main · Dua fitur utama | Completed | Pencatatan pesanan dan prediksi operasional memakai rute Flask dan PostgreSQL. Tes API mencakup keduanya. |
| Main · Hasil sesuai aksi/input | Partial | Uji API mencakup omzet, stok, dan hari selesai. Saluran susut aktual tersedia lewat API. |
| Main · Feedback proses, berhasil dan gagal | Partial | `src/App.jsx` menangani loading dan pesan transaksi. Tes mencakup galat database, validasi dan konflik. |
| Main · Mudah digunakan dan ada panduan | Partial | Panduan ada di README. Kesesuaian alur dengan revisi Figma menunggu akses. |
| Main · URL publik termasuk ponsel | Pending | Jalur deployment ada di `docs/IMPLEMENTATION.md`. URL publik belum tersedia. |
| Arsitektur · FE dan BE decoupled | Completed | React memakai HTTP Fetch ke Flask melalui `src/api.js`. |
| Arsitektur · Module bundler | Completed | Vite berhasil menghasilkan build produksi. |
| Arsitektur · Express dan API sesuai konvensi | Requires Mentor Confirmation | Flask dan rute `/api/v1` mengikuti arahan mentoring. Konfirmasi ekuivalensi perlu diminta. |
| Arsitektur · CSS framework dan komponen UI | Partial | CSS existing dan komponen React/Lucide dipertahankan. Bukti framework UI belum ada. |
| Arsitektur · Axios | Requires Mentor Confirmation | Fetch dipakai sesuai keputusan tim. Konfirmasi ekuivalensi perlu diminta. |
| Data · Persistensi | Completed | PostgreSQL 16, DDL, psycopg2 dan uji transaksi operasional. Cadangan produksi belum diimpor. |
| Data · Gen AI via backend | Deferred | Tahap Gen AI berikutnya. |
| Data · Hasil Data Science pada fitur | Completed | Endpoint analitik memakai CSV tim. Uji HTTP prediksi menjalankan tiga artefak aktual. |
| Data · Riwayat Gen AI di database | Deferred | Tahap Gen AI berikutnya. |
| Keandalan · Schema validation seperti Joi | Requires Mentor Confirmation | Pydantic pada `schemas.py`. Uji payload tidak valid. Konfirmasi ekuivalensi jika rubric mensyaratkan Joi. |
| Keandalan · Galat aplikasi, Gen AI dan DS | Partial | Flask mengembalikan JSON untuk galat input, konflik, database, analitik dan model. Bagian Gen AI ditunda. |
| UX · Mockup sebelum pengembangan | Blocked | Brief mencantumkan Figma revisi ketua. Figma MCP menolak akses file untuk akun yang terhubung. |
| UX · Responsif | Partial | CSS responsif existing. Lihat hasil pengujian viewport dalam laporan QA. |
| Distribusi · Git/GitHub | Partial | Perubahan tercatat pada working tree Git. Publikasi versi ini menunggu tim. |
| Distribusi · Kontrak disepakati lintas tim | Partial | Kontrak DS/ML tersedia di `dashboard/dash/KONTRAK_DAN_FORMAT_DATA.md`. Persetujuan endpoint baru dan Gen AI belum tercatat. |
| Distribusi · Free-tier deploy | Pending | Target hosting dan akses akun belum ditetapkan. |

### Database bersama untuk tim

| Kriteria | Status | Verifikasi |
| --- | --- | --- |
| Konfigurasi Neon dan proteksi credential | Completed | URL pooled/direct, TLS, `.env` ignored dan respons database generik diuji di tingkat konfigurasi. |
| Cadangan lokal dan Price List | Completed | Katalog dump diverifikasi. 9 harga seed cocok dengan data lokal. |
| Migrasi dan smoke test Neon | Completed | TLS 1.3, migration 001–004, 8 tabel, 9 harga, siklus dan transaksi sintetis terverifikasi. |
| Neon pada dua perangkat dan setelah idle | Pending | Uji dilakukan pada satu perangkat dengan PostgreSQL Neon. |
