"""Every table. A change here needs a migration: alembic revision --autogenerate -m "...".

No message is ever stored, only the id of the last one seen in each channel.
"""

from __future__ import annotations

from sqlalchemy import BigInteger, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.src.db.orm.base import Base


class TelegramLoginRow(Base):
    """A Telegram login. The hash and the session are encrypted (security/crypto.py)."""

    __tablename__ = "telegram_logins"

    id: Mapped[int] = mapped_column(primary_key=True)
    api_id: Mapped[int] = mapped_column(BigInteger)
    api_hash_encrypted: Mapped[str] = mapped_column(Text)
    session_encrypted: Mapped[str] = mapped_column(Text)


class RouteRow(Base):
    """Where messages go. `source` and `destination` are plug-in names."""

    __tablename__ = "routes"

    id: Mapped[int] = mapped_column(primary_key=True)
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
