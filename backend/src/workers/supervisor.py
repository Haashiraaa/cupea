"""Keeps one task running per route, and follows the database: a route that is switched on, off or
changed is started, stopped or restarted within seconds.

A route that breaks is tried again, after 5 seconds at first and up to 5 minutes later. One that
needs its owner (Telegram ended the login, a channel was locked) is marked as failed and left alone.
One route breaking never touches another.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass

from sqlalchemy.exc import SQLAlchemyError

from backend.src.exceptions.errors import (
    ChannelError,
    ConfigError,
    CupeaError,
    EncryptionError,
    NotSignedIn,
    PluginError,
)
from backend.src.logger import logger, report_error
from backend.src.schemas import Job, RouteState

LOOK_EVERY_S = 2.0
ALIVE_EVERY_S = 30.0
FIRST_WAIT_S = 5.0
LONGEST_WAIT_S = 300.0
STEADY_S = 300.0  # after running this long, the next break counts as the first again

NEEDS_OWNER = (NotSignedIn, ChannelError, ConfigError, EncryptionError, PluginError)

Load = Callable[[], list[Job]]
Work = Callable[[Job, Callable[[], None]], Awaitable[None]]
"""Copies for one job until cancelled, and calls the function once it has started."""


def write_nothing(route_id: int, state: RouteState, note: str | None) -> None:
    """For a dry run."""


@dataclass
class Slot:
    job: Job
    task: asyncio.Task[None] | None = None
    started: float = 0
    due: float = 0
    wait: float = FIRST_WAIT_S
    given_up: bool = False


class Supervisor:
    def __init__(
        self,
        load: Load,
        work: Work,
        write_state: Callable[[int, RouteState, str | None], None] = write_nothing,
        write_alive: Callable[[list[int]], None] = lambda ids: None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.load = load
        self.work = work
        self.write_state = write_state
        self.write_alive = write_alive
        self.clock = clock
        self.slots: dict[int, Slot] = {}
        self.alive_due = 0.0

    async def run(self) -> None:
        try:
            while True:
                try:
                    await self.look()
                except SQLAlchemyError as exc:  # what already runs goes on running
                    report_error("the database could not be read or written; trying again", exc, "supervisor")
                await asyncio.sleep(LOOK_EVERY_S)
        finally:
            for route_id in list(self.slots):
                await self.drop(route_id)

    async def look(self) -> None:
        """One round: compares what runs with what should."""
        wanted = {job.route_id: job for job in self.load()}
        for route_id, slot in list(self.slots.items()):
            if wanted.get(route_id) != slot.job:
                await self.drop(route_id)
        for route_id, job in wanted.items():
            self.look_after(self.slots.setdefault(route_id, Slot(job)))
        if self.slots and self.clock() >= self.alive_due:
            self.write_alive(list(self.slots))
            self.alive_due = self.clock() + ALIVE_EVERY_S

    async def drop(self, route_id: int) -> None:
        """Waits until it has really ended: the next one may use the same login."""
        task = self.slots.pop(route_id).task
        if task is not None:
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            logger.info(f"route {route_id}: stopped")

    def look_after(self, slot: Slot) -> None:
        if slot.task is not None and slot.task.done():
            self.ended(slot, slot.task)
        if slot.task is None and not slot.given_up and self.clock() >= slot.due:
            slot.started = self.clock()
            slot.task = asyncio.create_task(self.start(slot.job))

    async def start(self, job: Job) -> None:
        def ready() -> None:
            logger.info(f"route {job.route_id}: copying")
            self.write_state(job.route_id, RouteState.COPYING, None)

        await self.work(job, ready)

    def ended(self, slot: Slot, task: asyncio.Task[None]) -> None:
        """Writes the state first: if that fails, the next round comes back here."""
        exc = None if task.cancelled() else task.exception()
        if isinstance(exc, NEEDS_OWNER):
            self.tell(slot, RouteState.FAILED, str(exc))
            slot.task, slot.given_up = None, True
            return
        if exc is not None and not isinstance(exc, CupeaError):
            report_error(f"route {slot.job.route_id} broke", exc, "supervisor")
        self.tell(slot, RouteState.RETRYING, str(exc) if isinstance(exc, CupeaError) else "Something went wrong")
        slot.task = None
        if self.clock() - slot.started >= STEADY_S:
            slot.wait = FIRST_WAIT_S
        slot.due = self.clock() + slot.wait
        slot.wait = min(slot.wait * 2, LONGEST_WAIT_S)

    def tell(self, slot: Slot, state: RouteState, note: str) -> None:
        logger.warning(f"route {slot.job.route_id}: {state}, {note}")
        self.write_state(slot.job.route_id, state, note)
