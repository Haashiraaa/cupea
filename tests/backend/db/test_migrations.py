"""Updating a database that is already in use loses nothing."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config

from backend.src.config import get_settings

ROOT = Path(__file__).resolve().parents[3]


def rows(file: Path, query: str) -> list[tuple]:
    with sqlite3.connect(file) as connection:
        return connection.execute(query).fetchall()


def test_the_terminals_route_and_its_place_survive_both_ways(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    file = tmp_path / "old_test"
    monkeypatch.setattr(get_settings(), "database_url", f"sqlite:///{file}")
    config = Config(str(ROOT / "alembic.ini"))
    command.upgrade(config, "392d184bddb5")
    with sqlite3.connect(file) as connection:
        connection.execute("INSERT INTO telegram_logins VALUES (1, 5, 'hash', 'session')")
        connection.execute("INSERT INTO routes VALUES (1, 'telegram', 'telegram', -9, 'To')")
        connection.execute("INSERT INTO route_sources VALUES (1, 1, -1, 'From', 42)")
    command.upgrade(config, "head")
    assert rows(file, "SELECT user_id, enabled, chat_id FROM routes") == [(None, 1, -9)]
    assert rows(file, "SELECT user_id, api_id FROM telegram_logins") == [(None, 5)]
    assert rows(file, "SELECT route_id, last_message_id FROM route_sources") == [(1, 42)]
    command.check(config)
    command.downgrade(config, "392d184bddb5")
    assert rows(file, "SELECT * FROM routes") == [(1, "telegram", "telegram", -9, "To")]
    assert rows(file, "SELECT * FROM route_sources") == [(1, 1, -1, "From", 42)]
