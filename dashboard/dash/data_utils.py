from __future__ import annotations
import io
import numpy as np
import pandas as pd
import config as C


def muat_harian(sumber) -> pd.DataFrame:
    """sumber: path CSV atau file upload (CSV/Excel)."""
    nama = getattr(sumber, "name", str(sumber)).lower()
    if nama.endswith((".xlsx", ".xls")):
        df = pd.read_excel(sumber)
    else:
        df = pd.read_csv(sumber)
    return df


def validasi_harian(df: pd.DataFrame):
    """Validasi dasar. Return (df_bersih, errors, warnings). Jika errors tidak kosong, jangan ditampilkan."""
    err, warn = [], []
    hilang = [c for c in C.KOLOM_WAJIB if c not in df.columns]
    if hilang:
        return None, [f"Kolom wajib tidak ditemukan: {', '.join(hilang)}"], warn
    d = df.copy()
    d["tanggal"] = pd.to_datetime(d["tanggal"], errors="coerce")
    n_bad = int(d["tanggal"].isna().sum())
    if n_bad:
        err.append(f"{n_bad} baris punya tanggal tidak valid.")
    num = [c for c in C.KOLOM_WAJIB if c not in ("tanggal",)]
    for c in num:
        d[c] = pd.to_numeric(d[c], errors="coerce")
    if d["tanggal"].duplicated().any():
        err.append("Ada tanggal ganda; satu baris harus = satu hari.")
    for c in ("kg_terjual", "pendapatan", "kg_beli", "modal_beli", "susut_kg", "mati_kg"):
        if (d[c] < 0).any():
            err.append(f"Kolom {c} berisi nilai negatif.")
        if d[c].isna().any():
            err.append(f"Kolom {c} berisi nilai kosong/non-angka ({int(d[c].isna().sum())} baris).")
    if not d["hari_minggu"].dropna().between(0, 6).all():
        err.append("hari_minggu harus 0-6 (0=Senin).")
    if err:
        return None, err, warn
    d = d.sort_values("tanggal").reset_index(drop=True)
    rentang = pd.date_range(d["tanggal"].min(), d["tanggal"].max())
    if len(rentang) != len(d):
        warn.append(f"Ada {len(rentang) - len(d)} tanggal yang hilang di tengah rentang data.")
    sel = d["kg_terjual"] > 0
    if (sel & (d["pendapatan"] / d["kg_terjual"].where(sel)).between(20000, 70000).eq(False)).any():
        warn.append("Ada hari dengan harga jual rata-rata di luar Rp20.000-70.000/kg; cek data.")
    return d, err, warn


def terapkan_filter(d: pd.DataFrame, tgl_awal, tgl_akhir, hari: list[int]) -> pd.DataFrame:
    m = d["tanggal"].between(pd.Timestamp(tgl_awal), pd.Timestamp(tgl_akhir)) & d["hari_minggu"].isin(hari)
    return d[m].copy()


def kg_beli_terpilih(d: pd.DataFrame, supplier: list[str]) -> pd.Series:
    s = pd.Series(0.0, index=d.index)
    if "POULTRY" in supplier:
        s += d["kg_beli_poultry"].fillna(0)
    if "LOKAL" in supplier:
        s += d["kg_beli_lokal"].fillna(0)
    return s


def harga_beli_rata(d: pd.DataFrame, pb: pd.DataFrame | None, supplier: list[str],
                    tgl_awal, tgl_akhir, hari: list[int]) -> float:
    """Harga beli rata-rata berbobot kg. Pakai pembelian_bersih bila ada (bisa per supplier)."""
    if pb is not None:
        p = pb.copy()
        p["tanggal"] = pd.to_datetime(p["tanggal"])
        p = p[p["tanggal"].between(pd.Timestamp(tgl_awal), pd.Timestamp(tgl_akhir))
              & p["tanggal"].dt.dayofweek.isin(hari)
              & p["jenis_supplier"].isin(supplier) & (p["flag_harga_tidak_wajar"] == 0)]
        if p["kg"].sum() > 0:
            return float(p["nominal"].sum() / p["kg"].sum())
    return float(d["modal_beli"].sum() / d["kg_beli"].sum()) if d["kg_beli"].sum() > 0 else float("nan")


def hitung_kpi(f: pd.DataFrame, kg_beli: pd.Series, h_beli: float) -> dict:
    kg_jual = float(f["kg_terjual"].sum())
    rp = float(f["pendapatan"].sum())
    h_jual = rp / kg_jual if kg_jual else float("nan")
    margin = (h_jual - h_beli) / h_beli * 100 if h_beli and not np.isnan(h_beli) else float("nan")
    beli = float(f["kg_beli"].sum())  # susut/mati tidak tercatat per supplier -> bagi total pembelian
    adj = float(f["susut_kg"].sum() + f["mati_kg"].sum())
    return dict(kg_jual=kg_jual, rp=rp, h_jual=h_jual, h_beli=h_beli, margin=margin,
                adj_kg=adj, adj_pct=adj / beli * 100 if beli else float("nan"),
                hari_negatif=int(f["flag_stok_negatif"].sum()), n_hari=len(f))


def rp(x: float) -> str:
    if x is None or np.isnan(x):
        return "-"
    return ("-" if x < 0 else "") + "Rp{:,.0f}".format(abs(x)).replace(",", ".")


def angka(x: float, desimal=0) -> str:
    return "-" if x is None or np.isnan(x) else f"{x:,.{desimal}f}".replace(",", "X").replace(".", ",").replace("X", ".")
