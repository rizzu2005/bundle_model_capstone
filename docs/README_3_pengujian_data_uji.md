# Pengujian Model dengan Data Uji yang Disisihkan

## Prosedur pengujian

Dataset dibagi menjadi:

- 1.275 data non-uji untuk seleksi dan pelatihan akhir;
- 225 data uji yang disisihkan dan dibuka satu kali pada akhir proses.

Model terpilih dilatih ulang pada seluruh data non-uji, lalu diprediksi pada
225 data uji. Data uji memuat 28 siklus rugi.

## Metrik regresi

Karena target utama adalah `profit_pct` yang bersifat kontinu, metrik utama
adalah MAE, RMSE, dan R2.

| Hari | Model | MAE | RMSE | R2 |
|---|---|---:|---:|---:|
| 1 | Linear Regression, terpisah | 7.20 | 10.22 | 0.285 |
| 2 | Random Forest, terpisah | 5.06 | 8.62 | 0.491 |
| 3 | Linear Regression, terpisah | 1.29 | 1.66 | 0.981 |

Hasil tersebut menunjukkan bahwa prediksi Hari 3 paling akurat, sedangkan Hari
1 memiliki kesalahan terbesar. Nilai R2 Hari 3 sebesar 0.981 menunjukkan bahwa
model menjelaskan sebagian besar variasi `profit_pct` pada data uji.

## Metrik risiko rugi

Status rugi digunakan untuk menilai kemampuan model memberi peringatan risiko.
Metrik yang dilaporkan adalah akurasi status, recall, precision, dan F2.

F2 dihitung dari recall dan precision dengan bobot recall lebih besar.

| Hari | Ambang peringatan | Akurasi status | Recall rugi | Precision rugi | F2 |
|---|---:|---:|---:|---:|---:|
| 1 | +6.5% | 81.3% | 89.3% | 24.5% | 58.4% |
| 2 | +5.0% | 87.1% | 82.1% | 41.8% | 68.8% |
| 3 | +0.5% | 98.7% | 100.0% | 90.3% | 97.9% |

Nilai recall tinggi menunjukkan bahwa peringatan berhasil menangkap sebagian
besar siklus rugi. Precision Hari 1 relatif rendah, sehingga peringatan masih
memiliki kemungkinan positif palsu yang lebih besar.

## Metrik tambahan

| Hari | Cakupan rentang 90% |
|---|---:|
| 1 | 88.0% |
| 2 | 84.4% |
| 3 | 89.3% |

Rentang sekitar 90% digunakan untuk menunjukkan ketidakpastian prediksi.
Cakupan Hari 1 dan Hari 3 mendekati target 90%, sedangkan Hari 2 lebih rendah.

## Kesimpulan pengujian

- Model Hari 3 memberikan hasil paling kuat pada data uji.
- Model Hari 2 memberikan keseimbangan yang lebih baik antara kesalahan
  prediksi dan deteksi risiko rugi.
- Model Hari 1 memiliki akurasi status yang cukup baik, tetapi precision
  peringatan rugi masih rendah.
- F1-score tidak dipakai sebagai metrik utama karena tugas utama adalah
  regresi. F2 dipakai untuk peringatan rugi karena recall lebih diprioritaskan.

Sumber nilai: `hasil_uji_model_terpilih.csv`, `lampiran_uji_semua_kandidat.csv`,
dan `LAPORAN_RINGKAS.txt` dalam `hasil_seleksi_final.zip`.
