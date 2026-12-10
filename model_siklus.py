"""Compatibility layer that routes API predictions through Dummy_Siklus models."""

from dashboard.dash import config as dashboard_config
from dashboard.dash import model_siklus as dashboard_model


KG_PER_EKOR = dashboard_config.KG_PER_EKOR
model_ready = dashboard_model.model_ready


def status_dari_pct(p):
    return dashboard_model.status_dari_pct(p)


def predict_cycle(total_ayam_kg, harga_beli_per_kg, harga_jual_per_kg,
                  penjualan_kg, hari_mulai=0, total_ayam_ekor=None):
    total_kg = float(total_ayam_kg)
    total_birds = float(total_ayam_ekor) if total_ayam_ekor is not None else total_kg / KG_PER_EKOR
    modal_rp = total_kg * float(harga_beli_per_kg)
    return dashboard_model.predict_cycle(
        modal_rp=modal_rp,
        total_ekor=total_birds,
        total_kg=total_kg,
        harga_jual_per_kg=harga_jual_per_kg,
        penjualan_kg=penjualan_kg,
        hari_mulai=hari_mulai,
    )
