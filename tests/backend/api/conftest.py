"""The API with a database of its own, and Telegram faked."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.src.telegram import login as steps
from tests.fakes import FakeClient, LoginClient

ADA = {
    "first_name": "Ada", "last_name": "Obi", "email": "Ada@Example.com", "username": "Ada_1",
    "password": "correct horse", "date_of_birth": "1990-05-01",
}


@pytest.fixture
def api(database: Path) -> Iterator[TestClient]:
    from backend.src.main import create_app

    with TestClient(create_app(), raise_server_exceptions=False) as client:
        yield client


@pytest.fixture
def ada(api: TestClient) -> TestClient:
    """Logged in the way the Android app is."""
    answer = api.post("/api/auth/register", json=ADA)
    assert answer.status_code == 201, answer.text
    api.cookies.clear()
    api.headers["Authorization"] = f"Bearer {answer.json()['access_token']}"
    return api


@pytest.fixture
def telegram(monkeypatch: pytest.MonkeyPatch, fake: FakeClient) -> LoginClient:
    """Both the steps of logging in and the channel list."""
    client = LoginClient()
    monkeypatch.setattr(steps, "make_client", lambda login, updates=True: client.opened(updates))
    return client
