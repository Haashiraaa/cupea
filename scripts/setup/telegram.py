"""Log in to Telegram, or log out again.

    cupea setup telegram            # asks for your API ID and hash, phone number and code
    cupea setup telegram --remove   # logs Cupea out at Telegram and deletes the login here

Get the API ID and hash at https://my.telegram.org (API development tools). The login is encrypted
before it is stored. Use the account that is in the channel you copy from and may post in the
channel you copy to.
"""

from __future__ import annotations

import argparse
import asyncio
from getpass import getpass

from pydantic import SecretStr

from backend.src.db import queries
from backend.src.db.session import create_session
from backend.src.exceptions.errors import LoginFailed
from backend.src.schemas import TelegramLogin
from backend.src.security.crypto import get_crypto
from backend.src.telegram.login import log_in, log_out


def ask_details() -> tuple[TelegramLogin, str]:
    api_id = input("API ID: ").strip()
    if not api_id.isdigit():
        raise LoginFailed("The API ID is a number. You find it at https://my.telegram.org")
    api_hash = getpass("API hash (hidden): ").strip()
    phone = input("Phone number, with country code: ").strip()
    return TelegramLogin(api_id=int(api_id), api_hash=SecretStr(api_hash)), phone


def add() -> int:
    crypto = get_crypto()  # a missing key is told before the questions, not after them
    with create_session() as session:
        details, phone = ask_details()
        login = asyncio.run(log_in(
            details, phone,
            ask_code=lambda: input("Code from Telegram: ").strip(),
            ask_password=lambda: getpass("Two-step password (hidden): "),
        ))
        queries.save_login(session, None, login, crypto)
        session.commit()
    print("logged in. Next: cupea setup channels")
    return 0


def remove() -> int:
    with create_session() as session:
        login = queries.stored_login(session, None, get_crypto())
        if login is None:
            print("there is no login to remove")
            return 0
        asyncio.run(log_out(login))
        queries.remove_login(session, None)
        session.commit()
    print("logged out, and the login is deleted")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--remove", action="store_true", help="log out and delete the stored login")
    return remove() if parser.parse_args(argv).remove else add()


if __name__ == "__main__":
    raise SystemExit(main())
