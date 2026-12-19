# Integrasi AI Business Advisor

React mengirim pertanyaan ke Flask dan merender teks, tabel serta card dari respons terstruktur. Flask membatasi cakupan riwayat untuk konteks, memilih data operasional dan historis yang relevan, serta menggunakan Gemini untuk analisis dan saran. Panduan yang cocok dapat diambil langsung dari panduan aplikasi. Pertanyaan panduan yang kurang jelas dapat diklasifikasi menggunakan pilihan yang sudah tersedia.

Jalur penyimpanan menyimpan pasangan pertanyaan dan jawaban beserta presentasi JSONB dalam Neon PostgreSQL. Token acak disimpan pada profil browser dan hash-nya digunakan di backend. GET riwayat memuat halaman percakapan tanpa memanggil Gemini kembali. ID request menghindari duplikasi penyimpanan. Revisi sesi melindungi penghapusan dari penulisan ulang oleh balasan yang terlambat.

Kartu membedakan kondisi aktual, catatan historis, estimasi, dan saran. Rekomendasi pembelian bersifat kualitatif selama jumlah yang dapat dipertanggungjawabkan belum tersedia. Bukti dialog hapus menunjukkan tahap konfirmasi, dan pasangan gambar sebelum serta sesudah refresh menunjukkan pemulihan tampilan sesi. Advisor menggunakan tanggal operasional untuk analisis harian dan perbandingan antarhari. Gangguan Gemini dibedakan menjadi layanan sementara tidak tersedia, batas permintaan, batas waktu, atau kegagalan pemrosesan. Pesan pada layar memberi pengguna cara untuk mencoba kembali. Riwayat yang sudah tersimpan tetap dapat dimuat.

Rujukan [Chatbot.jsx](../src/Chatbot.jsx), [chatbot.py](../chatbot.py), [gemini_service.py](../gemini_service.py), [chat_history.py](../chat_history.py) dan [SQL penyimpanan](../migrations/005_chat_history.sql).

## Bukti visual

### Bukti analisis dan panduan

- [Analisis harian](../evaluasi/fullstack/chatbot/analisis_harian.png)
- [Analisis kerugian](../evaluasi/fullstack/chatbot/analisis_kerugian.png)
- [Analisis keseluruhan siklus](../evaluasi/fullstack/chatbot/analisis_keseluruhan_siklus.png)
![Analisis kondisi usaha](../evaluasi/fullstack/chatbot/analisis_kondisi_usaha.png)

- [Analisis tren](../evaluasi/fullstack/chatbot/analisis_tren.png)
- [Chatbot diluar topik](../evaluasi/fullstack/chatbot/chatbot_diluar_topik.png)
- [Chatbot hapus percakapan](../evaluasi/fullstack/chatbot/chatbot_hapus_percakapan.png)
- [Chatbot loading](../evaluasi/fullstack/chatbot/chatbot_loading.png)
- [Chatbot sebelum refresh](../evaluasi/fullstack/chatbot/chatbot_sebelum_refresh.png)
- [Chatbot setelah refresh](../evaluasi/fullstack/chatbot/chatbot_setelah_refresh.png)
- [Panduan edit pencatatan](../evaluasi/fullstack/chatbot/panduan_edit_pencatatan.png)
- [Panduan export excel](../evaluasi/fullstack/chatbot/panduan_export_excel.png)
- [Panduan pencatatan pesanan](../evaluasi/fullstack/chatbot/panduan_pencatatan_pesanan.png)
- [Panduan pencatatan stok](../evaluasi/fullstack/chatbot/panduan_pencatatan_stok.png)
- [Panduan pengaturan siklus](../evaluasi/fullstack/chatbot/panduan_pengaturan_siklus.png)
- [Panduan pengelolaan siklus](../evaluasi/fullstack/chatbot/panduan_pengelolaan_siklus.png)
- [Perbandingan antarhari](../evaluasi/fullstack/chatbot/perbandingan_antarhari.png)
- [Perbandingan antarsiklus](../evaluasi/fullstack/chatbot/perbandingan_antarsiklus.png)
- [Prediksi keuntungan](../evaluasi/fullstack/chatbot/prediksi_keuntungan.png)
- [Rekomendasi bisnis](../evaluasi/fullstack/chatbot/rekomendasi_bisnis.png)
- [Rekomendasi pembelian](../evaluasi/fullstack/chatbot/rekomendasi_pembelian.png)
- [Panduan riwayat prediksi](../evaluasi/fullstack/chatbot/panduan_riwayat_prediksi.png)

