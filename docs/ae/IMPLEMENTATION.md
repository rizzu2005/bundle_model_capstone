# Implementasi APM

```text
React/Vite → Fetch HTTP → Flask/Waitress → PostgreSQL (psycopg2)
                                       → model_siklus.py + model_hari*.joblib
                                       → CSV historis dashboard/dash/data
```

## Struktur dan ERD

`api.py` mendaftarkan rute Flask dan menangani kegagalan. `schemas.py` memvalidasi payload Pydantic. `operations.py` menyimpan pencatatan, mengagregasi pesanan, dan membentuk input model. `src/api.js` menangani permintaan dari UI. `migrations` berisi DDL dan seed daftar harga. `tests` berisi pengujian API dan PostgreSQL.

```mermaid
erDiagram
    cycles ||--o{ cycle_days : memiliki
    cycle_days ||--o{ orders : mencatat
    cycle_days ||--o{ stock_losses : mencatat
    cycle_days ||--o{ predictions : menghasilkan
    price_lists ||--o{ orders : menyediakan
    cycles o|--o| legacy_import : diteruskan
```

`cycles` menyimpan modal, tanggal mulai, bobot, dan jumlah ekor. `cycle_days` memiliki kunci `(cycle_id, day)` dan waktu penutupan. `orders` menyimpan harga transaksi per ekor. `stock_losses` menyimpan berat susut atau berat dan jumlah ayam mati. `predictions` menyimpan input, hasil, identitas file model dan waktu. `legacy_import` menyimpan cadangan lama. Nilai uang dan berat disimpan sebagai NUMERIC. Rekap pemasukan dihitung dari pesanan. Laba/rugi yang ditampilkan berasal dari model.

## Kontrak REST

Semua rute baru memakai prefiks `/api/v1`. Galat mengembalikan JSON `{"detail":"..."}`. Validasi 400, tipe konten 415, data hilang 404, konflik 409, dan layanan tidak tersedia 503. Pesanan dan susut menggunakan UUID dari pemanggil untuk retry aman.

| Metode dan rute | Data |
| --- | --- |
| GET `/health` | Status Flask, keberadaan file model, kesiapan database |
| GET `/dashboard` | Siklus aktif, daftar siklus, pesanan, rekap penjualan, susut, hari lengkap dan prediksi |
| GET `/prices` | Daftar bobot dan harga per ekor |
| GET `/analytics` | Seri harian dan mingguan historis, serta referensi pembelian |
| POST `/cycles` | `name`, `startedAt` (YYYY-MM-DD), `totalKg`, `totalBirds`, `totalCapital` |
| PATCH `/cycles/:id` | Nilai lengkap formulir Pengaturan Siklus |
| POST `/cycles/:id/orders` | `id` (UUID), `day`, `quantity`, `weight`, `customerName` (opsional) |
| POST `/cycles/:id/losses` | `id` (UUID), `day`, `kind` (`shrinkage` atau `mortality`), `weight`, `birds` |
| POST `/cycles/:id/days/complete` | `day` antara 1 dan 3 |
| POST `/cycles/:id/complete` | Penutupan siklus setelah hari ketiga |
| POST `/cycles/:id/predictions` | `day` terakhir yang dipakai untuk prediksi |

Rute lama `GET /api/health`, `GET /api/analytics`, dan `POST /api/predict` tetap tersedia. Rute prediksi lama mengikuti kontrak model tim dan tidak memerlukan ID siklus. Endpoint prediksi operasional menyimpan hasil ke database.

## Migrasi data browser

Simpan nilai asli key `apm-siklus-data-v1` dari **Application → Local Storage** pada DevTools browser lama ke file JSON privat. Setelah menjalankan migrasi skema pada database kosong, jalankan `.venv/Scripts/python import_legacy.py <path-backup.json>`. Importer menyimpan arsip asli dan meneruskan siklus aktif jika total penjualan dapat direkonsiliasi dengan pesanan. Penjualan dan prediksi historis tampil dari arsip. Cadangan dengan transaksi aktif yang ambigu perlu direkonsiliasi sebelum impor. Verifikasi jumlah catatan, berat, dan omzet sebelum menghapus salinan browser. Simpan cadangan di luar repo.

## Pengujian dan deployment

- Jalankan `.venv/Scripts/python -m unittest discover -s tests -v`. Atur `APM_TEST_DATABASE_URL` ke database uji agar tes PostgreSQL aktif. Tes membuat skema terisolasi dan menghapusnya setelah pengujian.
- Jalankan `npm run build` untuk menghasilkan `dist/`. Host `dist/` pada reverse proxy yang meneruskan `/api` ke Waitress. Semua halaman yang memuat data operasional dan seluruh rute API harus berada di balik kontrol akses organisasi dan HTTPS. Deployment adalah satu workspace UMKM.
- `DATABASE_URL` hanya dibaca backend. `API_HOST` dan `API_PORT` mengatur listener Waitress. Isi `VITE_API_BASE_URL` sebelum build dan izinkan origin yang tepat melalui `CORS_ORIGINS` jika hosting terpisah. Satu origin lebih sederhana untuk menerapkan autentikasi di proxy.
- Sediakan database khusus, jalankan `operations.py` dan cek `/api/v1/health`. Verifikasi prediksi hari 1–3 setelah deploy dan pantau memori saat tiga model sudah dimuat. Proses Flask lokal mencapai sekitar 271 MiB working set setelah tiga prediksi. Ukur juga pemakaian di lingkungan hosting dengan jumlah worker dan beban yang dituju. Kredensial, kontrol akses, dan URL publik masih perlu disiapkan bersama tim.
- Integrasi Gen AI berada di tahap lanjutan.

### Kandidat demo gratis

Cloudflare Pages dapat membangun frontend dengan `npm ci && npm run build` dan menerbitkan `dist/`. Render menyediakan Python Web Service untuk demo, dengan build `pip install -r requirements_api.txt` dan start `waitress-serve --listen=0.0.0.0:$PORT api:app`. Paket model harus tersedia bersama backend. Render Free menidurkan layanan yang tidak aktif; uji cold start dan memori di instance pilihan. Neon Free adalah kandidat PostgreSQL terpisah dengan kuota dan kondisi penghentian komputasi sesuai paket. Siapkan database, migrasi, HTTPS dan kontrol akses sebelum menghubungkan data APM ke salah satu kandidat ini. Untuk frontend dan backend terpisah, gateway juga perlu meneruskan sesi autentikasi dengan konfigurasi origin yang sesuai. [Cloudflare Pages limits](https://developers.cloudflare.com/pages/platform/limits/) · [Render Free](https://render.com/docs/free) · [Neon plans](https://neon.com/docs/introduction/plans)

Untuk analisis transaksi terbaru, pilih **Siklus aktif** pada filter grafik. Data volume penjualan, omzet, stok aktual dan penyesuaian dihitung dari transaksi PostgreSQL.

### Data aktual, prediksi, dan bisnis

`GET /api/v1/data` memberikan snapshot JSON dalam tiga kelompok. Dashboard React tetap memakai `GET /api/v1/dashboard` dan `GET /api/v1/prices`.

| Kelompok | Pemetaan data |
| --- | --- |
| `actual` | Rekap penjualan dan omzet dari pesanan. `current_stock` adalah stok buku siklus aktif setelah penjualan dan kehilangan yang tercatat. `stock_losses` berisi data susut/kematian aktual. Pengeluaran operasional belum dicatat secara terpisah dan dikembalikan sebagai `null`. |
| `predictions` | Estimasi hasil seluruh siklus. `target_period` menunjukkan hari 1–3, sedangkan `input_through_day` menunjukkan batas data yang dipakai. `created_at`, `model_artifact` dan `inputs` berasal dari riwayat PostgreSQL. Metadata arsip yang tidak tersedia dan versi model yang belum tercatat dikembalikan sebagai `null`. |
| `business` | Informasi siklus, stok awal, modal pembelian, harga beli per kg dan daftar harga jual per ekor. |

`0` pada rekap penjualan berarti hari tercatat tanpa penjualan. Harga rata-rata per kg bernilai `null` jika volume penjualan nol. Hari yang belum diisi bernilai `null` dalam input model. Susut atau kematian pada `predictions` adalah estimasi model. File `parameter_data.json` tetap berfungsi sebagai parameter estimasi model dan bukan sumber transaksi.

Field operasional dashboard lama `sales[].revenue`, `orders[].pricePerBird`, `predictions[].profit_rp`, dan `cycle.totalCapital` masing-masing sepadan dengan `actual.sales[].revenue_rp`, `actual.orders[].price_rp_per_bird`, `predictions[].estimated_profit_rp`, dan `business.cycles[].purchase_capital_rp` pada kontrak baru.

## Database bersama di Neon

### Pilih branch dan masukkan koneksi

1. Di [Neon Console](https://console.neon.tech/), masuk dengan akun tim dan buka project `apm-capstone` di **AWS Asia Pacific (Singapore)**. Proyek ini menggunakan paket **Free**. [Region Neon](https://neon.com/docs/introduction/regions)
2. Dari **Connect**, pilih branch **development** dan database **neondb**. Periksa pilihan branch setiap kali mengambil URL. Maintainer menyalin URL **direct** untuk migrasi dan backup. Untuk Flask, salin URL dengan pooling jika memakai role aplikasi biasa. Host pooled lazimnya mengandung `-pooler`. Pertahankan `sslmode=require` atau mode TLS yang lebih ketat dan parameter tambahan dari Console. [Panduan pooling Neon](https://neon.com/docs/connect/connection-pooling)
3. Salin `.env.example` ke `.env` jika file belum ada. Tempel URL langsung melalui VS Code. Anggota tim biasa hanya memerlukan `DATABASE_URL`. Nilai pada environment terminal yang sudah diekspor memiliki prioritas atas `.env`; gunakan terminal baru setelah beralih dari PostgreSQL lokal agar URL pengujian lama tidak terpakai.

```dotenv
DATABASE_URL=postgresql://APP_ROLE:PASSWORD@POOLED_HOST/neondb?sslmode=require
DATABASE_MIGRATION_URL=postgresql://OWNER_ROLE:PASSWORD@DIRECT_HOST/neondb?sslmode=require
```

Nama dan URL di atas hanya contoh. Role dan kata sandi pemilik disimpan oleh maintainer selama migrasi. URL database tidak diletakkan pada variabel frontend `VITE_*`.

### Migrasi dan hak akses

Sebagai maintainer, jalankan `.venv/Scripts/python operations.py` dengan URL direct pada `DATABASE_MIGRATION_URL`. Aplikasi memakai `DATABASE_URL` saat melayani permintaan. Untuk PostgreSQL lokal atau satu URL direct, `DATABASE_MIGRATION_URL` boleh kosong. Migration 001–004 berjalan berurutan dalam satu transaksi. Script dapat dijalankan ulang dan seed daftar harga mengisi bobot yang belum ada.

Setelah migrasi, jalankan SQL berikut pada branch development sebagai pemilik database. Gunakan koneksi direct dan simpan kredensial role aplikasi di pengelola rahasia tim.

```sql
CREATE ROLE apm_app LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
GRANT CONNECT ON DATABASE neondb TO apm_app;
GRANT USAGE ON SCHEMA public TO apm_app;
GRANT SELECT ON public.price_lists, public.legacy_import, public.stock_losses_effective TO apm_app;
GRANT SELECT, INSERT ON public.orders, public.stock_losses TO apm_app;
GRANT SELECT, INSERT, UPDATE ON
    public.cycles, public.cycle_days, public.predictions, public.stock_loss_day_totals TO apm_app;
GRANT USAGE ON SEQUENCE public.cycles_id_seq, public.predictions_id_seq TO apm_app;
```

Set password role lewat alat admin yang digunakan tim, misalnya `\password apm_app` pada sesi `psql` yang sudah login sebagai pemilik. Untuk kolaborasi, distribusikan URL role dalam kanal privat tim atau gunakan role terpisah per anggota dengan hak runtime yang setara. Ulangi grants terkait jika migrasi berikutnya membuat objek baru. Pencatatan aplikasi memakai transaksi per operasi dan menutup koneksi setelahnya. Koneksi Neon memberi waktu awal 12 detik jika URL tidak menentukan timeout. Ketika compute habis idle, permintaan berikutnya membuka koneksi baru.

### pgAdmin dan backup

Di pgAdmin gunakan **Servers → Register → Server**. Isi host **direct**, port dari URL (biasanya `5432`), maintenance database `neondb`, serta username dan password sesuai role. Pilih SSL mode **Require** atau mode verifikasi sertifikat yang disiapkan tim. Gunakan pohon **Databases → neondb → Schemas → public → Tables**. Untuk mengecek cakupan TLS dan schema lewat Query Tool:

```sql
SELECT current_database(), current_setting('neon.branch_id', true) AS branch_id,
       (SELECT ssl FROM pg_stat_ssl WHERE pid = pg_backend_pid()) AS tls;
SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;
SELECT count(*) FROM public.price_lists;
```

Buat backup dari endpoint direct. Di pgAdmin gunakan **Backup → Custom**. Untuk `pg_dump`, gunakan klien yang versinya sama atau lebih baru dari versi PostgreSQL di server dan simpan file di lokasi privat di luar repositori, misalnya:

```powershell
pg_dump --host "<DIRECT_HOST>" --port 5432 --username "<BACKUP_ROLE>" --dbname neondb --format=custom --file "<PRIVATE_FOLDER>/apm-dev.dump" --password
pg_restore --list "<PRIVATE_FOLDER>/apm-dev.dump"
```

Gunakan `PGSSLMODE=require` pada sesi klien CLI untuk Neon. Password diminta secara interaktif. Uji restore ke database atau branch development kosong. Jangan gunakan opsi `--clean` untuk database yang sudah dipakai. [Backup dan batas koneksi pooled](https://neon.com/docs/connect/connection-pooling)

### Cakupan data dan verifikasi tim

- Migrasi memasang Price List dari sumber proyek. Pada audit, data lokal berisi empat siklus berlabel QA dan tiga siklus dengan asal data belum dikonfirmasi. Simpan cadangan lokal secara privat. Perlakukan pemindahan transaksi sebagai langkah terpisah yang menunggu klasifikasi dan persetujuan. Untuk development Neon, gunakan data sintetis baru.
- Setelah migrasi, cek `/api/v1/health` dan query TLS di atas. Uji pembuatan siklus, pesanan, susut, tutup hari, prediksi, filter, CSV, serta refresh. Catat ID pesanan uji dan jumlah baris, restart Flask, lalu cek ID yang sama.
- Pada perangkat kedua, jalankan Flask dengan URL Neon development yang sama dan lihat ID atau nama pesanan sintetis yang dibuat perangkat pertama. Catat hasil kedua perangkat. Untuk uji idle, biarkan compute development idle sesuai batas paket, lalu ulangi health check dan pembacaan ID tadi.
- Pisahkan development dari production sebelum APM memakai data nyata. Tetapkan backup berkala, akses aplikasi per pengguna dan siapa yang boleh mengelola data pelanggan. Jangan gunakan kredensial owner produksi sebagai URL anggota tim.
- Per 5 Desember 2026, Neon Free mencantumkan **1 GB penyimpanan, 100 CU-hours per proyek per bulan, dan 5 GB transfer publik per proyek per bulan**. Compute tidur setelah sekitar lima menit idle, dan riwayat pemulihan instan terbatas. Pantau penggunaan sebelum membuka akses yang lebih luas. [Neon Free Plan](https://neon.com/docs/introduction/plans#what-are-the-limits-and-quotas-for-the-free-plan)
