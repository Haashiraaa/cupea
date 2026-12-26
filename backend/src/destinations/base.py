"""What every destination plug-in looks like."""

from __future__ import annotations

from abc import abstractmethod
from typing import ClassVar

from backend.src.plugins import Plugin
from backend.src.schemas import Message


class Destination(Plugin):
    """Somewhere messages go. A new destination only has to write `send()`."""

    kind = "destination"
    registry: ClassVar = {}

    async def open(self) -> None:  # noqa: B027  (optional)
        """Connects, and checks that sending is possible."""

    async def close(self) -> None:  # noqa: B027  (optional)
        """Lets go of what open() took."""

    @abstractmethod
    async def send(self, message: Message) -> None:
        """Delivers one message. Raises DestinationBusy when it is worth trying again, and
        DestinationError when it is not. The same message may be sent again after
        DestinationBusy, and must still arrive only once."""
