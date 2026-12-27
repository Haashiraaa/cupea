"""New messages in Telegram channels, read through your own login.

A bot could not do this: a bot only reads a channel whose admin has added it.
"""

from __future__ import annotations

from typing import Any

from telethon import events
from telethon.errors import AuthKeyError, UnauthorizedError

from backend.src.exceptions.errors import NotSignedIn, SourceError
from backend.src.logger import logger
from backend.src.schemas import Message, TelegramSourceSettings
from backend.src.sources.base import Handler, Source
from backend.src.telegram.channels import check_source, find
from backend.src.telegram.client import SIGN_IN_AGAIN, Connection, borrow, give_back


def is_protected(event: Any) -> bool:  # noqa: ANN401  (a Telethon event)
    """The owner can turn copying off for the channel, at any time, or for one message."""
    return bool(event.message.noforwards or getattr(event.chat, "noforwards", False))


class TelegramSource(Source):
    name = "telegram"
    settings_model = TelegramSourceSettings
    settings: TelegramSourceSettings
    connection: Connection | None = None

    async def open(self) -> None:
        self.connection = await borrow(self.settings)
        for chat_id in self.settings.chats:
            check_source(find(self.connection.channels, chat_id))

    async def close(self) -> None:
        if self.connection is not None:
            await give_back(self.connection)
            self.connection = None

    async def listen(self, handle: Handler) -> None:
        if self.connection is None:
            raise SourceError("open() the source before listening")
        client = self.connection.client

        async def on_message(event: Any) -> None:  # noqa: ANN401
            message = self.read(event)
            if message is not None:
                await handle(message)

        client.add_event_handler(on_message, events.NewMessage())
        try:
            await client.run_until_disconnected()  # type: ignore[misc]
        except (UnauthorizedError, AuthKeyError):
            raise NotSignedIn(SIGN_IN_AGAIN) from None
        except OSError as exc:
            raise SourceError(f"Telegram cannot be reached ({type(exc).__name__})") from exc
        finally:
            client.remove_event_handler(on_message)
        raise SourceError("Telegram closed the connection")

    def read(self, event: Any) -> Message | None:  # noqa: ANN401
        """The event as a message, or None when it is not ours to copy."""
        if event.chat_id not in self.settings.chats:
            return None
        if is_protected(event):
            logger.warning(f"message {event.message.id} from {event.chat_id}: skipped, the owner has turned copying off")
            return None
        return Message(event.chat_id, event.message.id, event.message.message or "", event.message.date, self.name)
