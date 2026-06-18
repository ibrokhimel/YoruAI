"""Authorization and shell-command allowlisting helpers (pure functions)."""
from __future__ import annotations

import shlex
from typing import Iterable, Optional


def is_user_allowed(user_id: Optional[int], allowed_users: Iterable[int]) -> bool:
    """Return True only if ``user_id`` is a member of ``allowed_users``."""
    if user_id is None:
        return False
    return user_id in set(allowed_users)


def normalize_command(command: str) -> str:
    """Collapse surrounding/duplicate whitespace in a command string."""
    return " ".join((command or "").split())


def is_shell_command_allowed(
    command: str, allowed_prefixes: Iterable[str]
) -> bool:
    """Return True if ``command`` starts with an allowed prefix.

    Matching is token-aware: the prefix must align on whitespace boundaries so
    ``rm`` does not implicitly allow ``rmdir`` and ``git`` does not allow
    ``gitfoo``. An empty prefix list disables all shell commands.
    """
    prefixes = [normalize_command(p) for p in allowed_prefixes]
    prefixes = [p for p in prefixes if p]
    if not prefixes:
        return False

    norm = normalize_command(command)
    if not norm:
        return False

    for prefix in prefixes:
        if norm == prefix:
            return True
        if norm.startswith(prefix + " "):
            return True
    return False


def split_command(command: str) -> "list[str]":
    """Safely tokenize a command into argv with no shell interpretation.

    Raises ``ValueError`` on unbalanced quotes.
    """
    return shlex.split(command)
