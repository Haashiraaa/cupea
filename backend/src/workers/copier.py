"""The long-running process: listens to From and copies to To, until it is stopped.

Started by `cupea jobs copy`. It ends with an error when Telegram no longer accepts the login or
closes the connection for good, so whatever started it (systemd, Docker) can start it again.
"""

from __future__ import annotations

import asyncio
import signal
from contextlib import suppress
from datetime import timedelta
from functools import partial

from sqlalchemy.exc import OperationalError

import backend.src.sources  # noqa: F401  (importing registers the plug-ins)
from backend.src.config import get_settings
from backend.src.db import queries
from backend.src.db.session import create_session
from backend.src.destinations import Console
from backend.src.destinations.base import Destination
from backend.src.engine.copier import Claim, Copier
from backend.src.exceptions.errors import DatabaseNotReady, NoRoute, NotSignedIn
from backend.src.logger import logger
from backend.src.schemas import Message, PluginChoice, Route, TelegramLogin
from backend.src.security.crypto import get_crypto
from backend.src.sources.base import Source


def load_route() -> Route:
    """The stored From and To, with the login the plug-ins need."""
    try:
        with create_session() as session:
            row = queries.stored_route(session)
            login = queries.stored_login(session, get_crypto())
            if login is None:
                raise NotSignedIn("You are not logged in to Telegram. Log in with\n  cupea setup telegram")
            if row is None:
                raise NoRoute("Nothing to copy yet. Pick From and To with\n  cupea setup channels")
            account = account_settings(login)
            return Route(
                id=row.id,
                source=PluginChoice(name=row.source, settings={**account, "chats": [s.chat_id for s in row.sources]}),
                destination=PluginChoice(name=row.destination, settings={**account, "chat": row.chat_id}),
            )
    except OperationalError:
        raise DatabaseNotReady("The database cannot be read; it may need an update. Run\n  cupea setup database") from None


def account_settings(login: TelegramLogin) -> dict[str, object]:
    return {"api_id": login.api_id, "api_hash": login.api_hash, "session": login.session}


def claim_in_database(route_id: int, message: Message) -> bool:
    with create_session() as session:
        fresh = queries.claim(session, route_id, message)
        session.commit()
    return fresh


def claim_in_memory() -> Claim:
    """For a dry run, which must leave no trace: the real run still copies what it saw."""
    seen: set[tuple[int, int]] = set()

    def claim(message: Message) -> bool:
        key = (message.chat_id, message.id)
        fresh = key not in seen
        seen.add(key)
        return fresh

    return claim


async def copy(source: Source, destination: Destination, claim: Claim, max_age: timedelta) -> None:
    copier = Copier(destination, claim, max_age)
    try:
        await destination.open()
        await source.open()
        logger.info("copying; stop with Ctrl+C")
        await source.listen(copier.handle)
    finally:
        await source.close()
        await destination.close()


async def until_stopped(work: asyncio.Task[None]) -> None:
    """Runs the work until it ends, or until the process is told to stop (Ctrl+C, systemd)."""
    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):  # Windows has no signal handlers; Ctrl+C still ends it
            loop.add_signal_handler(sig, work.cancel)
    try:
        await work
    except asyncio.CancelledError:
        logger.info("stopped")


async def run(dry_run: bool = False) -> None:
    route = load_route()
    source = Source.from_choice(route.source)
    destination = Console() if dry_run else Destination.from_choice(route.destination)
    claim = claim_in_memory() if dry_run else partial(claim_in_database, route.id)
    max_age = timedelta(seconds=get_settings().max_message_age_seconds)
    await until_stopped(asyncio.create_task(copy(source, destination, claim, max_age)))
