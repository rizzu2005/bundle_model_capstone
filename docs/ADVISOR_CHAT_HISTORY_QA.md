# Riwayat percakapan AI Business Advisor

Sebelumnya React menyimpan pesan dan ID percakapan di memori. Refresh atau menutup browser membuang state tersebut. API chatbot menerima riwayat dari frontend untuk menjawab pertanyaan lanjutan, tetapi tidak menyimpan pesan.

## Mekanisme penyimpanan

- Migration `005_chat_history.sql` menambah `chat_sessions` dan `chat_turns`. Setiap giliran menyimpan pertanyaan, balasan, structured response JSONB, urutan, dan waktu. ID pesan dan role diturunkan dari nomor giliran. Metadata siklus dan hari disertakan dalam structured response jika relevan.
- Browser menyimpan token acak 256-bit di LocalStorage. Backend menyimpan hash token dan menggunakannya untuk membatasi akses setiap sesi. Riwayat tersedia pada profil browser dan origin aplikasi yang sama. Jika penyimpanan browser dibersihkan, profil tersebut kehilangan akses ke riwayatnya.
- `GET /api/v1/chat/history` memuat 20 giliran terbaru dan menyediakan akses ke halaman yang lebih lama. Kartu dirender dari data yang tersimpan saat balasan dibuat, tanpa memanggil Gemini.
- `POST /api/v1/chat` menyimpan pasangan pertanyaan dan balasan secara atomik. ID permintaan menghindari duplikasi saat permintaan yang sama dicoba lagi. Riwayat terbaru diambil dari sesi yang sama dan tetap mengikuti batas konteks layanan Gemini.
- `DELETE /api/v1/chat/history` menghapus giliran sesi tersebut dan menaikkan revisi dalam satu transaksi. Balasan yang membawa revisi sebelum penghapusan tidak dapat disimpan kembali.

## File yang diubah

- `chat_history.py` dan `migrations/005_chat_history.sql` untuk penyimpanan, pemuatan bertahap, deduplikasi, dan penghapusan.
- `chatbot.py` dan `api.py` untuk integrasi endpoint dan header sesi.
- `advisor_analysis.py` dan `advisor_presentation.py` untuk metadata siklus dan hari pada kartu.
- `src/Chatbot.jsx` dan `src/api.js` untuk memuat, mengirim, dan menghapus percakapan melalui API.
- `tests/test_api.py` untuk regresi PostgreSQL.

## Hasil verifikasi

Migration diterapkan pada Neon `neondb` yang dikonfigurasi di proyek. Kedua tabel dapat diakses dengan hak baca dan tulis dari koneksi aplikasi. Permintaan baca riwayat melalui Flask ke Neon berhasil dengan HTTP 200. Pengujian penyimpanan dan penghapusan pesan menggunakan PostgreSQL lokal yang terpisah dari data UMKM. Data uji tidak dimasukkan ke Neon operasional.

Browser Edge dan Gemini berhasil menguji pemulihan kartu setelah refresh, navigasi melalui Dashboard Status dan Riwayat Prediksi, penutupan dan pembukaan browser, restart Flask dan Vite, konteks pertanyaan lanjutan, pergantian siklus, pemisahan sesi, batal hapus, hapus terkonfirmasi, refresh setelah hapus, dan percakapan baru. Tangkapan layar kartu sebelum dan sesudah refresh memiliki hash SHA-256 yang sama.

Tes PostgreSQL memverifikasi bahwa pergantian siklus mempertahankan riwayat, pengiriman ulang tidak menggandakan pesan, pesan lama dapat dimuat bertahap, input yang menyerupai kredensial ditolak, dan permintaan tertunda gagal menulis setelah riwayat dihapus.

Percakapan dari sebelum perubahan hanya berada di memori React. Percakapan yang sudah hilang sebelum fitur ini dipasang tidak dapat dipulihkan.

## Perbaikan pemuatan di localhost

Flask lama di port 8000 mengembalikan HTTP 404 pada rute riwayat. Proxy Vite di port 5173 meneruskan status yang sama. Setelah Flask dimuat ulang, rute tersebut mengembalikan HTTP 200. Kedua tabel riwayat sudah tersedia di Neon development, sehingga migration ulang tidak diperlukan.

Ketika pemuatan gagal, pengguna masih dapat mengetik draf, mencoba memuat ulang, atau memilih contoh pertanyaan. Jika pengguna mencoba mengirim, aplikasi memulihkan riwayat terlebih dahulu dan hanya mengirim setelah versi sesi dikonfirmasi. Jika pemulihan gagal lagi, draf dan riwayat yang sudah ada dipertahankan.

Edge di localhost menerima HTTP 200, menampilkan kondisi kosong, dan mengaktifkan lima contoh serta input. Pemeriksaan Console hanya menemukan HTTP 404 untuk `favicon.ico`, di luar alur riwayat. Pada skema QA terisolasi di Neon development, pengujian Edge menyimulasikan satu kegagalan baca sementara. Klik Contoh Pertanyaan memulihkan riwayat dan mendapatkan balasan Gemini. Refresh, pertanyaan lanjutan, konfirmasi hapus, dan pengiriman baru berhasil. Pemeriksaan SQL langsung setelah penghapusan dan pengiriman baru menemukan tepat satu giliran dengan kartu JSONB. Build produksi berhasil.
