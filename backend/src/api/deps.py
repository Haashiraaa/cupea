"""Shared by the routes: who is asking, and their Telegram login."""

from __future__ import annotations

from collections.abc import Iterator

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.src.api.session import CLIENT_HEADER, CLIENT_VALUE, COOKIE_NAME, SAFE_METHODS
from backend.src.db import queries
from backend.src.db.orm.tables import User
from backend.src.db.session import create_session
from backend.src.exceptions.errors import NotSignedIn
from backend.src.schemas import AccessClaims, TelegramLogin
from backend.src.security.crypto import get_crypto
from backend.src.security.tokens import decode_access_token
from backend.src.telegram.login import log_out

_bearer = HTTPBearer(auto_error=False)

UNAUTHORIZED = HTTPException(
    status.HTTP_401_UNAUTHORIZED, "Not signed in", headers={"WWW-Authenticate": "Bearer"}
)


def get_db() -> Iterator[Session]:
    with create_session() as session:
        yield session


def request_token(request: Request, creds: HTTPAuthorizationCredentials | None) -> str:
    """The bearer token, or else the cookie, which has to prove it came from our own page."""
    if creds is not None:
        return creds.credentials
    token = request.cookies.get(COOKIE_NAME)
    if token is None:
        raise UNAUTHORIZED
    if request.method not in SAFE_METHODS and request.headers.get(CLIENT_HEADER) != CLIENT_VALUE:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Missing client header")
    return token


def get_current_user(
    request: Request,
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    claims = decode_access_token(request_token(request, creds))
    user = db.get(User, claims.user_id) if claims else None
    if claims is None or user is None or issued_before_password(claims, user):
        raise UNAUTHORIZED
    return user


def issued_before_password(claims: AccessClaims, user: User) -> bool:
    """A password change signs out every login made before it."""
    changed = user.password_changed_at
    return changed is not None and claims.issued_at < int(changed.timestamp())


def telegram_login(db: Session, user: User) -> TelegramLogin:
    login = queries.stored_login(db, user.id, get_crypto())
    if login is None:
        raise NotSignedIn("Telegram is not connected yet")
    return login


async def disconnect_telegram(db: Session, user: User) -> None:
    """Stops copying, ends the session at Telegram and deletes the login. When Telegram cannot be
    reached the login stays, so it can be tried again."""
    login = queries.stored_login(db, user.id, get_crypto())
    route = queries.stored_route(db, user.id)
    if route is not None:
        queries.switch(route, on=False)
    db.commit()
    if login is not None:
        await log_out(login)
        queries.remove_login(db, user.id)
        db.commit()
