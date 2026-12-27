"""Which release this is, and where its files are."""

from __future__ import annotations

from importlib import metadata

FILES = "https://github.com/haashiraaa/cupea/releases/download/cupea-v{version}/{name}"


def version() -> str:
    """The installed release. An update that did not reinstall shows the old number."""
    try:
        return metadata.version("cupea")
    except metadata.PackageNotFoundError:
        return "unknown"


def release_file(name: str) -> str:
    """The address of a file that was made for this release."""
    return FILES.format(version=version(), name=name)
