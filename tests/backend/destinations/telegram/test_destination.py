"""Posting to a channel through a login."""

from __future__ import annotations

import asyncio

import pytest
from telethon.errors import ChatWriteForbiddenError, FloodWaitError, RandomIdDuplicateError

from backend.src.destinations import TelegramDestination
from backend.src.destinations.telegram.destination import send_id
from backend.src.exceptions.errors import ChannelError, DestinationBusy, DestinationError
from tests.fakes import LOGIN, OTHER, OWN, PREMIUM, FakeClient, message


def send(*messages: object, chat: int = OWN) -> None:
    async def go() -> None:
        destination = TelegramDestination({**dict(LOGIN), "chat": chat})
        await destination.open()
        try:
            for one in messages:
                await destination.send(one)  # type: ignore[arg-type]
        finally:
            await destination.close()

    asyncio.run(go())


def test_the_text_is_posted_exactly_as_it_is(fake: FakeClient) -> None:
    send(message(text="**LONG** _BTC_ <b>"))
    [request] = fake.requests
    assert (request.peer, request.message, request.entities) == (OWN, "**LONG** _BTC_ <b>", None)


def test_the_same_message_always_has_the_same_id() -> None:
    first = send_id(message(1), OWN)
    assert first == send_id(message(1), OWN)
    others = {send_id(message(2), OWN), send_id(message(1, OTHER), OWN), send_id(message(1), OTHER)}
    assert first not in others and len(others) == 3
    assert -(2**63) <= first < 2**63


def test_a_repeat_that_telegram_already_has_counts_as_delivered(fake: FakeClient) -> None:
    fake.errors = [RandomIdDuplicateError(None)]
    send(message())


@pytest.mark.parametrize(("error", "wait"), [(FloodWaitError(None, capture=7), 7), (ConnectionError(), 2)])
def test_worth_trying_again(fake: FakeClient, error: Exception, wait: float) -> None:
    fake.errors = [error]
    with pytest.raises(DestinationBusy) as busy:
        send(message())
    assert busy.value.wait == wait


def test_not_worth_trying_again(fake: FakeClient) -> None:
    fake.errors = [ChatWriteForbiddenError(None)]
    with pytest.raises(DestinationError, match="ChatWriteForbiddenError") as refused:
        send(message())
    assert not isinstance(refused.value, DestinationBusy)


def test_a_channel_you_cannot_post_in_is_refused_at_the_start(fake: FakeClient) -> None:
    with pytest.raises(ChannelError, match="cannot post"):
        send(chat=PREMIUM)
