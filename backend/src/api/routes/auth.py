"""Accounts: sign up, log in, log out, change the password, delete the account, and who am I.

A wrong password is a 400, not a 401, so the app can log people out on any 401 without mixing them up.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import SecretStr
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.src.api import limits
from backend.src.api.deps import disconnect_telegram, get_current_user, get_db
from backend.src.api.schemas import DeleteIn, LoginIn, PasswordIn, RegisterIn, TokenOut, UserOut
from backend.src.api.session import end_session, start_session
from backend.src.config import get_settings
from backend.src.db import queries
from backend.src.db.orm.base import utc_now
from backend.src.db.orm.tables import User
from backend.src.security.passwords import DUMMY_HASH, hash_password, verify_password
from backend.src.security.ratelimit import RateLimiter, client_ip, get_limiter

router = APIRouter(prefix="/auth", tags=["accounts"])

# does not say which of the two is taken: a stranger could look up emails that way
TAKEN = "This email or username cannot be used. If you already have an account, log in"
FULL = "This server takes no more accounts. Ask whoever runs it"
WRONG_LOGIN = "Wrong name or password"


def signed_in(request: Request, response: Response, user: User) -> TokenOut:
    return TokenOut(access_token=start_session(request, response, user), user=UserOut.model_validate(user))


def confirm(user: User, password: SecretStr, limiter: RateLimiter) -> None:
    """Asks for the password again before something that a stolen login must not be able to do."""
    failures = [limits.password_failures(user.id)]
    limiter.check(failures)
    if not verify_password(user.password_hash, password.get_secret_value()):
        limiter.hit(failures)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The password is wrong")


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(body: RegisterIn, request: Request, response: Response, db: Session = Depends(get_db),
             limiter: RateLimiter = Depends(get_limiter)) -> TokenOut:
    limiter.consume([limits.register_attempts(client_ip(request))])
    user = User(
        first_name=body.first_name, last_name=body.last_name, email=body.email, username=body.username,
        date_of_birth=body.date_of_birth, password_hash=hash_password(body.password.get_secret_value()),
    )
    db.add(user)
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        if not queries.has_room(db, get_settings().signup_limit):  # the same answer as for a free name: it tells nothing
            raise HTTPException(status.HTTP_403_FORBIDDEN, FULL) from None
        raise HTTPException(status.HTTP_409_CONFLICT, TAKEN) from None
    # counted after writing, which holds the write lock: two people cannot both take the last place
    if not queries.has_room(db, get_settings().signup_limit, joining=1):
        db.rollback()
        raise HTTPException(status.HTTP_403_FORBIDDEN, FULL)
    db.commit()
    return signed_in(request, response, user)


@router.post("/login")
def login(body: LoginIn, request: Request, response: Response, db: Session = Depends(get_db),
          limiter: RateLimiter = Depends(get_limiter)) -> TokenOut:
    ip = client_ip(request)
    failures = limits.login_failures(ip, body.login)
    limiter.consume([limits.login_attempts(ip)])
    limiter.check([failures])
    user = queries.user_by_login(db, body.login)
    right = verify_password(user.password_hash if user else DUMMY_HASH, body.password.get_secret_value())
    if user is None or not right:
        limiter.hit([failures])
        raise HTTPException(status.HTTP_400_BAD_REQUEST, WRONG_LOGIN)
    return signed_in(request, response, user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(response: Response) -> None:
    end_session(response)


@router.get("/me")
def me(user: User = Depends(get_current_user)) -> UserOut:
    return UserOut.model_validate(user)


@router.post("/password")
def change_password(body: PasswordIn, request: Request, response: Response, user: User = Depends(get_current_user),
                    db: Session = Depends(get_db), limiter: RateLimiter = Depends(get_limiter)) -> TokenOut:
    """Logs out everywhere else, and answers with a new login for here."""
    confirm(user, body.current_password, limiter)
    user.password_hash = hash_password(body.new_password.get_secret_value())
    user.password_changed_at = utc_now()
    db.commit()
    return signed_in(request, response, user)


@router.post("/delete", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(body: DeleteIn, response: Response, user: User = Depends(get_current_user),
                         db: Session = Depends(get_db), limiter: RateLimiter = Depends(get_limiter)) -> None:
    """Deletes the account and everything that belongs to it, and ends its session at Telegram. When
    Telegram cannot be reached nothing is deleted, so no session is left behind that nobody can end."""
    confirm(user, body.password, limiter)
    await disconnect_telegram(db, user)
    db.delete(user)
    db.commit()
    end_session(response)
