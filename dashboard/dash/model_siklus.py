"""
model_siklus.py - fitur + prediksi untung/rugi siklus 3 hari (UMKM ayam).
Satu sumber kebenaran: dipakai oleh notebook (latihan) DAN oleh aplikasi/dashboard (prediksi),
supaya rumus fitur tidak pernah berbeda.

Pemakaian di aplikasi:
    from model_siklus import predict_cycle, hitung_penjualan_kg
    kg1 = hitung_penjualan_kg(ekor=600, bobot_per_ekor_kg=0.91)
    hasil = predict_cycle(modal_rp=63_000_000, total_ekor=1900, total_kg=1750,
                          harga_jual_per_kg=41000, penjualan_kg=[kg1, None, None], hari_mulai=0)
"""
from pathlib import Path
import numpy as np
import pandas as pd
import joblib

_DIR = Path(__file__).parent / "models"
_CACHE = {}
BATAS_IMPAS = 0.5   # |profit| <= 0,5% = Impas

# total_ekor & bobot_awal_per_ekor SENGAJA tidak dipakai sebagai fitur: di data simulasi bobot/ekor hampir konstan
# (0,91 +/- 0,0001), sehingga bobot nyata (mis. 0,85 atau 0,95) membuat model linear meleset jauh.
STATIC_COLS = ["total_kg", "modal_rp", "harga_beli_per_kg", "harga_jual_per_kg", "margin", "hari_sin", "hari_cos"]
STEP_COLS = ["p", "porsi", "kum_porsi", "rasio_pend_modal", "delta", "rasio_hari"]
LOSS_FEATURE_COLS = [
    "hari_minggu", "awal_umur2_kg", "awal_umur3_kg", "harga_beli_per_kg",
]
_LOSS_CACHE = {}


def hitung_penjualan_kg(ekor, bobot_per_ekor_kg):
    """Penjualan satu hari (kg) = jumlah ekor x bobot rata-rata per ekor (kg)."""
    return float(ekor) * float(bobot_per_ekor_kg)


def status_dari_pct(p):
    return "Untung" if p > BATAS_IMPAS else ("Rugi" if p < -BATAS_IMPAS else "Impas")


def bangun_fitur(modal_rp, total_ekor, total_kg, harga_jual_per_kg, penjualan_kg, hari_mulai=0):
    """Ubah input pemilik menjadi fitur deret-waktu (lag, selisih, kumulatif).
    penjualan_kg = [h1, h2, h3]; hari yang belum terjadi = None. Wajib berurutan dari hari 1."""
    k = 0
    for x in penjualan_kg:
        if x is None:
            break
        k += 1
    if k == 0 or any(x is not None for x in penjualan_kg[k:]):
        raise ValueError("Isi penjualan berurutan mulai dari hari 1.")
    p = [float(x) for x in penjualan_kg[:k]]
    total, modal, jual = float(total_kg), float(modal_rp), float(harga_jual_per_kg)
    beli = modal / total
    f = {
        "total_kg": total, "total_ekor": float(total_ekor),
        "bobot_awal_per_ekor": total / float(total_ekor),
        "modal_rp": modal, "harga_beli_per_kg": beli, "harga_jual_per_kg": jual,
        "margin": jual / beli,
        "hari_sin": float(np.sin(2 * np.pi * int(hari_mulai) / 7)),
        "hari_cos": float(np.cos(2 * np.pi * int(hari_mulai) / 7)),
    }
    kum = 0.0
    for t, x in enumerate(p, start=1):
        kum += x
        f[f"p_{t}"] = x
        f[f"porsi_{t}"] = x / total
        f[f"kum_porsi_{t}"] = kum / total
        f[f"rasio_pend_modal_{t}"] = kum * jual / modal
        f[f"delta_{t}"] = x - p[t - 2] if t > 1 else 0.0          # lag: selisih dgn hari lalu
        f[f"rasio_hari_{t}"] = x / (p[t - 2] + 1.0) if t > 1 else 1.0
    f["kum_kg"] = kum
    f["sisa_kg"] = total - kum
    f["laju_rata"] = kum / k
    f["pendapatan_sementara"] = kum * jual
    return f, k


def kolom_fitur(k):
    """Kolom untuk model tabular pada hari ke-k (hanya info hari <= k)."""
    cols = list(STATIC_COLS)
    for t in range(1, k + 1):
        cols += [f"p_{t}", f"porsi_{t}", f"kum_porsi_{t}", f"rasio_pend_modal_{t}"]
        if t > 1:
            cols += [f"delta_{t}", f"rasio_hari_{t}"]
    return cols + ["kum_kg", "sisa_kg", "laju_rata", "pendapatan_sementara"]


def bangun_df(df_siklus, k):
    """Bangun tabel fitur hari ke-k dari sheet Dummy_Siklus (rumus sama dgn aplikasi)."""
    baris = []
    for r in df_siklus.itertuples(index=False):
        pj = [r.penjualan_hari1_kg, r.penjualan_hari2_kg, r.penjualan_hari3_kg][:k]
        f, _ = bangun_fitur(r.total_biaya_rp, r.total_ayam_awal_ekor, r.total_ayam_awal_kg,
                            r.harga_jual_per_kg, pj, r.hari_mulai)
        baris.append(f)
    return pd.DataFrame(baris, index=df_siklus.index)


class GRUModel:
    """Model deret waktu (GRU): tiap hari penjualan = satu langkah waktu; fitur statis digabung."""

    def __init__(self, k, units=32, seed=42):
        self.k, self.units, self.seed = k, units, seed
        self.model = self.sc_seq = self.sc_stat = None
        self.y_mean, self.y_std = 0.0, 1.0

    def _arrays(self, X):
        seq = np.stack([X[[f"{c}_{t}" for c in STEP_COLS]].values for t in range(1, self.k + 1)], axis=1)
        return seq.astype("float32"), X[STATIC_COLS].values.astype("float32")

    def _scale(self, seq, stat, fit=False):
        from sklearn.preprocessing import StandardScaler
        n, k, F = seq.shape
        if fit:
            self.sc_seq = StandardScaler().fit(seq.reshape(-1, F))
            self.sc_stat = StandardScaler().fit(stat)
        s = self.sc_seq.transform(seq.reshape(-1, F)).reshape(n, k, F)
        return s.astype("float32"), self.sc_stat.transform(stat).astype("float32")

    def fit(self, X, y, Xv, yv, epochs=400):
        import tensorflow as tf
        from tensorflow import keras
        from tensorflow.keras import layers
        keras.utils.set_random_seed(self.seed)
        seq, stat = self._arrays(X)
        seq, stat = self._scale(seq, stat, fit=True)
        vseq, vstat = self._scale(*self._arrays(Xv))
        self.y_mean, self.y_std = float(np.mean(y)), float(np.std(y))
        ys, yvs = (np.asarray(y) - self.y_mean) / self.y_std, (np.asarray(yv) - self.y_mean) / self.y_std
        a = layers.Input((self.k, seq.shape[2]))
        b = layers.Input((stat.shape[1],))
        h = layers.concatenate([layers.GRU(self.units)(a), layers.Dense(32, activation="relu")(b)])
        h = layers.Dense(32, activation="relu")(h)
        self.model = keras.Model([a, b], layers.Dense(1)(h))
        self.model.compile(optimizer=keras.optimizers.Adam(1e-3), loss="mse")
        es = keras.callbacks.EarlyStopping(patience=30, restore_best_weights=True, monitor="val_loss")
        self.model.fit([seq, stat], ys, validation_data=([vseq, vstat], yvs),
                       epochs=epochs, batch_size=32, verbose=0, callbacks=[es])
        return self

    def predict(self, X):
        seq, stat = self._scale(*self._arrays(X))
        return self.model.predict([seq, stat], verbose=0).ravel() * self.y_std + self.y_mean

    def save(self, prefix):
        self.model.save(f"{prefix}.keras")
        joblib.dump({"k": self.k, "sc_seq": self.sc_seq, "sc_stat": self.sc_stat,
                     "y_mean": self.y_mean, "y_std": self.y_std, "units": self.units}, f"{prefix}_meta.joblib")

    @classmethod
    def load(cls, prefix):
        from tensorflow import keras
        meta = joblib.load(f"{prefix}_meta.joblib")
        m = cls(meta["k"], meta["units"])
        m.sc_seq, m.sc_stat = meta["sc_seq"], meta["sc_stat"]
        m.y_mean, m.y_std = meta["y_mean"], meta["y_std"]
        m.model = keras.models.load_model(f"{prefix}.keras")
        return m


GAB_COLS = (
    STATIC_COLS + [f"p_{t}" for t in (1, 2, 3)] + [f"porsi_{t}" for t in (1, 2, 3)]
    + ["delta_2", "delta_3", "kum_porsi", "rasio_pend_modal", "kum_kg", "sisa_kg", "laju_rata",
       "pendapatan_sementara", "day_number"]
)


def fitur_gabungan(f, k):
    """Ubah fitur hari ke-k menjadi baris untuk model gabungan (hari yang belum terjadi = 0, plus day_number)."""
    d = {c: f[c] for c in STATIC_COLS}
    for t in (1, 2, 3):
        d[f"p_{t}"] = f[f"p_{t}"] if t <= k else 0.0
        d[f"porsi_{t}"] = f[f"porsi_{t}"] if t <= k else 0.0
    d["delta_2"] = f["delta_2"] if k >= 2 else 0.0
    d["delta_3"] = f["delta_3"] if k >= 3 else 0.0
    d["kum_porsi"], d["rasio_pend_modal"] = f[f"kum_porsi_{k}"], f[f"rasio_pend_modal_{k}"]
    for c in ["kum_kg", "sisa_kg", "laju_rata", "pendapatan_sementara"]:
        d[c] = f[c]
    d["day_number"] = k
    return d


def _load(k):
    if k not in _CACHE:
        b = joblib.load(_DIR / f"model_hari{k}.joblib")
        if b["jenis"] == "gru":
            b["model"] = GRUModel.load(str(_DIR / b["prefix"]))
        _CACHE[k] = b
    return _CACHE[k]


def _load_loss_models():
    if "bundle" not in _LOSS_CACHE:
        path = _DIR / "loss_harian.joblib"
        if not path.is_file():
            raise RuntimeError("Model kehilangan dari sheet Dummy_Harian belum tersedia.")
        bundle = joblib.load(path)
        if bundle.get("sumber_data") != "Dummy_Harian":
            raise RuntimeError("Model kehilangan harus dilatih dari sheet Dummy_Harian.")
        _LOSS_CACHE["bundle"] = bundle
    return _LOSS_CACHE["bundle"]


def model_ready():
    return all(
        (_DIR / f"model_hari{day}.joblib").is_file()
        for day in range(1, 4)
    ) and (_DIR / "loss_harian.joblib").is_file()


def predict_cycle(modal_rp, total_ekor, total_kg, harga_jual_per_kg, penjualan_kg, hari_mulai=0):
    """Dipanggil setelah hari 1, 2, atau 3 diisi. Mengembalikan dict hasil estimasi."""
    f, k = bangun_fitur(modal_rp, total_ekor, total_kg, harga_jual_per_kg, penjualan_kg, hari_mulai)
    b = _load(k)
    if b["jenis"] == "gru":
        X = pd.DataFrame([f])
        pct = float(b["model"].predict(X)[0])
    elif b["jenis"] == "sklearn_gabungan":
        X = pd.DataFrame([fitur_gabungan(f, k)])[b["kolom"]]
        pct = float(b["model"].predict(X)[0])
    else:
        X = pd.DataFrame([f])
        pct = float(b["model"].predict(X[b["kolom"]])[0])
    if "batas" in b:   # jaga agar estimasi tidak keluar dari rentang data latih (hindari ekstrapolasi liar)
        pct = float(np.clip(pct, b["batas"][0], b["batas"][1]))
    hasil = {
        "profit_pct": pct,
        "status": status_dari_pct(pct),
        "hari_terisi": k,
        "profit_rp": pct / 100.0 * float(modal_rp),
        "sisa_tercatat_kg": f["sisa_kg"],
        "model": b["nama"],
    }
    if "rentang" in b:
        hasil["rentang_pct"] = [pct + b["rentang"][0], pct + b["rentang"][1]]
    if "ambang_rugi" in b:
        hasil["peringatan_risiko_rugi"] = bool(pct < b["ambang_rugi"])
    hasil["estimasi_penyusutan"] = estimasi_penyusutan(
        total_kg, modal_rp / float(total_kg), penjualan_kg, hari_mulai,
    )
    return hasil


def estimasi_penyusutan(total_kg, harga_beli_per_kg, penjualan_kg, hari_mulai=0):
    """Forecast losses for the next day from the last completed day's snapshot."""
    total = float(total_kg)
    sales = [float(value) if value is not None else None for value in penjualan_kg]
    input_days = 0
    for value in sales:
        if value is None:
            break
        input_days += 1
    if input_days == 0 or input_days >= 3:
        return []

    loss_bundle = _load_loss_models()
    loss_models = loss_bundle["loss_models"]

    def predict_loss(day, old_stock):
        features = pd.DataFrame([{
            "hari_minggu": (int(hari_mulai) + day - 1) % 7,
            "awal_umur2_kg": old_stock if day == 2 else 0.0,
            "awal_umur3_kg": old_stock if day == 3 else 0.0,
            "harga_beli_per_kg": float(harga_beli_per_kg),
        }])[loss_bundle["kolom"]]
        shrinkage = float(loss_models["susut"]["model"].predict(features)[0])
        shrinkage = min(max(shrinkage, 0.0), old_stock)
        available = max(old_stock - shrinkage, 0.0)
        mortality = 0.0
        if day == 3:
            predicted_mortality = float(loss_models["mati"]["model"].predict(features)[0])
            mortality = min(max(predicted_mortality, 0.0), available)
        return shrinkage, mortality, available

    stock_at_day2 = max(total - sales[0], 0.0)
    if input_days == 1:
        day, stock = 2, stock_at_day2
    else:
        _, day2_mortality, day2_available = predict_loss(2, stock_at_day2)
        day2_sales = min(max(sales[1], 0.0), day2_available)
        day, stock = 3, max(day2_available - day2_sales - day2_mortality, 0.0)

    shrinkage, mortality, available = predict_loss(day, stock)
    return [{
        "hari": day,
        "input_sampai_hari": input_days,
        "susut_kg": shrinkage,
        "mati_kg": mortality,
        "sisa_setelah_susut_kg": available,
        "model_susut": loss_models["susut"]["nama"],
        "model_mati": loss_models["mati"]["nama"],
        "sumber_data": "Dummy_Harian",
    }]
