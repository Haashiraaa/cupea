"""Which channels are listed, and which may be From and To."""

from __future__ import annotations

import asyncio
from typing import Any, cast

import pytest

from backend.src.exceptions.errors import ChannelError
from backend.src.telegram.channels import check_route, find, read_channels
from tests.fakes import OTHER, OWN, PREMIUM, FakeClient, dialog, info


def test_only_broadcast_channels_are_listed_with_what_you_can_do() -> None:
    client = FakeClient([
        dialog(1, "Locked", protected=True), dialog(2, "A group", broadcast=False),
        dialog(3, "Mine", creator=True), dialog(4, "I help", post=True, username="help"),
    ])
    found = asyncio.run(read_channels(cast(Any, client)))
    assert [(c.title, c.protected, c.can_post, c.private) for c in found] == [
        ("Locked", True, False, True), ("Mine", False, True, True), ("I help", False, True, False)]


def test_a_good_route_passes() -> None:
    check_route([info(PREMIUM), info(OTHER)], info(OWN, can_post=True))


@pytest.mark.parametrize(("sources", "to", "why"), [
    ([], info(OWN, can_post=True), "at least one"),
    ([info(PREMIUM, protected=True)], info(OWN, can_post=True), "turned copying off"),
    ([info(PREMIUM)], info(OTHER), "cannot post"),
    ([info(OWN, can_post=True)], info(OWN, can_post=True), "both From and To"),
])
def test_a_bad_route_says_why(sources: list[Any], to: Any, why: str) -> None:  # noqa: ANN401
    with pytest.raises(ChannelError, match=why):
        check_route(sources, to)


def test_a_channel_you_are_not_in() -> None:
    with pytest.raises(ChannelError, match="-5"):
        find({}, -5)
