"""Reading the channel list with Telethon's own code, and only Telegram's answers faked."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from typing import Any

from telethon import TelegramClient
from telethon.sessions import StringSession
from telethon.tl import types
from telethon.tl.types.messages import Dialogs, DialogsSlice

from backend.src.telegram.channels import read_channels

NOW = datetime(2026, 12, 27, tzinfo=UTC)
QUIET = types.PeerNotifySettings()


def channel(id: int) -> types.Channel:
    return types.Channel(id=id, title=f"Channel {id}", photo=types.ChatPhotoEmpty(), date=NOW, broadcast=True, access_hash=1)


def dialog(id: int) -> types.Dialog:
    return types.Dialog(types.PeerChannel(id), 1, 0, 0, 0, 0, 0, 0, QUIET)


def post(id: int) -> types.Message:
    return types.Message(id=1, peer_id=types.PeerChannel(id), date=NOW, message="hi")


def page(ids: range, with_community: bool) -> dict[str, Any]:
    community = types.Community(900, "A community", types.ChatPhotoEmpty(), NOW, access_hash=1)
    return {
        "dialogs": [*([types.DialogCommunity(900, QUIET)] if with_community else []), *map(dialog, ids)],
        "messages": [post(i) for i in ids],
        "chats": [*([community] if with_community else []), *map(channel, ids)],
        "users": [],
    }


class Client(TelegramClient):
    def __init__(self, *pages: Any) -> None:  # noqa: ANN401
        super().__init__(StringSession(), 1, "hash")
        self.pages = list(pages)

    async def __call__(self, request: Any, ordered: bool = False, flood_sleep_threshold: int | None = None) -> Any:  # noqa: ANN401
        return self.pages.pop(0)


def test_a_community_is_passed_over_and_the_next_page_is_still_read() -> None:
    async def go() -> list[str]:
        client = Client(
            DialogsSlice(count=105, **page(range(1, 100), with_community=True)),  # a full page: 100 entries
            Dialogs(**page(range(100, 105), with_community=False)),
        )
        return [c.title for c in await read_channels(client)]

    assert asyncio.run(go()) == [f"Channel {i}" for i in range(1, 105)]
