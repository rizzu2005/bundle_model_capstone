# Kontrak Model & Format Data (Anggota 1 <-> Anggota 2 <-> Gen AI <-> Full-stack)

## 1. Jawaban untuk Gen AI: apakah susut bisa diprediksi dari data pembelian & penjualan?

**Data riil: tidak.** PIC menyatakan tidak ada data susut ayam yang tercatat. Kolom `susut_kg` di `dataset_harian_bersih.csv`
hanya terisi di 12 dari 211 hari, dan 5 kejadian terbesar (1.021-2.690 kg) menyumbang ~88% dari total. Itu penyesuaian hasil cek stok,
bukan penurunan bobot. PIC juga bilang stok negatif = ada penjualan yang tidak tercatat, jadi sebagian penyesuaian bisa
berasal dari pencatatan, bukan susut. Tidak ada label bobot harian per ayam/batch yang bisa dipelajari model.

**Data dummy: bisa, tapi itu mempelajari aturan yang kita tulis sendiri.** Di `dataset_dummy_siklus3hari.csv`, `susut_kg`
dibangkitkan dari sisa ayam yang belum terjual (susut ~3,4% per malam dari sisa; korelasi `susut_kg` dengan sisa akhir hari 2 = 0,90).
Model yang "memprediksi" susut dari penjualan hanya menemukan kembali rumus itu. Akurasinya tinggi bukan bukti akurat di dunia nyata.

**Saran:** jangan jadikan `susut_kg` target model. Perlakukan susut sebagai parameter asumsi (rentang dari PIC) di dalam simulasi,
dan prediksi `profit_pct` / `status` dari input yang benar-benar dimasukkan pemilik.

## 2. Parameter susut dari PIC (untuk kalibrasi dummy)
PIC: 2.000 ekor datang, 1.000 ekor terjual hari 1 -> sisa 1.000 ekor menyusut ~25-50 kg per malam (hari 2 dan hari 3 sama, jarang >50 kg).
- Per ekor: 0,025-0,050 kg/ekor/malam. Pada 0,91 kg/ekor itu setara 2,7%-5,5% dari bobot sisa.
- Dummy saat ini: malam hari 2 rata-rata 2,5%, malam hari 3 rata-rata 5,5%. Hari 3 dibuat dua kali hari 2, padahal kata PIC sama.
- Usulan: kedua malam ~ Uniform(0,025; 0,050) kg/ekor (rata-rata ~4,1%), tanpa kenaikan di hari 3.
- Perlu dikonfirmasi ke PIC: apakah angka 25-50 kg dihitung per malam dari sisa ekor saat itu, dan apakah 0,91 kg/ekor wajar.
- Masih asumsi tim (belum ada dasar dari PIC): peluang mati hari 3 (30%), diskon harga (0/1/4%), harga obral sisa (70%).

## 3. Kolom data untuk Gen AI
Semua dari `dataset_harian_bersih.csv` (data riil, harian) dan `dataset_dummy_siklus3hari.csv` (SIMULASI, per siklus).
Tanpa identitas pelanggan/supplier. Daftar lengkap ada di `data_dictionary.csv`.
Isi dari Gen AI: kolom tambahan yang mereka butuhkan -> catat di sini: ______

## 4. Kontrak fungsi model (Anggota 2 -> dasbor)
Buat `model_siklus.py` di folder dasbor berisi:

```python
def predict_cycle(total_ayam_kg, harga_beli_per_kg, harga_jual_per_kg,
                  penjualan_kg, hari_mulai=0) -> dict:
    # penjualan_kg = [h1, h2, h3]; hari yang belum terjadi = None (minimal h1 terisi)
    # hari_mulai: 0=Senin ... 6=Minggu
    return {
        "profit_pct": -4.2,            # WAJIB, % dari biaya beli
        "status": "Rugi",              # WAJIB: "Untung" | "Impas" | "Rugi" (|profit| <= 0,5% = Impas)
        "hari_terisi": 2,              # WAJIB: jumlah hari yang diisi
        "profit_rp": -2400000,         # opsional
        "proba": {"Untung": .2, "Impas": .1, "Rugi": .7},  # opsional
        "model": "RandomForest v1",    # opsional
    }
```
Dasbor memanggilnya 1x untuk setelah hari 1, 2x setelah hari 2, 3x setelah hari 3 (data hari berikutnya = None).
Jika file ini belum ada, dasbor memakai estimator sementara (aturan sederhana, bukan ML) dan menampilkan labelnya.

## 5. Menjalankan dasbor
```
pip install -r requirements.txt
streamlit run app.py
```
Upload file harus memuat kolom yang sama dengan `dataset_harian_bersih.csv` (kolom wajib ada di `config.py: KOLOM_WAJIB`).
Dasbor menolak file bila kolom hilang, tanggal ganda/tidak valid, atau ada nilai negatif/kosong pada kg/rupiah.
