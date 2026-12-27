"""Shared by the scripts that show channels: reading them with the stored login, and the list."""

from __future__ import annotations

from collections.abc import Sequence

from backend.src.db import queries
from backend.src.db.session import create_session
from backend.src.exceptions.errors import NotSignedIn
from backend.src.schemas import ChannelInfo
from backend.src.security.crypto import get_crypto
from backend.src.telegram.client import list_channels


async def my_channels() -> list[ChannelInfo]:
    with create_session() as session:
        login = queries.stored_login(session, None, get_crypto())
    if login is None:
        raise NotSignedIn("Telegram is not connected yet")
    return await list_channels(login)


def notes(channel: ChannelInfo) -> str:
    said = ["private" if channel.private else "public"]
    if channel.protected:
        said.append("locked: the owner has turned copying off")
    if channel.can_post:
        said.append("you can post")
    return ", ".join(said)


def as_list(channels: Sequence[ChannelInfo]) -> str:
    return "\n".join(f"{n:>3}  {c.title}  ({notes(c)})  {c.id}" for n, c in enumerate(channels, 1))
