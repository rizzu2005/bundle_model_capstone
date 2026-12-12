# Analisis AI Business Advisor

Sebelumnya, AI Business Advisor menyediakan lima contoh pertanyaan dan dapat menjawab pertanyaan tentang pencatatan usaha. Balasan belum menyediakan tampilan terstruktur untuk membandingkan hari, tanggal, dan siklus.

## Kemampuan analisis

- Analisis Hari 1–3 dan ringkasan siklus menggunakan pencatatan pada siklus yang dipilih. Siklus berjalan ditandai sebagai sementara.
- Analisis hari ini, kemarin, minggu ini, dan tanggal eksplisit menggunakan tanggal pencatatan dengan acuan Asia/Jakarta.
- Perbandingan antarhari dan antarsiklus menampilkan selisih aktual. Persentase perubahan tidak dihitung ketika nilai pembanding nol. Hari tanpa pencatatan ditandai sebagai belum tercatat.
- Tren operasional dan tren bulanan dari dataset DS disajikan terpisah. Estimasi ML ditampilkan sesuai siklus dan cakupan hari dari prediksi yang tersimpan.
- Pertanyaan lanjutan dapat meneruskan atau mengganti cakupan hari dan siklus. Hapus Percakapan mengosongkan riwayat dan konteks sesi.
- Saran operasional menggunakan data yang tersedia. Stok historis membutuhkan catatan yang memadai. Model yang tersedia tidak menghasilkan rekomendasi jumlah pembelian atau penjelasan faktor penyebab prediksi.

## Endpoint dan sumber data

`POST /api/v1/chat` tetap menerima pesan, ID percakapan, dan riwayat dengan format yang sama. Balasan terstruktur dibangun dari kontrak operasional yang juga digunakan `GET /api/v1/data`. Sumbernya mencakup pesanan, hari siklus, stok, susut, dan hasil prediksi tersimpan dari PostgreSQL. Tren bulanan menggunakan dataset historis tim DS. Integrasi tim AE tetap menggunakan layanan Gemini yang sudah ada untuk menyusun penjelasan dan saran.

## File pengembangan

- `advisor_analysis.py` dan `advisor_presentation.py` menentukan cakupan pertanyaan dan menyiapkan data terverifikasi untuk kartu.
- `chatbot.py` meneruskan cakupan dan data kepada layanan Gemini serta mengembalikan balasan terstruktur.
- `chatbot_datasets.py` menyiapkan tren historis bulanan dari sumber yang sudah tersedia.
- `src/Chatbot.jsx` menggunakan komponen kartu yang sama untuk hasil analisis.
- `tests/test_advisor_analysis.py` dan `tests/test_chatbot.py` memeriksa pemilihan cakupan, angka, serta kompatibilitas percakapan.

## Verifikasi browser

Pengujian memakai PostgreSQL lokal yang terpisah dan Gemini dengan data pengujian. Angka penjualan harian, pendapatan berdasarkan tanggal, selisih perbandingan, dan nominal estimasi diperiksa terhadap kontrak API dan output model yang tersimpan. Tangkapan layar mencakup analisis harian, tanggal, siklus, kedua jenis perbandingan, tren, rekomendasi, dan hari yang belum tercatat. Verifikasi ini memakai alur PostgreSQL aplikasi pada database pengujian. Kesesuaian setiap angka dengan data operasional Neon belum diverifikasi.

Seluruh 68 tes backend lulus dengan PostgreSQL pengujian. Build produksi frontend dan `git diff --check` juga lulus. Kelima contoh pertanyaan berhasil setelah pengujian ulang. Beberapa permintaan awal mengalami HTTP 503 dari Gemini dan aplikasi menampilkan pesan kegagalan.
