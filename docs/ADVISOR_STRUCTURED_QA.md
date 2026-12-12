# Balasan terstruktur AI Business Advisor

## Data dan integrasi

React mengirim pertanyaan ke `POST /api/v1/chat`. Respons lama `reply`, `conversation_id`, dan `sources` tetap tersedia. Untuk pertanyaan yang membutuhkan kartu, server menambahkan `presentation` dari kontrak yang sama dengan `GET /api/v1/data`. Angka tidak diambil dari paragraf Gemini.

| Kartu | Sumber |
| --- | --- |
| Penjualan hari ini | Pesanan PostgreSQL untuk tanggal pencatatan dan hari siklus aktif yang sama dengan Dashboard Status. |
| Penjualan dan ringkasan siklus | Penjualan, pesanan, stok awal, serta modal pembelian untuk ID siklus yang dipilih. |
| Sisa stok, susut, dan mati | Saldo pembukuan untuk siklus aktif serta catatan susut dan mati. Untuk riwayat, sisa dihitung dari stok awal dikurangi penjualan dan susut/mati yang tercatat. |
| Estimasi hasil siklus | Hasil prediksi tersimpan dari alur model DS `model_hari1.joblib` sampai `model_hari3.joblib`. Uji browser memakai prediksi Hari 1. |
| Estimasi aritmetika dan rekomendasi pembelian | Ditandai belum tersedia karena kontrak saat ini tidak menyediakan hasil terverifikasi untuk kedua nilai tersebut. Tidak ditemukan model time series pembelian yang terintegrasi ke endpoint ini. |
| Rekomendasi, catatan, dan saran | Gemini melalui chatbot AE. Untuk pembelian, balasan dibatasi pada saran kualitatif dan jumlah rekomendasi tetap tidak diisi. |

## Verifikasi

- Pembacaan Neon pada saat pengujian menemukan 11 siklus selesai dan tidak ada siklus aktif. Status kosong untuk pertanyaan mengenai siklus aktif sesuai dengan data saat diperiksa.
- PostgreSQL QA terpisah dipakai untuk menguji kelima pertanyaan dalam kondisi kosong dan aktif, serta ringkasan berdasarkan nama siklus setelah siklus ditutup. Pada kondisi aktif, omzet Rp1.560.000, saldo stok, susut 2 kg, mati 1 kg, dan persentase prediksi dicocokkan dengan kontrak API.
- Playwright menguji pertanyaan bebas di HP 390 px, loading, Hapus Percakapan, dan respons error API yang disimulasikan. Permintaan balasan dalam skenario utama memakai konfigurasi Gemini yang sudah ada.
- 64 tes backend, build produksi, dan pemeriksaan diff lulus. Snapshot percakapan memakai data QA.
