# Model Siklus

API Flask dan dashboard Streamlit menggunakan satu paket model kanonis di `dashboard/dash/`.
Model profit memakai ekspor `Dummy_Siklus` di
`dashboard/dash/data/dataset_dummy_siklus3hari.csv`. Model kehilangan memakai ekspor
`Dummy_Harian` di `dashboard/dash/data/dataset_dummy_harian.csv`, dengan target harian
`susut_kg` dan `mati_kg`. Setelah Hari 1 ditutup, dashboard menampilkan estimasi Hari 2; setelah
Hari 2 ditutup, dashboard menampilkan estimasi Hari 3. Prediksi tidak berubah setiap input pesanan.
Target profit dan label susut/mati adalah hasil simulasi, bukan catatan kehilangan aktual; input
penjualan harian tetap mengikuti nilai pada workbook.

Contoh kontrak API kompatibilitas:

```python
import model_siklus

hasil = model_siklus.predict_cycle(
    total_ayam_kg=1800,
    harga_beli_per_kg=35000,
    harga_jual_per_kg=40000,
    penjualan_kg=[600, None, None],
    hari_mulai=0,
)
```

Ekspor sheet harian lalu latih ulang model kehilangan dari folder `dashboard/dash`:

```powershell
py export_dummy_harian.py <path-ke-Dummy_Dataset_UMKM_Ayam.xlsx>
py train_models.py
```

Profit memakai Linear Regression (hari 1), Random Forest (hari 2), dan Linear Regression (hari 3)
dari paket seleksi terbaru. Target susut dan mati memakai Random Forest yang dilatih dari
`Dummy_Harian` dan disimpan sebagai `models/loss_harian.joblib`. Pelatihan ini tidak mengubah
model profit terpilih. Dependensi ada di `dashboard/dash/requirements.txt`.
Dashboard React tetap menampilkan catatan aktual dari PostgreSQL pada bagian pencatatan stok;
estimasi model tidak ditulis sebagai kehilangan aktual.
