"""The database file."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.src.db.session import create_session, session_factory
from backend.src.exceptions.errors import DatabaseNotReady


def test_a_missing_database_says_how_to_make_it() -> None:
    session_factory.cache_clear()
    with pytest.raises(DatabaseNotReady, match="copea setup database"):
        create_session()


def test_only_you_can_read_it(database: Path) -> None:
    assert database.stat().st_mode & 0o777 == 0o600


def test_foreign_keys_are_checked(db: Session) -> None:
    with pytest.raises(IntegrityError):
        db.execute(text("INSERT INTO route_sources (route_id, chat_id, title) VALUES (99, 1, 'x')"))
