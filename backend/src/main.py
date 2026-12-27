"""The API: cupea jobs api"""

from __future__ import annotations

from pathlib import Path

from fastapi import Depends, FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session

from backend.src.api.deps import get_db
from backend.src.api.routes import auth, copying, live, telegram
from backend.src.api.schemas import HealthOut
from backend.src.api.web import WEB_DIR, add_screens
from backend.src.config import get_settings
from backend.src.db import queries
from backend.src.exceptions.errors import (
    ChannelError,
    LoginFailed,
    NotSignedIn,
    RequestRateLimited,
    SourceError,
)
from backend.src.logger import report_error
from backend.src.version import release_file, version

# Errors whose message is written for the person. The first match counts, and any other is a 500.
ANSWERS: list[tuple[type[Exception], int]] = [
    (LoginFailed, status.HTTP_400_BAD_REQUEST),
    (ChannelError, status.HTTP_400_BAD_REQUEST),
    (NotSignedIn, status.HTTP_409_CONFLICT),  # at Telegram; not a 401, which means "log in to Cupea"
    (SourceError, status.HTTP_502_BAD_GATEWAY),
]


def create_app(web_dir: Path = WEB_DIR) -> FastAPI:
    app = FastAPI(title="Cupea API", version=version(), docs_url="/api/docs", redoc_url=None, openapi_url="/api/openapi.json")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=get_settings().cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    for router in (auth.router, telegram.router, copying.router, live.router):
        app.include_router(router, prefix="/api")
    app.add_api_route("/api/health", health, methods=["GET"])
    app.add_api_route("/get", get_page, methods=["GET"], include_in_schema=False)
    app.add_api_route("/cupea.apk", android_app, methods=["GET"], include_in_schema=False)
    for error, _ in ANSWERS:
        app.add_exception_handler(error, told)
    app.add_exception_handler(RequestRateLimited, too_many)  # type: ignore[arg-type]
    app.add_exception_handler(RequestValidationError, invalid)  # type: ignore[arg-type]
    app.add_exception_handler(Exception, server_error)
    add_screens(app, web_dir)
    return app


def told(request: Request, exc: Exception) -> JSONResponse:
    code = next(code for error, code in ANSWERS if isinstance(exc, error))
    return JSONResponse({"detail": str(exc)}, code)


def too_many(request: Request, exc: RequestRateLimited) -> JSONResponse:
    return JSONResponse({"detail": str(exc)}, status.HTTP_429_TOO_MANY_REQUESTS,
                        headers={"Retry-After": str(exc.retry_after)})


def invalid(request: Request, exc: RequestValidationError) -> JSONResponse:
    """FastAPI's own answer repeats what was sent, and that may be a password."""
    wrong = [{"field": ".".join(str(part) for part in e["loc"][1:]), "message": e["msg"].removeprefix("Value error, ")}
             for e in exc.errors()]
    return JSONResponse({"detail": "Some details are missing or wrong", "fields": wrong}, 422)


def server_error(request: Request, exc: Exception) -> JSONResponse:
    """Any error no route handled: saved to the error log, answered as a plain 500."""
    report_error("unhandled API error", exc, f"{request.method} {request.url.path}")
    return JSONResponse({"detail": "Something went wrong on the server"}, status.HTTP_500_INTERNAL_SERVER_ERROR)


def health(db: Session = Depends(get_db)) -> HealthOut:
    """Says Cupea is running, and whether the app may offer to make an account."""
    return HealthOut(status="ok", version=version(), sign_up_open=queries.has_room(db, get_settings().signup_limit))


def get_page() -> RedirectResponse:
    """A short address to share: the page that says how to put Cupea on a phone."""
    return RedirectResponse("/#/get")


def android_app() -> RedirectResponse:
    """The Android app of the same release as this server, so the two always fit."""
    return RedirectResponse(release_file("cupea.apk"))


app = create_app()
