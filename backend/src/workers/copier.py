"""The long-running process behind `cupea jobs copy`: copies for every route that is switched on.

What should run is in the database, where the API and the setup scripts write it. The supervisor
(supervisor.py) starts, stops and restarts one copy() per route; this file knows how to do one.
"""

from __future__ import annotations

import asyncio
import signal
from collections.abc import Awaitable, Callable
from contextlib import suppress
from datetime import timedelta
from functools import partial

from pydantic import SecretStr
from sqlalchemy.exc import OperationalError, SQLAlchemyError

import backend.src.sources  # noqa: F401  (importing registers the plug-ins)
from backend.src.config import get_settings
from backend.src.db import queries
from backend.src.db.orm.base import utc_now
from backend.src.db.session import create_session
from backend.src.destinations import Console
from backend.src.destinations.base import Destination
from backend.src.engine.copier import Claim, Copier
from backend.src.exceptions.errors import DatabaseNotReady
from backend.src.logger import logger, report_error
from backend.src.schemas import Job, Message, Outcome, PluginChoice, Route, RouteState
from backend.src.security.crypto import get_crypto
from backend.src.sources.base import Handler, Source
from backend.src.workers.supervisor import Supervisor

Copied = Callable[[], None]


# ---------- the database ----------
def load_jobs() -> list[Job]:
    with create_session() as session:
        return queries.enabled_jobs(session)


def switch_on_the_terminals_route() -> None:
    """`cupea jobs copy` typed by hand means "start": also after the last run gave up."""
    try:
        with create_session() as session:
            route = queries.stored_route(session, None)
            if route is not None:
                queries.switch(route, on=True)
            session.commit()
    except OperationalError:
        raise DatabaseNotReady("The database cannot be read; it may need an update. Run\n  cupea setup database") from None


def write_state(route_id: int, state: RouteState, note: str | None) -> None:
    with create_session() as session:
        queries.record_state(session, route_id, state, note)
        session.commit()


def write_alive(route_ids: list[int]) -> None:
    with create_session() as session:
        queries.record_alive(session, route_ids)
        session.commit()


def write_copy(route_id: int) -> None:
    """Only shown to the person, so failing to write it must not disturb the copying."""
    try:
        with create_session() as session:
            queries.record_copy(session, route_id, utc_now())
            session.commit()
    except SQLAlchemyError as exc:
        report_error("the time of the last copy was not saved", exc, f"route {route_id}")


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


# ---------- one route ----------
def open_route(job: Job) -> Route:
    """The job with its login decrypted: only now, right before connecting."""
    crypto = get_crypto()
    account = {
        "api_id": job.api_id,
        "api_hash": SecretStr(crypto.decrypt(job.api_hash_encrypted)),
        "session": SecretStr(crypto.decrypt(job.session_encrypted)),
    }
    return Route(
        id=job.route_id,
        source=PluginChoice(name=job.source, settings={**account, "chats": list(job.chats)}),
        destination=PluginChoice(name=job.destination, settings={**account, "chat": job.chat}),
    )


def counting(handle: Callable[[Message], Awaitable[Outcome]], copied: Copied) -> Handler:
    async def handler(message: Message) -> None:
        if await handle(message) is Outcome.COPIED:
            copied()

    return handler


async def copy(source: Source, destination: Destination, copier: Copier, ready: Callable[[], None], copied: Copied) -> None:
    try:
        await destination.open()
        await source.open()
        ready()
        await source.listen(counting(copier.handle, copied))
    finally:
        await source.close()
        await destination.close()


async def copy_job(job: Job, ready: Callable[[], None]) -> None:
    route = open_route(job)
    destination = Destination.from_choice(route.destination)
    copier = Copier(destination, partial(claim_in_database, job.route_id), max_age())
    await copy(Source.from_choice(route.source), destination, copier, ready, partial(write_copy, job.route_id))


async def show_job(job: Job, ready: Callable[[], None]) -> None:
    """A dry run: prints, sends nothing, and leaves no trace."""
    destination = Console()
    copier = Copier(destination, claim_in_memory(), max_age())
    await copy(Source.from_choice(open_route(job).source), destination, copier, ready, copied=lambda: None)


def max_age() -> timedelta:
    return timedelta(seconds=get_settings().max_message_age_seconds)


# ---------- the process ----------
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
    get_settings().require_encryption_key()  # told now, not once per route
    if dry_run:
        supervisor = Supervisor(load_jobs, show_job)
    else:
        switch_on_the_terminals_route()
        supervisor = Supervisor(load_jobs, copy_job, write_state, write_alive)
    logger.info("watching for routes to copy; stop with Ctrl+C")
    await until_stopped(asyncio.create_task(supervisor.run()))
