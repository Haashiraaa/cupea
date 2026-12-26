"""Database connections. Nothing connects until a session is first asked for."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import create_engine, event
from sqlalchemy.engine import Engine, make_url
from sqlalchemy.orm import Session, sessionmaker

from backend.src.config import get_settings
from backend.src.exceptions.errors import DatabaseNotReady

BUSY_MS = 5000  # how long a write waits for another process's write


def database_file(url: str) -> Path | None:
    """The file of an SQLite database, or None for any other."""
    parsed = make_url(url)
    if parsed.get_backend_name() != "sqlite" or not parsed.database or parsed.database == ":memory:":
        return None
    return Path(parsed.database)


def prepare_sqlite(connection: Any, _record: object) -> None:  # noqa: ANN401  (a DBAPI connection)
    """SQLite checks foreign keys only when asked, and WAL lets one process read while one writes."""
    cursor = connection.cursor()
    for pragma in ("foreign_keys = ON", "journal_mode = WAL", f"busy_timeout = {BUSY_MS}"):
        cursor.execute(f"PRAGMA {pragma}")
    cursor.close()


def make_engine(url: str) -> Engine:
    engine = create_engine(url)
    if engine.dialect.name == "sqlite":
        event.listen(engine, "connect", prepare_sqlite)
    return engine


@lru_cache
def session_factory() -> sessionmaker[Session]:
    url = get_settings().database_url
    file = database_file(url)
    if file is not None and not file.exists():
        raise DatabaseNotReady(f"There is no database at {file} yet. Make it with\n  cupea setup database")
    return sessionmaker(bind=make_engine(url), autoflush=False, expire_on_commit=False)


def create_session() -> Session:
    return session_factory()()
