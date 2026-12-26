"""Copy new messages from From to To, until you stop it with Ctrl+C.

    copea jobs copy             # copies
    copea jobs copy --dry-run   # prints what would be copied, and sends nothing
"""

from __future__ import annotations

import argparse
import asyncio

from backend.src.workers.copier import run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dry-run", action="store_true", help="print instead of sending")
    asyncio.run(run(dry_run=parser.parse_args(argv).dry_run))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
