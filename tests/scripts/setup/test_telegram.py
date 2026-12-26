"""Logging in and out from the terminal."""

from __future__ import annotations

import pytest
from pydantic import SecretStr
from sqlalchemy.orm import Session

from backend.src.db import queries
from backend.src.exceptions.errors import LoginFailed
from backend.src.schemas import TelegramLogin
from backend.src.security.crypto import get_crypto
from scripts.setup import telegram
from tests.fakes import LOGIN


def answer(monkeypatch: pytest.MonkeyPatch, api_id: str) -> None:
    given = iter([api_id, "+234"])
    monkeypatch.setattr("builtins.input", lambda prompt: next(given))
    monkeypatch.setattr(telegram, "getpass", lambda prompt: "the-hash")


def test_a_login_is_stored_and_no_secret_is_shown(
    db: Session, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    async def log_in(login: TelegramLogin, phone: str, **ask: object) -> TelegramLogin:
        return login.model_copy(update={"session": SecretStr("the-session")})

    answer(monkeypatch, "1")
    monkeypatch.setattr(telegram, "log_in", log_in)
    assert telegram.main([]) == 0
    assert queries.stored_login(db, None, get_crypto()) == LOGIN
    assert "the-" not in "".join(capsys.readouterr())


def test_the_api_id_is_a_number(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    answer(monkeypatch, "abc")
    with pytest.raises(LoginFailed, match="number"):
        telegram.main([])


def test_remove_logs_out_and_deletes(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    ended: list[TelegramLogin] = []

    async def log_out(login: TelegramLogin) -> None:
        ended.append(login)

    monkeypatch.setattr(telegram, "log_out", log_out)
    queries.save_login(db, None, LOGIN, get_crypto())
    db.commit()
    assert telegram.main(["--remove"]) == 0
    assert ended == [LOGIN]
    assert queries.stored_login(db, None, get_crypto()) is None
