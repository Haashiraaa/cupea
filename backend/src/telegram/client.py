"""One Telegram connection per login, shared by everything that uses that login.

The source and the destination usually have the same login. They borrow the same connection, and
it is closed when the last of them gives it back.
"""

from __future__ import annotations

from telethon import TelegramClient
from telethon.errors import AuthKeyError, RPCError, UnauthorizedError
from telethon.sessions import StringSession

from backend.src.exceptions.errors import NotSignedIn, SourceError
from backend.src.schemas import ChannelInfo, TelegramLogin
from backend.src.telegram.channels import read_channels

SIGN_IN_AGAIN = "Telegram no longer accepts this login. Connect Telegram again"


def make_client(login: TelegramLogin, updates: bool = True) -> TelegramClient:
    """`updates` is for the connection that listens for new messages, and for no other: Telegram
    sends them to one connection of a login, so a second one could take them away from the first."""
    return TelegramClient(
        StringSession(login.session.get_secret_value()),
        login.api_id,
        login.api_hash.get_secret_value(),
        device_model="Cupea",
        receive_updates=updates,
        sequential_updates=True,  # one message at a time, in the order they were posted
        raise_last_call_error=True,  # Telegram's own error, not "failed 5 times"
    )


class Connection:
    """A connected, signed-in client and the channels its account is in."""

    def __init__(self, client: TelegramClient) -> None:
        self.client = client
        self.channels: dict[int, ChannelInfo] = {}
        self.users = 0

    async def start(self) -> None:
        try:
            await self.client.connect()
            if not await self.client.is_user_authorized():
                raise NotSignedIn(SIGN_IN_AGAIN)
            # reading the list also teaches the client how to address each channel
            self.channels = {c.id: c for c in await read_channels(self.client)}
            # from here on nobody waits silently: the core decides whether a message can wait
            self.client.flood_sleep_threshold = 0
        except (UnauthorizedError, AuthKeyError):
            await self.stop()
            raise NotSignedIn(SIGN_IN_AGAIN) from None
        except RPCError as exc:
            await self.stop()
            raise SourceError(f"Telegram refused to list your channels ({type(exc).__name__})") from exc
        except OSError as exc:
            await self.stop()
            raise SourceError(f"Telegram cannot be reached ({type(exc).__name__})") from exc
        except BaseException:
            await self.stop()
            raise

    async def stop(self) -> None:
        await self.client.disconnect()  # type: ignore[misc]  (telethon's own type is wrong)


_open: dict[str, Connection] = {}


async def borrow(login: TelegramLogin) -> Connection:
    """The connection for this login, made if there is none. Give it back when done."""
    name = login.session.get_secret_value()
    if not name:
        raise NotSignedIn("Telegram is not connected yet")
    connection = _open.get(name)
    if connection is None:
        connection = Connection(make_client(login))
        await connection.start()
        _open[name] = connection
    connection.users += 1
    return connection


async def give_back(connection: Connection) -> None:
    connection.users -= 1
    if connection.users > 0:
        return
    for name in [name for name, known in _open.items() if known is connection]:
        del _open[name]
    await connection.stop()


async def list_channels(login: TelegramLogin) -> list[ChannelInfo]:
    """Reads the channels over a connection of its own, which leaves a running copy alone."""
    connection = Connection(make_client(login, updates=False))
    await connection.start()
    await connection.stop()
    return list(connection.channels.values())
