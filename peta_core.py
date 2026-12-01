"""Logika inti Peta UMKM & Kampus.

Modul ini sengaja tidak bergantung pada Streamlit agar mudah diuji dengan pytest.
"""

from __future__ import annotations

from typing import Iterable, Optional, Tuple

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

EARTH_RADIUS_KM = 6371.0088

REQUIRED_COLUMNS = [
    "id",
    "nama",
    "kategori",
    "jenis",
    "kota",
    "provinsi",
    "latitude",
    "longitude",
    "alamat",
    "rating",
    "jumlah_ulasan",
    "jam_buka",
    "deskripsi",
]


def validate_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Validasi skema dan nilai data, lalu kembalikan dataframe yang sama.

    Raises:
        ValueError: jika data kosong, kolom wajib tidak ada, ID duplikat,
            koordinat/rating tidak valid, atau nilai numerik tidak dapat dibaca.
    """
    if not isinstance(df, pd.DataFrame):
        raise ValueError("Data harus berupa pandas DataFrame.")
    if df.empty:
        raise ValueError("Data lokasi kosong. Tambahkan minimal satu baris.")

    missing = [column for column in REQUIRED_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"Kolom wajib belum ada: {', '.join(missing)}")

    if df["id"].isna().any() or df["id"].astype(str).str.strip().eq("").any():
        raise ValueError("Kolom id tidak boleh kosong.")
    if df["id"].duplicated().any():
        duplicates = df.loc[df["id"].duplicated(), "id"].astype(str).tolist()
        raise ValueError(f"ID lokasi harus unik. Duplikat: {', '.join(duplicates)}")

    for column in ["nama", "kategori", "kota", "provinsi"]:
        if df[column].isna().any() or df[column].astype(str).str.strip().eq("").any():
            raise ValueError(f"Kolom {column} tidak boleh kosong.")

    for column in ["latitude", "longitude", "rating", "jumlah_ulasan"]:
        numeric = pd.to_numeric(df[column], errors="coerce")
        if numeric.isna().any() or not np.isfinite(numeric.to_numpy(dtype=float)).all():
            raise ValueError(f"Kolom {column} harus berisi angka valid, bukan NaN atau tak hingga.")

    latitude = pd.to_numeric(df["latitude"], errors="coerce")
    longitude = pd.to_numeric(df["longitude"], errors="coerce")
    rating = pd.to_numeric(df["rating"], errors="coerce")
    reviews = pd.to_numeric(df["jumlah_ulasan"], errors="coerce")

    if not latitude.between(-90, 90).all():
        raise ValueError("Latitude harus berada pada rentang -90 sampai 90.")
    if not longitude.between(-180, 180).all():
        raise ValueError("Longitude harus berada pada rentang -180 sampai 180.")
    if not rating.between(0, 5).all():
        raise ValueError("Rating harus berada pada rentang 0 sampai 5.")
    if (reviews < 0).any():
        raise ValueError("Jumlah ulasan tidak boleh negatif.")

    return df


def haversine_km(
    lat1: float,
    lon1: float,
    lat2: np.ndarray | float,
    lon2: np.ndarray | float,
) -> np.ndarray | float:
    """Hitung jarak lingkaran besar (km) dengan rumus haversine.

    Parameter kedua pasangan koordinat dapat berupa array sehingga fungsi dapat
    menghitung jarak dari satu titik acuan ke banyak lokasi secara efisien.
    """
    lat1_rad = np.radians(lat1)
    lon1_rad = np.radians(lon1)
    lat2_rad = np.radians(lat2)
    lon2_rad = np.radians(lon2)

    delta_lat = lat2_rad - lat1_rad
    delta_lon = lon2_rad - lon1_rad
    a = (
        np.sin(delta_lat / 2.0) ** 2
        + np.cos(lat1_rad) * np.cos(lat2_rad) * np.sin(delta_lon / 2.0) ** 2
    )
    a = np.clip(a, 0.0, 1.0)
    distance = 2.0 * EARTH_RADIUS_KM * np.arcsin(np.sqrt(a))
    if np.ndim(distance) == 0:
        return float(distance)
    return distance


def filter_locations(
    df: pd.DataFrame,
    query: str = "",
    categories: Optional[Iterable[str]] = None,
    provinces: Optional[Iterable[str]] = None,
    min_rating: float = 0.0,
) -> pd.DataFrame:
    """Saring lokasi berdasarkan teks, kategori, provinsi, dan rating minimum.

    Daftar kategori/provinsi yang kosong atau None berarti tidak ada batasan.
    Pencarian teks bersifat case-insensitive dan mencakup nama, jenis, kota,
    provinsi, serta deskripsi.
    """
    result = df.copy()
    categories = list(categories or [])
    provinces = list(provinces or [])

    if categories:
        result = result[result["kategori"].isin(categories)]
    if provinces:
        result = result[result["provinsi"].isin(provinces)]

    result = result[pd.to_numeric(result["rating"], errors="coerce") >= min_rating]

    normalized_query = query.strip()
    if normalized_query:
        searchable = (
            result[["nama", "jenis", "kota", "provinsi", "deskripsi"]]
            .fillna("")
            .astype(str)
            .agg(" ".join, axis=1)
        )
        mask = searchable.str.contains(normalized_query, case=False, regex=False)
        result = result[mask]

    return result.reset_index(drop=True)


def recommend_locations(
    df: pd.DataFrame,
    user_lat: float,
    user_lon: float,
    top_n: int = 5,
    max_distance_km: Optional[float] = None,
) -> pd.DataFrame:
    """Rekomendasikan lokasi dengan gabungan rating, ulasan, dan kedekatan.

    Skor 0-100 bersifat transparan (bukan prediksi AI generatif):
      55% rating ternormalisasi + 15% popularitas log(jumlah ulasan)
      + 30% kedekatan exp(-jarak/250 km).

    Args:
        df: Data lokasi yang sudah divalidasi/difilter.
        user_lat: Latitude titik acuan pengguna.
        user_lon: Longitude titik acuan pengguna.
        top_n: Jumlah hasil maksimum.
        max_distance_km: Batas jarak opsional; None berarti tanpa batas.
    """
    if top_n < 1:
        raise ValueError("top_n harus minimal 1.")
    if not -90 <= user_lat <= 90 or not -180 <= user_lon <= 180:
        raise ValueError("Koordinat titik acuan tidak valid.")

    result = df.copy()
    if result.empty:
        result["distance_km"] = pd.Series(dtype=float)
        result["recommendation_score"] = pd.Series(dtype=float)
        return result

    distances = haversine_km(
        user_lat,
        user_lon,
        result["latitude"].to_numpy(dtype=float),
        result["longitude"].to_numpy(dtype=float),
    )
    result["distance_km"] = distances

    if max_distance_km is not None:
        if max_distance_km <= 0:
            raise ValueError("max_distance_km harus lebih besar dari 0.")
        result = result[result["distance_km"] <= max_distance_km].copy()

    if result.empty:
        result["recommendation_score"] = pd.Series(dtype=float)
        return result

    rating_score = result["rating"].astype(float).clip(0, 5) / 5.0
    review_values = result["jumlah_ulasan"].astype(float).clip(lower=0)
    max_log_reviews = float(np.log1p(review_values.max()))
    review_score = (
        np.log1p(review_values) / max_log_reviews
        if max_log_reviews > 0
        else pd.Series(0.0, index=result.index)
    )
    proximity_score = np.exp(-result["distance_km"] / 250.0)
    result["recommendation_score"] = 100.0 * (
        0.55 * rating_score + 0.15 * review_score + 0.30 * proximity_score
    )

    return result.sort_values(
        ["recommendation_score", "distance_km", "nama"],
        ascending=[False, True, True],
    ).head(top_n).reset_index(drop=True)


def _coordinates_to_local_xy(df: pd.DataFrame) -> np.ndarray:
    """Proyeksi equirectangular lokal ke kilometer untuk clustering geografis."""
    latitude = np.radians(df["latitude"].to_numpy(dtype=float))
    longitude = np.radians(df["longitude"].to_numpy(dtype=float))
    mean_latitude = float(np.mean(latitude))
    x = EARTH_RADIUS_KM * longitude * np.cos(mean_latitude)
    y = EARTH_RADIUS_KM * latitude
    return np.column_stack([x, y])


def cluster_locations(df: pd.DataFrame, n_clusters: int = 4) -> Tuple[pd.DataFrame, float]:
    """Kelompokkan lokasi secara geografis menggunakan K-Means.

    Kolom ``cluster`` ditambahkan dengan label 1..n_clusters. Nilai kedua yang
    dikembalikan adalah inertia K-Means. random_state dibuat tetap agar hasil
    demonstrasi dan pengujian dapat direproduksi.
    """
    if df.empty:
        raise ValueError("Clustering membutuhkan minimal satu lokasi.")
    if not 1 <= n_clusters <= len(df):
        raise ValueError("n_clusters harus berada antara 1 dan jumlah lokasi.")

    coordinates = _coordinates_to_local_xy(df)
    model = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
    labels = model.fit_predict(coordinates)
    result = df.copy()
    result["cluster"] = labels + 1
    return result, float(model.inertia_)
