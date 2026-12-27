"""The answer that stays open and tells how copying goes."""

from __future__ import annotations

import asyncio
from pathlib import Path

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.src.api.routes.live import tell, until_logged_out
from backend.src.db import queries
from backend.src.db.orm.base import utc_now
from backend.src.db.session import create_session
from backend.src.db.watch import Watch
from tests.fakes import OWN, PREMIUM, info


def test_it_needs_a_login(api: TestClient) -> None:
    assert api.get("/api/route/live").status_code == 401


def test_a_change_by_another_connection_is_told_at_once(database: Path, db: Session) -> None:
    route = queries.save_route(db, None, [info(PREMIUM)], info(OWN), "telegram")
    db.commit()

    def read() -> str:
        with create_session() as session:
            row = queries.stored_route(session, None)
            return str(row and row.copied)

    async def run() -> list[str]:
        lines = tell(read(), read, Watch(), quiet=30)
        heard = [await anext(lines)]
        for _ in range(2):
            with create_session() as other:
                queries.record_copy(other, route.id, utc_now())
                queries.record_copy(other, route.id, utc_now())
                other.commit()
            heard.append(await asyncio.wait_for(anext(lines), 5))
        await lines.aclose()  # type: ignore[attr-defined]
        return heard

    assert asyncio.run(run()) == ["data: 0\n\n", "data: 2\n\n", "data: 4\n\n"]


def test_it_says_it_is_there_when_nothing_changes_and_ends_with_the_login(database: Path) -> None:
    answers = iter(["same", "same"])

    def read() -> str:
        try:
            return next(answers)
        except StopIteration:
            raise HTTPException(401) from None

    async def run() -> list[str]:
        return [line async for line in until_logged_out(tell("same", read, Watch(), quiet=0.05))]

    heard = asyncio.run(run())
    assert heard[0] == "data: same\n\n" and set(heard[1:]) == {": still here\n\n"}


def test_the_watch_stops_when_nobody_looks(database: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("backend.src.db.watch.LOOK_EVERY_S", 0.01)

    async def run() -> bool:
        watch = Watch()
        with watch.changes() as changed:
            await changed.wait()
        assert watch.task is not None
        await asyncio.wait_for(watch.task, 2)
        return watch.task.done()

    assert asyncio.run(run())
