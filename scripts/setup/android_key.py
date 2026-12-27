"""Make the key that signs the Android app, for whoever publishes releases.

    cupea setup android-key
    cupea setup android-key --folder ~/somewhere-else

Android installs an update only when it is signed with the same key as the app on the phone. So make
it once, back it up, and never share it: whoever has it can publish an app that phones take for yours.
"""

from __future__ import annotations

import argparse
import base64
import os
import secrets
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import BestAvailableEncryption, pkcs12
from cryptography.x509.oid import NameOID

ALIAS = b"cupea"  # frontend/android/app/build.gradle asks for it by this name
VALID_FOR = timedelta(days=30 * 365)  # an app cannot change its key, so it has to last
FOLDER = Path.home() / "cupea-android-key"

NEXT = """The key is in {folder}. Copy the whole folder somewhere safe that is not this computer.

Then add two secrets on GitHub: the repository, Settings, Secrets and variables, Actions.
  ANDROID_KEY            what is in {folder}/ANDROID_KEY.txt
  ANDROID_KEY_PASSWORD   what is in {folder}/ANDROID_KEY_PASSWORD.txt

Or, with the gh command, in the project folder:
  gh secret set ANDROID_KEY < {folder}/ANDROID_KEY.txt
  gh secret set ANDROID_KEY_PASSWORD < {folder}/ANDROID_KEY_PASSWORD.txt"""


def new_key(password: str, now: datetime) -> bytes:
    """A PKCS12 file with a key and the certificate Android wants around it."""
    key = rsa.generate_private_key(public_exponent=65537, key_size=4096)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Cupea")])
    certificate = (
        x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
        .serial_number(x509.random_serial_number()).not_valid_before(now).not_valid_after(now + VALID_FOR)
        .sign(key, hashes.SHA256())
    )
    return pkcs12.serialize_key_and_certificates(ALIAS, key, certificate, None, BestAvailableEncryption(password.encode()))


def save(file: Path, content: bytes) -> None:
    """Readable by you alone from the first moment, and never over an existing one."""
    with os.fdopen(os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as out:
        out.write(content)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--folder", type=Path, default=FOLDER, help=f"where to put it (default {FOLDER})")
    folder: Path = parser.parse_args(argv).folder.expanduser()
    if folder.exists():
        print(f"{folder} is already there. Phones only take updates signed with the first key, so it is left alone")
        return 1
    folder.mkdir(parents=True, mode=0o700)
    password = secrets.token_urlsafe(32)
    key = new_key(password, datetime.now(UTC))
    save(folder / "cupea.p12", key)
    save(folder / "ANDROID_KEY.txt", base64.b64encode(key))
    save(folder / "ANDROID_KEY_PASSWORD.txt", password.encode())
    print(NEXT.format(folder=folder))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
