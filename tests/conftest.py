"""Shared test setup. Tests are laid out like the code: backend/src/x/y.py in tests/backend/x/.

No test touches Telegram: a fake client stands in for it (fakes.py). Every database test gets a new
SQLite file whose name ends in _test, made by the real migrations. Before any app module is
imported, DATABASE_URL points at a file that does not exist, so nothing can reach your own data.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Iterator
from pathlib import Path

import pytest
from cryptography.fernet import Fernet
from sqlalchemy.orm import Session

os.environ["DATABASE_URL"] = "sqlite:////nowhere/cupea_test"
os.environ["ENCRYPTION_KEY"] = Fernet.generate_key().decode()  # never the real one
os.environ["JWT_SECRET"] = "x" * 32
os.environ["ERROR_LOG_DIR"] = tempfile.mkdtemp(prefix="cupea-test-logs-")


@pytest.fixture
def database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterator[Path]:
    """An empty database with every table, which the app's own sessions use too."""
    from backend.src.config import get_settings
    from backend.src.db.session import session_factory
    from scripts.setup import database as setup

    file = tmp_path / "cupea_test"
    monkeypatch.setattr(get_settings(), "database_url", f"sqlite:///{file}")
    session_factory.cache_clear()
    setup.main([])
    yield file
    if session_factory.cache_info().currsize:
        session_factory().kw["bind"].dispose()
    session_factory.cache_clear()


@pytest.fixture
def db(database: Path) -> Iterator[Session]:
    from backend.src.db.session import create_session

    with create_session() as session:
        yield session
