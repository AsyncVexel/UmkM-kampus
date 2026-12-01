"""Smoke test UI berbasis Streamlit AppTest (tanpa browser)."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def run_app() -> AppTest:
    app = AppTest.from_file(str(APP_PATH), default_timeout=30)
    app.run()
    assert not app.exception
    return app


def test_app_initial_render():
    app = run_app()
    assert "Peta UMKM" in app.title[0].value
    assert len(app.tabs) == 4
    assert app.metric[0].value == "42"


def test_app_search_bandung():
    app = run_app()
    app.text_input[0].set_value("Bandung")
    app.run()
    assert not app.exception
    assert app.metric[0].value == "2"


def test_app_handles_no_search_result():
    app = run_app()
    app.text_input[0].set_value("lokasi-yang-tidak-ada-123")
    app.run()
    assert not app.exception
    assert app.metric[0].value == "0"
    assert any("Tidak ada lokasi" in warning.value for warning in app.warning)
