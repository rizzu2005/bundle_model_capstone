# Paket Model Siklus 3 Hari — Angga Putra Mandiri

Isi paket:
- model_hari1.joblib, model_hari2.joblib, model_hari3.joblib : model terbaik tiap hari
- model_siklus.py        : fungsi predict_cycle(...) untuk dashboard
- parameter_data.json    : parameter hasil belajar dari data (bobot/ekor, laju susut, rentang data)
- requirements_model.txt : versi library saat model dibuat (samakan agar tidak muncul warning versi)
- evaluasi/              : seluruh tabel (CSV + Excel) dan grafik evaluasi

## Cara pakai
```python
import model_siklus
hasil = model_siklus.predict_cycle(
    total_ayam_kg=1800, harga_beli_per_kg=35000, harga_jual_per_kg=40000,
    penjualan_kg=[600, None, None],   # hari belum terjadi = None
    hari_mulai=0)                     # 0=Senin ... 6=Minggu
print(hasil)   # profit_pct, status, hari_terisi, profit_rp, rentang_pct, model, peringatan
```

## Penting
- Model dilatih pada DATA DUMMY (simulasi), bukan data asli UMKM. Akurasi belum tentu sama di dunia nyata.
- Estimasi hari 1 bersifat kasar (hanya satu hari penjualan diketahui).
- Letakkan model_siklus.py dan file .joblib di folder yang sama.
- Gunakan versi pada `requirements_model.txt`; XGBoost 2.1.4 diperlukan agar model hari 1 dapat dibaca.
- Aturan status: profit_pct > 0,5 = Untung; < -0,5 = Rugi; selain itu Impas.
