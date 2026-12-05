# Progres APM

- Audit awal menemukan API Python berbasis http.server, penyimpanan localStorage, tiga artefak model dan dashboard Data Science yang sudah tersedia.
- Akses Figma MCP ditolak untuk akun yang terhubung. Pengerjaan dilanjutkan pada backend, database, dan integrasi alur lama.

- Flask kini melayani data operasional, prediksi, dan grafik historis. Migrasi PostgreSQL dan importer cadangan browser ditambahkan.
- Build Vite berhasil dan enam tes API/PostgreSQL lulus. Importer diuji dengan cadangan contoh yang dibuat untuk pengujian. Database uji menggunakan PostgreSQL 16 lokal.
- Browser Edge menjalankan alur satu siklus penuh. Perbandingan visual dengan revisi Figma menunggu akses file.

## Revisi responsif Dashboard dan Riwayat

- Layout desktop merujuk pada prototype Figma revisi ketua yang sudah diperiksa di Chrome. Pemeriksaan ulang lewat Figma MCP masih ditolak, sehingga nilai layer dan token desain belum bisa diverifikasi langsung.
- Riwayat menata ulang filter sesuai lebar area. Teks **Semua Status** mempunyai ruang tersendiri dari ikon dan panah. Tabel memuat delapan kolom, menyediakan gulir horizontal pada panel tabel, dan menampilkan petunjuk geser pada layar sempit. Detail berpindah ke bawah tabel saat ruang untuk dua panel tidak cukup.
- Dashboard dan komponen bersama menyesuaikan lebar kartu, legenda grafik, sidebar, tombol footer dan modal. Perubahan kode ada di `src/App.jsx` dan `src/styles.css`.
- Playwright dengan Edge memeriksa Dashboard dan Riwayat pada 1920×1080, 1440×900, 1366×768, 1280×720, 1024×768, 768×1024, 430×932, 390×844, dan 360×800. Fixture mencakup nama siklus panjang, nilai rupiah besar, data pesanan, kehilangan stok, dan prediksi. Pemeriksaan mencakup overflow halaman, keterbacaan filter status, keterjangkauan kolom Aksi, tab detail, pencarian, filter tanggal, CSV dan dialog.
- Zoom 80%, 90%, 100%, 110%, 125%, 150%, 175%, dan 200% disimulasikan melalui Chromium DevTools Protocol. Pengujian membagi viewport referensi 1440×900 dengan faktor zoom dan memverifikasi ukuran CSS serta device pixel ratio. Pengaturan zoom dari menu browser tidak diuji secara langsung. Semua skenario browser tersebut dan `npm run build` lulus. Pengujian UI memakai data sintetis sehingga data PostgreSQL tidak diubah.

### Bukti visual

| Kondisi | Screenshot |
| --- | --- |
| Riwayat 1440×900 | [Sebelum](screenshots/responsive/sebelum-riwayat-1440.png) · [Sesudah](screenshots/responsive/sesudah-riwayat-1440.png) |
| Riwayat dengan simulasi zoom 150% | [Sesudah](screenshots/responsive/sesudah-riwayat-150-zoom.png) |
| Riwayat dengan simulasi zoom 200% | [Sesudah](screenshots/responsive/sesudah-riwayat-200-zoom.png) |
| Ponsel 390×844 | [Riwayat](screenshots/responsive/sesudah-riwayat-390.png) · [Dashboard](screenshots/responsive/sesudah-dashboard-390.png) |

## Perbaikan Simpan Pesanan

- Penyebab direproduksi di browser. `saveOrder` memanggil `openCycleSettings` saat dashboard belum menerima siklus aktif, sehingga klik Simpan Pesanan langsung membuka modal alih-alih menjelaskan kebutuhan stok awal. Pada kondisi ini tidak ada HTTP POST.
- `src/App.jsx` memisahkan penyimpanan pesanan dari pembukaan modal, memvalidasi konfigurasi siklus, kuantitas, berat, Price List dan sisa stok, serta menampilkan galat di dekat formulir. Data isian dipertahankan saat stok awal belum disiapkan atau permintaan gagal. Penyimpanan memakai satu permintaan aktif dan memakai kembali UUID yang sama untuk retry payload identik. Setelah sukses, data dashboard diambil dari respons dan formulir dikosongkan. `src/styles.css` menata pesan validasi agar dapat terbaca di form yang ada.
- `POST /api/v1/cycles/:id/orders` tetap memakai validasi Flask dan transaksi PostgreSQL. Backend memastikan hari aktif, tarif dari Price List dan batas stok berat serta ekor. Penolakan saat transaksi gagal tetap dilaporkan sebagai HTTP 503. Hari aktif tidak berubah saat menyimpan pesanan.
- Bukti pada database QA terpisah `apm_order_qa_9ff3dbdf`. Pesanan 40 ekor dengan bobot 0,90 kg untuk pelanggan sintetis `key` menerima HTTP 201, tersimpan sebagai 36 kg dan Rp1.560.000, serta muncul pada modal Pesanan Hari Ini tanpa refresh. Dashboard menunjukkan sisa 60 ekor dan 36% stok terjual. Grafik Siklus Aktif dan hasil prediksi juga terisi.
- Uji akhir menggunakan Edge, Flask, dan PostgreSQL lokal. Pembacaan SQL menunjukkan 6 pesanan, 48 ekor, 42,050 kg terjual dan omzet Rp1.823.000. Sisa stok 52 ekor dan 57,950 kg. Hari 1 bertahan selama seluruh penyimpanan. Kondisi setelah refresh dan modal daftar pesanan diverifikasi. Percobaan pada siklus yang sudah ditutup mendapat HTTP 409.
- Uji lain mencakup isian kosong, jumlah pecahan, bobot di luar Price List, stok tidak cukup, nama opsional, beberapa pesanan berurutan, klik ganda, rollback PostgreSQL melalui constraint uji khusus, dan respons jaringan yang terputus setelah commit. Retry terakhir menerima HTTP 200 dengan UUID yang sama serta jumlah baris dan stok yang konsisten. Data operasional tidak disentuh.
- Figma MCP masih menolak akses ke file, sehingga verifikasi alur memakai prototype yang sebelumnya sudah diperiksa di Chrome dan tidak mencakup pembacaan layer terbaru melalui MCP.

Bukti browser dengan data sintetis: [Form saat stok awal belum diatur](screenshots/order-qa/01-stok-awal.png) · [Pesanan tersimpan](screenshots/order-qa/02-pesanan-tersimpan.png) · [Isian bertahan saat database menolak transaksi](screenshots/order-qa/03-gagal-database.png).

## Migrasi Neon

- Branch `feature/fullstack-apm` diperiksa. `.env` lokal terhubung ke `neondb` pada project Neon `apm-capstone`. Pemeriksaan pola kredensial pada file teks terlacak tidak menemukan kandidat credential database aktif.
- Backup PostgreSQL uji tersimpan privat pada `.venv/apm-backups/apm-local-20261205-193519.dump`. Katalog `pg_restore` memuat delapan entri data tabel. Audit lokal menemukan 7 siklus, 15 pesanan dan 26 prediksi. Empat siklus berlabel QA dan tiga lainnya belum diklasifikasikan. Data operasional tidak dipindahkan.
- Bootstrap Neon memakai migration 001–004. Pengujian memakai database PostgreSQL 16 terpisah. Daftar harga hasil seed sama persis dengan 9 harga pada database lokal. Dua kali migrasi berhasil. 15 tes Python lulus. Smoke test HTTP membuktikan transaksi 40 ekor/36 kg bernilai Rp1.560.000, retry tidak menggandakan transaksi, susut memperbarui stok, prediksi tersimpan, dan pesanan tetap terbaca setelah Flask dimulai ulang. Build Vite berhasil.
- Migrasi 001–004 berhasil pada endpoint direct. Endpoint pooled Flask dan direct memakai TLS 1.3 serta melaporkan ID branch yang sama. Delapan tabel dan sembilan harga terverifikasi. Satu siklus sintetis selesai dengan pesanan, stok, susut, prediksi, dan riwayat terverifikasi. Filter riwayat, ekspor CSV, dan refresh lulus setelah restart Flask. Build Vite lulus. Uji dua perangkat belum dijalankan. Lihat [Panduan Neon](IMPLEMENTATION.md#database-bersama-di-neon).
