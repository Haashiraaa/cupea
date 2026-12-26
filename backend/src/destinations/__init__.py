"""Destination plug-ins: where messages are sent."""

from backend.src.destinations.console import Console
from backend.src.destinations.telegram import TelegramDestination

__all__ = ["Console", "TelegramDestination"]
