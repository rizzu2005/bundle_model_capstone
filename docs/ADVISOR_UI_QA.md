# Verifikasi Grafik Dashboard dan AI Business Advisor

## Cakupan perubahan

- Grafik historis menampilkan dua grafik mingguan berdampingan dan grafik stok selebar panel di bawahnya. Filter 7, 14, dan 30 hari serta siklus aktif tetap tersedia. Opsi Seluruh histori memakai dataset tim yang sama. Penanda merah mengikuti flag atau nilai stok negatif pada dataset. Tooltip menampilkan periode dan nilai setiap seri.
- Advisor menggunakan menu dan halaman yang sudah ada. Pertanyaan contoh dan input manual memakai `POST /api/v1/chat`. Ringkasan numerik menggunakan snapshot siklus aktif dari Flask. Balasan teks dirender sebagai paragraf, heading, daftar, atau tabel tanpa HTML mentah.
- Browser mengirim maksimal enam pesan sebelumnya sebagai konteks, sesuai batas API. Riwayat percakapan hidup di memori sesi halaman. Hapus Percakapan membersihkan sesi UI dan pembaruan halaman menghapus percakapan. Backend tidak menyimpan riwayat chat di PostgreSQL.
- Gemini memakai model yang dikonfigurasi tim di backend. Penanganan HTTP 429 memakai pesan khusus. System prompt dan file model tim tidak diubah.

## Hasil uji

| Pemeriksaan | Hasil |
| --- | --- |
| Backend dengan PostgreSQL QA terpisah | 63 tes lulus, termasuk chatbot, model, penyimpanan pesanan, dan pergantian siklus. |
| UI grafik | Tiga grafik terbaca dari Flask. Filter historis dan siklus aktif, tooltip melalui klik dan keyboard, serta batas panel terverifikasi. |
| Lebar browser | 1920, 1440, 1366, 1280, 768, 430, 390, dan 360 px terverifikasi tanpa overflow pada area yang diuji. Zoom diperiksa melalui viewport setara 1440, 1152, 960, dan 720 CSS px, mewakili 100%, 125%, 150%, dan 200% dari 1440 px. |
| Lima pertanyaan contoh | Semua terkirim. Empat mendapat jawaban Gemini. Pertanyaan jumlah pembelian mendapat respons pembatas dari backend karena data tidak mendukung angka rekomendasi. |
| Pertanyaan bebas | Enter mengirim pertanyaan. Satu permintaan pada percakapan panjang mendapat HTTP 502 dan pesan kesalahannya tampil. Pertanyaan bebas di percakapan baru pada tampilan HP mendapat HTTP 200 dan balasan tampil. |
| Loading, error, dan penghapusan | Indikator loading tampil dan kirim dinonaktifkan selama permintaan. Simulasi HTTP 429 menampilkan pesan yang sesuai serta mengembalikan isi input. Hapus Percakapan mengembalikan empty state. |
| Prediksi dan data operasional | Pesanan QA 40 ekor pada 0,90 kg tercatat sebagai 36 kg dengan omzet Rp1.560.000. Prediksi untuk siklus QA tersedia dan tampil sebagai prediksi. |
| Neon dan build | Health check Flask melalui Vite menunjukkan `database: ready` dan `model: files_present`. Uji pencatatan hanya dilakukan di QA. Build produksi dan pemeriksaan diff lulus. |

## Bukti visual

Paket bukti memuat `apm-grafik-1.png` hingga `apm-grafik-3.png`, `apm-advisor-awal.png`, lima gambar `apm-advisor-balasan-*.png` secara berurutan sesuai pertanyaan contoh, dan `apm-advisor-hp-balasan.png`. Screenshot percakapan menggunakan data QA terpisah.
