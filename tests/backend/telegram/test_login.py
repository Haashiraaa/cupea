"""Logging in: the code, the two-step password, and errors in plain words."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Iterator
from types import SimpleNamespace

import pytest
from telethon.errors import (
    ApiIdInvalidError,
    FloodWaitError,
    PasswordHashInvalidError,
    PhoneCodeInvalidError,
    SessionPasswordNeededError,
)

from backend.src.exceptions.errors import LoginFailed
from backend.src.schemas import TelegramLogin
from backend.src.telegram import login as module
from tests.fakes import LOGIN, FakeClient


class LoginClient(FakeClient):
    session = SimpleNamespace(save=lambda: "new-session")
    code, password = "12345", None
    logged_out = False
    refuse: Exception | None = None

    async def send_code_request(self, phone: str) -> None:
        if self.refuse:
            raise self.refuse

    async def sign_in(self, phone: str | None = None, code: str | None = None, *, password: str | None = None) -> None:
        if password is not None:
            if password != self.password:
                raise PasswordHashInvalidError(None)
        elif code != self.code:
            raise PhoneCodeInvalidError(None)
        elif self.password:
            raise SessionPasswordNeededError(None)

    async def log_out(self) -> None:
        self.logged_out = True


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch) -> LoginClient:
    fake = LoginClient()
    monkeypatch.setattr(module, "make_client", lambda login: fake)
    return fake


def answers(*given: str) -> Callable[[], str]:
    left: Iterator[str] = iter(given)
    return lambda: next(left)


def log_in(code: Callable[[], str], password: Callable[[], str] = answers()) -> TelegramLogin:
    return asyncio.run(module.log_in(LOGIN, "+234", code, password))


def test_a_code_is_enough_and_may_be_mistyped(client: LoginClient) -> None:
    login = log_in(answers("1", "2", "12345"))
    assert login.session.get_secret_value() == "new-session"
    assert not client.connected


def test_three_wrong_codes_end_it(client: LoginClient) -> None:
    with pytest.raises(LoginFailed, match="code is wrong"):
        log_in(answers("1", "2", "3", "12345"))
    assert not client.connected


def test_the_two_step_password_is_asked_when_needed(client: LoginClient) -> None:
    client.password = "pass"  # type: ignore[assignment]
    assert log_in(answers("12345"), answers("no", "pass")).session.get_secret_value() == "new-session"
    with pytest.raises(LoginFailed, match="password is wrong"):
        log_in(answers("12345"), answers("a", "b", "c"))


@pytest.mark.parametrize(("error", "says"), [
    (ApiIdInvalidError(None), "my.telegram.org"),
    (FloodWaitError(None, capture=300), "300 seconds"),
    (ConnectionError(), "cannot be reached"),
])
def test_refusals_say_what_to_do(client: LoginClient, error: Exception, says: str) -> None:
    client.refuse = error
    with pytest.raises(LoginFailed, match=says):
        log_in(answers())


def test_logging_out_ends_the_session_at_telegram(client: LoginClient) -> None:
    asyncio.run(module.log_out(LOGIN))
    assert client.logged_out and not client.connected
