"""The one command: groups, scripts found by themselves, and errors in plain words."""

from __future__ import annotations

import pytest

from backend.src.exceptions.errors import CupeaError
from scripts import cli


def test_every_group_and_script_has_a_line_of_help() -> None:
    for group in cli.GROUPS:
        assert cli.summary(cli.SCRIPTS / group / "__init__.py")
        for module in cli.scripts_in(group).values():
            assert cli.summary(cli.module_file(module))


def test_scripts_are_found_and_helpers_are_not() -> None:
    assert set(cli.scripts_in("setup")) == {
        "android-key", "channels", "database", "encryption-key", "jwt-secret", "telegram", "web"}


def test_a_typo_gets_a_hint(capsys: pytest.CaptureFixture[str]) -> None:
    assert cli.main(["setup", "chanels"]) == 2
    assert "Did you mean 'channels'" in capsys.readouterr().err


def test_our_own_errors_show_no_traceback(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    def fail(*_: object, **__: object) -> None:
        raise CupeaError("do this")

    monkeypatch.setattr(cli.runpy, "run_module", fail)
    assert cli.main(["check", "channels"]) == 1
    assert capsys.readouterr().err == "cupea: do this\n"
