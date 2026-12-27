"""scripts/setup/android_key.py makes a key that opens, and never replaces one."""

from __future__ import annotations

import base64
from pathlib import Path

import pytest
from cryptography.hazmat.primitives.serialization import pkcs12

from scripts.setup import android_key


def test_the_key_opens_and_nothing_secret_is_shown(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    folder = tmp_path / "key"
    assert android_key.main(["--folder", str(folder)]) == 0
    password = (folder / "ANDROID_KEY_PASSWORD.txt").read_text()
    stored = pkcs12.load_pkcs12(base64.b64decode((folder / "ANDROID_KEY.txt").read_text()), password.encode())
    assert stored.key is not None and stored.cert is not None
    assert stored.cert.friendly_name == b"cupea"
    assert password not in capsys.readouterr().out
    assert {f.stat().st_mode & 0o777 for f in folder.iterdir()} == {0o600}


def test_the_first_key_is_never_replaced(tmp_path: Path) -> None:
    (tmp_path / "cupea.p12").write_text("the first")
    assert android_key.main(["--folder", str(tmp_path)]) == 1
    assert (tmp_path / "cupea.p12").read_text() == "the first"
