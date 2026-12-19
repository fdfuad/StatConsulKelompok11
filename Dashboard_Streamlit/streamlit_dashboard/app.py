"""Dashboard tiket pesawat (tiket.com) - Streamlit.

Jalankan lokal:   pip install -r requirements.txt   lalu   streamlit run app.py
Data: data/flight_clean_slim.parquet (hasil tiket_clean.py; tanggal kurang lengkap dan anomali volume sudah dikeluarkan).
Kolom kursi (seat_available) kosong di data sumber, jadi kursi terjual belum bisa dihitung.
"""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

DATA = Path(__file__).resolve().parent / "data" / "flight_clean_slim.parquet"

st.set_page_config(page_title="Dashboard Tiket Pesawat", layout="wide")

HUBS = ["CGK", "DPS", "KNO", "PDG", "YIA", "SUB", "BPN", "PNK", "UPG", "MDC", "AMQ", "DJJ"]
CAB = {"economy": "Ekonomi", "business": "Bisnis"}
DOW = ["Sen", "Sel", "Rab", "Kam", "Jum", "Sab", "Min"]
TRIP_ORDER = ["Diduga langsung", "Diduga transit", "Transit (pasti)"]
PALETTE = {"Diduga langsung": "#2b6cdb", "Diduga transit": "#e8742e", "Transit (pasti)": "#1fa58a"}


def rp(v):
    if pd.isna(v):
        return "—"
    return f"Rp{v/1e6:,.2f} jt".replace(",", "X").replace(".", ",").replace("X", ".")


def n(v):
    return f"{v:,.0f}".replace(",", ".")


@st.cache_data(show_spinner="Memuat data...")
def load():
    if not DATA.exists():
        st.error(f"File data tidak ditemukan: {DATA}. Pastikan folder data/ ikut diunggah ke GitHub bersama app.py.")
        st.stop()
    df = pd.read_parquet(DATA)
    df = df[df["trip_type"] != "Tidak diketahui"].copy()
    df["trip_type"] = df["trip_type"].astype(str)
    df["rute"] = df["from_airport"].astype(str) + " – " + df["to_airport"].astype(str)
    return df


df = load()

# ---------------- filter ----------------
st.sidebar.header("Filter")
dmin, dmax = df["departure_date"].min().date(), df["departure_date"].max().date()
periode = st.sidebar.date_input("Periode keberangkatan", (dmin, dmax), min_value=dmin, max_value=dmax)
cab = st.sidebar.radio("Kelas kabin", list(CAB), format_func=CAB.get, horizontal=True)
kota_asal = st.sidebar.multiselect("Kota asal", sorted(df["origin_city"].dropna().unique()))
kota_tujuan = st.sidebar.multiselect("Kota tujuan", sorted(df["destination_city"].dropna().unique()))
maskapai = st.sidebar.multiselect(
    "Maskapai (satu maskapai)", sorted(a for a in df["airline_group"].dropna().unique() if a != "Multi-maskapai"),
    help="Itinerary multi-maskapai tidak ikut jika filter ini diisi.")
jenis = st.sidebar.multiselect("Jenis perjalanan", TRIP_ORDER, default=TRIP_ORDER)

f = df[df["cabin_class"] == cab]
if isinstance(periode, tuple) and len(periode) == 2:
    f = f[(f["departure_date"].dt.date >= periode[0]) & (f["departure_date"].dt.date <= periode[1])]
if kota_asal:
    f = f[f["origin_city"].isin(kota_asal)]
if kota_tujuan:
    f = f[f["destination_city"].isin(kota_tujuan)]
if maskapai:
    f = f[f["airline_group"].isin(maskapai)]
if jenis:
    f = f[f["trip_type"].isin(jenis)]

st.title("Dashboard Tiket Pesawat · tiket.com")
st.caption("Satu itinerary = satu kombinasi tiket yang tampil di hasil pencarian (bisa lebih dari satu penerbangan). "
           "Jenis langsung/transit adalah dugaan dari durasi. Jumlah itinerary mengikuti cakupan scraping, bukan jumlah pesawat.")

if f.empty:
    st.warning("Tidak ada data untuk kombinasi filter ini.")
    st.stop()

direct = f["trip_type"].eq("Diduga langsung")
c = st.columns(5)
c[0].metric("Itinerary", n(len(f)))
c[1].metric("Diduga langsung", f"{direct.mean()*100:,.1f}%".replace(".", ","))
c[2].metric("Median harga", rp(f["price_idr"].median()))
c[3].metric("Median harga langsung", rp(f.loc[direct, "price_idr"].median()))
c[4].metric("Rute", n(f["rute"].nunique()))

tab1, tab2, tab3, tab4 = st.tabs(["Pasokan", "Harga", "Rute", "Data & kursi"])

with tab1:
    daily = f.groupby(["departure_date", "trip_type"], observed=True).size().reset_index(name="itinerary")
    st.subheader("Itinerary per tanggal keberangkatan")
    st.altair_chart(alt.Chart(daily).mark_bar().encode(
        x=alt.X("departure_date:T", title=None), y=alt.Y("itinerary:Q", title="Itinerary"),
        color=alt.Color("trip_type:N", scale=alt.Scale(domain=TRIP_ORDER, range=list(PALETTE.values())), title=None),
        tooltip=["departure_date:T", "trip_type:N", "itinerary:Q"]).properties(height=300), width="stretch")
    a, b = st.columns(2)
    hr = f.groupby(["dep_hour", "trip_type"], observed=True).size().reset_index(name="itinerary")
    hr["itinerary"] = hr["itinerary"] / f["departure_date"].nunique()
    a.subheader("Per jam keberangkatan (rata-rata per hari)")
    a.altair_chart(alt.Chart(hr).mark_bar().encode(
        x=alt.X("dep_hour:O", title="Jam"), y=alt.Y("itinerary:Q", title="Itinerary/hari"),
        color=alt.Color("trip_type:N", scale=alt.Scale(domain=TRIP_ORDER, range=list(PALETTE.values())), legend=None),
        tooltip=["dep_hour:O", "trip_type:N", alt.Tooltip("itinerary:Q", format=".1f")]).properties(height=260), width="stretch")
    dw = f.groupby(["dow", "trip_type"], observed=True).size().reset_index(name="itinerary")
    dw["hari"] = dw["dow"].map(lambda i: DOW[int(i)])
    b.subheader("Per hari dalam pekan (total)")
    b.altair_chart(alt.Chart(dw).mark_bar().encode(
        x=alt.X("hari:N", sort=DOW, title=None), y=alt.Y("itinerary:Q", title="Itinerary"),
        color=alt.Color("trip_type:N", scale=alt.Scale(domain=TRIP_ORDER, range=list(PALETTE.values())), legend=None),
        tooltip=["hari:N", "trip_type:N", "itinerary:Q"]).properties(height=260), width="stretch")

with tab2:
    st.subheader("Harga harian: median dan rentang antarkuartil")
    g = f.groupby(["departure_date", "trip_type"], observed=True)["price_idr"].agg(
        median="median", p25=lambda s: s.quantile(.25), p75=lambda s: s.quantile(.75)).reset_index()
    base = alt.Chart(g).encode(x=alt.X("departure_date:T", title=None),
                               color=alt.Color("trip_type:N", scale=alt.Scale(domain=TRIP_ORDER, range=list(PALETTE.values())), title=None))
    st.altair_chart(base.mark_area(opacity=.15).encode(y=alt.Y("p25:Q", title="Harga (Rp)"), y2="p75:Q") +
                    base.mark_line().encode(y="median:Q", tooltip=["departure_date:T", "trip_type:N", alt.Tooltip("median:Q", format=",.0f")]),
                    width="stretch")
    a, b = st.columns(2)
    d = f[f["trip_type"].eq("Diduga langsung") & ~f["airline_group"].eq("Multi-maskapai")]
    air = d.groupby("airline_group", observed=True)["price_idr"].agg(median="median", n="size").reset_index()
    air = air[air["n"] >= 30].sort_values("median")
    a.subheader("Per maskapai (penerbangan langsung, minimal 30 itinerary)")
    if air.empty:
        a.info("Tidak ada maskapai dengan sampel cukup untuk filter ini.")
    else:
        a.altair_chart(alt.Chart(air).mark_bar(color="#2b6cdb").encode(
            y=alt.Y("airline_group:N", sort="x", title=None), x=alt.X("median:Q", title="Median harga (Rp)"),
            tooltip=["airline_group:N", alt.Tooltip("median:Q", format=",.0f"), "n:Q"]).properties(height=max(120, 26 * len(air))), width="stretch")
    dw = f.groupby("dow")["price_idr"].median().reset_index()
    dw["hari"] = dw["dow"].map(lambda i: DOW[int(i)])
    b.subheader("Median harga per hari keberangkatan")
    b.altair_chart(alt.Chart(dw).mark_bar(color="#2b6cdb").encode(
        x=alt.X("hari:N", sort=DOW, title=None), y=alt.Y("price_idr:Q", title="Median harga (Rp)"),
        tooltip=["hari:N", alt.Tooltip("price_idr:Q", format=",.0f")]).properties(height=260), width="stretch")
    ring = f.groupby("trip_type", observed=True).agg(
        itinerary=("price_idr", "size"), median_harga=("price_idr", "median"), median_durasi_menit=("duration_min", "median")).reset_index()
    ring["porsi_%"] = (ring["itinerary"] / ring["itinerary"].sum() * 100).round(1)
    st.subheader("Ringkasan menurut jenis perjalanan")
    st.dataframe(ring, hide_index=True, width="stretch")

with tab3:
    st.subheader("Cari rute")
    q = st.text_input("Ketik kota atau kode bandara", placeholder="mis. Medan, SUB, Denpasar").strip().lower()
    r = f.groupby(["rute", "origin_city", "destination_city"], observed=True).agg(
        itinerary=("price_idr", "size"), langsung=("trip_type", lambda s: int((s == "Diduga langsung").sum())),
        median_harga=("price_idr", "median"), hari=("departure_date", "nunique")).reset_index()
    r["itinerary_per_hari"] = (r["itinerary"] / r["hari"]).round(1)
    r["rute_kota"] = r["origin_city"].astype(str) + " – " + r["destination_city"].astype(str)
    if q:
        r = r[(r["rute_kota"] + " " + r["rute"]).str.lower().str.contains(q, regex=False)]
    r = r.sort_values("itinerary", ascending=False)
    st.caption(f"{n(len(r))} rute. Menampilkan 100 teratas. 'langsung' = jumlah itinerary yang diduga penerbangan langsung (0 = hanya dilayani lewat transit).")
    st.dataframe(r.head(100)[["rute_kota", "rute", "itinerary_per_hari", "langsung", "median_harga"]], hide_index=True, width="stretch")
    st.subheader("Peta harga antar 12 hub (median, penerbangan langsung)")
    h = f[f["from_airport"].isin(HUBS) & f["to_airport"].isin(HUBS) & f["trip_type"].eq("Diduga langsung")]
    if h.empty:
        st.info("Tidak ada itinerary langsung antar hub untuk filter ini.")
    else:
        m = h.groupby(["from_airport", "to_airport"], observed=True)["price_idr"].agg(median="median", n="size").reset_index()
        m["from_airport"] = m["from_airport"].astype(str); m["to_airport"] = m["to_airport"].astype(str)
        st.altair_chart(alt.Chart(m).mark_rect().encode(
            x=alt.X("to_airport:N", sort=HUBS, title="Tujuan"), y=alt.Y("from_airport:N", sort=HUBS, title="Asal"),
            color=alt.Color("median:Q", scale=alt.Scale(scheme="blues"), title="Median (Rp)"),
            tooltip=["from_airport:N", "to_airport:N", alt.Tooltip("median:Q", format=",.0f"), "n:Q"]).properties(height=420), width="stretch")

with tab4:
    st.error("Kursi terjual belum bisa dihitung.")
    st.markdown("""
- Kolom `seat_available` bernilai 0 di semua baris, bagasi 0, tipe pesawat kosong.
- Tiap tanggal keberangkatan hanya diambil sekali (H-1), jadi selisih antarwaktu tidak bisa dihitung.
- Nomor penerbangan berupa hash, bukan nomor asli.

**Yang harus dibereskan:** (1) perbaiki pengambilan `seat_available` di scraper tiket.com, (2) ambil tiap tanggal beberapa kali (mis. H-30, H-14, H-7, H-3, H-1) dengan nomor penerbangan asli, (3) isi tipe pesawat dan tabel kapasitas kursi.

**Rumus saat data ada:** terjual dalam selang waktu = sisa kursi awal − sisa kursi akhir (batas bawah); tingkat keterisian = terjual ÷ kapasitas.
""")
    cov = df.groupby("departure_date").size().reset_index(name="baris")
    st.subheader("Cakupan data per tanggal keberangkatan (semua filter dilepas)")
    st.altair_chart(alt.Chart(cov).mark_bar(color="#2b6cdb").encode(x=alt.X("departure_date:T", title=None), y=alt.Y("baris:Q", title="Baris"),
                    tooltip=["departure_date:T", "baris:Q"]).properties(height=240), width="stretch")
    st.caption("Tanggal dengan cakupan di bawah 80% median (23 dan 27 Sep) serta bisnis 4 Sep (volume anomali) sudah dikeluarkan.")
