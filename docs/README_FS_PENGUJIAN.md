# Pengujian dan penanganan kegagalan

Bukti visual di bawah menunjukkan keadaan antarmuka pada saat dicatat. Bukti dialog menunjukkan bahwa konfirmasi tampil. Bukti notifikasi menunjukkan hasil yang dilaporkan aplikasi setelah aksi tertentu. Pengujian presentasi responsif didokumentasikan terpisah di [Responsive Design](README_FS_RESPONSIVE.md).

Skenario regresi tanggal operasional dapat dijalankan dari [pengujian API](../tests/test_api.py). Skenario ini meliputi tanggal Hari 1, tanggal manual untuk hari berikutnya, dan perlindungan hari yang sudah ditutup. Bukti visual di bawah mendokumentasikan fitur pada versi saat gambar diambil.

| Skenario | Cakupan yang dapat diverifikasi |
|---|---|
| Pengaturan siklus dan form pesanan | Pengisian stok, modal, bobot, dan pelanggan opsional. Notifikasi penyimpanan tersedia untuk siklus dan pesanan. |
| Validasi pesanan | Bobot yang tidak tersedia pada daftar harga ditolak dan pesan ditampilkan di form. |
| Penutupan hari, siklus, dan arsip | Dialog konfirmasi dan tindakan yang tersedia terlihat. |
| Estimasi siklus dan ekspor | Tampilan Untung, Rugi, dan Impas serta berkas Excel dengan kolom Catatan berbaris. |
| Kegagalan layanan | Handler database dan model mengembalikan pesan, sedangkan Gemini memiliki respons terpisah untuk gangguan, batas permintaan, dan batas waktu. Tes otomatis menguji beberapa jalur dengan pengganti layanan. Lampiran visual belum membuktikan seluruh skenario kegagalan dari browser. |

Tes berada di [tests](../tests). Tes integrasi PostgreSQL memerlukan `APM_TEST_DATABASE_URL` untuk lingkungan pengujian terpisah. Build frontend menggunakan `npm run build`. Jalur validasi dan format respons dijelaskan pada [REST API](README_FS_REST_API.md).

## Bukti visual

### Pengujian fitur

- [Form input pesanan yang sudah diisi](../evaluasi/fullstack/pengujian/form_input_pesanan_yang_sudah_diisi.png)
![Hasil export excel](../evaluasi/fullstack/pengujian/hasil_export_excel.png)

- [Hasil prediksi rugi](../evaluasi/fullstack/pengujian/hasil_prediksi_rugi.png)
- [Hasil prediksi untung](../evaluasi/fullstack/pengujian/hasil_prediksi_untung.png)
- [Hasil prediksi Impas](../evaluasi/fullstack/pengujian/hasil_prediksi_impas.png). Pada lingkungan pengembangan lokal, kartu Estimasi Hasil Siklus menampilkan badge Impas dengan prediksi Hari 1 sebesar −0,13% (−Rp95.296).
- [Notifikasi berhasil menyimpan pengaturan siklus](../evaluasi/fullstack/pengujian/notifikasi_berhasil_menyimpan_pengaturan_siklus.png)
- [Notifikasi berhasil menyimpan pesanan](../evaluasi/fullstack/pengujian/notifikasi_berhasil_menyimpan_pesanan.png)
- [Pop up konfirmasi hapus riwayat](../evaluasi/fullstack/pengujian/pop_up_konfirmasi_hapus_riwayat.png)
- [Pop up lihat pesanan hari ini](../evaluasi/fullstack/pengujian/pop_up_lihat_pesanan_hari_ini.png)
- [Pop up selesai input hari ini](../evaluasi/fullstack/pengujian/pop_up_selesai_input_hari_ini.png)
- [Pop up tutup siklus](../evaluasi/fullstack/pengujian/pop_up_tutup_siklus.png)
- [Uji pengaturan siklus](../evaluasi/fullstack/pengujian/uji_pengaturan_siklus.png)
- [Validasi input tidak valid](../evaluasi/fullstack/pengujian/validasi_input_tidak_valid.png)

