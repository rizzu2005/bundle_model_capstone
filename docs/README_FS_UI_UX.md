# Perancangan dan penggunaan APM

APM dirancang untuk pemilik dan pengelola usaha ayam yang memerlukan pencatatan stok, modal, pesanan, susut, ayam mati, dan hasil siklus dalam satu alur. Dashboard menempatkan ringkasan penjualan dan stok di bagian atas, lalu form pencatatan, rekap siklus, dan grafik.

## Tanggal operasional dan status prediksi

Hari 1 mengikuti tanggal mulai pada **Pengaturan Siklus**. Untuk Hari 2 dan Hari 3, pengguna membuka **Edit Tanggal** pada hari aktif dan menyimpan tanggal dengan sekali klik. Aplikasi tidak membuka dialog tanggal saat hari berganti. Pembaruan pada satu hari tidak mengubah tanggal hari sebelumnya. Dashboard, riwayat, grafik, dan ekspor menggunakan tanggal operasional yang tersimpan.

Badge **Untung** berwarna hijau dan **Rugi** berwarna merah. **Impas** juga dapat muncul pada hasil prediksi dan digunakan sebagai filter Riwayat Prediksi. Rentang estimasi −0,5% hingga 0,5%, termasuk kedua batas, diklasifikasikan sebagai Impas.

## Perancangan

Desain awal memperlihatkan beberapa alternatif tampilan dashboard. Revisi menggunakan sidebar hijau, identitas UMKM, dan susunan halaman yang memisahkan Dashboard Status, Riwayat Prediksi, dan AI Business Advisor. Prototype Pengaturan Siklus mendemonstrasikan perpindahan dari dashboard ke dialog pengisian.

## Panduan penggunaan

1. Pada **Dashboard Status → Kelola Siklus → Edit Pengaturan Siklus**, isi tanggal mulai, stok awal dalam ekor, serta total pembelian. Periksa konversi berat dan harga beli rata-rata sebelum memilih **Simpan**.
2. Di **Input Pesanan**, isi jumlah dan berat per ekor yang tersedia pada daftar harga. Nama pelanggan opsional. Pilih **Simpan Pesanan** dan periksa **Lihat Pesanan Hari Ini**.
3. Gunakan **Pantau Stok & Siklus** untuk melihat sisa stok. Pada **Edit Pencatatan → Susut dan ayam mati**, isi total dalam kg selama hari berjalan masih terbuka.
4. Pilih **Selesai Input Hari Ini**, tinjau ringkasan, kemudian konfirmasi. Hari 1 dan 2 beralih ke hari berikutnya. Setelah Hari 3 selesai, gunakan **Tutup Siklus** dan konfirmasi. Isi stok serta pembelian baru secara manual untuk siklus berikutnya.
5. Buka **Riwayat Prediksi** dan pilih ikon mata untuk melihat ringkasan, pemesanan, pencatatan stok, atau hasil prediksi. Ikon pensil mengganti nama siklus. **Ekspor Excel** memakai filter yang aktif, sedangkan ikon unduh memakai siklus pada baris tersebut. Siklus selesai dapat diarsipkan.
6. Pada **AI Business Advisor**, gunakan contoh pertanyaan atau tulis pertanyaan sendiri. Penghapusan riwayat sesi memerlukan konfirmasi.

Rujukan implementasi [App.jsx](../src/App.jsx) dan [panduan internal chatbot](../advisor_guides.py).

## Bukti visual

- [Formulir Input Pesanan dan tanggal Hari 2 di production](../evaluasi/fullstack/deployment/deployment_desktop.png)
- [Dialog Edit Tanggal pada tablet 768 × 1024](../evaluasi/fullstack/responsive/tablet/edit_tanggal_tablet_production.png)
- [Grafik Siklus Aktif dengan tanggal pencatatan](../evaluasi/fullstack/responsive/desktop/grafik_siklus_aktif_production.png)
- [Riwayat Prediksi dengan penanda tanggal yang perlu diverifikasi](../evaluasi/fullstack/responsive/desktop/riwayat_operasional_production.png)

### Desain awal

![Figma desain awal](../evaluasi/fullstack/figma/desain_awal/figma_desain_awal.png)


### Desain revisi

- [Figma ai business advisor](../evaluasi/fullstack/figma/desain_revisi/figma_ai_business_advisor.png)
- [Figma dashboard status](../evaluasi/fullstack/figma/desain_revisi/figma_dashboard_status.png)
![Figma desain revisi](../evaluasi/fullstack/figma/desain_revisi/figma_desain_revisi.png)


### Prototype

![Figma prototype pengaturan siklus](../evaluasi/fullstack/figma/prototype/figma_prototype_pengaturan_siklus.png)


