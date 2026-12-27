"""Run the API that the screens talk to, until you stop it with Ctrl+C.

    cupea jobs api
    cupea jobs api --reload   # starts again whenever the code changes, for development

It copies nothing: `cupea jobs copy` has to run next to it. Try it at http://127.0.0.1:8000/api/docs
"""

from __future__ import annotations

import argparse

import uvicorn

from backend.src.config import get_settings
from backend.src.db.session import create_session

GOODBYE_S = 3  # the live answers never end by themselves, so stopping would wait for them forever


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reload", action="store_true", help="for development")
    args = parser.parse_args(argv)
    settings = get_settings()
    # what is missing is told now, not on the first request
    settings.require_jwt_secret()
    settings.require_encryption_key()
    create_session().close()
    uvicorn.run("backend.src.main:app", host=settings.api_host, port=settings.api_port, reload=args.reload,
                timeout_graceful_shutdown=GOODBYE_S)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
