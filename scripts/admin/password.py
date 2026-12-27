"""Give an account a new password, for somebody who forgot theirs.

    cupea admin password ada        # the username or the email; asks for the new password

It logs the account out everywhere. Cupea sends no emails, so this is the only way back in.
"""

from __future__ import annotations

import argparse
from getpass import getpass

from pydantic import TypeAdapter, ValidationError

from backend.src.api.schemas import NewPassword
from backend.src.db import queries
from backend.src.db.orm.base import utc_now
from backend.src.db.session import create_session
from backend.src.security.passwords import hash_password


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("name", help="the username or the email")
    name = parser.parse_args(argv).name
    with create_session() as session:
        user = queries.user_by_login(session, name)
        if user is None:
            raise SystemExit(f"no account is called {name!r}")
        try:
            password = TypeAdapter(NewPassword).validate_python(getpass("New password (hidden): "))
        except ValidationError:
            raise SystemExit("a password has 8 to 128 characters") from None
        user.password_hash = hash_password(password.get_secret_value())
        user.password_changed_at = utc_now()
        session.commit()
    print(f"{user.username} has a new password, and is logged out everywhere")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
