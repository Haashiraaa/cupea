"""Prints messages on the terminal instead of sending them: `cupea jobs copy --dry-run`."""

from __future__ import annotations

from backend.src.destinations.base import Destination
from backend.src.schemas import Message


class Console(Destination):
    name = "console"

    async def send(self, message: Message) -> None:
        print(f"--- message {message.id} from {message.chat_id}\n{message.text or '(no text)'}\n", flush=True)
