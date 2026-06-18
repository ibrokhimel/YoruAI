"""Windows control connector: run an allowlisted command on a remote PC over SSH.

The owner's Windows machine exposes an OpenSSH server on the local subnet. We
shell out to the system ``ssh`` binary with key-based, non-interactive auth and
pass the remote command as a single argument so the *local* shell never splits
it. The remote command itself is allowlisted by prefix exactly like ``/shell``.
"""
from __future__ import annotations

from typing import Optional

from ..config import Config
from ..security import is_shell_command_allowed
from .base import CommandError, CommandResult, run_command


class WindowsDisabledError(CommandError):
    """Raised when the Windows connector is invoked while not configured."""


class WindowsNotAllowedError(CommandError):
    """Raised when a remote command is not on the allowlist."""


def build_argv(
    command: str,
    *,
    host: str,
    user: Optional[str] = None,
    key: Optional[str] = None,
    port: int = 22,
    ssh_bin: str = "ssh",
) -> "list[str]":
    """Build the argv for a non-interactive ssh invocation.

    ``command`` is appended as a single argv element; OpenSSH joins remote args
    with spaces and hands them to the remote shell, so quoting/spaces survive.
    ``BatchMode`` guarantees we never block on a password prompt.
    """
    target = f"{user}@{host}" if user else host
    argv = [
        ssh_bin,
        "-p",
        str(port),
        "-o",
        "BatchMode=yes",
        "-o",
        "StrictHostKeyChecking=accept-new",
        "-o",
        "ConnectTimeout=10",
    ]
    if key:
        argv += ["-i", key]
    argv += [target, command]
    return argv


async def run(config: Config, command: str) -> CommandResult:
    if not config.windows_enabled:
        raise WindowsDisabledError(
            "windows control is disabled (set WINDOWS_SSH_HOST and "
            "WINDOWS_ALLOWED_PREFIXES to enable)"
        )
    if not is_shell_command_allowed(command, config.windows_allowed_prefixes):
        raise WindowsNotAllowedError("remote command is not on the allowlist")

    argv = build_argv(
        command,
        host=config.windows_ssh_host,  # type: ignore[arg-type]
        user=config.windows_ssh_user,
        key=config.windows_ssh_key,
        port=config.windows_ssh_port,
        ssh_bin=config.ssh_bin,
    )
    return await run_command(argv, timeout=config.windows_timeout)
