"""Settings, and .env.example naming every one of them."""

from __future__ import annotations

from pathlib import Path

import pytest
from pydantic import ValidationError

from backend.src.config.settings import Settings
from backend.src.exceptions.errors import ConfigError

EXAMPLE = Path(__file__).resolve().parents[3] / ".env.example"


def test_a_missing_key_says_the_command_that_makes_it() -> None:
    with pytest.raises(ConfigError, match="copea setup encryption-key"):
        Settings(encryption_key=" ").require_encryption_key()


def test_the_age_limit_has_limits() -> None:
    with pytest.raises(ValidationError):
        Settings(max_message_age_seconds=0)


def test_every_setting_is_explained() -> None:
    names = {line.split("=")[0] for line in EXAMPLE.read_text().splitlines() if "=" in line and line[0] != "#"}
    assert names == {name.upper() for name in Settings.model_fields}
