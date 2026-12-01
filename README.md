# APM — Dashboard Siklus Ayam

Dashboard pencatatan penjualan ayam dan estimasi hasil siklus menggunakan model dari paket ini. Asisten AI sengaja tidak disertakan. Catatan disimpan di `localStorage` browser yang digunakan; model berjalan melalui API Python lokal.

## Menjalankan aplikasi

Gunakan Python 3.12 (versi pustaka harus sesuai dengan model) dan Node.js:

1. Pasang dependensi model dan API:
   ```powershell
   py -3.12 -m pip install -r requirements_api.txt
   ```
2. Pasang dependensi UI:
   ```powershell
   npm install
   ```
3. Jalankan API model di terminal pertama:
   ```powershell
   py -3.12 api.py
   ```
4. Jalankan UI Vite di terminal kedua:
   ```powershell
   npm run dev
   ```
5. Buka URL lokal yang dicetak Vite.

Jalankan `npm run build` untuk membuat UI produksi di `dist/`. API Python dijalankan terpisah dari UI.

## Alur pencatatan

- Bagian **Pencatatan Hari Ini** menyediakan aksi untuk mengatur stok awal, menambah pesanan, serta mencatat susut dan ayam mati. Pesanan hari ini dapat dilihat kembali dari bilah aksi bawah.
- **Price List** menampilkan harga jual per ekor untuk bobot 0,6–1 kg. Form **Input Pesanan** di dashboard menerima jumlah ayam, berat rata-rata per ekor, dan nama pelanggan opsional; estimasi berat serta harga dihitung otomatis dari daftar.
- **Grafik & Analisis Siklus** membaca data historis dari `dashboard/dash/data/dataset_harian_bersih.csv` dan `pembelian_bersih.csv` melalui `/api/analytics`.
- Atur nama, tanggal, bobot ayam awal, dan harga beli melalui **Pengaturan Siklus**.
- Pesanan yang disimpan dari dashboard memperbarui stok, omzet, dan estimasi hasil siklus. Catatan pesanan, susut, dan mati tersimpan di browser.
- Setelah pencatatan, aplikasi meminta model hari yang sesuai untuk memperbarui estimasi. Ekspor catatan ke CSV tersedia di halaman riwayat.
- **Mulai Siklus Baru** mengosongkan catatan siklus aktif, tetapi catatan lama tetap ada di browser dan bisa dilihat pada riwayat.

## Catatan model

Model dilatih dengan data dummy/simulasi. Akurasi dan hasil prediksi tidak menjamin hasil aktual usaha. Prediksi hanya tersedia jika API Python aktif dan dependensi pada `requirements_model.txt` terpasang. XGBoost dipatok ke 2.1.4 karena model hari pertama memakai format serialisasi yang tidak dapat dibaca oleh XGBoost 3.4.1.
