import os
import sys
for _p in (os.path.dirname(os.path.abspath(__file__)), os.getcwd()):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import config as C
import data_utils as U
import model_adapter as M

st.set_page_config(page_title="Angga Putra Mandiri - Pemantauan Ayam", page_icon="🐔", layout="wide")
DATA = next((p for p in (os.path.join(os.path.dirname(os.path.abspath(__file__)), "data"), os.path.join(os.getcwd(), "data")) if os.path.isdir(p)), "data")


@st.cache_data
def baca_default():
    return U.muat_harian(os.path.join(DATA, "dataset_harian_bersih.csv"))


@st.cache_data
def baca_pembelian():
    p = os.path.join(DATA, "pembelian_bersih.csv")
    return pd.read_csv(p) if os.path.exists(p) else None


@st.cache_data
def baca_dummy():
    p = os.path.join(DATA, "dataset_dummy_siklus3hari.csv")
    return pd.read_csv(p) if os.path.exists(p) else None


# ------------------------------------------------------------------ sidebar
st.sidebar.title("🐔 Angga Putra Mandiri")
halaman = st.sidebar.radio("Halaman", ["Dasbor data riil", "Simulasi siklus 3 hari"])

# ---------------------------------------------------------------- sumber data
def pilih_data():
    st.sidebar.markdown("---")
    st.sidebar.subheader("Sumber data")
    up = st.sidebar.file_uploader("Upload CSV/Excel (format = dataset_harian_bersih.csv)",
                                  type=["csv", "xlsx", "xls"])
    if up is None:
        d, err, warn = U.validasi_harian(baca_default())
        return d, baca_pembelian(), "Data riil UMKM (default)", warn
    try:
        d, err, warn = U.validasi_harian(U.muat_harian(up))
    except Exception as e:  # file rusak
        st.error(f"File tidak bisa dibaca: {e}")
        st.stop()
    if err:
        st.error("File ditolak karena gagal validasi:")
        for e in err:
            st.markdown(f"- {e}")
        st.caption("Pakai kolom & format yang sama dengan dataset_harian_bersih.csv.")
        st.stop()
    return d, None, f"Upload: {up.name}", warn


# ============================================================= HALAMAN DASBOR
if halaman == "Dasbor data riil":
    d, pb, label, warn = pilih_data()
    st.title("Dasbor Penjualan & Stok Ayam")
    st.caption(f"Sumber: **{label}** · {len(d)} hari ({d['tanggal'].min():%d %b %Y} - {d['tanggal'].max():%d %b %Y})")
    for w in warn:
        st.warning(w)

    st.sidebar.markdown("---")
    st.sidebar.subheader("Filter")
    rentang = st.sidebar.date_input("Rentang tanggal", (d["tanggal"].min().date(), d["tanggal"].max().date()),
                                    min_value=d["tanggal"].min().date(), max_value=d["tanggal"].max().date())
    if not isinstance(rentang, tuple) or len(rentang) != 2:
        st.info("Pilih tanggal awal dan akhir.")
        st.stop()
    supplier = st.sidebar.multiselect("Jenis supplier", ["POULTRY", "LOKAL"], default=["POULTRY", "LOKAL"])
    hari_pilih = st.sidebar.multiselect("Hari dalam seminggu", C.NAMA_HARI, default=C.NAMA_HARI)
    if not supplier or not hari_pilih:
        st.info("Pilih minimal satu jenis supplier dan satu hari.")
        st.stop()
    hari_idx = [C.NAMA_HARI.index(h) for h in hari_pilih]

    f = U.terapkan_filter(d, rentang[0], rentang[1], hari_idx)
    if f.empty:
        st.info("Tidak ada data pada filter ini.")
        st.stop()
    kgb = U.kg_beli_terpilih(f, supplier)
    hb = U.harga_beli_rata(f, pb, supplier, rentang[0], rentang[1], hari_idx)
    k = U.hitung_kpi(f, kgb, hb)

    c = st.columns(6)
    c[0].metric("Total penjualan", f"{U.angka(k['kg_jual'])} kg", U.rp(k["rp"]), delta_color="off")
    c[1].metric("Harga jual rata-rata", U.rp(k["h_jual"]) + "/kg")
    c[2].metric("Margin kotor kasar", f"{U.angka(k['margin'], 1)}%",
                help="(harga jual rata-rata - harga beli rata-rata) / harga beli. Sebelum biaya operasional.")
    c[3].metric("Susut + mati tercatat", f"{U.angka(k['adj_pct'], 2)}%",
                help="Dari kolom susut & mati pada catatan stok, terhadap pembelian. Lihat catatan di bawah.")
    c[4].metric("Hari stok negatif", k["hari_negatif"], help="Stok negatif = ada penjualan yang belum tercatat (konfirmasi PIC).")
    c[5].metric("Harga beli rata-rata", U.rp(k["h_beli"]) + "/kg")

    with st.expander("Catatan membaca 'Susut + mati'"):
        st.markdown(
            "- Angka ini berasal dari **catatan stok**, bukan penimbangan ayam. Isinya jarang (hanya beberapa hari) dan besar, "
            "jadi lebih mirip **penyesuaian hasil cek stok** daripada penurunan bobot harian.\n"
            "- PIC menyampaikan bahwa **stok negatif berarti ada penjualan yang tidak tercatat**, jadi sebagian penyesuaian bisa "
            "mencerminkan pencatatan, bukan susut.\n"
            "- PIC juga menyampaikan **tidak ada data susut ayam yang tercatat**. Jangan membaca angka ini sebagai persentase susut bobot.")

    # 1 tren penjualan
    t = f.set_index("tanggal")
    fig = go.Figure()
    fig.add_bar(x=t.index, y=t["kg_terjual"], name="Harian", opacity=.4)
    fig.add_scatter(x=t.index, y=t["kg_terjual"].rolling(7, min_periods=1).mean(), name="Rata-rata 7 hari", line=dict(width=3))
    fig.update_layout(title="Tren penjualan harian (kg)", yaxis_title="kg", height=340, margin=dict(t=50, b=10))
    st.plotly_chart(fig, width="stretch")

    a, b = st.columns(2)
    # 2 pembelian vs penjualan mingguan
    w = pd.DataFrame({"Pembelian": kgb.set_axis(f["tanggal"]).resample("W").sum(),
                      "Penjualan": f.set_index("tanggal")["kg_terjual"].resample("W").sum()})
    fig = go.Figure()
    for col in w.columns:
        fig.add_scatter(x=w.index, y=w[col], name=col, mode="lines+markers")
    fig.update_layout(title="Pembelian vs penjualan per minggu (kg)", height=340, margin=dict(t=50, b=10))
    a.plotly_chart(fig, width="stretch")

    # 4 harga jual vs beli (mingguan, berbobot kg)
    hj = (t["pendapatan"].resample("W").sum() / t["kg_terjual"].resample("W").sum().replace(0, np.nan))
    if pb is not None:
        p = pb.copy(); p["tanggal"] = pd.to_datetime(p["tanggal"])
        p = p[p["jenis_supplier"].isin(supplier) & (p["flag_harga_tidak_wajar"] == 0)
              & p["tanggal"].between(pd.Timestamp(rentang[0]), pd.Timestamp(rentang[1]))]
        p = p.set_index("tanggal")
        hbw = p["nominal"].resample("W").sum() / p["kg"].resample("W").sum().replace(0, np.nan)
    else:
        hbw = t["modal_beli"].resample("W").sum() / t["kg_beli"].resample("W").sum().replace(0, np.nan)
    fig = go.Figure()
    fig.add_scatter(x=hj.index, y=hj, name="Harga jual", mode="lines+markers")
    fig.add_scatter(x=hbw.index, y=hbw, name="Harga beli", mode="lines+markers")
    fig.update_layout(title="Harga jual vs harga beli (Rp/kg, mingguan)", height=340, margin=dict(t=50, b=10))
    b.plotly_chart(fig, width="stretch")

    # 3 stok & kejadian susut
    fig = go.Figure()
    fig.add_scatter(x=t.index, y=t["stok_akhir_kg"], name="Stok akhir (kg)", line=dict(width=2))
    neg = t[t["flag_stok_negatif"] == 1]
    fig.add_scatter(x=neg.index, y=neg["stok_akhir_kg"], mode="markers", name="Stok negatif",
                    marker=dict(color="red", size=9))
    ev = t[(t["susut_kg"] > 0) | (t["mati_kg"] > 0)]
    fig.add_bar(x=ev.index, y=ev["susut_kg"], name="Susut tercatat (kg)", opacity=.55)
    fig.add_bar(x=ev.index, y=ev["mati_kg"], name="Mati/potong (kg)", opacity=.55)
    fig.update_layout(title="Stok akhir dan kejadian susut/mati yang tercatat", barmode="stack", height=360,
                      margin=dict(t=50, b=10))
    st.plotly_chart(fig, width="stretch")

    with st.expander("Tabel data terfilter"):
        st.dataframe(f, width="stretch")

# ================================================================ HALAMAN SIMULASI
else:
    st.title("Simulasi Siklus 3 Hari")
    st.error("**SIMULASI** - hasil di halaman ini adalah estimasi, bukan data aktual UMKM dan belum dijamin akurat.", icon="🧪")
    if not M.MODEL_TERSEDIA:
        st.error("Model dari sheet Dummy_Siklus belum tersedia. Jalankan `python train_models.py` di folder dashboard/dash.")
        st.stop()

    d, _, _ = U.validasi_harian(baca_default())
    pb = baca_pembelian()
    h_beli_def = U.harga_beli_rata(d, pb, ["POULTRY"], d["tanggal"].min(), d["tanggal"].max(), list(range(7)))
    h_jual_def = float(d["pendapatan"].sum() / d["kg_terjual"].sum())

    with st.form("siklus"):
        l, r = st.columns(2)
        satuan = l.radio("Satuan jumlah ayam", ["kg", "ekor"], horizontal=True)
        total = l.number_input(f"Total ayam yang dibeli dari pusat ({satuan})", min_value=0.0, value=None,
                               step=50.0, placeholder="mis. 1800")
        hari_mulai = r.selectbox("Hari ayam datang", C.NAMA_HARI)
        hb = l.number_input("Harga beli (Rp/kg)", min_value=1000.0, value=float(round(h_beli_def, -2)), step=100.0)
        hj = r.number_input("Harga jual (Rp/kg)", min_value=1000.0, value=float(round(h_jual_def, -2)), step=100.0)
        st.caption("Harga bawaan diambil dari rata-rata data riil; ubah bila perlu.")
        p1, p2, p3 = st.columns(3)
        s1 = p1.number_input("Penjualan hari 1 (kg)", min_value=0.0, value=None, step=10.0)
        s2 = p2.number_input("Penjualan hari 2 (kg)", min_value=0.0, value=None, step=10.0, help="Kosongkan bila belum terjadi")
        s3 = p3.number_input("Penjualan hari 3 (kg)", min_value=0.0, value=None, step=10.0, help="Kosongkan bila belum terjadi")
        ok = st.form_submit_button("Hitung estimasi", type="primary")

    if ok:
        kg_total = None if total is None else (total * C.KG_PER_EKOR if satuan == "ekor" else total)
        jual = [s1, s2, s3]
        galat = []
        if not kg_total:
            galat.append("Isi total ayam yang dibeli.")
        if s1 is None:
            galat.append("Isi minimal penjualan hari 1.")
        if (s2 is None and s3 is not None) or (s1 is None and s2 is not None):
            galat.append("Isi hari secara berurutan (hari 2 setelah hari 1, hari 3 setelah hari 2).")
        if kg_total and sum(x for x in jual if x) > kg_total:
            galat.append("Total penjualan melebihi jumlah ayam yang dibeli.")
        if galat:
            for g in galat:
                st.error(g)
            st.stop()

        terisi = sum(x is not None for x in jual)
        hasil = []
        for k in range(1, terisi + 1):
            o = M.predict_cycle(kg_total, hb, hj, jual[:k] + [None] * (3 - k), C.NAMA_HARI.index(hari_mulai))
            hasil.append(o)
        o = hasil[-1]
        biaya = kg_total * hb
        profit_rp = o.get("profit_rp", o["profit_pct"] / 100 * biaya)

        c = st.columns(4)
        c[0].metric("Estimasi untung/rugi", f"{o['profit_pct']:+.1f}%")
        c[1].metric("Status", o["status"])
        c[2].metric("Estimasi nominal", U.rp(profit_rp))
        c[3].metric("Dasar estimasi", f"Data hari 1-{o['hari_terisi']}")
        if o["status"] == "Rugi":
            st.warning("Estimasi rugi. Pertimbangkan menjual lebih awal atau memproses sisa sebelum hari ke-3.")
        if "proba" in o:
            st.caption("Peluang: " + ", ".join(f"{k} {v:.0%}" for k, v in o["proba"].items()))
        st.caption(f"Sumber estimasi: {o['model']}")
        if o.get("estimasi_penyusutan"):
            estimates = " · ".join(
                f"Hari {loss['hari']}: susut {U.angka(loss['susut_kg'], 2)} kg, "
                f"mati {U.angka(loss['mati_kg'], 2)} kg"
                for loss in o["estimasi_penyusutan"]
            )
            st.caption(f"Estimasi harian dari Dummy_Harian: {estimates}. Bukan catatan aktual.")

        if len(hasil) > 1:
            st.subheader("Perubahan estimasi tiap hari")
            st.dataframe(pd.DataFrame({
                "Setelah hari": [f"Hari {x['hari_terisi']}" for x in hasil],
                "Estimasi untung/rugi (%)": [round(x["profit_pct"], 1) for x in hasil],
                "Status": [x["status"] for x in hasil]}), hide_index=True, width="stretch")

        dm = baca_dummy()
        if dm is not None:
            fig = go.Figure()
            fig.add_histogram(x=dm["profit_pct"], nbinsx=50, name="Siklus simulasi", opacity=.6)
            fig.add_vline(x=o["profit_pct"], line_width=3, line_color="red", annotation_text="Siklus Anda")
            fig.update_layout(title="SIMULASI - sebaran untung/rugi pada 1.500 siklus dummy", xaxis_title="profit_pct (%)",
                              height=320, margin=dict(t=50, b=10))
            st.plotly_chart(fig, width="stretch")
            st.caption("Data dummy dibuat tim dari asumsi dan pola data riil; bukan catatan aktual UMKM.")
