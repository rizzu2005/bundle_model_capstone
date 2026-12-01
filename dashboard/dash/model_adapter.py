"""Penghubung dasbor <-> model Anggota 2.

KONTRAK (sepakati dengan Anggota 2):

    predict_cycle(total_ayam_kg, harga_beli_per_kg, harga_jual_per_kg,
                  penjualan_kg, hari_mulai=0) -> dict

    penjualan_kg : list 3 elemen [h1, h2, h3]; hari yang belum terjadi = None
    hari_mulai   : 0=Senin ... 6=Minggu (hari kedatangan ayam)

    return dict WAJIB berisi:
        profit_pct : float   estimasi untung/rugi (% dari biaya beli)
        status     : str     "Untung" | "Impas" | "Rugi"   (|profit| <= 0.5% = Impas)
        hari_terisi: int     1, 2, atau 3
    OPSIONAL: profit_rp, sisa_estimasi_kg, susut_estimasi_kg, proba (dict status->prob), model (nama)

Anggota 2 cukup membuat file `model_siklus.py` di folder ini yang berisi fungsi
`predict_cycle` di atas. Jika file itu ada, dasbor otomatis memakainya.
Jika tidak ada, dipakai estimator sementara (aturan sederhana, BUKAN model ML).
"""
from __future__ import annotations
import config as C

try:  # model Anggota 2
    from model_siklus import predict_cycle as _model_predict  # type: ignore
    MODEL_TERSEDIA = True
except Exception:  # file belum ada / gagal import
    _model_predict = None
    MODEL_TERSEDIA = False

IMPAS_BATAS = 0.5  # persen


def status_dari_pct(p: float) -> str:
    return "Untung" if p > IMPAS_BATAS else ("Rugi" if p < -IMPAS_BATAS else "Impas")


def _estimator_sementara(total_ayam_kg, harga_beli_per_kg, harga_jual_per_kg,
                         penjualan_kg, hari_mulai=0) -> dict:
    """Aturan sederhana & transparan: hari belum terjadi diasumsikan terjual
    sebanyak rata-rata hari yang sudah diisi."""
    diisi = [x for x in penjualan_kg if x is not None]
    k = len(diisi)
    rata = sum(diisi) / k
    sisa, rev, susut = float(total_ayam_kg), 0.0, 0.0
    for d in (1, 2, 3):
        if d >= 2:
            loss = sisa * C.SUSUT_PERSEN_MALAM
            sisa -= loss
            susut += loss
        q = penjualan_kg[d - 1] if penjualan_kg[d - 1] is not None else rata
        q = min(q, sisa)
        rev += q * harga_jual_per_kg * (1 - C.DISKON_HARGA[d])
        sisa -= q
    rev += sisa * harga_jual_per_kg * C.HARGA_SISA_OBRAL
    biaya = total_ayam_kg * harga_beli_per_kg
    profit = rev - biaya
    pct = profit / biaya * 100 if biaya else 0.0
    return dict(profit_pct=pct, status=status_dari_pct(pct), hari_terisi=k,
                profit_rp=profit, sisa_estimasi_kg=sisa, susut_estimasi_kg=susut,
                model="Estimator sementara (aturan, bukan ML)")


def predict_cycle(total_ayam_kg, harga_beli_per_kg, harga_jual_per_kg,
                  penjualan_kg, hari_mulai=0) -> dict:
    if len(penjualan_kg) != 3 or all(x is None for x in penjualan_kg):
        raise ValueError("Isi minimal penjualan hari 1.")
    fn = _model_predict if MODEL_TERSEDIA else _estimator_sementara
    out = fn(total_ayam_kg, harga_beli_per_kg, harga_jual_per_kg, penjualan_kg, hari_mulai)
    for key in ("profit_pct", "status", "hari_terisi"):
        if key not in out:
            raise KeyError(f"Output model harus memuat '{key}'")
    out.setdefault("model", "model_siklus.predict_cycle" if MODEL_TERSEDIA else "sementara")
    return out
