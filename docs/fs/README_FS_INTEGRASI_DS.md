# Integrasi Data Science

Pengembangan dan pemilihan model, dataset, serta evaluasi berada pada lingkup tim Data Science dan AI Engineer. Full-Stack menghubungkan hasil pekerjaan tersebut ke alur pemesanan, prediksi siklus, dan visualisasi.

Flask menyusun bobot awal, jumlah ayam, harga beli per kg, harga jual rata-rata, penjualan kg per hari, dan hari mulai dari catatan siklus. Artefak hari 1–3 menghasilkan status, perkiraan rupiah dan persentase, serta informasi terkait yang tersedia. Input dan hasil disimpan bersama catatan prediksi. Estimasi susut Hari 2 dan 3 memakai model kehilangan dan ditampilkan terpisah dari pencatatan aktual. Model profit dan label kehilangan dilatih menggunakan data simulasi sesuai [dokumentasi model tim](../README_integrasi.md).

Grafik historis menampilkan referensi CSV sampai batas tanggal yang ditampilkan di dashboard, lalu menggunakan pencatatan aplikasi setelah batas tersebut untuk menghindari tumpang tindih. Grafik Siklus Aktif menggunakan pencatatan Neon dan menempatkan titik berdasarkan tanggal operasional. Estimasi tetap diberi keterangan tersendiri. Bukti tampilan dapat dilihat pada [grafik desktop](../evaluasi/fullstack/responsive/desktop/grafik_analisis_desktop.png), [hasil Rugi](../evaluasi/fullstack/pengujian/hasil_prediksi_rugi.png), dan [hasil Untung](../evaluasi/fullstack/pengujian/hasil_prediksi_untung.png).

Rujukan [operations.py](../operations.py), [api.py](../api.py), dan [paket dashboard tim DS](../dashboard/dash).
