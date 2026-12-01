"""Peta UMKM & Kampus Indonesia.

Jalankan dengan: streamlit run app.py
Semua nama dan atribut lokasi pada data/lokasi.csv adalah data demonstrasi.
"""

from __future__ import annotations

from html import escape
from pathlib import Path
from urllib.parse import quote

import folium
import pandas as pd
import streamlit as st
from folium.plugins import MarkerCluster
from streamlit_folium import st_folium

from peta_core import (
    REQUIRED_COLUMNS,
    cluster_locations,
    filter_locations,
    recommend_locations,
    validate_dataframe,
)

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "lokasi.csv"

st.set_page_config(
    page_title="Peta UMKM & Kampus Indonesia",
    page_icon="🗺️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
      .block-container {padding-top: 1.4rem; padding-bottom: 2rem;}
      [data-testid="stMetric"] {
        background: rgba(240, 248, 255, .65); border: 1px solid #dbeafe;
        padding: .75rem; border-radius: .8rem;
      }
      .app-note {color: #475569; font-size: .93rem;}
      .legend {
        background: white; padding: 10px 12px; border: 1px solid #cbd5e1;
        border-radius: 8px; line-height: 1.8; font-size: 13px; color: #0f172a;
      }
      .dot {display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 5px;}
    </style>
    """,
    unsafe_allow_html=True,
)

CITY_PRESETS = {
    "Jakarta": (-6.2000, 106.8167),
    "Bandung": (-6.9147, 107.6098),
    "Yogyakarta": (-7.7956, 110.3695),
    "Surabaya": (-7.2575, 112.7521),
    "Medan": (3.5952, 98.6722),
    "Denpasar": (-8.6705, 115.2126),
    "Makassar": (-5.1477, 119.4327),
    "Jayapura": (-2.5916, 140.6690),
}
CLUSTER_COLORS = ["#2563eb", "#16a34a", "#ea580c", "#9333ea", "#0891b2", "#e11d48"]


@st.cache_data(show_spinner=False)
def load_default_data() -> pd.DataFrame:
    data = pd.read_csv(DATA_PATH)
    return validate_dataframe(data)


def make_map(data: pd.DataFrame, user_lat: float, user_lon: float) -> folium.Map:
    """Buat peta Folium dengan marker berwarna menurut cluster."""
    center = [float(data["latitude"].mean()), float(data["longitude"].mean())]
    initial_zoom = 12 if len(data) == 1 else 5
    fmap = folium.Map(location=center, zoom_start=initial_zoom, tiles="OpenStreetMap", control_scale=True)
    marker_group = MarkerCluster(name="Lokasi", options={"showCoverageOnHover": False}).add_to(fmap)

    for row in data.itertuples(index=False):
        color = CLUSTER_COLORS[(int(row.cluster) - 1) % len(CLUSTER_COLORS)]
        popup_html = f"""
        <div style="font-family:Arial,sans-serif;min-width:210px">
          <h4 style="margin:0 0 6px 0">{escape(str(row.nama))}</h4>
          <b>{escape(str(row.kategori))}</b> · {escape(str(row.jenis))}<br>
          {escape(str(row.kota))}, {escape(str(row.provinsi))}<br>
          ⭐ {float(row.rating):.1f} · {int(row.jumlah_ulasan)} ulasan<br>
          Cluster geografis: <b>{int(row.cluster)}</b><br>
          <span>{escape(str(row.jam_buka))}</span>
        </div>
        """
        folium.CircleMarker(
            location=[float(row.latitude), float(row.longitude)],
            radius=9,
            color="white",
            weight=2,
            fill=True,
            fill_color=color,
            fill_opacity=0.9,
            tooltip=f"{row.nama} — {row.kategori}",
            popup=folium.Popup(popup_html, max_width=300),
        ).add_to(marker_group)

    folium.Marker(
        location=[user_lat, user_lon],
        tooltip="Titik acuan rekomendasi",
        icon=folium.Icon(color="red", icon="user", prefix="fa"),
    ).add_to(fmap)

    if len(data) > 1:
        south = min(float(data["latitude"].min()), user_lat)
        north = max(float(data["latitude"].max()), user_lat)
        west = min(float(data["longitude"].min()), user_lon)
        east = max(float(data["longitude"].max()), user_lon)
        fmap.fit_bounds([[south, west], [north, east]], padding=(25, 25))

    legend_items = "".join(
        '<span style="display:inline-block;width:10px;height:10px;border-radius:50%;'
        f'margin-right:5px;background:{CLUSTER_COLORS[i]}"></span>Cluster {i + 1}<br>'
        for i in range(min(int(data["cluster"].nunique()), len(CLUSTER_COLORS)))
    )
    legend = folium.Element(
        '<div style="position:fixed;bottom:30px;left:30px;z-index:9999;background:white;'
        'padding:10px 12px;border:1px solid #cbd5e1;border-radius:8px;line-height:1.8;'
        'font:13px Arial,sans-serif;color:#0f172a">'
        f"<b>Legenda</b><br>{legend_items}"
        '<span style="color:#dc2626">●</span> Titik acuan pengguna</div>'
    )
    fmap.get_root().html.add_child(legend)
    return fmap


def location_label(row: pd.Series) -> str:
    return f'{row["nama"]} — {row["kota"]}, {row["provinsi"]}'


st.title("🗺️ Peta UMKM & Kampus Indonesia")
st.markdown(
    '<div class="app-note">Eksplorasi lokasi, clustering geografis K-Means, dan rekomendasi '
    "berbasis jarak/rating. <b>Seluruh data bawaan bersifat fiksi/demonstrasi, bukan direktori resmi.</b></div>",
    unsafe_allow_html=True,
)

try:
    raw_data = load_default_data().copy()
except (FileNotFoundError, ValueError, pd.errors.ParserError) as exc:
    st.error(f"Data bawaan tidak dapat dimuat: {exc}")
    st.stop()

with st.sidebar:
    st.header("⚙️ Kontrol")
    uploaded_file = st.file_uploader(
        "Unggah CSV sendiri (opsional)",
        type=["csv"],
        help=f"Kolom wajib: {', '.join(REQUIRED_COLUMNS)}",
    )
    if uploaded_file is not None:
        try:
            candidate = pd.read_csv(uploaded_file)
            raw_data = validate_dataframe(candidate).copy()
            st.success(f"CSV aktif: {len(raw_data)} lokasi")
        except (ValueError, pd.errors.ParserError, UnicodeDecodeError) as exc:
            st.error(f"CSV ditolak; data bawaan tetap digunakan. {exc}")

    st.subheader("Filter lokasi")
    query = st.text_input("Cari nama/jenis/kota", placeholder="Contoh: kopi atau Bandung")
    all_categories = sorted(raw_data["kategori"].dropna().unique().tolist())
    all_provinces = sorted(raw_data["provinsi"].dropna().unique().tolist())
    selected_categories = st.multiselect("Kategori", all_categories, default=all_categories)
    selected_provinces = st.multiselect("Provinsi", all_provinces, default=all_provinces)
    min_rating = st.slider("Rating minimum", 0.0, 5.0, 0.0, 0.5)

    st.subheader("Titik acuan")
    preset = st.selectbox("Pilih kota acuan", list(CITY_PRESETS) + ["Koordinat manual"])
    if preset == "Koordinat manual":
        user_lat = float(st.number_input("Latitude", -90.0, 90.0, -6.2000, format="%.6f"))
        user_lon = float(st.number_input("Longitude", -180.0, 180.0, 106.8167, format="%.6f"))
    else:
        user_lat, user_lon = CITY_PRESETS[preset]
        st.caption(f"{preset}: {user_lat:.4f}, {user_lon:.4f}")

    st.subheader("Pengaturan ML")
    max_clusters = max(1, min(6, len(raw_data)))
    if max_clusters == 1:
        n_clusters = 1
        st.info("Clustering dinonaktifkan karena hanya ada satu lokasi.")
    else:
        n_clusters = st.slider("Jumlah cluster K-Means", 2, max_clusters, min(4, max_clusters))
    top_n = st.slider("Jumlah rekomendasi", 1, 10, 5)

filtered = filter_locations(
    raw_data,
    query=query,
    categories=selected_categories,
    provinces=selected_provinces,
    min_rating=min_rating,
)

metric_columns = st.columns(4)
metric_columns[0].metric("Lokasi tampil", len(filtered), f"dari {len(raw_data)} data")
metric_columns[1].metric("UMKM", int((filtered["kategori"] == "UMKM").sum()))
metric_columns[2].metric("Kampus", int((filtered["kategori"] == "Kampus").sum()))
metric_columns[3].metric(
    "Rating rata-rata",
    f'{filtered["rating"].mean():.2f}' if not filtered.empty else "—",
)

map_tab, recommendation_tab, analysis_tab, about_tab = st.tabs(
    ["🗺️ Peta", "✨ Rekomendasi", "📊 Analisis & Data", "ℹ️ Tentang"]
)

with map_tab:
    if filtered.empty:
        st.warning("Tidak ada lokasi yang cocok. Longgarkan filter atau hapus kata pencarian.")
    else:
        effective_clusters = min(n_clusters, len(filtered))
        try:
            mapped_data, inertia = cluster_locations(filtered, effective_clusters)
        except ValueError as exc:
            st.error(str(exc))
            st.stop()

        st.caption(
            f"Warna menunjukkan {effective_clusters} cluster geografis. "
            f"Inertia K-Means: {inertia:,.0f} km². Klik marker untuk melihat detail."
        )
        fmap = make_map(mapped_data, user_lat, user_lon)
        st_folium(fmap, height=540, use_container_width=True, returned_objects=[])

        selected_name = st.selectbox(
            "Lihat detail lokasi",
            mapped_data.apply(location_label, axis=1).tolist(),
        )
        selected = mapped_data.loc[
            mapped_data.apply(location_label, axis=1) == selected_name
        ].iloc[0]
        detail_left, detail_right = st.columns([2, 1])
        with detail_left:
            st.subheader(selected["nama"])
            st.write(
                f'**{selected["kategori"]} · {selected["jenis"]}**  \n'
                f'{selected["alamat"]}  \n'
                f'{selected["deskripsi"]}'
            )
            st.write(
                f'🕒 {selected["jam_buka"]} · ⭐ {selected["rating"]:.1f} '
                f'({int(selected["jumlah_ulasan"])} ulasan) · Cluster {int(selected["cluster"])}'
            )
        with detail_right:
            route_query = quote(
                f'{user_lat},{user_lon};{selected["latitude"]},{selected["longitude"]}'
            )
            st.link_button(
                "📍 Buka rute di OpenStreetMap",
                f"https://www.openstreetmap.org/directions?engine=fossgis_osrm_foot&route={route_query}",
            )
            st.caption(
                f'Koordinat: {selected["latitude"]:.5f}, {selected["longitude"]:.5f}. '
                "Tautan rute memerlukan koneksi internet."
            )

with recommendation_tab:
    st.subheader("Rekomendasi lokasi berbasis skor transparan")
    st.write(
        "Skor menggabungkan **rating (55%)**, **jumlah ulasan (15%)**, dan "
        "**kedekatan dari titik acuan (30%)**. Filter di sidebar ikut diterapkan."
    )
    recommendations = recommend_locations(filtered, user_lat, user_lon, top_n=top_n)
    if recommendations.empty:
        st.info("Belum ada rekomendasi karena hasil filter kosong.")
    else:
        display_recommendations = recommendations[
            [
                "nama",
                "kategori",
                "kota",
                "provinsi",
                "rating",
                "jumlah_ulasan",
                "distance_km",
                "recommendation_score",
            ]
        ].copy()
        display_recommendations["distance_km"] = display_recommendations["distance_km"].round(1)
        display_recommendations["recommendation_score"] = display_recommendations[
            "recommendation_score"
        ].round(1)
        st.dataframe(
            display_recommendations,
            hide_index=True,
            width="stretch",
            column_config={
                "nama": "Nama",
                "kategori": "Kategori",
                "kota": "Kota",
                "provinsi": "Provinsi",
                "rating": st.column_config.NumberColumn("Rating", format="%.1f"),
                "jumlah_ulasan": "Ulasan",
                "distance_km": st.column_config.NumberColumn("Jarak (km)", format="%.1f"),
                "recommendation_score": st.column_config.ProgressColumn(
                    "Skor rekomendasi", min_value=0.0, max_value=100.0, format="%.1f"
                ),
            },
        )
        best = recommendations.iloc[0]
        st.success(
            f'Pilihan teratas: **{best["nama"]}**, {best["kota"]} — '
            f'{best["distance_km"]:.1f} km, skor {best["recommendation_score"]:.1f}/100.'
        )
        st.caption(
            "Skor adalah peringkat heuristik untuk demonstrasi, bukan jaminan kualitas. "
            "Jarak haversine adalah jarak garis lurus, bukan jarak tempuh jalan."
        )

with analysis_tab:
    if filtered.empty:
        st.warning("Tidak ada data untuk dianalisis.")
    else:
        chart_left, chart_right = st.columns(2)
        with chart_left:
            st.subheader("Jumlah per kategori")
            category_counts = filtered["kategori"].value_counts().rename("Jumlah")
            st.bar_chart(category_counts)
        with chart_right:
            st.subheader("Lokasi per provinsi")
            province_counts = filtered["provinsi"].value_counts().rename("Jumlah")
            st.bar_chart(province_counts)

        st.subheader("Data hasil filter")
        st.dataframe(filtered, hide_index=True, width="stretch")
        st.download_button(
            "⬇️ Unduh hasil filter (CSV)",
            data=filtered.to_csv(index=False).encode("utf-8-sig"),
            file_name="hasil_filter_lokasi.csv",
            mime="text/csv",
        )

with about_tab:
    st.subheader("Cara pakai singkat")
    st.markdown(
        """
1. Gunakan **filter** di sidebar untuk memilih kategori, provinsi, rating, atau kata kunci.
2. Pada tab **Peta**, klik marker atau pilih lokasi untuk melihat detail.
3. Pilih **titik acuan**, lalu buka tab **Rekomendasi** untuk melihat skor dan jarak.
4. Ubah jumlah **cluster K-Means** untuk membandingkan pengelompokan geografis.
5. Unduh data hasil filter pada tab **Analisis & Data**.
6. Untuk data sendiri, unggah CSV dengan skema yang sama melalui sidebar.
        """
    )
    st.subheader("Batasan dan etika data")
    st.markdown(
        """
- Data bawaan adalah contoh sintetis; ganti dengan data terverifikasi sebelum publikasi.
- K-Means hanya memakai posisi geografis, bukan menilai kualitas lokasi.
- Rekomendasi bersifat heuristik dan dapat dipengaruhi bias rating/jumlah ulasan.
- Jangan mengunggah data pribadi atau lokasi sensitif tanpa izin.
- Tile peta © kontributor OpenStreetMap; penggunaan produksi harus mengikuti kebijakan layanan OSM.
        """
    )
    st.code("streamlit run app.py", language="bash")
