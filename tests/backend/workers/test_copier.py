"""The whole path, from a post in From to a post in To, with only Telegram faked."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime

import pytest
from sqlalchemy.orm import Session

from backend.src.db import queries
from backend.src.exceptions.errors import NoRoute, NotSignedIn, SourceError
from backend.src.security.crypto import get_crypto
from backend.src.workers import copier
from tests.fakes import LOGIN, OTHER, OWN, PREMIUM, FakeClient, event, info


@pytest.fixture
def ready(db: Session, fake: FakeClient) -> FakeClient:
    queries.save_login(db, LOGIN, get_crypto())
    queries.save_route(db, [info(PREMIUM), info(OTHER)], info(OWN), "telegram")
    db.commit()
    fake.events = [event(1, text="LONG BTC"), event(1, OTHER, text="SHORT ETH"), event(1, text="LONG BTC")]
    for one in fake.events:
        one.message.date = datetime.now(UTC)
    return fake


def run(dry_run: bool = False) -> None:
    with pytest.raises(SourceError, match="closed the connection"):
        asyncio.run(copier.run(dry_run))


def test_messages_arrive_once_even_after_a_restart(ready: FakeClient) -> None:
    run()
    run()
    assert [r.message for r in ready.requests] == ["LONG BTC", "SHORT ETH"]
    assert ready.connects == 2 and not ready.connected  # one connection per run, shared


def test_a_dry_run_prints_sends_nothing_and_leaves_no_trace(
    ready: FakeClient, capsys: pytest.CaptureFixture[str]
) -> None:
    run(dry_run=True)
    assert capsys.readouterr().out.count("LONG BTC") == 1
    assert not ready.requests
    run()
    assert len(ready.requests) == 2


def test_what_is_missing_is_said(db: Session) -> None:
    with pytest.raises(NotSignedIn, match="cupea setup telegram"):
        copier.load_route()
    queries.save_login(db, LOGIN, get_crypto())
    db.commit()
    with pytest.raises(NoRoute, match="cupea setup channels"):
        copier.load_route()


def test_being_told_to_stop_is_not_an_error() -> None:
    async def go() -> None:
        work = asyncio.create_task(asyncio.sleep(60))
        asyncio.get_running_loop().call_soon(work.cancel)
        await copier.until_stopped(work)

    asyncio.run(go())
