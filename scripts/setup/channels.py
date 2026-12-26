"""Pick the channels to copy from, and the one to copy to.

    cupea setup channels                                      # shows your channels and asks
    cupea setup channels --from -1001234 --from -1005678 --to -1009999

Running it again replaces the choice. A running `cupea jobs copy` follows within seconds.
"""

from __future__ import annotations

import argparse
import asyncio
from collections.abc import Sequence

from backend.src.db import queries
from backend.src.db.session import create_session
from backend.src.exceptions.errors import ChannelError
from backend.src.schemas import ChannelInfo
from backend.src.telegram.channels import check_route, find
from scripts._channels import as_list, my_channels

PLUGIN = "telegram"


def pick(answer: str, channels: Sequence[ChannelInfo]) -> list[ChannelInfo]:
    """The channels behind an answer such as "1, 3"."""
    numbers = answer.replace(",", " ").split()
    if not numbers or not all(n.isdigit() and 1 <= int(n) <= len(channels) for n in numbers):
        raise ChannelError(f"Answer with numbers from the list, 1 to {len(channels)}")
    return [channels[int(n) - 1] for n in dict.fromkeys(numbers)]


def ask(channels: Sequence[ChannelInfo]) -> tuple[list[ChannelInfo], ChannelInfo]:
    open_ones = [c for c in channels if not c.protected]
    own = [c for c in channels if c.can_post]
    if not open_ones or not own:
        raise ChannelError("You need a channel to copy from, and one that you may post in")
    print(f"Your channels:\n{as_list(open_ones)}\n")
    sources = pick(input("Copy from (one number, or several with commas): "), open_ones)
    print(f"\nChannels you can post in:\n{as_list(own)}\n")
    chosen = pick(input("Copy to (one number): "), own)
    if len(chosen) != 1:
        raise ChannelError("Pick one channel to copy to")
    return sources, chosen[0]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="sources", type=int, action="append", metavar="ID", help="a channel to copy from; repeat for more")
    parser.add_argument("--to", type=int, metavar="ID", help="the channel to copy to")
    args = parser.parse_args(argv)
    if bool(args.sources) != bool(args.to):
        parser.error("give both --from and --to, or neither")
    channels = asyncio.run(my_channels())
    if args.to:
        known = {c.id: c for c in channels}
        sources, to = [find(known, i) for i in dict.fromkeys(args.sources)], find(known, args.to)
    else:
        sources, to = ask(channels)
    check_route(sources, to)
    with create_session() as session:
        queries.switch(queries.save_route(session, None, sources, to, PLUGIN), on=True)
        session.commit()
    print(f"From: {', '.join(c.title for c in sources)}\nTo:   {to.title}\nstart with: cupea jobs copy")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
