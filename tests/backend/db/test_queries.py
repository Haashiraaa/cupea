"""The login is encrypted, and a message is seen once."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy.orm import Session

from backend.src.db import queries
from backend.src.security.crypto import get_crypto
from tests.fakes import LOGIN, OTHER, OWN, PREMIUM, info, message


def test_the_login_comes_back_and_is_unreadable_in_the_file(db: Session, database: Path) -> None:
    queries.save_login(db, None, LOGIN, get_crypto())
    queries.save_login(db, None, LOGIN, get_crypto())
    db.commit()
    assert queries.stored_login(db, None, get_crypto()) == LOGIN
    raw = b"".join(f.read_bytes() for f in database.parent.glob("cupea_test*"))
    assert b"telegram_logins" in raw
    assert b"the-session" not in raw and b"the-hash" not in raw


def test_removing_the_login(db: Session) -> None:
    queries.save_login(db, None, LOGIN, get_crypto())
    queries.remove_login(db, None)
    assert queries.stored_login(db, None, get_crypto()) is None


def test_a_message_is_claimed_once_per_channel(db: Session) -> None:
    route = queries.save_route(db, None, [info(PREMIUM), info(OTHER)], info(OWN), "telegram")
    assert queries.claim(db, route.id, message(5))
    assert not queries.claim(db, route.id, message(5))
    assert not queries.claim(db, route.id, message(4))
    assert queries.claim(db, route.id, message(5, OTHER))
    assert queries.claim(db, route.id, message(6))
    assert not queries.claim(db, route.id, message(7, chat_id=-1))


def test_picking_again_replaces_the_route_but_keeps_its_place(db: Session) -> None:
    route = queries.save_route(db, None, [info(PREMIUM)], info(OWN), "telegram")
    queries.claim(db, route.id, message(5))
    db.commit()
    db.expire_all()
    again = queries.save_route(db, None, [info(PREMIUM), info(OTHER)], info(OWN), "telegram")
    db.commit()
    assert again.id == route.id
    assert {s.chat_id: s.last_message_id for s in again.sources} == {PREMIUM: 5, OTHER: 0}
