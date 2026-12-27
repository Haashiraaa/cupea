"""Posts messages to a Telegram channel, through your own login.

A message from Telegram is copied by Telegram itself: Cupea only says which one, so everything stays as
it was (bold text, links, emoji, pictures, files) and nothing is downloaded. It does not say "forwarded
from". Telegram refuses this for a protected channel, and Cupea leaves it at that.

Every message is sent with an id worked out from where it came from. Telegram refuses an id it has
just seen from an account, so trying the same message again does not post it twice.
"""

from __future__ import annotations

import hashlib

from telethon import TelegramClient
from telethon.errors import FloodWaitError, RandomIdDuplicateError, RPCError
from telethon.tl.functions.messages import ForwardMessagesRequest, SendMessageRequest

from backend.src.destinations.base import Destination
from backend.src.exceptions.errors import DestinationBusy, DestinationError
from backend.src.schemas import Message, TelegramDestinationSettings
from backend.src.telegram.channels import check_destination, find
from backend.src.telegram.client import Connection, borrow, give_back

RETRY_S = 2.0


def send_id(message: Message, chat: int) -> int:
    """The same number every time for the same message going to the same channel (64 bits)."""
    key = f"cupea:{message.chat_id}:{message.id}:{chat}".encode()
    return int.from_bytes(hashlib.sha256(key).digest()[:8], "big", signed=True)


class TelegramDestination(Destination):
    name = "telegram"
    settings_model = TelegramDestinationSettings
    settings: TelegramDestinationSettings
    connection: Connection | None = None

    async def open(self) -> None:
        self.connection = await borrow(self.settings)
        check_destination(find(self.connection.channels, self.settings.chat))

    async def close(self) -> None:
        if self.connection is not None:
            await give_back(self.connection)
            self.connection = None

    async def send(self, message: Message) -> None:
        if self.connection is None:
            raise DestinationError("open() the destination before sending")
        client = self.connection.client
        try:
            await client(await self.request(client, message))
        except RandomIdDuplicateError:
            return  # an earlier try did arrive
        except FloodWaitError as exc:
            raise DestinationBusy("Telegram asks to slow down", wait=exc.seconds) from exc
        except OSError as exc:
            raise DestinationBusy(f"Telegram cannot be reached ({type(exc).__name__})", wait=RETRY_S) from exc
        except RPCError as exc:
            raise DestinationError(f"Telegram refused the message ({type(exc).__name__})") from exc

    async def request(self, client: TelegramClient, message: Message) -> ForwardMessagesRequest | SendMessageRequest:
        to = await client.get_input_entity(self.settings.chat)
        random_id = send_id(message, self.settings.chat)
        if message.source != self.name:  # Telegram does not have this one, so only its text can be sent
            return SendMessageRequest(peer=to, message=message.text, no_webpage=True, random_id=random_id)
        return ForwardMessagesRequest(
            from_peer=await client.get_input_entity(message.chat_id),
            id=[message.id],
            to_peer=to,
            drop_author=True,
            random_id=[random_id],
        )
