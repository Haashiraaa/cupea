"""The whole path, from a post in From to a post in To, with only Telegram faked."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from backend.src.db import queries
from backend.src.exceptions.errors import DatabaseNotReady
from backend.src.schemas import RouteState
from backend.src.security.crypto import get_crypto
from backend.src.workers import copier, supervisor
from tests.fakes import LOGIN, OTHER, OWN, PREMIUM, FakeClient, event, info


@pytest.fixture
def ready(db: Session, fake: FakeClient, monkeypatch: pytest.MonkeyPatch) -> FakeClient:
    monkeypatch.setattr(supervisor, "LOOK_EVERY_S", 0.02)
    queries.save_login(db, None, LOGIN, get_crypto())
    queries.switch(queries.save_route(db, None, [info(PREMIUM), info(OTHER)], info(OWN), "telegram"), on=True)
    db.commit()
    fake.events = [event(1, text="LONG BTC"), event(1, OTHER, text="SHORT ETH"), event(1, text="LONG BTC")]
    for one in fake.events:
        one.message.date = datetime.now(UTC)
    return fake


def run(dry_run: bool = False) -> None:
    """One round of the process. The fake connection closes once its messages are read."""
    async def go() -> None:
        work = asyncio.create_task(copier.run(dry_run))
        await asyncio.sleep(0.2)
        work.cancel()
        await asyncio.gather(work, return_exceptions=True)

    asyncio.run(go())


def test_messages_arrive_once_even_after_a_restart(ready: FakeClient) -> None:
    run()
    run()
    assert [(r.from_peer, r.id) for r in ready.requests] == [(PREMIUM, [1]), (OTHER, [1])]
    assert ready.listening == [True, True] and not ready.connected  # one connection per run, shared


def test_a_dry_run_prints_sends_nothing_and_leaves_no_trace(
    ready: FakeClient, db: Session, capsys: pytest.CaptureFixture[str]
) -> None:
    run(dry_run=True)
    assert capsys.readouterr().out.count("LONG BTC") == 1
    assert not ready.requests
    route = queries.stored_route(db, None)
    assert route is not None and route.last_copied_at is None and route.state == RouteState.STARTING
    run()
    assert len(ready.requests) == 2


def test_the_state_is_written_for_the_person(ready: FakeClient, db: Session) -> None:
    run()
    route = queries.stored_route(db, None)
    assert route is not None and route.last_copied_at is not None and route.checked_at is not None
    assert (route.state, route.note, route.enabled) == ("retrying", "Telegram closed the connection", True)


def test_a_login_that_ended_switches_the_route_off_until_the_next_login(ready: FakeClient, db: Session) -> None:
    ready.authorized = False
    run()
    route = queries.stored_route(db, None)
    assert route is not None and not route.enabled and route.state == RouteState.FAILED
    assert "Connect Telegram again" in (route.note or "")
    queries.save_login(db, None, LOGIN, get_crypto())
    assert route.enabled and route.note is None


def test_an_old_database_says_the_command(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, database: Path) -> None:
    database.write_bytes(b"")
    for extra in database.parent.glob("cupea_test-*"):
        extra.unlink()
    with pytest.raises(DatabaseNotReady, match="cupea setup database"):
        copier.switch_on_the_terminals_route()


def test_being_told_to_stop_is_not_an_error() -> None:
    async def go() -> None:
        work = asyncio.create_task(asyncio.sleep(60))
        asyncio.get_running_loop().call_soon(work.cancel)
        await copier.until_stopped(work)

    asyncio.run(go())
