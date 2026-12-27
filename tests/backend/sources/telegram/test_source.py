"""Reading channels through a login."""

from __future__ import annotations

import asyncio
from types import SimpleNamespace

import pytest
from telethon.errors import AuthKeyDuplicatedError, AuthKeyUnregisteredError

from backend.src.exceptions.errors import ChannelError, NotSignedIn, SourceError
from backend.src.schemas import Message
from backend.src.sources import TelegramSource
from tests.fakes import LOGIN, OTHER, OWN, PREMIUM, FakeClient, dialog, event, message


def source(*chats: int) -> TelegramSource:
    return TelegramSource({**dict(LOGIN), "chats": list(chats)})


def listen(*chats: int) -> list[Message]:
    got: list[Message] = []

    async def handle(message: Message) -> None:
        got.append(message)

    async def go() -> None:
        reader = source(*chats)
        await reader.open()
        try:
            with pytest.raises(SourceError, match="closed the connection"):
                await reader.listen(handle)
        finally:
            await reader.close()

    asyncio.run(go())
    return got


def test_only_the_picked_channels_are_read(fake: FakeClient) -> None:
    fake.events = [event(1), event(2, OTHER), event(3, OWN)]
    assert listen(PREMIUM, OTHER) == [message(1), message(2, OTHER)]
    assert not fake.connected and not fake.handlers


def test_posts_made_by_the_same_account_are_read_too(fake: FakeClient) -> None:
    fake.events = [event(1, out=True)]
    assert listen(PREMIUM) == [message(1)]


@pytest.mark.parametrize("locked", [event(1, protected_message=True), event(1, protected_chat=True)])
def test_copying_stops_when_the_owner_turns_it_off_later(fake: FakeClient, locked: SimpleNamespace) -> None:
    fake.events = [locked, event(2)]
    assert listen(PREMIUM) == [message(2)]


def test_a_locked_channel_is_refused_at_the_start(fake: FakeClient) -> None:
    fake.dialogs = [dialog(PREMIUM, "Premium", protected=True)]
    with pytest.raises(ChannelError, match="turned copying off"):
        asyncio.run(source(PREMIUM).open())


@pytest.mark.parametrize("error", [AuthKeyUnregisteredError(None), AuthKeyDuplicatedError(None)])
def test_a_login_ended_elsewhere_says_to_log_in_again(fake: FakeClient, error: Exception) -> None:
    fake.end = error

    async def go() -> None:
        reader = source(PREMIUM)
        await reader.open()
        await reader.listen(lambda m: asyncio.sleep(0))

    with pytest.raises(NotSignedIn, match="Connect Telegram again"):
        asyncio.run(go())
