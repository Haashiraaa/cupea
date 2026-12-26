"""List the channels your account is in, with their ids and what you can do with each.

    copea check channels
"""

from __future__ import annotations

import argparse
import asyncio

from scripts._channels import as_list, my_channels


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.parse_args(argv)
    channels = asyncio.run(my_channels())
    print(as_list(channels) or "your account is in no channels")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
