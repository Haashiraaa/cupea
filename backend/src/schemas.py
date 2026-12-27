"""Shared data types: what the core passes around, and the plug-ins' settings."""

from __future__ import annotations

import json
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
    text: str  # empty for a picture without a caption
    posted_at: datetime  # with a timezone
    source: str  # the plug-in it came from; its own destination can copy more than the text


class Outcome(StrEnum):
    """What became of a message."""

    COPIED = "copied"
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


class RouteState(StrEnum):
    """How a route is doing, as the worker last wrote it (OFFLINE is worked out: see api/schemas.py)."""

    STOPPED = "stopped"
    STARTING = "starting"
    COPYING = "copying"
    RETRYING = "retrying"  # it stopped by itself and will be tried again
    FAILED = "failed"  # it stays off until the person does something
    OFFLINE = "offline"  # it is on, but no worker is running


@dataclass(frozen=True)
class Job:
    """A route that should be running, with its login still encrypted. Two jobs are equal only when
    nothing about them changed, which is how the worker knows what to restart."""

    route_id: int
    source: str
    destination: str
    chats: tuple[int, ...]
    chat: int
    api_id: int
    api_hash_encrypted: str
    session_encrypted: str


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


class PendingLogin(TelegramLogin):
    """A login waiting for its code, or for the two-step password."""

    phone: SecretStr
    code_hash: SecretStr
    password_needed: bool = False

    def reveal(self) -> str:
        """Everything as JSON with the secrets readable. Only for encrypting right away."""
        values = {name: getattr(self, name) for name in type(self).model_fields}
        return json.dumps({k: v.get_secret_value() if isinstance(v, SecretStr) else v for k, v in values.items()})


# --------------------------------------------------------------------------------------
# Accounts
# --------------------------------------------------------------------------------------
@dataclass(frozen=True)
class AccessClaims:
    """What a login token says."""

    user_id: int
    issued_at: int  # seconds since the epoch


@dataclass(frozen=True)
class Rule:
    """At most `limit` events in `bucket` within `window` seconds."""

    bucket: str
    limit: int
    window: int
