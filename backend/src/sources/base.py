"""What every source plug-in looks like."""

from __future__ import annotations

from abc import abstractmethod
from collections.abc import Awaitable, Callable
from typing import ClassVar

from backend.src.plugins import Plugin
from backend.src.schemas import Message

Handler = Callable[[Message], Awaitable[object]]


class Source(Plugin):
    """Somewhere messages come from. A new source only has to write `listen()`."""

    kind = "source"
    registry: ClassVar = {}

    async def open(self) -> None:  # noqa: B027  (optional)
        """Connects, and checks that reading is possible."""

    async def close(self) -> None:  # noqa: B027  (optional)
        """Lets go of what open() took."""

    @abstractmethod
    async def listen(self, handle: Handler) -> None:
        """Passes each new message to `handle`, one after another in the order they were posted,
        until cancelled. Raises SourceError when reading is no longer possible."""
