"""Reads and writes. Callers own the session and commit."""

from __future__ import annotations

from collections.abc import Sequence

from pydantic import SecretStr
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from backend.src.db.orm.tables import RouteRow, RouteSourceRow, TelegramLoginRow
from backend.src.schemas import ChannelInfo, Message, TelegramLogin
from backend.src.security.crypto import Crypto


# ---------- the Telegram login ----------
def save_login(session: Session, login: TelegramLogin, crypto: Crypto) -> None:
    """Replaces the stored login: there is one."""
    remove_login(session)
    session.add(TelegramLoginRow(
        api_id=login.api_id,
        api_hash_encrypted=crypto.encrypt(login.api_hash.get_secret_value()),
        session_encrypted=crypto.encrypt(login.session.get_secret_value()),
    ))


def stored_login(session: Session, crypto: Crypto) -> TelegramLogin | None:
    row = session.scalar(select(TelegramLoginRow))
    if row is None:
        return None
    return TelegramLogin(
        api_id=row.api_id,
        api_hash=SecretStr(crypto.decrypt(row.api_hash_encrypted)),
        session=SecretStr(crypto.decrypt(row.session_encrypted)),
    )


def remove_login(session: Session) -> None:
    session.execute(delete(TelegramLoginRow))


# ---------- From and To ----------
def stored_route(session: Session) -> RouteRow | None:
    return session.scalar(select(RouteRow))


def save_route(session: Session, sources: Sequence[ChannelInfo], to: ChannelInfo, plugin: str) -> RouteRow:
    """Replaces the stored route. A channel that stays keeps its place, so nothing is copied twice."""
    route = stored_route(session) or RouteRow()
    places = {s.chat_id: s.last_message_id for s in route.sources} if route.chat_id == to.id else {}
    route.source = route.destination = plugin
    route.chat_id, route.title = to.id, to.title
    route.sources.clear()
    session.add(route)
    session.flush()  # the old rows go before the new ones come: a channel is in a route once
    route.sources.extend(
        RouteSourceRow(chat_id=c.id, title=c.title, last_message_id=places.get(c.id, 0)) for c in sources
    )
    session.flush()
    return route


def claim(session: Session, route_id: int, message: Message) -> bool:
    """Marks a message as seen, in one step, so two processes can never both get it.
    False when it, or a later one, already was."""
    result = session.execute(
        update(RouteSourceRow)
        .where(
            RouteSourceRow.route_id == route_id,
            RouteSourceRow.chat_id == message.chat_id,
            RouteSourceRow.last_message_id < message.id,
        )
        .values(last_message_id=message.id)
        .returning(RouteSourceRow.id)
    )
    return result.first() is not None
