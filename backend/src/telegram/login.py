"""Logging in to Telegram: phone number, the code Telegram sends, and the two-step password.

It goes in steps, because over the API each answer is a new request: send_code(), then
finish_with_code(), then finish_with_password() if the account has one. Between the steps
everything is in the PendingLogin, and nothing stays connected. Nothing is stored here.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager, suppress
from typing import TypeVar

from pydantic import SecretStr
from telethon import TelegramClient
from telethon.errors import (
    ApiIdInvalidError,
    AuthKeyError,
    FloodWaitError,
    PasswordHashInvalidError,
    PhoneCodeExpiredError,
    PhoneCodeInvalidError,
    PhoneNumberBannedError,
    PhoneNumberInvalidError,
    RPCError,
    SessionPasswordNeededError,
    UnauthorizedError,
)

from backend.src.exceptions.errors import LoginFailed, WrongAnswer
from backend.src.schemas import PendingLogin, TelegramLogin
from backend.src.telegram.client import make_client

TRIES = 3
T = TypeVar("T")
Ask = Callable[[], str]

REASONS: dict[type[RPCError], str] = {
    ApiIdInvalidError: "Telegram does not know this API ID and hash. Copy them again from https://my.telegram.org",
    PhoneNumberInvalidError: "Telegram does not know this phone number. Include the country code, such as +234",
    PhoneNumberBannedError: "Telegram has banned this phone number",
    PhoneCodeInvalidError: "That code is wrong",
    PhoneCodeExpiredError: "That code has expired. Start again to get a new one",
    PasswordHashInvalidError: "That password is wrong",
}


def explain(exc: RPCError) -> LoginFailed:
    if isinstance(exc, FloodWaitError):
        return LoginFailed(f"Too many tries. Telegram asks you to wait {exc.seconds} seconds")
    kind = WrongAnswer if isinstance(exc, (PhoneCodeInvalidError, PasswordHashInvalidError)) else LoginFailed
    return kind(REASONS.get(type(exc), f"Telegram refused the login ({type(exc).__name__})"))


@asynccontextmanager
async def connected(login: TelegramLogin) -> AsyncIterator[TelegramClient]:
    """A connection for one step. Telegram's refusals come out as LoginFailed."""
    client = make_client(login, updates=False)
    try:
        await client.connect()
        yield client
    except RPCError as exc:
        raise explain(exc) from None
    except OSError as exc:
        raise LoginFailed(f"Telegram cannot be reached ({type(exc).__name__})") from exc
    finally:
        await client.disconnect()  # type: ignore[misc]


def session_of(client: TelegramClient) -> SecretStr:
    return SecretStr(client.session.save())  # type: ignore[union-attr]


def signed_in(pending: PendingLogin, client: TelegramClient) -> TelegramLogin:
    return TelegramLogin(api_id=pending.api_id, api_hash=pending.api_hash, session=session_of(client))


async def send_code(login: TelegramLogin, phone: SecretStr) -> PendingLogin:
    async with connected(login) as client:
        sent = await client.send_code_request(phone.get_secret_value())
        return PendingLogin(
            api_id=login.api_id, api_hash=login.api_hash, session=session_of(client),
            phone=phone, code_hash=SecretStr(sent.phone_code_hash),
        )


async def finish_with_code(pending: PendingLogin, code: SecretStr) -> TelegramLogin | PendingLogin:
    """The login, or a PendingLogin that now needs the two-step password."""
    async with connected(pending) as client:
        try:
            await client.sign_in(
                pending.phone.get_secret_value(), code.get_secret_value(),
                phone_code_hash=pending.code_hash.get_secret_value(),
            )
        except SessionPasswordNeededError:
            return pending.model_copy(update={"session": session_of(client), "password_needed": True})
        return signed_in(pending, client)


async def finish_with_password(pending: PendingLogin, password: SecretStr) -> TelegramLogin:
    async with connected(pending) as client:
        await client.sign_in(password=password.get_secret_value())
        return signed_in(pending, client)


async def retry(step: Callable[[SecretStr], Awaitable[T]], ask: Ask) -> T:
    """Asks again after a wrong answer, a few times. Other refusals end it at once."""
    for left in reversed(range(TRIES)):
        try:
            return await step(SecretStr(ask()))
        except WrongAnswer:
            if not left:
                raise
    raise AssertionError("unreachable")


async def log_in(login: TelegramLogin, phone: str, ask_code: Ask, ask_password: Ask) -> TelegramLogin:
    """All the steps, for the terminal. A wrong answer is asked for again."""
    pending = await send_code(login, SecretStr(phone))
    answer = await retry(lambda given: finish_with_code(pending, given), ask_code)
    if isinstance(answer, PendingLogin):
        waiting = answer
        return await retry(lambda given: finish_with_password(waiting, given), ask_password)
    return answer


async def log_out(login: TelegramLogin) -> None:
    """Ends the session at Telegram too, so a stolen copy of it is worth nothing."""
    async with connected(login) as client:
        with suppress(UnauthorizedError, AuthKeyError):  # Telegram had already ended it
            if await client.is_user_authorized():
                await client.log_out()
