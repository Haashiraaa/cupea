"""Reads and writes. Callers own the session and commit.

`user_id` says whose login or route it is. None is the terminal's own, which belongs to no account.
It is never optional, so nobody can forget it and get somebody else's.
"""

from __future__ import annotations

from collections.abc import Collection, Sequence
from datetime import datetime, timedelta

from pydantic import SecretStr
from sqlalchemy import and_, delete, func, or_, select, update
from sqlalchemy.orm import Session, selectinload

from backend.src.db.orm.base import utc_now
from backend.src.db.orm.tables import (
    PendingLoginRow,
    RouteRow,
    RouteSourceRow,
    TelegramLoginRow,
    User,
)
from backend.src.schemas import ChannelInfo, Job, Message, PendingLogin, RouteState, TelegramLogin
from backend.src.security.crypto import Crypto


# ---------- accounts ----------
def user_by_login(session: Session, login: str) -> User | None:
    """By email or username. A username cannot hold an @, so the two never mix."""
    name = login.strip().lower()
    return session.scalar(select(User).where(or_(User.email == name, User.username == name)))


def count_users(session: Session) -> int:
    return session.scalar(select(func.count()).select_from(User)) or 0


def has_room(session: Session, limit: int, joining: int = 0) -> bool:
    """Whether one more account fits. `joining` counts the ones already written that still have to fit."""
    return limit == 0 or count_users(session) - joining < limit


# ---------- the Telegram login ----------
def save_login(session: Session, user_id: int | None, login: TelegramLogin, crypto: Crypto) -> None:
    """Replaces the stored login: everybody has one. A route that had failed gets another chance."""
    remove_login(session, user_id)
    session.add(TelegramLoginRow(
        user_id=user_id,
        api_id=login.api_id,
        api_hash_encrypted=crypto.encrypt(login.api_hash.get_secret_value()),
        session_encrypted=crypto.encrypt(login.session.get_secret_value()),
    ))
    route = stored_route(session, user_id)
    if route is not None and route.state == RouteState.FAILED:
        switch(route, on=True)


def stored_login(session: Session, user_id: int | None, crypto: Crypto) -> TelegramLogin | None:
    row = session.scalar(select(TelegramLoginRow).where(TelegramLoginRow.user_id == user_id))
    if row is None:
        return None
    return TelegramLogin(
        api_id=row.api_id,
        api_hash=SecretStr(crypto.decrypt(row.api_hash_encrypted)),
        session=SecretStr(crypto.decrypt(row.session_encrypted)),
    )


def has_login(session: Session, user_id: int | None) -> bool:
    return session.scalar(select(TelegramLoginRow.id).where(TelegramLoginRow.user_id == user_id)) is not None


def remove_login(session: Session, user_id: int | None) -> None:
    session.execute(delete(TelegramLoginRow).where(TelegramLoginRow.user_id == user_id))


# ---------- a login that waits for its code ----------
def save_pending(session: Session, user_id: int, pending: PendingLogin, crypto: Crypto) -> None:
    """Replaces the one that was waiting."""
    remove_pending(session, user_id)
    session.add(PendingLoginRow(user_id=user_id, details_encrypted=crypto.encrypt(pending.reveal())))


def stored_pending(session: Session, user_id: int, max_age: timedelta, crypto: Crypto) -> PendingLogin | None:
    session.execute(delete(PendingLoginRow).where(PendingLoginRow.created_at < utc_now() - max_age))
    row = session.scalar(select(PendingLoginRow).where(PendingLoginRow.user_id == user_id))
    return None if row is None else PendingLogin.model_validate_json(crypto.decrypt(row.details_encrypted))


def remove_pending(session: Session, user_id: int) -> None:
    session.execute(delete(PendingLoginRow).where(PendingLoginRow.user_id == user_id))


# ---------- From and To ----------
def stored_route(session: Session, user_id: int | None) -> RouteRow | None:
    return session.scalar(select(RouteRow).where(RouteRow.user_id == user_id))


def save_route(session: Session, user_id: int | None, sources: Sequence[ChannelInfo], to: ChannelInfo, plugin: str) -> RouteRow:
    """Replaces the stored route. A channel that stays keeps its place, so nothing is copied twice.
    A new route is off."""
    route = stored_route(session, user_id) or RouteRow(user_id=user_id, enabled=False, state=RouteState.STOPPED)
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


def switch(route: RouteRow, on: bool) -> None:
    route.enabled = on
    route.state = RouteState.STARTING if on else RouteState.STOPPED
    route.note = None
    route.checked_at = utc_now()  # a worker has this long to pick it up before it counts as offline


# ---------- what the worker reads and writes ----------
def enabled_jobs(session: Session) -> list[Job]:
    """Every route that is switched on and has a login."""
    owner = RouteRow.user_id.is_not_distinct_from(TelegramLoginRow.user_id)  # the terminal's is NULL on both
    rows = session.execute(
        select(RouteRow, TelegramLoginRow)
        .join(TelegramLoginRow, owner)
        .where(RouteRow.enabled)
        .options(selectinload(RouteRow.sources))
        .order_by(RouteRow.id)
    ).all()
    return [Job(
        route.id, route.source, route.destination, tuple(s.chat_id for s in route.sources), route.chat_id,
        login.api_id, login.api_hash_encrypted, login.session_encrypted,
    ) for route, login in rows]


def record_state(session: Session, route_id: int, state: RouteState, note: str | None) -> None:
    """A failed route is switched off. One the person switched off meanwhile is left alone."""
    session.execute(
        update(RouteRow)
        .where(and_(RouteRow.id == route_id, RouteRow.enabled))
        .values(state=state, note=note, checked_at=utc_now(), enabled=state != RouteState.FAILED)
    )


def record_alive(session: Session, route_ids: Collection[int]) -> None:
    session.execute(update(RouteRow).where(RouteRow.id.in_(route_ids)).values(checked_at=utc_now()))


def record_copy(session: Session, route_id: int, at: datetime) -> None:
    session.execute(update(RouteRow).where(RouteRow.id == route_id).values(last_copied_at=at, copied=RouteRow.copied + 1))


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
