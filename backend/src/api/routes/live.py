"""One long answer that says how copying goes, the moment it changes (server-sent events)."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Callable
from functools import partial

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials
from starlette.concurrency import run_in_threadpool

from backend.src.api.deps import bearer, get_current_user
from backend.src.api.schemas import RouteOut
from backend.src.db import queries
from backend.src.db.orm.base import utc_now
from backend.src.db.session import create_session
from backend.src.db.watch import Watch, watch

router = APIRouter(tags=["copying"])

QUIET_S = 15.0  # says something at least this often: it shows both ends that the line still works

Read = Callable[[], str]


def route_now(request: Request, creds: HTTPAuthorizationCredentials | None) -> str:
    """The route as GET /route gives it, or null. Raises once the login no longer counts.
    It has a session of its own, because one that stays open for hours would hold up the database."""
    with create_session() as db:
        user = get_current_user(request, creds, db)
        route = queries.stored_route(db, user.id)
        return RouteOut.of(route, utc_now()).model_dump_json() if route else "null"


async def tell(first: str, read: Read, changes: Watch, quiet: float = QUIET_S) -> AsyncIterator[str]:
    said = first
    yield f"data: {said}\n\n"
    with changes.changes() as changed:
        while True:
            try:
                await asyncio.wait_for(changed.wait(), quiet)
            except TimeoutError:
                yield ": still here\n\n"
            changed.clear()
            now = await run_in_threadpool(read)
            if now != said:
                said = now
                yield f"data: {said}\n\n"


async def until_logged_out(lines: AsyncIterator[str]) -> AsyncIterator[str]:
    """Ends the answer in place of breaking it. The app then asks again, and is told why it may not."""
    try:
        async for line in lines:
            yield line
    except HTTPException:
        return


@router.get("/route/live", response_class=StreamingResponse)
async def live(request: Request, creds: HTTPAuthorizationCredentials | None = Depends(bearer)) -> StreamingResponse:
    read = partial(route_now, request, creds)
    first = await run_in_threadpool(read)  # before the answer starts, so a missing login is still a 401
    return StreamingResponse(until_logged_out(tell(first, read, watch)), media_type="text/event-stream",
                             headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"})
