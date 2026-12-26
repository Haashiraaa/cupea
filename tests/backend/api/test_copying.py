"""Connecting Telegram, picking channels, and switching copying on, the way the app does it."""

from __future__ import annotations

from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.src.config import get_settings
from backend.src.db import queries
from backend.src.db.orm.base import utc_now
from backend.src.db.orm.tables import RouteRow
from backend.src.schemas import RouteState
from backend.src.security.crypto import get_crypto
from tests.backend.api.conftest import ADA
from tests.fakes import LOGIN, OTHER, OWN, PREMIUM, FakeClient, LoginClient, dialog, info

DETAILS = {"api_id": 5, "api_hash": "the-api-hash", "phone": "+2348000000"}
PICK = {"sources": [PREMIUM, OTHER], "destination": OWN}


@pytest.fixture
def connected(ada: TestClient, telegram: LoginClient) -> TestClient:
    assert ada.post("/api/telegram/code", json=DETAILS).status_code == 204
    assert ada.post("/api/telegram/login", json={"code": "12345"}).json()["connected"]
    return ada


def test_a_code_connects(connected: TestClient, db: Session, telegram: LoginClient) -> None:
    assert connected.get("/api/telegram").json()["connected"]
    login = queries.stored_login(db, 1, get_crypto())
    assert login is not None and login.session.get_secret_value() == "new-session"
    assert True not in telegram.listening  # only the worker may take new messages


def test_a_wrong_code_may_be_entered_again_and_the_password_comes_after(ada: TestClient, telegram: LoginClient) -> None:
    telegram.password = "two-step"
    ada.post("/api/telegram/code", json=DETAILS)
    wrong = ada.post("/api/telegram/login", json={"code": "9"})
    assert (wrong.status_code, wrong.json()["detail"]) == (400, "That code is wrong")
    assert ada.post("/api/telegram/password", json={"password": "two-step"}).status_code == 400  # too early
    assert ada.post("/api/telegram/login", json={"code": "12345"}).json() == {"connected": False, "password_needed": True}
    assert ada.post("/api/telegram/password", json={"password": "no"}).status_code == 400
    assert ada.post("/api/telegram/password", json={"password": "two-step"}).json()["connected"]


def test_an_old_code_is_not_kept(ada: TestClient, telegram: LoginClient, db: Session) -> None:
    ada.post("/api/telegram/code", json=DETAILS)
    db.execute(text("UPDATE pending_logins SET created_at = '2020-01-01 00:00:00.000000'"))
    db.commit()
    assert "new code" in ada.post("/api/telegram/login", json={"code": "12345"}).json()["detail"]
    assert db.execute(text("SELECT count(*) FROM pending_logins")).scalar() == 0


def test_no_secret_is_readable_in_the_file(ada: TestClient, telegram: LoginClient, database: Path) -> None:
    def raw() -> bytes:
        return b"".join(f.read_bytes() for f in database.parent.glob("cupea_test*"))

    ada.post("/api/telegram/code", json=DETAILS)
    halfway = raw()
    ada.post("/api/telegram/login", json={"code": "12345"})
    for secret in ("the-api-hash", "new-session", "+2348000000", "code-hash", ADA["password"]):
        assert secret.encode() not in halfway + raw()


def test_picking_starting_and_stopping(connected: TestClient, fake: FakeClient) -> None:
    assert connected.get("/api/route").status_code == 404
    assert [c["title"] for c in connected.get("/api/channels").json()] == ["Premium", "Other", "Mine"]
    assert fake.listening == [False]  # reading the list must not take messages away from the worker
    route = connected.put("/api/route", json=PICK).json()
    assert [s["title"] for s in route["sources"]] == ["Premium", "Other"] and route["destination"]["title"] == "Mine"
    assert (route["enabled"], route["state"]) == (False, "stopped")
    assert connected.post("/api/route/start").json()["state"] == "starting"
    assert connected.put("/api/route", json={**PICK, "sources": [OTHER]}).json()["enabled"]
    assert connected.post("/api/route/stop").json()["state"] == "stopped"


def test_a_locked_channel_is_refused(connected: TestClient, fake: FakeClient) -> None:
    fake.dialogs = [dialog(PREMIUM, "Premium", protected=True), dialog(OWN, "Mine", creator=True)]
    answer = connected.put("/api/route", json={**PICK, "sources": [PREMIUM]})
    assert answer.status_code == 400 and "turned copying off" in answer.json()["detail"]


def test_copying_is_not_claimed_when_no_worker_runs(connected: TestClient, db: Session) -> None:
    connected.put("/api/route", json=PICK)
    connected.post("/api/route/start")
    queries.record_state(db, 1, RouteState.COPYING, None)
    db.commit()
    assert connected.get("/api/route").json()["state"] == "copying"
    row = db.get_one(RouteRow, 1)
    db.refresh(row)
    row.checked_at = utc_now() - timedelta(minutes=2)
    db.commit()
    assert connected.get("/api/route").json()["state"] == "offline"


def test_disconnecting_stops_copying_and_logs_out(connected: TestClient, telegram: LoginClient) -> None:
    connected.put("/api/route", json=PICK)
    connected.post("/api/route/start")
    assert connected.delete("/api/telegram").status_code == 204
    assert telegram.logged_out
    assert connected.get("/api/route").json()["enabled"] is False
    assert connected.post("/api/route/start").status_code == 409


def test_deleting_the_account_takes_everything_of_it_and_nothing_else(
    connected: TestClient, telegram: LoginClient, db: Session
) -> None:
    connected.put("/api/route", json=PICK)
    queries.save_login(db, None, LOGIN, get_crypto())
    queries.save_route(db, None, [info(PREMIUM)], info(OWN), "telegram")
    db.commit()
    assert connected.post("/api/auth/delete", json={"password": ADA["password"]}).status_code == 204
    assert telegram.logged_out
    left = [db.execute(text(f"SELECT count(*) FROM {t}")).scalar() for t in ("telegram_logins", "routes", "route_sources")]
    assert left == [1, 1, 1]


def test_one_account_never_sees_anothers(connected: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    connected.put("/api/route", json=PICK)
    monkeypatch.setattr(get_settings(), "sign_up_open", True)
    other = connected.post("/api/auth/register", json={**ADA, "email": "b@example.com", "username": "bola"}).json()
    headers = {"Authorization": f"Bearer {other['access_token']}"}
    assert connected.get("/api/telegram", headers=headers).json()["connected"] is False
    assert connected.get("/api/route", headers=headers).status_code == 404
    assert connected.get("/api/channels", headers=headers).status_code == 409


def test_an_unexpected_error_says_nothing_about_itself(connected: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    def broken(*_: object) -> None:
        raise RuntimeError("the-api-hash")

    monkeypatch.setattr(queries, "has_login", broken)
    answer = connected.get("/api/telegram")
    assert answer.status_code == 500 and "the-api-hash" not in answer.text
