# Deployment Full-Stack Angga Putra Mandiri

Dokumentasi ini mencatat konfigurasi demo APM dan bukti deployment yang diverifikasi pada 18 Desember 2026.

## 1. Tujuan deployment

Deployment menyediakan aplikasi APM yang dapat dibuka oleh reviewer untuk meninjau Dashboard Status, Riwayat Prediksi, dan AI Business Advisor. Database demo terpisah dari lingkungan pengembangan supaya aktivitas evaluasi tidak mengubah data development.

## 2. Teknologi dan layanan hosting

| Lapisan | Teknologi dan layanan | Proyek |
| --- | --- | --- |
| Frontend | React, Vite, Vercel Hobby | `apm-capstone-demo` |
| Backend | Flask, Python 3.12, Vercel Functions pada Vercel Hobby | `apm-capstone-api-demo` |
| Database | PostgreSQL di Neon | `apm-capstone`, database `neondb`, branch `demo` |
| AI dan prediksi | Gemini API untuk Advisor dan artefak model `.joblib` untuk prediksi siklus | Dipanggil atau dimuat oleh backend |

## 3. Arsitektur deployment

1. Browser memuat aplikasi dari domain frontend Vercel.
2. Browser mengirim permintaan `/api/v1/*` ke origin frontend. Rewrite meneruskannya ke proyek Flask dengan path yang sama.
3. Flask memeriksa akses, melayani REST API, dan menggunakan koneksi PostgreSQL pooled ke Neon branch `demo`.
4. Flask menggunakan artefak model untuk prediksi dan memanggil Gemini saat alur Advisor membutuhkannya. Kredensial layanan disiapkan pada backend.

Rewrite eksternal mempertahankan URL frontend di browser, sehingga cookie sesi digunakan dalam alur same-origin. [Konfigurasi rewrite APM](../vercel.json) · [Dokumentasi rewrite Vercel](https://vercel.com/docs/routing/rewrites)

## 4. Deployment frontend

| Pengaturan | Nilai |
| --- | --- |
| Proyek Vercel | `apm-capstone-demo` |
| Domain Production | [apm-capstone-demo.vercel.app](https://apm-capstone-demo.vercel.app/) |
| Integrasi Git | Repository GitHub, branch Production `main` |
| Install command | `npm ci` |
| Build command | `npm run build` |
| Output directory | `dist` |
| Commit frontend production | `0b350d5` |
| ID deployment frontend | `dpl_B39TubStewA85P4zF25xqnsiYLmZ` (Ready) |

Push yang diterima di `main` memicu deployment Production otomatis. Screenshot Overview memperlihatkan status **Ready**, domain Production, branch `main`, dan commit tersebut. [Bukti deployment frontend](../evaluasi/fullstack/deployment/vercel_frontend_deployment.png) · [Integrasi Git Vercel](https://vercel.com/docs/git)

## 5. Deployment backend

Proyek `apm-capstone-api-demo` tersedia di [apm-capstone-api-demo.vercel.app](https://apm-capstone-api-demo.vercel.app/). Deployment dilakukan melalui Vercel CLI. Screenshot Overview menunjukkan status **Ready** dan sumber deployment CLI. [Bukti deployment backend](../evaluasi/fullstack/deployment/vercel_backend_deployment.png)

Skrip [prepare_vercel_backend.py](../scripts/prepare_vercel_backend.py) membuat folder sementara dengan kode runtime, dataset dan artefak model yang diperlukan, daftar dependensi Python, `.python-version` 3.12, dan entry point Flask `app.py`. Entry point menetapkan mode demo. Konfigurasi paket mengaktifkan Fluid Compute. Skrip menyiapkan paket secara lokal dan mencetak jalurnya.

Gunakan [GET /api/v1/health](https://apm-capstone-api-demo.vercel.app/api/v1/health) untuk memeriksa kesiapan layanan. Path root backend dapat mengembalikan 404 karena aplikasi publik dilayani di proyek frontend. [Implementasi API](../api.py)

## 6. Konfigurasi database Neon

| Lingkungan | Proyek | Database | Branch |
| --- | --- | --- | --- |
| Pengembangan lokal | `apm-capstone` | `neondb` | `development` |
| Demo online | `apm-capstone` | `neondb` | `demo` |

Untuk runtime, gunakan connection string pooled dari Neon dengan SSL melalui `sslmode=require`. Pilih branch sesuai lingkungannya sebelum mengambil connection string. Backend Production menyimpan koneksi branch `demo` sebagai `DATABASE_URL`. Konfigurasi lokal menggunakan koneksi branch `development`. [Bukti branch demo](../evaluasi/fullstack/deployment/neon_database_demo.png) · [Connection pooling Neon](https://neon.com/docs/connect/connection-pooling)

Branch demo sudah disiapkan terpisah dengan skema dan daftar harga awal proyek. Deployment aplikasi menggunakan struktur yang tersedia. Validasi schema dan inisialisasi branch baru merupakan pekerjaan database tersendiri. [Dokumentasi database APM](README_FS_DATABASE.md) · [Migration](../migrations/)

## 7. Konfigurasi environment variables

Tabel mencatat nama dan fungsi variabel. Masukkan nilai rahasia melalui pengaturan lingkungan backend Vercel atau file lokal yang diabaikan Git. [Template konfigurasi](../.env.example) · [Environment variables Vercel](https://vercel.com/docs/environment-variables/managing-environment-variables)

| Variabel | Lingkungan | Penggunaan |
| --- | --- | --- |
| `DATABASE_URL` | Backend Production dan lokal | URL PostgreSQL pooled ber-SSL untuk branch masing-masing |
| `APM_DEMO_ACCESS_KEY` | Backend Production | Kode akses reviewer. Backend mensyaratkan minimal 24 karakter ASCII tanpa spasi. |
| `APM_DEMO_MODE` | Backend | Paket Vercel menetapkan `1` melalui entry point. Mode lokal mengikuti konfigurasi pengembangan. |
| `CORS_ORIGINS` | Backend Production | Daftar origin eksplisit untuk akses lintas origin. Origin frontend demo adalah `https://apm-capstone-demo.vercel.app`. |
| `GEMINI_API_KEY` | Backend | Kredensial untuk permintaan ke Gemini |
| `GEMINI_MODEL` | Backend | Nama model Gemini yang dikonfigurasi untuk Advisor |
| `APM_DEMO_CHAT_PER_MINUTE_PER_PEER` dan `APM_DEMO_CHAT_PER_MINUTE_TOTAL` | Backend, opsional | Batas per klien dan total per menit. Default kode masing-masing 5 dan 12. |
| `DATABASE_MIGRATION_URL` | Administrasi database, opsional | Koneksi langsung dengan role migrasi saat operator menjalankan migration |
| `API_HOST` dan `API_PORT` | Backend lokal | Default `127.0.0.1:8000` untuk server lokal |

Frontend Production memakai request relatif dan rewrite di `vercel.json`. `VITE_API_BASE_URL` masih tercantum pada template lama, sedangkan client saat ini menggunakan path relatif. Jaga seluruh kredensial tetap di sisi backend. [Client REST API](../src/api.js)

## 8. Integrasi frontend, backend, database, dan AI

Frontend menampilkan data yang diterima dari REST API Flask. Flask membaca dan menulis catatan siklus melalui PostgreSQL. Data referensi historis dan model dipaketkan bersama runtime backend. Untuk AI Business Advisor, backend menyiapkan konteks berdasarkan data yang relevan, lalu menggunakan Gemini sesuai alur masing-masing pertanyaan. Riwayat percakapan menggunakan penyimpanan PostgreSQL. Screenshot Advisor menunjukkan salah satu balasan terstruktur pada aplikasi online. [Integrasi AI](README_FS_INTEGRASI_GENAI.md) · [Bukti Advisor online](../evaluasi/fullstack/deployment/deployment_ai_business_advisor.png)

## 9. Mekanisme keamanan akses reviewer

- Flask memvalidasi kode reviewer dan melindungi endpoint operasional, termasuk akses baca. Health check publik hanya melaporkan status layanan.
- Login melalui `POST /api/v1/access` menerbitkan cookie sesi bertanda tangan dengan atribut `HttpOnly`, `SameSite=Lax`, dan `Secure` pada HTTPS Production.
- Sesi berlaku sampai lima jam sejak login atau perpanjangan terakhir. `POST /api/v1/access/activity` memperpanjang sesi saat ada interaksi pengguna. Pemeriksaan `GET /api/v1/access` tidak memperpanjangnya.
- Tombol **Keluar** menghapus cookie melalui `DELETE /api/v1/access`. Penggantian kode akses membatalkan sesi yang ditandatangani dengan kode lama.
- Percobaan kode yang salah dan permintaan Advisor dibatasi di backend. Validasi akses tetap dilakukan oleh Flask saat permintaan melewati rewrite.
- Google Password Manager dapat mengenali identitas tetap **Kode Reviewer**. Formulir hanya menampilkan kolom kode akses dan tombol **Buka**, yang tetap diperlukan untuk mengirim formulir.

[Implementasi sesi dan rate limit](../demo_access.py) · [Rute autentikasi Flask](../api.py) · [Form akses](../src/ReviewerAccess.jsx)

## 10. Langkah deployment dan redeployment

### Frontend

1. Pastikan proyek Vercel frontend terhubung ke repository dan Production Branch diatur ke `main`.
2. Gunakan `npm ci`, `npm run build`, dan `dist` sesuai konfigurasi di atas. Pastikan rewrite mengarah ke domain backend demo yang benar.
3. Setelah perubahan disetujui, push ke `main` melalui alur Git tim. Periksa status **Ready**, commit yang ditampilkan, dan domain Production.

### Backend

1. Dari root repository yang sudah diverifikasi, jalankan skrip persiapan dan simpan lokasi folder yang dicetak.

   ```powershell
   $apmBackendDir = python .\scripts\prepare_vercel_backend.py
   if ($LASTEXITCODE -ne 0) { throw "Persiapan paket backend gagal." }
   ```

2. Hubungkan folder tersebut ke proyek Vercel yang sudah ada. Pilih scope tim dan proyek `apm-capstone-api-demo` saat CLI meminta pilihan.

   ```powershell
   npx vercel link --cwd "$apmBackendDir"
   ```

3. Periksa bahwa Environment **Production** proyek backend memuat konfigurasi yang diperlukan dan bahwa `DATABASE_URL` menunjuk ke branch Neon `demo`. Setelah deployment disetujui, jalankan perintah berikut.

   ```powershell
   npx vercel deploy --prod --cwd "$apmBackendDir"
   ```

4. Tunggu status **Ready**, lalu jalankan pemeriksaan pada bagian berikut. Buat paket baru bila runtime, dependensi, atau artefak model berubah. Perubahan environment variables Production memerlukan deployment baru agar nilai diterapkan.

[Deployment menggunakan Vercel CLI](https://vercel.com/docs/projects/deploy-from-cli)

Deployment backend terbaru berstatus Ready dengan ID `dpl_5FJ2NVZANrsd2V3srWEKhgTtSaQo`. Migration [006](../migrations/006_operational_dates.sql) telah diterapkan pada Neon `demo` dan `development`.

## 11. Pengujian aplikasi setelah deployment

### Hasil pemeriksaan publik pada 18 Desember 2026

| Pemeriksaan baca-saja | Hasil |
| --- | --- |
| `GET /` pada domain frontend | HTTP 200 |
| `GET /api/v1/health` langsung ke domain backend | HTTP 200 dengan `database: ready`, `model: files_present`, dan `status: ok` |
| `GET /api/v1/health` melalui domain frontend | HTTP 200 dengan respons yang sama melalui rewrite |
| `GET /api/v1/access` melalui domain frontend tanpa sesi | HTTP 401 dengan `demo_access_required` |

### Pemeriksaan fungsional setelah deployment berikutnya

1. Buka domain frontend pada sesi baru dan periksa halaman akses.
2. Gunakan kode reviewer yang dibagikan secara privat. Periksa Dashboard Status dan Riwayat Prediksi. Refresh untuk memeriksa sesi, lalu uji **Keluar**.
3. Periksa dashboard pada desktop dan viewport mobile. Pastikan navigasi dan tombol dapat digunakan.
4. Pada branch demo, ajukan satu pertanyaan dari Advisor dan periksa bahwa balasan dapat dimuat.

Screenshot yang dilampirkan memperlihatkan login, Dashboard Status di desktop dan emulasi mobile, serta balasan Advisor. Pada verifikasi rilis, sesi reviewer dapat membaca dashboard dan sembilan daftar harga. Health check memeriksa koneksi database dan keberadaan file model. Pengujian inferensi dilakukan secara terpisah.

## 12. Bukti screenshot deployment

Screenshot dashboard desktop dan mobile memperlihatkan siklus aktif pada production. Bukti dashboard Vercel, Neon, halaman akses, dan Advisor merekam kondisi pada saat masing-masing gambar diambil. Bukti tersimpan dalam [folder bukti deployment](../evaluasi/fullstack/deployment/).

| Bukti | Yang ditunjukkan |
| --- | --- |
| [Deployment frontend Vercel](../evaluasi/fullstack/deployment/vercel_frontend_deployment.png) | Status Ready, domain Production, branch `main`, dan commit `9c7a5f2` |
| [Deployment backend Vercel](../evaluasi/fullstack/deployment/vercel_backend_deployment.png) | Status Ready, domain API, dan sumber deployment CLI |
| [Health backend](../evaluasi/fullstack/deployment/vercel_backend_health.png) | Respons endpoint health pada domain API |
| [Neon branch demo](../evaluasi/fullstack/deployment/neon_database_demo.png) | Overview branch `demo` pada proyek `apm-capstone` |
| [Login online](../evaluasi/fullstack/deployment/deployment_login.png) | Halaman akses pada domain frontend dengan kolom kode kosong |
| [Dashboard desktop](../evaluasi/fullstack/deployment/deployment_desktop.png) | Dashboard Status production pada viewport 1440 × 900, dengan tanggal operasional Hari 2 dan formulir Input Pesanan |
| [Dashboard mobile](../evaluasi/fullstack/deployment/deployment_mobile.png) | Dashboard production pada viewport Chrome 390 × 844, dengan indikator tanggal dan tombol Edit Tanggal. |
| [AI Business Advisor online](../evaluasi/fullstack/deployment/deployment_ai_business_advisor.png) | Pertanyaan dan bagian balasan terstruktur yang terlihat pada layar |

Pemeriksaan visual tidak menemukan kode akses, API key, sandi database, token, atau connection string pada kedelapan screenshot.

## 13. Keterbatasan deployment

- Vercel Hobby dan Neon Free memiliki kuota. Cold start Functions dan waktu bangun compute database dapat menambah latensi. Advisor juga bergantung pada kuota dan ketersediaan Gemini. [Batas Vercel](https://vercel.com/docs/limits)
- Pembatasan percobaan kode dan permintaan Advisor saat ini disimpan per instance backend. Instance Functions yang berbeda memiliki penghitung masing-masing.
- Logout menghapus cookie browser yang sedang digunakan. Salinan token sesi yang sudah terambil dapat tetap berlaku sampai kedaluwarsa atau kode akses diganti.
- Status `files_present` pada health check menunjukkan berkas model tersedia. Pengujian inferensi dan balasan Gemini memerlukan alur fitur masing-masing.
- Screenshot mobile mendokumentasikan satu viewport emulasi. Screenshot Advisor memperlihatkan bagian balasan yang muat pada layar.
