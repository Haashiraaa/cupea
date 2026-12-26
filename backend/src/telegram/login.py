"""Logging in to Telegram: phone number, the code Telegram sends, and the two-step password."""

from __future__ import annotations

from collections.abc import Callable

from pydantic import SecretStr
from telethon import TelegramClient
from telethon.errors import (
    ApiIdInvalidError,
    FloodWaitError,
    PasswordHashInvalidError,
    PhoneCodeExpiredError,
    PhoneCodeInvalidError,
    PhoneNumberBannedError,
    PhoneNumberInvalidError,
    RPCError,
    SessionPasswordNeededError,
)

from backend.src.exceptions.errors import LoginFailed
from backend.src.schemas import TelegramLogin
from backend.src.telegram.client import make_client

TRIES = 3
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
    return LoginFailed(REASONS.get(type(exc), f"Telegram refused the login ({type(exc).__name__})"))


async def enter_password(client: TelegramClient, ask_password: Ask) -> None:
    for left in reversed(range(TRIES)):
        try:
            await client.sign_in(password=ask_password())
            return
        except PasswordHashInvalidError:
            if not left:
                raise


async def enter_code(client: TelegramClient, phone: str, ask_code: Ask, ask_password: Ask) -> None:
    for left in reversed(range(TRIES)):
        try:
            await client.sign_in(phone, ask_code())
            return
        except SessionPasswordNeededError:
            await enter_password(client, ask_password)
            return
        except PhoneCodeInvalidError:
            if not left:
                raise


async def log_in(login: TelegramLogin, phone: str, ask_code: Ask, ask_password: Ask) -> TelegramLogin:
    """The same login with its session filled in. Nothing is stored here."""
    client = make_client(login)
    try:
        await client.connect()
        await client.send_code_request(phone)
        await enter_code(client, phone, ask_code, ask_password)
        session = client.session.save()  # type: ignore[union-attr]
        return login.model_copy(update={"session": SecretStr(session)})
    except RPCError as exc:
        raise explain(exc) from None
    except OSError as exc:
        raise LoginFailed(f"Telegram cannot be reached ({type(exc).__name__})") from exc
    finally:
        await client.disconnect()  # type: ignore[misc]


async def log_out(login: TelegramLogin) -> None:
    """Ends the session at Telegram too, so a stolen copy of it is worth nothing."""
    client = make_client(login)
    try:
        await client.connect()
        if await client.is_user_authorized():
            await client.log_out()
    finally:
        await client.disconnect()  # type: ignore[misc]
