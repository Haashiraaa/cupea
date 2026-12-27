"""Get the app's screens that belong to this release.

    cupea setup web

Every release has them ready made, so a server needs no Node. Restart the API afterwards. To make
them yourself, see frontend/README.md.
"""

from __future__ import annotations

import argparse
import shutil
import tarfile
import tempfile
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from backend.src.api.web import WEB_DIR
from backend.src.exceptions.errors import ScreensNotFound
from backend.src.version import version

ADDRESS = "https://github.com/haashiraaa/cupea/releases/download/cupea-v{version}/cupea-web.tar.gz"
TIMEOUT_S = 60


def download(address: str, to: Path) -> None:
    try:
        with urlopen(address, timeout=TIMEOUT_S) as answer, to.open("wb") as file:
            shutil.copyfileobj(answer, file)
    except (URLError, TimeoutError) as exc:
        raise ScreensNotFound(
            f"Could not get {address}\n({exc}). A new release needs a few minutes to make them; then try again"
        ) from None


def put_in_place(archive: Path, folder: Path) -> None:
    """Unpacks next to the old ones first, so a broken download changes nothing."""
    folder.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder.parent) as made:
        new = Path(made) / "dist"
        with tarfile.open(archive) as tar:
            tar.extractall(new, filter="data")  # refuses paths that lead out of the folder
        if not (new / "index.html").is_file():
            raise ScreensNotFound("The download has no index.html in it")
        shutil.rmtree(folder, ignore_errors=True)
        new.rename(folder)


def main(argv: list[str] | None = None, folder: Path = WEB_DIR, address: str = ADDRESS) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.parse_args(argv)
    with tempfile.TemporaryDirectory() as made:
        archive = Path(made) / "web.tar.gz"
        download(address.format(version=version()), archive)
        put_in_place(archive, folder)
    print(f"the screens of {version()} are in {folder}; restart the API to use them")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
