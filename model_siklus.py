# -*- coding: utf-8 -*-
# model_siklus.py  (dibuat otomatis oleh notebook; letakkan sejajar file model_hari*.joblib)
import json
from pathlib import Path
import joblib
import pandas as pd

_DIR = Path(__file__).resolve().parent
_CACHE = {}
_PARAM = {}


def _load(k):
    if k not in _CACHE:
        _CACHE[k] = joblib.load(_DIR / f"model_hari{k}.joblib")
    return _CACHE[k]


def parameter():
    # Parameter hasil belajar dari data (kg/ekor, laju susut, rentang data, dll.)
    if not _PARAM:
        with open(_DIR / "parameter_data.json", encoding="utf-8") as f:
            _PARAM.update(json.load(f))
    return _PARAM


def status_dari_pct(p):
    return "Untung" if p > 0.5 else ("Rugi" if p < -0.5 else "Impas")


def ekor_ke_kg(ekor):
    return float(ekor) * parameter()["kg_per_ekor"]


def _bersihkan(total_ayam_kg, penjualan_kg):
    if len(penjualan_kg) > 3:
        raise ValueError("Maksimal 3 hari penjualan.")
    k, p = 0, []
    for x in penjualan_kg:
        if x is None:
            break
        if float(x) < 0:
            raise ValueError("Penjualan tidak boleh negatif.")
        p.append(float(x))
        k += 1
    if k == 0 or any(x is not None for x in penjualan_kg[k:]):
        raise ValueError("Isi penjualan berurutan mulai dari hari 1.")
    if sum(p) > float(total_ayam_kg) * (1 + 1e-9):
        raise ValueError("Total penjualan melebihi total ayam awal.")
    return k, p


def estimasi_penyusutan(total_ayam_kg, penjualan_kg):
    # Perkiraan susut & ayam mati per hari memakai laju yang dipelajari dari data.
    k, p = _bersihkan(total_ayam_kg, penjualan_kg)
    par = parameter()
    total = float(total_ayam_kg)
    sisa = []
    kum = 0.0
    for x in p:
        kum += x
        sisa.append(max(total - kum, 0.0))
    hasil = []
    for i in range(1, k + 1):
        susut = par["laju_susut_malam1"] * sisa[0]
        if i >= 2:
            susut += par["laju_susut_malam2"] * sisa[1]
        susut = min(susut, total)
        mati = par["laju_mati_hari3"] * max(sisa[i - 1] - susut, 0.0) if i == 3 else 0.0
        akhir = max(sisa[i - 1] - susut - mati, 0.0)
        hasil.append({
            "hari": i,
            "sisa_belum_terjual_kg": sisa[i - 1],
            "susut_kumulatif_kg": susut,
            "mati_perkiraan_kg": mati,
            "sisa_setelah_susut_kg": akhir,
            "sisa_setelah_susut_ekor": akhir / par["kg_per_ekor"],
        })
    return hasil


def predict_cycle(total_ayam_kg, harga_beli_per_kg, harga_jual_per_kg,
                  penjualan_kg, hari_mulai=0):
    # penjualan_kg = [h1, h2, h3]; hari yang belum terjadi = None (minimal h1 terisi)
    # hari_mulai: 0=Senin ... 6=Minggu
    if total_ayam_kg <= 0 or harga_beli_per_kg <= 0 or harga_jual_per_kg <= 0:
        raise ValueError("Total ayam dan harga harus bernilai positif.")
    if not (0 <= int(hari_mulai) <= 6):
        raise ValueError("hari_mulai harus 0 (Senin) sampai 6 (Minggu).")
    k, p = _bersihkan(total_ayam_kg, penjualan_kg)
    total = float(total_ayam_kg)
    kum = sum(p)

    # Rumus fitur HARUS sama dengan fitur_lengkap() di notebook
    f = {
        "total_ayam_awal_kg": total,
        "harga_beli_per_kg": float(harga_beli_per_kg),
        "harga_jual_per_kg": float(harga_jual_per_kg),
        "hari_mulai": int(hari_mulai),
        "margin": float(harga_jual_per_kg) / float(harga_beli_per_kg),
        f"kum_h{k}": kum,
        f"kum_porsi_h{k}": kum / total,
        f"sisa_est_h{k}": total - kum,
    }
    for i, x in enumerate(p, start=1):
        f[f"penjualan_hari{i}_kg"] = x
        f[f"porsi_h{i}"] = x / total

    bundle = _load(k)
    X = pd.DataFrame([f])[bundle["kolom"]]
    pct = float(bundle["model"].predict(X)[0])

    rmse = float(bundle.get("rmse_test", 0.0))
    par = parameter()
    peringatan = []
    cek = {"total_ayam_awal_kg": total,
           "harga_beli_per_kg": float(harga_beli_per_kg),
           "harga_jual_per_kg": float(harga_jual_per_kg)}
    for nama, nilai in cek.items():
        lo, hi = par["rentang"][nama]
        if nilai < lo or nilai > hi:
            fmt = lambda v: f"{v:,.0f}".replace(",", ".")
            peringatan.append(f"{nama} = {fmt(nilai)} di luar rentang data latih ({fmt(lo)} - {fmt(hi)}); prediksi kurang bisa diandalkan.")

    return {
        "profit_pct": round(pct, 2),
        "status": status_dari_pct(pct),
        "hari_terisi": k,
        "profit_rp": int(round(pct / 100 * total * float(harga_beli_per_kg))),
        "rentang_pct": [round(pct - rmse, 2), round(pct + rmse, 2)],
        "model": bundle["nama"],
        "peringatan": peringatan,
    }
