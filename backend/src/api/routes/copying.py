"""The channels to choose from, the From and To that were picked, and turning copying on and off.

Nothing is copied here. This writes what the person wants; the worker (cupea jobs copy) reads it
within seconds and writes back how it is going.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from backend.src.api import limits
from backend.src.api.deps import get_current_user, get_db, telegram_login
from backend.src.api.schemas import ChannelOut, RouteIn, RouteOut
from backend.src.db import queries
from backend.src.db.orm.base import utc_now
from backend.src.db.orm.tables import RouteRow, User
from backend.src.schemas import ChannelInfo
from backend.src.security.ratelimit import RateLimiter, get_limiter
from backend.src.telegram.channels import check_route, find
from backend.src.telegram.client import list_channels

router = APIRouter(tags=["copying"])

PLUGIN = "telegram"


async def my_channels(user: User = Depends(get_current_user), db: Session = Depends(get_db),
                      limiter: RateLimiter = Depends(get_limiter)) -> list[ChannelInfo]:
    login = telegram_login(db, user)
    limiter.consume([limits.channel_reads(user.id)])
    return await list_channels(login)


def my_route(user: User = Depends(get_current_user), db: Session = Depends(get_db)) -> RouteRow:
    route = queries.stored_route(db, user.id)
    if route is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Pick From and To first")
    return route


@router.get("/channels")
def channels(found: list[ChannelInfo] = Depends(my_channels)) -> list[ChannelOut]:
    """Read from Telegram every time, so it takes a moment."""
    return [ChannelOut.model_validate(c) for c in found]


@router.get("/route")
def show(route: RouteRow = Depends(my_route)) -> RouteOut:
    return RouteOut.of(route, utc_now())


@router.put("/route")
def pick(body: RouteIn, found: list[ChannelInfo] = Depends(my_channels), user: User = Depends(get_current_user),
         db: Session = Depends(get_db)) -> RouteOut:
    """Replaces From and To. When copying is on it goes on with the new choice."""
    known = {c.id: c for c in found}
    sources, to = [find(known, i) for i in dict.fromkeys(body.sources)], find(known, body.destination)
    check_route(sources, to)
    route = queries.save_route(db, user.id, sources, to, PLUGIN)
    db.commit()
    return RouteOut.of(route, utc_now())


@router.post("/route/start")
def start(route: RouteRow = Depends(my_route), user: User = Depends(get_current_user),
          db: Session = Depends(get_db)) -> RouteOut:
    telegram_login(db, user)
    if not route.enabled:
        queries.switch(route, on=True)
        db.commit()
    return RouteOut.of(route, utc_now())


@router.post("/route/stop")
def stop(route: RouteRow = Depends(my_route), db: Session = Depends(get_db)) -> RouteOut:
    queries.switch(route, on=False)
    db.commit()
    return RouteOut.of(route, utc_now())
