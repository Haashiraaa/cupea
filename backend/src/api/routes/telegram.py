"""Connecting Telegram: ask for a code, enter it, and the two-step password if the account has one."""

from __future__ import annotations

from datetime import timedelta

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.src.api import limits
from backend.src.api.deps import disconnect_telegram, get_current_user, get_db
from backend.src.api.schemas import CodeIn, EnterCodeIn, TelegramOut, TwoStepIn
from backend.src.db import queries
from backend.src.db.orm.tables import User
from backend.src.exceptions.errors import LoginFailed
from backend.src.schemas import PendingLogin, TelegramLogin
from backend.src.security.crypto import get_crypto
from backend.src.security.ratelimit import RateLimiter, get_limiter
from backend.src.telegram import login as telegram

router = APIRouter(prefix="/telegram", tags=["telegram"])

CODE_LASTS = timedelta(minutes=10)


def waiting(db: Session, user: User) -> PendingLogin:
    pending = queries.stored_pending(db, user.id, CODE_LASTS, get_crypto())
    db.commit()  # expired ones are gone
    if pending is None:
        raise LoginFailed("That took too long. Ask for a new code")
    return pending


def connected(db: Session, user: User, login: TelegramLogin) -> TelegramOut:
    queries.save_login(db, user.id, login, get_crypto())
    queries.remove_pending(db, user.id)
    db.commit()
    return TelegramOut(connected=True)


@router.get("")
def show(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> TelegramOut:
    return TelegramOut(connected=queries.has_login(db, user.id))


@router.post("/code", status_code=status.HTTP_204_NO_CONTENT)
async def send_code(body: CodeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db),
                    limiter: RateLimiter = Depends(get_limiter)) -> None:
    """Telegram sends a code to the account's other devices."""
    limiter.consume([limits.telegram_codes(user.id)])
    pending = await telegram.send_code(TelegramLogin(api_id=body.api_id, api_hash=body.api_hash), body.phone)
    queries.save_pending(db, user.id, pending, get_crypto())
    db.commit()


@router.post("/login")
async def enter_code(body: EnterCodeIn, user: User = Depends(get_current_user), db: Session = Depends(get_db),
                     limiter: RateLimiter = Depends(get_limiter)) -> TelegramOut:
    limiter.consume([limits.telegram_tries(user.id)])
    answer = await telegram.finish_with_code(waiting(db, user), body.code)
    if not isinstance(answer, PendingLogin):
        return connected(db, user, answer)
    queries.save_pending(db, user.id, answer, get_crypto())
    db.commit()
    return TelegramOut(connected=False, password_needed=True)


@router.post("/password")
async def enter_password(body: TwoStepIn, user: User = Depends(get_current_user), db: Session = Depends(get_db),
                         limiter: RateLimiter = Depends(get_limiter)) -> TelegramOut:
    limiter.consume([limits.telegram_tries(user.id)])
    pending = waiting(db, user)
    if not pending.password_needed:
        raise LoginFailed("Enter the code first")
    return connected(db, user, await telegram.finish_with_password(pending, body.password))


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def disconnect(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> None:
    await disconnect_telegram(db, user)
