# Pemeriksaan dan Penanganan Ketidakseimbangan Kelas

## Pemeriksaan jumlah data

Dataset `Dummy_Siklus` berisi 1.500 siklus. Pemeriksaan kolom `status`
menunjukkan jumlah kelas berikut:

| Kelas | Jumlah | Persentase |
|---|---:|---:|
| Untung | 1.307 | 87.13% |
| Rugi | 189 | 12.60% |
| Impas | 4 | 0.27% |
| **Total** | **1.500** | **100%** |

Dataset tidak seimbang. Kelas `Untung` jauh lebih dominan, sedangkan `Impas`
hanya memiliki empat data.

## Cara penanganan

Tugas utama notebook adalah regresi `profit_pct`, bukan klasifikasi tiga kelas.
Kolom `status` dipakai untuk menilai risiko rugi dan status akhir. Karena itu,
penanganan ketidakseimbangan dilakukan dengan cara berikut:

1. **Stratified split berbasis kelas rugi**
   - Label sementara `y_rugi` dibuat sebagai `status == "Rugi"`.
   - Pembagian train, validation, dan test memakai `stratify=y_rugi`.
   - Tujuan pembagian ini adalah menjaga proporsi kelas rugi dan non-rugi pada
     setiap subset.

2. **Pengelompokan kelas minoritas untuk pembagian**
   - `Impas` digabung ke kelompok non-rugi pada proses stratifikasi.
   - Penggabungan ini diperlukan karena jumlah `Impas` terlalu sedikit untuk
     dijadikan kelas terpisah pada pembagian data.

3. **Ambang peringatan yang disetel**
   - Peringatan risiko rugi tidak hanya memakai status hasil prediksi.
   - Ambang disetel pada data non-uji dengan metrik F2, sehingga recall rugi
     lebih diprioritaskan daripada precision.

4. **Tidak memakai SMOTE atau oversampling**
   - Data sintetis dapat mengubah hubungan fisik antara penjualan, modal,
     harga, dan `profit_pct`.
   - Karena target utama adalah regresi kontinu, penambahan sampel sintetis
     berisiko menghasilkan nilai keuntungan yang tidak realistis.

## Pemeriksaan subset uji

Data uji berjumlah 225 siklus dan dibuka satu kali pada akhir proses. Data uji
memuat 28 kelas rugi dan 197 kelas non-rugi. Proporsi rugi pada data uji adalah
sekitar 12.44%, mendekati proporsi rugi pada seluruh dataset yaitu 12.60%.

## Kesimpulan

Ketidakseimbangan ditangani melalui stratifikasi berbasis rugi/non-rugi dan
penyetelan ambang peringatan berbasis F2. Pendekatan ini menjaga pembagian data
tetap representatif tanpa membuat sampel sintetis untuk target regresi.
