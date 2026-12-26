"""Every rate limit the API enforces, in one place. Change a number here and nowhere else."""

from __future__ import annotations

from backend.src.schemas import Rule
from backend.src.security.ratelimit import digest

MINUTE = 60
HOUR = 3600


def login_attempts(ip: str) -> Rule:
    """Every login from one address: stops a script going through many accounts."""
    return Rule(f"login:{ip}", 30, 10 * MINUTE)


def login_failures(ip: str, name: str) -> Rule:
    """Wrong passwords for one account from one address. Per address on purpose: a limit on the
    account alone would let a stranger lock the owner out."""
    return Rule(f"login-fail:{ip}:{digest(name)}", 5, 10 * MINUTE)


def register_attempts(ip: str) -> Rule:
    return Rule(f"register:{ip}", 5, HOUR)


def password_failures(user_id: int) -> Rule:
    """Wrong current passwords while changing it: a stolen login must not be able to guess."""
    return Rule(f"password-fail:{user_id}", 5, 10 * MINUTE)


def telegram_codes(user_id: int) -> Rule:
    """Telegram itself blocks a number that asks for too many codes, for up to a day."""
    return Rule(f"telegram-code:{user_id}", 5, HOUR)


def telegram_tries(user_id: int) -> Rule:
    return Rule(f"telegram-try:{user_id}", 10, 10 * MINUTE)


def channel_reads(user_id: int) -> Rule:
    """Reading the channel list opens a connection to Telegram every time."""
    return Rule(f"channels:{user_id}", 20, 5 * MINUTE)
