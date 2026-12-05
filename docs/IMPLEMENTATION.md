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
