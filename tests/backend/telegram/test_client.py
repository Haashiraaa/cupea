"""The shared connection."""

from __future__ import annotations

import asyncio

import pytest
from pydantic import SecretStr
from telethon.errors import AuthKeyUnregisteredError

from backend.src.exceptions.errors import NotSignedIn, SourceError
from backend.src.telegram.client import borrow, give_back, make_client
from tests.fakes import LOGIN, PREMIUM, FakeClient


def test_one_login_is_one_connection_closed_by_the_last_user(fake: FakeClient) -> None:
    async def go() -> None:
        first, second = await borrow(LOGIN), await borrow(LOGIN)
        assert first is second and fake.connects == 1
        assert PREMIUM in first.channels
        await give_back(first)
        assert fake.connected
        await give_back(second)
        assert not fake.connected
        await borrow(LOGIN)
        assert fake.connects == 2

    asyncio.run(go())


def test_telethon_never_waits_by_itself(fake: FakeClient) -> None:
    asyncio.run(borrow(LOGIN))
    assert fake.flood_sleep_threshold == 0


def test_not_logged_in(fake: FakeClient) -> None:
    with pytest.raises(NotSignedIn, match="copea setup telegram"):
        asyncio.run(borrow(LOGIN.model_copy(update={"session": SecretStr("")})))
    fake.authorized = False
    with pytest.raises(NotSignedIn, match="no longer accepts"):
        asyncio.run(borrow(LOGIN))
    assert not fake.connected


@pytest.mark.parametrize(("error", "expected"), [
    (AuthKeyUnregisteredError(None), NotSignedIn), (ConnectionError("down"), SourceError)])
def test_a_failed_start_is_explained_and_closed(
    fake: FakeClient, monkeypatch: pytest.MonkeyPatch, error: Exception, expected: type[Exception]
) -> None:
    async def fail() -> bool:
        raise error

    monkeypatch.setattr(fake, "is_user_authorized", fail)
    with pytest.raises(expected):
        asyncio.run(borrow(LOGIN))
    assert not fake.connected


def test_the_real_client_can_be_made_without_a_session() -> None:
    async def go() -> None:
        make_client(LOGIN.model_copy(update={"session": SecretStr("")}))

    asyncio.run(go())
