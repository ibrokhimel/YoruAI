"""Shell connector: runs only allowlisted command prefixes.

Disabled unless ``SHELL_ALLOWED_PREFIXES`` is configured.
"""
from __future__ import annotations

from ..config import Config
from ..security import is_shell_command_allowed, split_command
from .base import CommandError, CommandResult, run_command


class ShellDisabledError(CommandError):
    """Raised when the shell connector is invoked while disabled."""


class ShellNotAllowedError(CommandError):
    """Raised when a command is not on the allowlist."""


async def run(config: Config, command: str) -> CommandResult:
    if not config.shell_enabled:
        raise ShellDisabledError(
            "shell is disabled (set SHELL_ALLOWED_PREFIXES to enable)"
        )
    if not is_shell_command_allowed(command, config.shell_allowed_prefixes):
        raise ShellNotAllowedError("command is not on the allowlist")

    try:
        argv = split_command(command)
    except ValueError as exc:
        raise CommandError(f"could not parse command: {exc}") from exc
    if not argv:
        raise CommandError("empty command")

    return await run_command(argv, timeout=config.shell_timeout)
