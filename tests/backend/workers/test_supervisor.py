"""Starting, stopping and retrying, with the clock and the work both faked."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import replace

from backend.src.exceptions.errors import ChannelError, SourceError
from backend.src.schemas import Job, RouteState
from backend.src.workers.supervisor import Supervisor

ONE = Job(1, "telegram", "telegram", (-1,), -9, 5, "hash", "session")
TWO = replace(ONE, route_id=2)


class World:
    def __init__(self) -> None:
        self.jobs = [ONE]
        self.now = 0.0
        self.errors: dict[int, Exception] = {}
        self.starts: list[Job] = []
        self.running: set[int] = set()
        self.told: list[tuple[int, RouteState]] = []
        self.alive: list[list[int]] = []
        self.supervisor = Supervisor(
            lambda: list(self.jobs), self.work, lambda i, s, note: self.told.append((i, s)), self.alive.append,
            clock=lambda: self.now)

    async def work(self, job: Job, ready: Callable[[], None]) -> None:
        assert job.route_id not in self.running, "the old one had not ended"
        self.starts.append(job)
        self.running.add(job.route_id)
        try:
            if job.route_id in self.errors:
                raise self.errors[job.route_id]
            ready()
            await asyncio.sleep(3600)
        finally:
            await asyncio.sleep(0)  # closing a connection takes a moment
            self.running.discard(job.route_id)

    async def look(self) -> None:
        await self.supervisor.look()
        for _ in range(5):
            await asyncio.sleep(0)


def test_it_follows_what_is_switched_on_off_and_changed() -> None:
    async def go() -> None:
        world = World()
        world.jobs = [ONE, TWO]
        await world.look()
        await world.look()
        assert world.starts == [ONE, TWO] and world.running == {1, 2}
        changed = replace(ONE, chats=(-1, -2))
        world.jobs = [changed]
        await world.look()
        assert world.starts == [ONE, TWO, changed] and world.running == {1}

    asyncio.run(go())


def test_a_break_is_tried_again_later_and_later_and_leaves_the_others_alone() -> None:
    async def go() -> None:
        world = World()
        world.jobs = [ONE, TWO]
        world.errors[1] = SourceError("down")
        tries = []
        for second in range(0, 40):
            world.now = float(second)
            before = world.starts.count(ONE)
            await world.look()
            if world.starts.count(ONE) > before:
                tries.append(second)
        assert tries == [0, 6, 17, 38]  # waits 5, 10 and 20 seconds, counted from noticing
        assert world.starts.count(TWO) == 1
        assert (1, RouteState.RETRYING) in world.told

    asyncio.run(go())


def test_what_needs_the_owner_is_not_tried_again() -> None:
    async def go() -> None:
        world = World()
        world.errors[1] = ChannelError("locked")
        for second in range(0, 1000, 10):
            world.now = float(second)
            await world.look()
        assert world.starts == [ONE] and world.told == [(1, RouteState.FAILED)]

    asyncio.run(go())


def test_it_says_that_it_is_alive_every_half_minute() -> None:
    async def go() -> None:
        world = World()
        for second in range(0, 61, 2):
            world.now = float(second)
            await world.look()
        assert world.alive == [[1], [1], [1]]

    asyncio.run(go())
