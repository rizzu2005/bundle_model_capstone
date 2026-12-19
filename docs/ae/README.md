# Preprocessing Data untuk Model

## Gen AI / Main Quest

| Kriteria | Status | Penjelasan |
| --- | --- | --- |
| Menerapkan tahapan preprocessing data sebelum digunakan model | Terpenuhi | Pembangunan fitur deret waktu (selisih antar hari, kumulatif, rasio terhadap modal), pembuangan kolom bocor (`susut`, `mati`, `sisa akhir`), dan scaling untuk model yang membutuhkannya. |

## Tahapan preprocessing

1. **Pembentukan fitur deret waktu**
   - Menghitung selisih nilai terhadap hari sebelumnya (`delta`).
   - Menghitung nilai kumulatif (`kum_porsi` dan fitur kumulatif lain).
   - Menghitung rasio terhadap modal (`rasio_pend_modal`) serta rasio antar hari (`rasio_hari`).

2. **Pembuangan kolom bocor**
   - Kolom `susut`, `mati`, dan `sisa akhir` tidak digunakan sebagai fitur model karena nilainya dapat mengungkap hasil atau informasi yang seharusnya belum tersedia saat prediksi dilakukan.

3. **Scaling**
   - Data dinormalisasi dengan `StandardScaler` untuk model yang membutuhkan skala fitur seragam.
   - Scaling diterapkan pada representasi sekuens dan fitur statistik sebelum proses pelatihan atau prediksi.

## Hasil

Data yang telah melewati tahapan preprocessing memiliki fitur deret waktu yang konsisten, tidak memuat kolom bocor, dan berada pada skala yang sesuai untuk model yang membutuhkan scaling. Dengan demikian, data siap digunakan untuk proses pelatihan maupun prediksi.
