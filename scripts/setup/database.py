"""Make the database, or bring it up to date after an update.

    cupea setup database

Safe to run again: it only adds what is missing. The file is readable by you alone.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from alembic import command
from alembic.config import Config

from backend.src.config import get_settings
from backend.src.db.session import database_file

ROOT = Path(__file__).resolve().parents[2]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.parse_args(argv)
    file = database_file(get_settings().database_url)
    if file is not None:
        file.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        file.touch(mode=0o600)
        file.chmod(0o600)
    command.upgrade(Config(str(ROOT / "alembic.ini")), "head")
    print(f"the database is ready{f' ({file})' if file else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
