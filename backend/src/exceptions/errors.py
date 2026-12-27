"""Every custom error in Cupea. Catch CupeaError to catch them all.

Each one also subclasses the built-in error it replaces, so `except KeyError` and the like
keep working. A message says what is wrong and what to do, and never holds a secret.
"""

from __future__ import annotations


class CupeaError(Exception):
    """Base of every Cupea error."""


# --------------------------------------------------------------------------------------
# Settings
# --------------------------------------------------------------------------------------
class ConfigError(CupeaError, RuntimeError):
    """A required setting is missing or wrong."""


class EncryptionError(CupeaError):
    """A secret could not be encrypted or decrypted (missing or wrong ENCRYPTION_KEY).
    Its message never includes the secret."""


class DatabaseNotReady(ConfigError):
    """The database file or its tables do not exist yet."""


class NoRoute(ConfigError):
    """No From and To have been picked yet."""


# --------------------------------------------------------------------------------------
# Plug-ins
# --------------------------------------------------------------------------------------
class PluginError(CupeaError):
    """A plug-in is defined or picked wrongly."""


class PluginDefinitionError(PluginError, TypeError):
    """A plug-in class has no name, or its name is already taken in its kind."""


class UnknownPlugin(PluginError, KeyError):
    """No plug-in of that kind is registered under that name."""

    def __str__(self) -> str:  # KeyError would wrap the message in quotes
        return str(self.args[0]) if self.args else ""


# --------------------------------------------------------------------------------------
# Reading and sending
# --------------------------------------------------------------------------------------
class SourceError(CupeaError, RuntimeError):
    """Messages cannot be read."""


class DestinationError(CupeaError, RuntimeError):
    """A message cannot be delivered, and trying again would not help."""


class DestinationBusy(DestinationError):
    """A message was not delivered yet, and may be tried again after `wait` seconds."""

    def __init__(self, message: str, wait: float) -> None:
        self.wait = wait
        super().__init__(message)


# --------------------------------------------------------------------------------------
# Telegram
# --------------------------------------------------------------------------------------
class NotSignedIn(SourceError):
    """There is no Telegram login, or Telegram no longer accepts it."""


class LoginFailed(CupeaError):
    """Telegram refused the login details."""


class WrongAnswer(LoginFailed):
    """The code or the two-step password is wrong, and may be entered again."""


class ChannelError(CupeaError, ValueError):
    """A channel cannot be used as From or To."""


# --------------------------------------------------------------------------------------
# API
# --------------------------------------------------------------------------------------
class RequestRateLimited(CupeaError):
    """A caller made too many attempts (the API answers 429 with Retry-After)."""

    def __init__(self, retry_after: int) -> None:
        self.retry_after = retry_after
        super().__init__(f"Too many attempts. Try again in {wait_text(retry_after)}.")


def wait_text(seconds: int) -> str:
    count, unit = (seconds, "second") if seconds < 60 else ((seconds + 59) // 60, "minute")
    return f"{count} {unit}{'s' if count != 1 else ''}"


# --------------------------------------------------------------------------------------
# Screens
# --------------------------------------------------------------------------------------
class ScreensNotFound(CupeaError):
    """The ready-made screens of this release could not be fetched."""
