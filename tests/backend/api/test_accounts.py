"""Signing up, logging in, and what a login may do."""

from __future__ import annotations

import time
from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from backend.src.api.schemas import age_on
from backend.src.config import get_settings
from backend.src.db import queries
from tests.backend.api.conftest import ADA


def bola() -> dict[str, str]:
    return {**ADA, "email": "bola@example.com", "username": "bola"}


def test_signing_up_and_who_am_i(ada: TestClient) -> None:
    me = ada.get("/api/auth/me").json()
    assert (me["email"], me["username"], me["first_name"]) == ("ada@example.com", "ada_1", "Ada")
    assert "password" not in str(me)


def test_no_more_accounts_than_the_limit(api: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    assert api.get("/api/health").json()["sign_up_open"] is True
    assert api.post("/api/auth/register", json=ADA).status_code == 201
    assert api.get("/api/health").json()["sign_up_open"] is False
    # a taken name and a free one get the same answer
    assert [api.post("/api/auth/register", json=who).status_code for who in (ADA, bola())] == [403, 403]
    monkeypatch.setattr(get_settings(), "signup_limit", 2)
    assert api.get("/api/health").json()["sign_up_open"] is True
    assert api.post("/api/auth/register", json=ADA).status_code == 409
    assert api.post("/api/auth/register", json=bola()).status_code == 201
    assert api.get("/api/health").json()["sign_up_open"] is False
    monkeypatch.setattr(get_settings(), "signup_limit", 0)  # no limit
    assert api.get("/api/health").json()["sign_up_open"] is True


@pytest.mark.parametrize(("today", "age"), [(date(2026, 4, 30), 17), (date(2026, 5, 1), 18)])
def test_age_counts_birthdays(today: date, age: int) -> None:
    assert age_on(date(2008, 5, 1), today) == age


@pytest.mark.parametrize("change", [
    {"date_of_birth": f"{date.today().year - 17}-01-01"}, {"date_of_birth": "1820-01-01"}, {"email": "no"},
    {"username": "a b"}, {"username": "x@y"}, {"first_name": "  "}, {"password": "short"}])
def test_wrong_details_are_named_and_never_repeated(api: TestClient, change: dict[str, str]) -> None:
    answer = api.post("/api/auth/register", json={**ADA, **change})
    assert answer.status_code == 422
    assert [f["field"] for f in answer.json()["fields"]] == list(change)
    assert "correct horse" not in answer.text and "short\"" not in answer.text


def test_logging_in_by_either_name(ada: TestClient) -> None:
    for name in ("ADA@example.com", " ada_1 "):
        assert ada.post("/api/auth/login", json={"login": name, "password": ADA["password"]}).status_code == 200


def test_guessing_is_stopped_and_other_accounts_are_not(ada: TestClient) -> None:
    def attempt(name: str, password: str) -> int:
        return ada.post("/api/auth/login", json={"login": name, "password": password}).status_code

    assert [attempt("ada_1", "wrong") for _ in range(6)] == [400] * 5 + [429]
    assert attempt("ada_1", ADA["password"]) == 429
    assert attempt("nobody", "wrong") == 400


def test_a_browser_gets_a_cookie_and_must_say_it_is_ours(ada: TestClient) -> None:
    del ada.headers["Authorization"]
    ada.headers["X-Cupea-Client"] = "web"
    answer = ada.post("/api/auth/login", json={"login": "ada_1", "password": ADA["password"]})
    assert answer.json()["access_token"] == ""
    assert "httponly" in answer.headers["set-cookie"].lower()
    del ada.headers["X-Cupea-Client"]
    assert ada.get("/api/auth/me").status_code == 200
    assert ada.post("/api/route/stop").status_code == 403
    ada.headers["X-Cupea-Client"] = "web"
    ada.post("/api/auth/logout")
    assert ada.get("/api/auth/me").status_code == 401


@pytest.mark.parametrize("path", ["/api/auth/me", "/api/telegram", "/api/channels", "/api/route"])
def test_nothing_without_a_login(api: TestClient, path: str) -> None:
    assert api.get(path).status_code == 401
    assert api.get(path, headers={"Authorization": "Bearer made.up.token"}).status_code == 401


def test_a_new_password_ends_older_logins(ada: TestClient) -> None:
    body = {"current_password": "wrong one", "new_password": "a new password"}
    assert ada.post("/api/auth/password", json=body).status_code == 400
    time.sleep(1.1)  # tokens count in whole seconds
    answer = ada.post("/api/auth/password", json={**body, "current_password": ADA["password"]})
    assert ada.get("/api/auth/me").status_code == 401
    ada.cookies.clear()
    ada.headers["Authorization"] = f"Bearer {answer.json()['access_token']}"
    assert ada.get("/api/auth/me").status_code == 200


def test_deleting_the_account_needs_the_password(ada: TestClient, db: Session) -> None:
    assert ada.post("/api/auth/delete", json={"password": "wrong"}).status_code == 400
    assert ada.post("/api/auth/delete", json={"password": ADA["password"]}).status_code == 204
    assert queries.count_users(db) == 0
    assert ada.get("/api/auth/me").status_code == 401
