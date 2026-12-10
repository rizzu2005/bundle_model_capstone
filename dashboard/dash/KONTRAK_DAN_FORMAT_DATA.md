# Kontrak Model & Format Data (Anggota 1 <-> Anggota 2 <-> Gen AI <-> Full-stack)

## 1. Jawaban untuk Gen AI: apakah susut bisa diprediksi dari data pembelian & penjualan?

**Data riil: tidak.** PIC menyatakan tidak ada data susut ayam yang tercatat. Kolom `susut_kg` di `dataset_harian_bersih.csv`
hanya terisi di 12 dari 211 hari, dan 5 kejadian terbesar (1.021-2.690 kg) menyumbang ~88% dari total. Itu penyesuaian hasil cek stok,
bukan penurunan bobot. PIC juga bilang stok negatif = ada penjualan yang tidak tercatat, jadi sebagian penyesuaian bisa
berasal dari pencatatan, bukan susut. Tidak ada label bobot harian per ayam/batch yang bisa dipelajari model.

Model profit bersumber dari sheet **`Dummy_Siklus`** (`data/dataset_dummy_siklus3hari.csv`).
Model kehilangan harian bersumber dari **`Dummy_Harian`** (`data/dataset_dummy_harian.csv`), yang
memiliki target `susut_kg` dan `mati_kg` per tanggal. Fitur pelatihan hanya memakai hari dalam
minggu, stok awal umur 2/3 hari, dan harga beli. Penjualan hari yang sedang diprediksi tidak
dipakai sebagai fitur, agar estimasi dapat tersedia saat hari dimulai dan tidak berubah setiap
pesanan dicatat.

Prediksi dibuat pada pergantian hari dari snapshot hari sebelumnya yang sudah ditutup: setelah
Hari 1 ditutup, dashboard menampilkan estimasi Hari 2; setelah Hari 2 ditutup, dashboard menampilkan
estimasi Hari 3. Pada satu siklus baru, Hari 2 memprediksi susut dari sisa ayam yang memasuki umur 2;
kematian Hari 2 nol karena belum ada stok umur 3. Hari 3 memprediksi susut dan kematian dari sisa
ayam umur 3. Labelnya tetap hasil aturan simulasi, bukan kehilangan aktual, dan tidak membuktikan
akurasi operasional.

## 3. Kolom data untuk Gen AI
Grafik data riil memakai `data/dataset_harian_bersih.csv` (harian) dan `data/pembelian_bersih.csv`.
Prediksi siklus memakai `data/dataset_dummy_siklus3hari.csv` (SIMULASI, per siklus). Kolom wajib dashboard didefinisikan di
`config.py: KOLOM_WAJIB`; data tidak memuat identitas pelanggan atau supplier.

## 4. Kontrak model simulasi dashboard
`model_adapter.py` mempertahankan kontrak input formulir dashboard lalu menerjemahkannya ke
`model_siklus.py`. Model yang dipakai dashboard berada di folder `models/`:

```python
def predict_cycle(modal_rp, total_ekor, total_kg, harga_jual_per_kg,
                  penjualan_kg, hari_mulai=0) -> dict:
    # penjualan_kg = [h1, h2, h3]; hari yang belum terjadi = None
    return {
        "profit_pct": -4.2,
        "status": "Rugi",
        "hari_terisi": 1,
        "profit_rp": -2400000,
        "model": "Linear Regression hari 1",
        "estimasi_penyusutan": [{
            "hari": 2, "susut_kg": 42.0, "mati_kg": 0.0,
        }],
    }
```

Model profit memakai Linear Regression (hari 1), Random Forest (hari 2), dan Linear Regression
(hari 3) dari paket seleksi terbaru. Model susut dan mati menggunakan Random Forest dari
`Dummy_Harian`, disimpan sebagai `models/loss_harian.joblib`. Ekspor ulang sheet dengan
`python export_dummy_harian.py <path-ke-workbook>`, lalu jalankan `python train_models.py` dari
folder `dashboard/dash`; model profit terpilih tidak ditimpa.

## 5. Menjalankan dasbor
```
pip install -r requirements.txt
streamlit run app.py
```
Upload file harus memuat kolom wajib sesuai `config.py: KOLOM_WAJIB`. Dashboard menolak file bila kolom hilang,
tanggal ganda/tidak valid, atau ada nilai negatif/kosong pada kg/rupiah.
