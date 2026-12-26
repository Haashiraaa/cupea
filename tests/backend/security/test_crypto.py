"""Stored secrets: rotation works, and errors never show the secret."""

from __future__ import annotations

import pytest
from cryptography.fernet import Fernet

from backend.src.exceptions.errors import EncryptionError
from backend.src.security.crypto import Crypto

OLD, NEW = Fernet.generate_key().decode(), Fernet.generate_key().decode()


def test_an_old_secret_is_still_read_after_a_new_key_is_added() -> None:
    assert Crypto(f"{NEW},{OLD}").decrypt(Crypto(OLD).encrypt("the-session")) == "the-session"


def test_the_wrong_key_is_an_error_without_the_secret() -> None:
    stored = Crypto(OLD).encrypt("the-session")
    with pytest.raises(EncryptionError) as error:
        Crypto(NEW).decrypt(stored)
    assert "the-session" not in str(error.value) and stored not in str(error.value)
