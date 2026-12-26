"""Shared data types: what the core passes around, and the plug-ins' settings."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, SecretStr


# --------------------------------------------------------------------------------------
# Messages
# --------------------------------------------------------------------------------------
@dataclass(frozen=True)
class Message:
    """One message, whatever it was read from."""

    chat_id: int
    id: int  # grows with every message in a chat
    text: str
    posted_at: datetime  # with a timezone


class Outcome(StrEnum):
    """What became of a message."""

    COPIED = "copied"
    EMPTY = "skipped, it has no text"
    OLD = "skipped, it is too old"
    SEEN = "skipped, it was already copied"
    FAILED = "not delivered"


# --------------------------------------------------------------------------------------
# Channels, and the route between them
# --------------------------------------------------------------------------------------
@dataclass(frozen=True)
class ChannelInfo:
    id: int
    title: str
    private: bool
    protected: bool  # the owner has turned copying off
    can_post: bool


class PluginChoice(BaseModel):
    """A plug-in picked by name, with its settings (validated by the plug-in itself)."""

    model_config = ConfigDict(extra="forbid")

    name: str
    settings: dict[str, Any] = Field(default_factory=dict)


@dataclass(frozen=True)
class Route:
    """From where to where, ready to run."""

    id: int
    source: PluginChoice
    destination: PluginChoice


# --------------------------------------------------------------------------------------
# Plug-in settings
# --------------------------------------------------------------------------------------
class NoSettings(BaseModel):
    """Settings model for a plug-in that has none."""

    model_config = ConfigDict(extra="forbid")


class TelegramLogin(BaseModel):
    """A signed-in Telegram account. The session is as good as the password: never show it."""

    model_config = ConfigDict(extra="forbid")

    api_id: int
    api_hash: SecretStr
    session: SecretStr = SecretStr("")


class TelegramSourceSettings(TelegramLogin):
    chats: list[int] = Field(min_length=1)


class TelegramDestinationSettings(TelegramLogin):
    chat: int
