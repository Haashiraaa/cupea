"""Every table. A change here needs a migration: alembic revision --autogenerate -m "...".

No message is ever stored, only the id of the last one seen in each channel.
"""

from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    Float,
    ForeignKey,
    Index,
    String,
    Text,
    UniqueConstraint,
    true,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.src.db.orm.base import Base, UtcDateTime, utc_now


def owner_column() -> Mapped[int | None]:
    """The account this belongs to. Empty for what was set up from the terminal, which has no account."""
    return mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, unique=True)


class User(Base):
    """An account. password_changed_at cancels every login token made before it (api/deps.py)."""

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("email = lower(email)", name="email_lower_case"),
        CheckConstraint("username = lower(username)", name="username_lower_case"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    first_name: Mapped[str] = mapped_column(String(60))
    last_name: Mapped[str] = mapped_column(String(60))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    username: Mapped[str] = mapped_column(String(30), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    date_of_birth: Mapped[date] = mapped_column(Date)
    password_changed_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)


class RateLimitEvent(Base):
    """One counted attempt (security/ratelimit.py). Old ones are deleted now and then."""

    __tablename__ = "rate_limit_events"
    __table_args__ = (Index("ix_rate_limit_events_bucket_at", "bucket", "at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    bucket: Mapped[str] = mapped_column(String(200))
    at: Mapped[float] = mapped_column(Float)  # seconds since the epoch


class PendingLoginRow(Base):
    """A Telegram login waiting for its code or password: everything in one encrypted JSON."""

    __tablename__ = "pending_logins"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True)
    details_encrypted: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(UtcDateTime, default=utc_now)


class TelegramLoginRow(Base):
    """A Telegram login. The hash and the session are encrypted (security/crypto.py)."""

    __tablename__ = "telegram_logins"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = owner_column()
    api_id: Mapped[int] = mapped_column(BigInteger)
    api_hash_encrypted: Mapped[str] = mapped_column(Text)
    session_encrypted: Mapped[str] = mapped_column(Text)


class RouteRow(Base):
    """Where messages go. `source` and `destination` are plug-in names. The person sets `enabled`;
    the worker writes how it is going."""

    __tablename__ = "routes"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = owner_column()
    enabled: Mapped[bool] = mapped_column(default=True, server_default=true())
    state: Mapped[str] = mapped_column(String(20), default="starting", server_default="starting")  # a RouteState
    note: Mapped[str | None] = mapped_column(Text)  # why it is not copying
    checked_at: Mapped[datetime | None] = mapped_column(UtcDateTime)  # when the worker last looked after it
    last_copied_at: Mapped[datetime | None] = mapped_column(UtcDateTime)
    copied: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")  # messages, since the start
    source: Mapped[str] = mapped_column(String(50))
    destination: Mapped[str] = mapped_column(String(50))
    chat_id: Mapped[int] = mapped_column(BigInteger)
    title: Mapped[str] = mapped_column(String(255))
    sources: Mapped[list[RouteSourceRow]] = relationship(
        cascade="all, delete-orphan", order_by="RouteSourceRow.id"
    )


class RouteSourceRow(Base):
    """One channel a route copies from, and how far it has got."""

    __tablename__ = "route_sources"
    __table_args__ = (UniqueConstraint("route_id", "chat_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    route_id: Mapped[int] = mapped_column(ForeignKey("routes.id", ondelete="CASCADE"))
    chat_id: Mapped[int] = mapped_column(BigInteger)
    title: Mapped[str] = mapped_column(String(255))
    last_message_id: Mapped[int] = mapped_column(BigInteger, default=0, server_default="0")
