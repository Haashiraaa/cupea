"""Picking From and To."""

from __future__ import annotations

from collections.abc import Callable

import pytest
from sqlalchemy.orm import Session

from backend.src.db import queries
from backend.src.exceptions.errors import ChannelError
from scripts.setup import channels
from tests.fakes import OTHER, OWN, PREMIUM, info

MINE = [info(PREMIUM, "Premium"), info(-1003, "Locked", protected=True), info(OTHER, "Other"),
        info(OWN, "Mine", can_post=True)]


@pytest.fixture(autouse=True)
def account(monkeypatch: pytest.MonkeyPatch) -> None:
    async def my_channels() -> list:
        return MINE

    monkeypatch.setattr(channels, "my_channels", my_channels)


def typing(monkeypatch: pytest.MonkeyPatch, *answers: str) -> Callable[..., str]:
    left = iter(answers)
    monkeypatch.setattr("builtins.input", lambda prompt: next(left))
    return input


def stored(db: Session) -> tuple[list[int], int]:
    route = queries.stored_route(db, None)
    assert route is not None
    return [s.chat_id for s in route.sources], route.chat_id


def test_by_answering(db: Session, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    typing(monkeypatch, "1, 2", "1")
    assert channels.main([]) == 0
    assert stored(db) == ([PREMIUM, OTHER], OWN)
    assert "Locked" not in capsys.readouterr().out


def test_by_id(db: Session) -> None:
    channels.main(["--from", str(PREMIUM), "--from", str(OTHER), "--to", str(OWN)])
    assert stored(db) == ([PREMIUM, OTHER], OWN)


def test_a_locked_channel_cannot_be_forced_by_id(db: Session) -> None:
    with pytest.raises(ChannelError, match="turned copying off"):
        channels.main(["--from", "-1003", "--to", str(OWN)])
    assert queries.stored_route(db, None) is None


@pytest.mark.parametrize("answer", ["", "0", "9", "x", "-1"])
def test_a_wrong_answer_is_refused(answer: str) -> None:
    with pytest.raises(ChannelError, match="1 to 4"):
        channels.pick(answer, MINE)


def test_half_a_choice_is_refused() -> None:
    with pytest.raises(SystemExit):
        channels.main(["--to", str(OWN)])
