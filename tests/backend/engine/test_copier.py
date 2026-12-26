"""The core: fresh, not seen before, pass it on."""

from __future__ import annotations

import asyncio
import os
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.src.destinations.base import Destination
from backend.src.engine import copier as module
from backend.src.engine.copier import Copier
from backend.src.exceptions.errors import DestinationBusy, DestinationError
from backend.src.schemas import Message, Outcome
from tests.fakes import NOW, message


class Box(Destination):
    """Keeps what it is sent. Fails first with each error it was given."""

    name = "test-box"

    def __init__(self, *errors: Exception) -> None:
        super().__init__()
        self.errors = list(errors)
        self.sent: list[Message] = []

    async def send(self, message: Message) -> None:
        if self.errors:
            raise self.errors.pop(0)
        self.sent.append(message)


class World:
    """A copier with a clock that only moves when it sleeps."""

    def __init__(self, *errors: Exception) -> None:
        self.now = NOW
        self.seen: set[tuple[int, int]] = set()
        self.box = Box(*errors)
        self.copier = Copier(self.box, self.claim, timedelta(seconds=60), lambda: self.now, self.sleep)

    def claim(self, message: Message) -> bool:
        key = (message.chat_id, message.id)
        fresh = key not in self.seen
        self.seen.add(key)
        return fresh

    async def sleep(self, seconds: float) -> None:
        self.now += timedelta(seconds=seconds)

    def handle(self, message: Message) -> Outcome:
        return asyncio.run(self.copier.handle(message))


def test_a_new_message_is_passed_on_unchanged() -> None:
    world = World()
    signal = message(text="  **LONG** #BTC\n\nTP 1  ")
    assert world.handle(signal) is Outcome.COPIED
    assert world.box.sent == [signal]


def test_the_same_message_is_copied_once() -> None:
    world = World()
    world.handle(message())
    assert world.handle(message()) is Outcome.SEEN
    assert len(world.box.sent) == 1


@pytest.mark.parametrize("text", ["", " \n"])
def test_a_message_without_text_is_skipped(text: str) -> None:
    world = World()
    assert world.handle(message(text=text)) is Outcome.EMPTY
    assert not world.box.sent


@pytest.mark.parametrize(("age", "outcome"), [(60, Outcome.COPIED), (61, Outcome.OLD)])
def test_an_old_message_is_never_copied(age: int, outcome: Outcome) -> None:
    world = World()
    assert world.handle(message(at=NOW - timedelta(seconds=age))) is outcome


def test_it_waits_as_long_as_asked_and_tries_again() -> None:
    world = World(DestinationBusy("slow down", wait=20))
    assert world.handle(message()) is Outcome.COPIED
    assert world.now == NOW + timedelta(seconds=20)


def test_it_gives_up_rather_than_deliver_late() -> None:
    world = World(DestinationBusy("slow down", wait=61))
    assert world.handle(message()) is Outcome.FAILED
    assert world.now == NOW and not world.box.sent


def test_it_does_not_try_forever() -> None:
    world = World(*[DestinationBusy("down", wait=0)] * 1000)
    assert world.handle(message()) is Outcome.FAILED
    assert world.now <= NOW + timedelta(seconds=60)


def test_a_message_that_failed_is_not_sent_later_and_does_not_stop_the_next() -> None:
    world = World(DestinationError("refused"))
    assert world.handle(message(1)) is Outcome.FAILED
    assert world.handle(message(1)) is Outcome.SEEN
    assert world.handle(message(2)) is Outcome.COPIED


def test_a_message_is_marked_as_seen_before_it_is_sent() -> None:
    world = World()

    async def send(message: Message) -> None:
        assert (message.chat_id, message.id) in world.seen

    world.box.send = send  # type: ignore[method-assign]
    assert world.handle(message()) is Outcome.COPIED


def test_what_a_message_says_is_not_logged(monkeypatch: pytest.MonkeyPatch) -> None:
    lines: list[str] = []
    monkeypatch.setattr(module, "logger", SimpleNamespace(info=lines.append, warning=lines.append))
    World(DestinationError("refused")).handle(message(text="secret signal"))
    World().handle(message(text="secret signal"))
    errors = Path(os.environ["ERROR_LOG_DIR"], "errors_log.jsonl").read_text()
    assert len(lines) == 2 and "refused" in errors
    assert "secret signal" not in "".join(lines) + errors
