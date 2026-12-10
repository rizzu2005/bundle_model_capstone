"""Penghubung input simulasi dashboard ke paket model siklus terpilih."""
from __future__ import annotations
import os
import sys
import config as C

_MODEL_DIR = os.path.dirname(os.path.abspath(__file__))
if _MODEL_DIR in sys.path:
    sys.path.remove(_MODEL_DIR)
sys.path.insert(0, _MODEL_DIR)

try:
    from model_siklus import model_ready as _model_ready, predict_cycle as _model_predict  # type: ignore
    MODEL_TERSEDIA = _model_ready()
except ModuleNotFoundError as exc:
    if exc.name != "model_siklus":
        raise
    _model_predict = None
    _model_ready = None
    MODEL_TERSEDIA = False

IMPAS_BATAS = 0.5  # persen


def status_dari_pct(p: float) -> str:
    return "Untung" if p > IMPAS_BATAS else ("Rugi" if p < -IMPAS_BATAS else "Impas")


def predict_cycle(total_ayam_kg, harga_beli_per_kg, harga_jual_per_kg,
                  penjualan_kg, hari_mulai=0) -> dict:
    if len(penjualan_kg) != 3 or all(x is None for x in penjualan_kg):
        raise ValueError("Isi minimal penjualan hari 1.")
    if not MODEL_TERSEDIA or _model_predict is None:
        raise RuntimeError("Model Dummy_Siklus belum tersedia. Jalankan train_models.py terlebih dahulu.")
    out = _model_predict(
        modal_rp=total_ayam_kg * harga_beli_per_kg,
        total_ekor=total_ayam_kg / C.KG_PER_EKOR,
        total_kg=total_ayam_kg,
        harga_jual_per_kg=harga_jual_per_kg,
        penjualan_kg=penjualan_kg,
        hari_mulai=hari_mulai,
    )
    for key in ("profit_pct", "status", "hari_terisi"):
        if key not in out:
            raise KeyError(f"Output model harus memuat '{key}'")
    out.setdefault("model", "model_siklus.predict_cycle")
    return out
