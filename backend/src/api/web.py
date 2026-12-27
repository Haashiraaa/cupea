"""Serves the app's screens: the files that `cupea setup web`, or `npm run build` in frontend/, put in place.

The API gives them out itself, so there is one address, one login cookie and nothing more to set up.
Without the files there is only the API.
"""

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from starlette.responses import Response
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

WEB_DIR = Path(__file__).resolve().parents[3] / "frontend" / "dist"

# the page may only load and call its own server, so a script that got in could not send anything out
HEADERS = {
    "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
                               "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
}
FOREVER = "public, max-age=31536000, immutable"  # names in assets/ change with what is in them
ASK_FIRST = "no-cache"  # so an update shows up the next time the app is opened


class Screens(StaticFiles):
    async def get_response(self, path: str, scope: Scope) -> Response:
        response = await super().get_response(path, scope)
        response.headers.update(HEADERS)
        response.headers["Cache-Control"] = FOREVER if path.startswith("assets/") else ASK_FIRST
        return response


def add_screens(app: FastAPI, folder: Path) -> None:
    """Call it last: it answers every address that nothing else has taken."""
    if (folder / "index.html").is_file():
        app.mount("/", Screens(directory=folder, html=True), name="screens")
