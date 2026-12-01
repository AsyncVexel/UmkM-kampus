from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from peta_core import (
    REQUIRED_COLUMNS,
    cluster_locations,
    filter_locations,
    haversine_km,
    recommend_locations,
    validate_dataframe,
)

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "lokasi.csv"


@pytest.fixture()
def sample_data() -> pd.DataFrame:
    data = pd.read_csv(DATA_PATH)
    return validate_dataframe(data)


def test_haversine_zero_and_symmetry():
    assert haversine_km(-6.2, 106.8, -6.2, 106.8) == pytest.approx(0.0)
    forward = haversine_km(-6.2, 106.8, -6.9147, 107.6098)
    backward = haversine_km(-6.9147, 107.6098, -6.2, 106.8)
    assert forward == pytest.approx(backward)


def test_haversine_jakarta_bandung_reasonable():
    distance = haversine_km(-6.2, 106.8167, -6.9147, 107.6098)
    assert 100 < distance < 140


def test_haversine_supports_arrays():
    distances = haversine_km(0, 0, np.array([0.0, 1.0]), np.array([0.0, 1.0]))
    assert distances.shape == (2,)
    assert distances[0] == pytest.approx(0.0)
    assert distances[1] > distances[0]


def test_filter_combines_query_category_province_and_rating(sample_data):
    result = filter_locations(
        sample_data,
        query="kopi",
        categories=["UMKM"],
        provinces=["Jawa Barat"],
        min_rating=4.5,
    )
    assert len(result) == 1
    assert result.iloc[0]["id"] == "UMK007"


def test_filter_query_is_case_insensitive_and_literal(sample_data):
    upper = filter_locations(sample_data, query="BANDUNG")
    lower = filter_locations(sample_data, query="bandung")
    assert upper["id"].tolist() == lower["id"].tolist()
    assert len(lower) == 2
    # Karakter regex diperlakukan sebagai teks biasa, bukan pola.
    assert filter_locations(sample_data, query="[").empty


def test_empty_multiselect_means_no_restriction(sample_data):
    result = filter_locations(sample_data, categories=[], provinces=[])
    assert len(result) == len(sample_data)


def test_recommendations_are_sorted_limited_and_have_distance(sample_data):
    result = recommend_locations(sample_data, -6.2, 106.8167, top_n=5)
    assert len(result) == 5
    assert result["distance_km"].ge(0).all()
    assert result["recommendation_score"].between(0, 100).all()
    assert result["recommendation_score"].is_monotonic_decreasing
    assert {"distance_km", "recommendation_score"}.issubset(result.columns)


def test_recommendation_max_distance(sample_data):
    result = recommend_locations(
        sample_data, -6.2, 106.8167, top_n=10, max_distance_km=150
    )
    assert not result.empty
    assert result["distance_km"].max() <= 150


def test_recommendation_empty_input_keeps_output_columns(sample_data):
    result = recommend_locations(sample_data.iloc[0:0], -6.2, 106.8167)
    assert result.empty
    assert {"distance_km", "recommendation_score"}.issubset(result.columns)

    no_nearby_result = recommend_locations(
        sample_data, -6.2, 106.8167, max_distance_km=0.001
    )
    assert no_nearby_result.empty
    assert {"distance_km", "recommendation_score"}.issubset(no_nearby_result.columns)


def test_clustering_is_reproducible_and_labels_are_complete(sample_data):
    subset = sample_data.head(12)
    first, inertia_first = cluster_locations(subset, n_clusters=3)
    second, inertia_second = cluster_locations(subset, n_clusters=3)
    assert first["cluster"].tolist() == second["cluster"].tolist()
    assert set(first["cluster"].unique()) == {1, 2, 3}
    assert inertia_first == pytest.approx(inertia_second)
    assert inertia_first >= 0


def test_clustering_rejects_invalid_cluster_count(sample_data):
    with pytest.raises(ValueError):
        cluster_locations(sample_data.head(2), n_clusters=3)
    with pytest.raises(ValueError):
        cluster_locations(sample_data.iloc[0:0], n_clusters=1)


def test_validation_rejects_missing_column_and_duplicate_id(sample_data):
    missing = sample_data.drop(columns=["rating"])
    with pytest.raises(ValueError, match="Kolom wajib"):
        validate_dataframe(missing)

    duplicate = sample_data.copy()
    duplicate.loc[1, "id"] = duplicate.loc[0, "id"]
    with pytest.raises(ValueError, match="unik"):
        validate_dataframe(duplicate)


def test_validation_rejects_invalid_coordinate_and_rating(sample_data):
    invalid_coordinate = sample_data.copy()
    invalid_coordinate.loc[0, "latitude"] = 100
    with pytest.raises(ValueError, match="Latitude"):
        validate_dataframe(invalid_coordinate)

    invalid_rating = sample_data.copy()
    invalid_rating.loc[0, "rating"] = 5.1
    with pytest.raises(ValueError, match="Rating"):
        validate_dataframe(invalid_rating)

    infinite_reviews = sample_data.copy()
    infinite_reviews["jumlah_ulasan"] = infinite_reviews["jumlah_ulasan"].astype(float)
    infinite_reviews.loc[0, "jumlah_ulasan"] = np.inf
    with pytest.raises(ValueError, match="tak hingga"):
        validate_dataframe(infinite_reviews)


def test_demo_dataset_contract(sample_data):
    assert len(sample_data) >= 40
    assert sample_data["id"].nunique() == len(sample_data)
    assert set(sample_data["kategori"]) == {"UMKM", "Kampus"}
    assert sample_data["provinsi"].nunique() >= 15
    assert set(REQUIRED_COLUMNS).issubset(sample_data.columns)
