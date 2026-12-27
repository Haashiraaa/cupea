"""The API gives out the app's screens too, when they are there."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.src.main import create_app


@pytest.fixture
def app(database: Path, tmp_path: Path) -> TestClient:
    folder = tmp_path / "dist"
    (folder / "assets").mkdir(parents=True)
    (folder / "index.html").write_text("<title>Cupea</title>")
    (folder / "assets" / "app-1a2b.js").write_text("run()")
    return TestClient(create_app(folder))


def test_the_page_is_always_fresh_and_may_only_load_its_own_files(app: TestClient) -> None:
    page = app.get("/")
    assert "<title>Cupea</title>" in page.text
    assert page.headers["cache-control"] == "no-cache"
    assert page.headers["content-security-policy"].startswith("default-src 'self'")


def test_assets_are_kept_by_the_browser(app: TestClient) -> None:
    assert "immutable" in app.get("/assets/app-1a2b.js").headers["cache-control"]


def test_the_api_comes_first_and_unknown_addresses_stay_unknown(app: TestClient) -> None:
    assert app.get("/api/health").json()["status"] == "ok"
    assert app.get("/api/nothing").status_code == 404
    assert app.get("/../../.env").status_code == 404


def test_without_the_files_there_is_only_the_api(database: Path, tmp_path: Path) -> None:
    api = TestClient(create_app(tmp_path / "none"))
    assert api.get("/").status_code == 404
    assert api.get("/api/health").status_code == 200


def test_a_short_address_leads_to_the_app_of_this_release(app: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("backend.src.version.version", lambda: "1.2.3")
    assert app.get("/get", follow_redirects=False).headers["location"] == "/#/get"
    assert app.get("/cupea.apk", follow_redirects=False).headers["location"].endswith("/cupea-v1.2.3/cupea.apk")
