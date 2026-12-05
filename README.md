# APM - Dashboard Siklus Ayam

APM membantu pemilik atau pengelola usaha ayam mencatat pembelian awal, pesanan, stok, dan hasil siklus tiga hari. Browser React/Vite memakai HTTP Fetch ke Flask. PostgreSQL menyimpan pencatatan operasional. Flask juga menjalankan paket model tim dan membaca CSV historis tim Data Science.

## Menjalankan secara lokal

Gunakan Python 3.12, Node.js dan PostgreSQL. Buat database khusus aplikasi, salin `.env.example` menjadi `.env`, lalu isi `DATABASE_URL` secara lokal. Jangan sertakan kredensial pada konfigurasi Vite.

```powershell
python -m venv .venv
.venv/Scripts/python -m pip install -r requirements_api.txt
.venv/Scripts/python operations.py
.venv/Scripts/python api.py
```

Di terminal kedua, jalankan `npm ci` lalu `npm run dev`. Vite memproksi `/api` ke `127.0.0.1:8000`. Buka URL lokal yang dicetak Vite. Database kosong menampilkan siklus yang belum diatur. Buat siklus lewat **Kelola Siklus**, isi data pembelian, dan mulai catat pesanan.

## Alur pencatatan

- Pesanan mengurangi stok aktual satu kali. Rekap penjualan dihitung dari pesanan dengan harga per ekor, sedangkan bobot tercatat dalam kilogram. Sisa stok estimasi di dashboard masih memakai asumsi paket model.
- **Lihat Pesanan Hari Ini** menampilkan pesanan siklus dan hari aktif berdasarkan tanggal Asia/Jakarta. **Input Hari Ini Selesai** mengunci hari dan memungkinkan pencatatan berikutnya. Hari yang ditutup tanpa pesanan dicatat sebagai penjualan nol. Penutupan siklus tersedia setelah hari ketiga.
- PostgreSQL menyimpan susut aktual berdasarkan berat dan kematian aktual berdasarkan berat serta ekor melalui REST API. Pengurangan stok aktual memakai jumlah yang dicatat.
- Riwayat tersedia setelah refresh. Riwayat dapat difilter serta diekspor ke CSV.
- Grafik historis memakai `dashboard/dash/data/dataset_harian_bersih.csv` dan `pembelian_bersih.csv`. Filter menampilkan potongan 7, 14 atau 30 hari terakhir dari dataset, serta pekan yang bersesuaian dengan jumlah tersebut.

## Model

Model dilatih dari data simulasi. Hasilnya merupakan estimasi dan akurasinya pada data operasional belum diketahui. Hari yang belum diisi dikirim sebagai `null`. Flask mengambil input prediksi operasional dari data transaksi yang tersimpan. Versi pustaka tim dipertahankan. XGBoost 2.1.4 diperlukan untuk membaca model hari pertama.

Lihat [kontrak model tim](README_integrasi.md), [skema dan API](docs/IMPLEMENTATION.md), [checklist ASAH](docs/FULLSTACK_CHECKLIST.md) dan [laporan QA](docs/FINAL_REPORT.md).
