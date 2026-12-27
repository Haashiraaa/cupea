"""The channels an account is in, and what may be done with each."""

from __future__ import annotations

from collections.abc import Collection
from typing import Any

from telethon import TelegramClient
from telethon.tl.types import DialogCommunity, PeerChannel

from backend.src.exceptions.errors import ChannelError
from backend.src.schemas import ChannelInfo

# Telegram lists the communities an account is in between its channels. Telethon 1.46 knows the type
# but asks every entry for a peer and a last message, which a community does not have, and crashes.
# With these it counts the entry, finds no channel 0, and goes on. Delete them once Telethon does it.
DialogCommunity.peer = PeerChannel(0)  # type: ignore[attr-defined]
DialogCommunity.top_message = 0  # type: ignore[attr-defined]


def describe(chat_id: int, channel: Any) -> ChannelInfo:  # noqa: ANN401  (a Telethon Channel)
    rights = channel.admin_rights
    return ChannelInfo(
        id=chat_id,
        title=channel.title,
        private=not channel.username,
        protected=bool(channel.noforwards),
        can_post=bool(channel.creator or (rights and rights.post_messages)),
    )


async def read_channels(client: TelegramClient) -> list[ChannelInfo]:
    """Every broadcast channel the account is in, most recently active first. Groups are left out."""
    found: list[ChannelInfo] = []
    async for dialog in client.iter_dialogs():
        if getattr(dialog.entity, "broadcast", False):
            found.append(describe(dialog.id, dialog.entity))
    return found


def find(channels: dict[int, ChannelInfo], chat_id: int) -> ChannelInfo:
    channel = channels.get(chat_id)
    if channel is None:
        raise ChannelError(f"Your Telegram account is not in a channel with the id {chat_id}")
    return channel


def check_source(channel: ChannelInfo) -> None:
    if channel.protected:
        raise ChannelError(
            f"The owner of {channel.title!r} has turned copying off, so Cupea does not copy from it. "
            "Ask the owner to allow saving content."
        )


def check_destination(channel: ChannelInfo) -> None:
    if not channel.can_post:
        raise ChannelError(f"You cannot post in {channel.title!r}. Pick a channel you own or manage.")


def check_route(sources: Collection[ChannelInfo], destination: ChannelInfo) -> None:
    """Raises ChannelError when these cannot be From and To."""
    if not sources:
        raise ChannelError("Pick at least one channel to copy from")
    if destination in sources:
        raise ChannelError(f"{destination.title!r} cannot be both From and To: it would copy itself forever")
    for channel in sources:
        check_source(channel)
    check_destination(destination)
