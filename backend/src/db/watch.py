"""Says when anything in the database changed, so that the API can tell the screens at once.

The worker is another process, and SQLite calls nobody. It does keep a number that is different after
every change by somebody else, and reading that number costs next to nothing. One task reads it for
everybody who waits, and only while somebody does.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from backend.src.db.session import create_session
from backend.src.logger import report_error

LOOK_EVERY_S = 0.25
ELSEWHERE_S = 2  # a database other than SQLite has no such number: there it counts as changed this often


def change_number(session: Session) -> int:
    connection = session.connection()
    if connection.dialect.name != "sqlite":
        return int(time.monotonic() / ELSEWHERE_S)
    return connection.exec_driver_sql("PRAGMA data_version").scalar_one()


class Watch:
    def __init__(self, open_session: Callable[[], Session] = create_session) -> None:
        self.open_session = open_session
        self.waiting: set[asyncio.Event] = set()
        self.task: asyncio.Task[None] | None = None

    @contextmanager
    def changes(self) -> Iterator[asyncio.Event]:
        """An event that is set after every change. Clear it before reading, and no change is missed."""
        event = asyncio.Event()
        self.waiting.add(event)
        if self.task is None or self.task.done():
            self.task = asyncio.create_task(self.look())
        try:
            yield event
        finally:
            self.waiting.discard(event)

    async def look(self) -> None:
        while self.waiting:
            try:
                await self.follow()
            except SQLAlchemyError as exc:
                report_error("the database could not be watched; trying again", exc, "live updates")
                await asyncio.sleep(ELSEWHERE_S)

    async def follow(self) -> None:
        # one session for all of it: the number only compares with an earlier one of the same connection
        with self.open_session() as session:
            seen: int | None = None  # the first look tells everybody: something may have changed before it
            while self.waiting:
                number = change_number(session)
                if number != seen:
                    seen = number
                    for event in self.waiting:
                        event.set()
                await asyncio.sleep(LOOK_EVERY_S)


watch = Watch()
