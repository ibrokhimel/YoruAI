"""Mode selection and connector dispatch (kept free of telegram types)."""
from __future__ import annotations

from typing import Awaitable, Callable, Dict

from .config import VALID_MODES, Config
from .connectors import CommandResult
from .connectors import claude as claude_connector
from .connectors import hermes as hermes_connector

# mode name -> async (config, prompt) -> CommandResult
ConnectorFn = Callable[[Config, str], Awaitable[CommandResult]]

CONNECTORS: Dict[str, ConnectorFn] = {
    "hermes": hermes_connector.run,
    "claude": claude_connector.run,
}


def is_valid_mode(mode: str) -> bool:
    return mode in VALID_MODES


class ModeStore:
    """Per-user selected mode, falling back to the configured default."""

    def __init__(self, default_mode: str) -> None:
        self._default = default_mode
        self._modes: Dict[int, str] = {}

    def get(self, user_id: int) -> str:
        return self._modes.get(user_id, self._default)

    def set(self, user_id: int, mode: str) -> None:
        if not is_valid_mode(mode):
            raise ValueError(f"invalid mode: {mode}")
        self._modes[user_id] = mode


def connector_for(mode: str) -> ConnectorFn:
    try:
        return CONNECTORS[mode]
    except KeyError as exc:
        raise ValueError(f"no connector for mode {mode!r}") from exc
