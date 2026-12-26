"""Counting attempts."""

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

from backend.src.exceptions.errors import RequestRateLimited
from backend.src.schemas import Rule
from backend.src.security.ratelimit import RateLimiter


def test_the_window_slides_and_a_refused_try_does_not_count(database: Path) -> None:
    now = [1000.0]
    limiter, rules = RateLimiter(clock=lambda: now[0]), [Rule("a", 2, 60)]
    limiter.consume(rules)
    now[0] += 30
    limiter.consume(rules)
    for _ in range(3):
        with pytest.raises(RequestRateLimited, match="30 seconds"):
            limiter.consume(rules)
    limiter.consume([Rule("b", 2, 60)])
    now[0] += 31
    limiter.consume(rules)


def test_many_at_once_cannot_share_the_last_place(database: Path) -> None:
    limiter = RateLimiter()

    def attempt(_: int) -> bool:
        try:
            limiter.consume([Rule("a", 5, 60)])
        except RequestRateLimited:
            return False
        return True

    with ThreadPoolExecutor(8) as pool:
        assert sum(pool.map(attempt, range(40))) == 5
