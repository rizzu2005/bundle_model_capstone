# APM - Dashboard Siklus Ayam

APM membantu pemilik atau pengelola usaha ayam mencatat pembelian awal, pesanan, stok, dan hasil siklus tiga hari. Browser React/Vite memakai HTTP Fetch ke Flask. PostgreSQL menyimpan pencatatan operasional. Flask juga menjalankan paket model tim dan membaca CSV historis tim Data Science.

## Menjalankan aplikasi untuk anggota tim

Gunakan branch yang disepakati tim. Branch yang diperiksa saat menyiapkan koneksi Neon adalah `feature/fullstack-apm`. Perubahan Neon ini perlu tersedia pada branch tim sebelum anggota lain mengambilnya.

```powershell
git clone --branch feature/fullstack-apm https://github.com/rizzu2005/bundle_model_capstone.git
cd bundle_model_capstone
py -3.12 -m venv .venv
.venv/Scripts/python -m pip install -r requirements_api.txt
npm ci
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Isi `.env` lewat VS Code dengan `DATABASE_URL` untuk role aplikasi pada project Neon `apm-capstone`, branch `development`, dan database `neondb`. Ambil URL lewat jalur privat tim dan pertahankan parameter TLS dari Neon. Jika memakai Neon, anggota tim tidak perlu memasang PostgreSQL lokal atau XAMPP. Pemilihan branch, migrasi oleh maintainer, pembuatan role, pgAdmin, dan backup dijelaskan di [Panduan Neon](docs/IMPLEMENTATION.md#database-bersama-di-neon). Konfigurasi PostgreSQL lokal juga tetap didukung melalui `DATABASE_URL`.

Jalankan API pada terminal pertama lalu jalankan Vite pada terminal kedua.

```powershell
.venv/Scripts/python api.py
```

```powershell
npm.cmd run dev
```

Buka alamat yang dicetak Vite. Untuk memastikan koneksi dan skema siap, cek bahwa `database` bernilai `ready` di [health check lokal](http://127.0.0.1:8000/api/v1/health). Saat `database` bernilai `unavailable`, cek apakah `.env` sudah diisi, Flask sudah dimulai ulang, dan maintainer sudah menjalankan migrasi.

## Alur pencatatan

- Pesanan mengurangi stok aktual satu kali. Rekap penjualan dihitung dari pesanan dengan harga per ekor, sedangkan bobot tercatat dalam kilogram. Sisa stok estimasi di dashboard masih memakai asumsi paket model.
- **Lihat Pesanan Hari Ini** menampilkan pesanan siklus dan hari aktif berdasarkan tanggal Asia/Jakarta. **Input Hari Ini Selesai** mengunci hari dan memungkinkan pencatatan berikutnya. Hari yang ditutup tanpa pesanan dicatat sebagai penjualan nol. Penutupan siklus tersedia setelah hari ketiga.
- PostgreSQL menyimpan susut aktual berdasarkan berat dan kematian aktual berdasarkan berat serta ekor melalui REST API. Pengurangan stok aktual memakai jumlah yang dicatat.
- Riwayat tersedia setelah refresh. **Ekspor Excel** mengunduh riwayat sesuai filter, dan ikon unduh pada kolom **Aksi** mengunduh siklus yang dipilih. Integrasi tetap bisa meminta CSV melalui `POST /api/v1/history/export/csv` dengan JSON `{"sale_ids": [...]}` yang berisi ID penjualan dari respons dashboard.
- Grafik historis memakai `dashboard/dash/data/dataset_harian_bersih.csv` dan `pembelian_bersih.csv`. Filter menampilkan potongan 7, 14 atau 30 hari terakhir dari dataset, serta pekan yang bersesuaian dengan jumlah tersebut.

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

Grafik data riil dan transaksi PostgreSQL tetap menampilkan catatan operasional, terpisah dari
data simulasi yang dipakai untuk prediksi.

Lihat [kontrak model tim](README_integrasi.md), [skema dan API](docs/IMPLEMENTATION.md), [checklist ASAH](docs/FULLSTACK_CHECKLIST.md) dan [laporan QA](docs/FINAL_REPORT.md).
