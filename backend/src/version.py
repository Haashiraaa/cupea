"""Which release this is."""

from __future__ import annotations

from importlib import metadata


def version() -> str:
    """The installed release. An update that did not reinstall shows the old number."""
    try:
        return metadata.version("cupea")
    except metadata.PackageNotFoundError:
        return "unknown"
