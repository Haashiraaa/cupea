"""scripts/setup/web.py puts a release's screens in place, or changes nothing."""

from __future__ import annotations

import tarfile
from pathlib import Path

import pytest

from backend.src.exceptions.errors import ScreensNotFound
from scripts.setup import web


@pytest.fixture
def old(tmp_path: Path) -> Path:
    folder = tmp_path / "frontend" / "dist"
    folder.mkdir(parents=True)
    (folder / "index.html").write_text("old")
    (folder / "gone.js").write_text("old")
    return folder


def archive(tmp_path: Path, name: str) -> str:
    """A file:// address, so that nothing touches the internet."""
    file = tmp_path / "made" / name
    file.parent.mkdir()
    file.write_text("new")
    with tarfile.open(tmp_path / "web.tar.gz", "w:gz") as tar:
        tar.add(file.parent, arcname=".")
    return (tmp_path / "web.tar.gz").as_uri()


def test_the_new_screens_replace_the_old_ones(tmp_path: Path, old: Path) -> None:
    assert web.main([], folder=old, address=archive(tmp_path, "index.html")) == 0
    assert (old / "index.html").read_text() == "new"
    assert not (old / "gone.js").exists()


@pytest.mark.parametrize("missing", [True, False])
def test_a_failed_download_keeps_the_old_ones(tmp_path: Path, old: Path, missing: bool) -> None:
    address = (tmp_path / "nothing").as_uri() if missing else archive(tmp_path, "other.html")
    with pytest.raises(ScreensNotFound):
        web.main([], folder=old, address=address)
    assert (old / "index.html").read_text() == "old"
    assert [p.name for p in old.parent.iterdir()] == ["dist"]
