"""Stand-ins for Telegram, shared by the tests."""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

from pydantic import SecretStr
from telethon.errors import (
    PasswordHashInvalidError,
    PhoneCodeInvalidError,
    SessionPasswordNeededError,
)

from backend.src.schemas import ChannelInfo, Message, TelegramLogin

NOW = datetime(2026, 12, 26, 12, 0, tzinfo=UTC)
LOGIN = TelegramLogin(api_id=1, api_hash=SecretStr("the-hash"), session=SecretStr("the-session"))
PREMIUM, OTHER, OWN = -1001, -1002, -1009


def message(id: int = 1, chat_id: int = PREMIUM, text: str = "LONG BTC", at: datetime = NOW,
            source: str = "telegram") -> Message:
    return Message(chat_id=chat_id, id=id, text=text, posted_at=at, source=source)


def info(id: int, title: str = "", protected: bool = False, can_post: bool = False) -> ChannelInfo:
    return ChannelInfo(id=id, title=title or str(id), private=True, protected=protected, can_post=can_post)


def dialog(id: int, title: str, broadcast: bool = True, protected: bool = False, post: bool = False,
           creator: bool = False, username: str | None = None) -> SimpleNamespace:
    entity = SimpleNamespace(
        title=title, username=username, noforwards=protected, creator=creator, broadcast=broadcast,
        admin_rights=SimpleNamespace(post_messages=post) if post else None,
    )
    return SimpleNamespace(id=id, entity=entity)


def event(id: int = 1, chat_id: int = PREMIUM, text: str = "LONG BTC", out: bool = False,
          protected_message: bool = False, protected_chat: bool = False) -> SimpleNamespace:
    return SimpleNamespace(
        chat_id=chat_id, chat=SimpleNamespace(noforwards=protected_chat),
        message=SimpleNamespace(id=id, message=text, date=NOW, out=out, noforwards=protected_message),
    )


class FakeClient:
    """The parts of TelegramClient that Cupea uses."""

    def __init__(self, dialogs: list[SimpleNamespace] | None = None) -> None:
        self.dialogs = dialogs if dialogs is not None else [
            dialog(PREMIUM, "Premium"), dialog(OTHER, "Other"), dialog(OWN, "Mine", creator=True)]
        self.authorized = True
        self.connected = False
        self.connects = 0
        self.listening: list[bool] = []  # for each client made: may it take new messages?
        self.flood_sleep_threshold = 60
        self.requests: list[Any] = []
        self.errors: list[Exception] = []  # raised by the next requests, first one first
        self.events: list[SimpleNamespace] = []  # arrive once somebody listens
        self.end: Exception | None = None  # how listening ends
        self.handlers: list[Callable[[Any], Awaitable[None]]] = []

    def opened(self, updates: bool) -> FakeClient:
        self.listening.append(updates)
        return self

    async def connect(self) -> None:
        self.connected = True
        self.connects += 1

    async def disconnect(self) -> None:
        self.connected = False

    async def is_user_authorized(self) -> bool:
        return self.authorized

    async def iter_dialogs(self) -> AsyncIterator[SimpleNamespace]:
        for one in self.dialogs:
            yield one

    async def get_input_entity(self, chat: int) -> int:
        return chat

    async def __call__(self, request: Any) -> None:  # noqa: ANN401
        self.requests.append(request)
        if self.errors:
            raise self.errors.pop(0)

    def add_event_handler(self, handler: Callable[[Any], Awaitable[None]], _event: object) -> None:
        self.handlers.append(handler)

    def remove_event_handler(self, handler: Callable[[Any], Awaitable[None]]) -> None:
        self.handlers.remove(handler)

    async def run_until_disconnected(self) -> None:
        for one in self.events:
            for handler in self.handlers:
                await handler(one)
        if self.end:
            raise self.end


class LoginClient(FakeClient):
    """A Telegram that can be logged in to."""

    session = SimpleNamespace(save=lambda: "new-session")
    code = "12345"
    password: str | None = None
    logged_out = False
    refuse: Exception | None = None

    async def send_code_request(self, phone: str) -> SimpleNamespace:
        if self.refuse:
            raise self.refuse
        return SimpleNamespace(phone_code_hash="code-hash")

    async def sign_in(self, phone: str | None = None, code: str | None = None, *, password: str | None = None,
                      phone_code_hash: str | None = None) -> None:
        if password is not None:
            if password != self.password:
                raise PasswordHashInvalidError(None)
        elif (code, phone_code_hash) != (self.code, "code-hash"):
            raise PhoneCodeInvalidError(None)
        elif self.password:
            raise SessionPasswordNeededError(None)

    async def log_out(self) -> None:
        self.logged_out = True
