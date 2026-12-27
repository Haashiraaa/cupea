"""A fake Telegram for the backend tests."""

from __future__ import annotations

from collections.abc import Iterator

import pytest

from backend.src.telegram import client as telegram
from tests.fakes import FakeClient


@pytest.fixture
def fake(monkeypatch: pytest.MonkeyPatch) -> Iterator[FakeClient]:
    """Every connection the app opens is this one."""
    client = FakeClient()
    monkeypatch.setattr(telegram, "make_client", lambda login, updates=True: client.opened(updates))
    yield client
    telegram._open.clear()
