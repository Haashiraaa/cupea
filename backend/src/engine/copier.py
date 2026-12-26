"""The core: one message in, at most one message out.

A message is copied when it has text, is fresh, and was not seen before. It is marked as seen
BEFORE it is sent, so a crash in between can lose a message but never send it twice: for a trading
signal, a second order is worse than a missed one.

A copy gets a new time wherever it lands, so an old message would look new there. That is why
freshness is checked on every try, not only on the first.
"""

from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta

from backend.src.destinations.base import Destination
from backend.src.exceptions.errors import DestinationBusy
from backend.src.logger import logger, report_error
from backend.src.schemas import Message, Outcome

MIN_WAIT_S = 1.0  # between two tries, whatever the destination asks for

Claim = Callable[[Message], bool]
"""Marks a message as seen. False when it already was."""


def utc_now() -> datetime:
    return datetime.now(UTC)


class Copier:
    def __init__(
        self,
        destination: Destination,
        claim: Claim,
        max_age: timedelta,
        clock: Callable[[], datetime] = utc_now,
        sleep: Callable[[float], Awaitable[None]] = asyncio.sleep,
    ) -> None:
        self.destination = destination
        self.claim = claim
        self.max_age = max_age
        self.clock = clock
        self.sleep = sleep

    async def handle(self, message: Message) -> Outcome:
        """Never raises: one bad message must not stop the ones after it."""
        try:
            outcome = self.refusal(message) or await self.deliver(message)
        except Exception as exc:
            report_error(f"message {message.id} was not copied", exc, context=f"chat {message.chat_id}")
            outcome = Outcome.FAILED
        self.log(message, outcome)
        return outcome

    def refusal(self, message: Message) -> Outcome | None:
        """Why this message is not copied, or None. Asking also claims the message."""
        if not message.text.strip():
            return Outcome.EMPTY
        if not self.is_fresh(message):
            return Outcome.OLD
        return None if self.claim(message) else Outcome.SEEN

    def is_fresh(self, message: Message, after: float = 0) -> bool:
        """Whether the message is still young enough `after` seconds from now."""
        return self.clock() + timedelta(seconds=after) - message.posted_at <= self.max_age

    async def deliver(self, message: Message) -> Outcome:
        while True:
            try:
                await self.destination.send(message)
                return Outcome.COPIED
            except DestinationBusy as busy:
                wait = max(busy.wait, MIN_WAIT_S)
                if not self.is_fresh(message, after=wait):
                    raise
                logger.warning(f"message {message.id}: {busy}; trying again in {wait:g} s")
                await self.sleep(wait)

    def log(self, message: Message, outcome: Outcome) -> None:
        """Ids only: what the message says stays out of the logs."""
        age = (self.clock() - message.posted_at).total_seconds()
        line = f"message {message.id} from {message.chat_id}: {outcome.value} ({age:.1f} s after it was posted)"
        if outcome in (Outcome.OLD, Outcome.FAILED):
            logger.warning(line)
        else:
            logger.info(line)
