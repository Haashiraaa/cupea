"""A new password for somebody who forgot theirs."""

from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy.orm import Session

from backend.src.db.orm.tables import User
from backend.src.security.passwords import verify_password
from scripts.admin import password


def test_it_changes_only_a_good_password_of_a_known_account(db: Session, monkeypatch: pytest.MonkeyPatch) -> None:
    user = User(first_name="A", last_name="O", email="a@b.co", username="ada", password_hash="x", date_of_birth=date(1990, 1, 1))
    db.add(user)
    db.commit()
    monkeypatch.setattr(password, "getpass", lambda _: "short")
    for name in ("ada", "nobody"):
        with pytest.raises(SystemExit):
            password.main([name])
    monkeypatch.setattr(password, "getpass", lambda _: "long enough")
    assert password.main(["A@b.co"]) == 0
    db.refresh(user)
    assert verify_password(user.password_hash, "long enough") and user.password_changed_at is not None
