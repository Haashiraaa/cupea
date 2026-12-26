"""Sliding-window rate limits, kept in the database so a restart forgets none.

A bucket is a string such as "login:203.0.113.7"; a Rule says how many events it may hold within a
window. Events are written in their own short transaction, so they count even when the request fails.

    consume(rules)  every request counts; a refused one is not recorded, so hammering a blocked
                    route does not extend the block
    check + hit     only failures count: check() before the work, hit() when it fails
"""

from __future__ import annotations

import hashlib
import ipaddress
import random
import time
from collections.abc import Callable, Sequence

from fastapi import Request
from sqlalchemy import delete, insert, select
from sqlalchemy.orm import Session

from backend.src.db.orm.tables import RateLimitEvent
from backend.src.db.session import create_session
from backend.src.exceptions.errors import RequestRateLimited
from backend.src.schemas import Rule

PRUNE_ODDS = 0.02  # delete old rows on about 1 write in 50
PRUNE_AFTER_S = 24 * 3600  # longer than any window


def client_ip(request: Request) -> str:
    """The caller's address. IPv6 is grouped by /64, because one person controls a whole /64.
    Behind a proxy on the same machine, uvicorn fills in the real client by itself."""
    host = request.client.host if request.client else "unknown"
    try:
        addr = ipaddress.ip_address(host)
    except ValueError:
        return host
    if isinstance(addr, ipaddress.IPv6Address):
        return str(ipaddress.ip_network(f"{addr}/64", strict=False).network_address)
    return str(addr)


def digest(value: str) -> str:
    """Names and emails go into buckets hashed, never as plain text."""
    return hashlib.sha256(value.strip().lower().encode()).hexdigest()[:32]


class RateLimiter:
    def __init__(self, sessions: Callable[[], Session] = create_session, clock: Callable[[], float] = time.time) -> None:
        self.sessions = sessions
        self.clock = clock

    def check(self, rules: Sequence[Rule]) -> None:
        """Raises RequestRateLimited if any rule is full. Records nothing."""
        with self.sessions() as session:
            self.refuse(max(self.wait(session, rule, already=0) for rule in rules))

    def hit(self, rules: Sequence[Rule]) -> None:
        """Records one event on every rule."""
        with self.sessions() as session:
            self.record(session, rules)
            session.commit()

    def consume(self, rules: Sequence[Rule]) -> None:
        """Counts this request, or raises RequestRateLimited without counting it.

        The event is written before the counting. Writing takes SQLite's one write lock, so two
        requests cannot both take the last place; a refused one is undone by not committing."""
        with self.sessions() as session:
            self.record(session, rules)
            self.refuse(max(self.wait(session, rule, already=1) for rule in rules))
            session.commit()

    def refuse(self, wait: float) -> None:
        if wait > 0:
            raise RequestRateLimited(max(1, int(wait + 0.999)))

    def record(self, session: Session, rules: Sequence[Rule]) -> None:
        now = self.clock()
        session.execute(insert(RateLimitEvent), [{"bucket": rule.bucket, "at": now} for rule in rules])
        if random.random() < PRUNE_ODDS:
            session.execute(delete(RateLimitEvent).where(RateLimitEvent.at < now - PRUNE_AFTER_S))

    def wait(self, session: Session, rule: Rule, already: int) -> float:
        """0 when the rule has room, else seconds until it does. `already` events are this request's own."""
        now = self.clock()
        times = session.scalars(
            select(RateLimitEvent.at)
            .where(RateLimitEvent.bucket == rule.bucket, RateLimitEvent.at > now - rule.window)
            .order_by(RateLimitEvent.at.desc(), RateLimitEvent.id.desc())
            .limit(rule.limit + already)
        ).all()
        if len(times) < rule.limit + already:
            return 0
        return times[-1] + rule.window - now  # the oldest of them leaves the window first


def get_limiter() -> RateLimiter:
    return RateLimiter()
