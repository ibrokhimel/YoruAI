"""Async subprocess runner with robust timeout handling.

All connectors exec an explicit argv list (never ``shell=True``) so user input
cannot be reinterpreted by a shell.
"""
from __future__ import annotations

import asyncio
import os
from dataclasses import dataclass
from typing import Optional, Sequence


class CommandError(Exception):
    """Base error for connector subprocess failures."""


class CommandTimeout(CommandError):
    """Raised when a subprocess exceeds its timeout and is killed."""


@dataclass
class CommandResult:
    argv0: str
    returncode: int
    stdout: str
    stderr: str

    @property
    def ok(self) -> bool:
        return self.returncode == 0

    def combined(self) -> str:
        """Human-readable combined output, stderr appended if present."""
        parts = []
        if self.stdout.strip():
            parts.append(self.stdout.rstrip())
        if self.stderr.strip():
            parts.append("[stderr]\n" + self.stderr.rstrip())
        if not parts:
            parts.append(f"(no output, exit code {self.returncode})")
        return "\n\n".join(parts)


async def run_command(
    argv: Sequence[str],
    timeout: int,
    cwd: Optional[str] = None,
    env_extra: "Optional[dict[str, str]]" = None,
) -> CommandResult:
    """Run ``argv`` to completion, killing it if it exceeds ``timeout`` seconds.

    Raises:
        CommandError: if the executable cannot be spawned.
        CommandTimeout: if the process is killed for exceeding the timeout.
    """
    if not argv:
        raise CommandError("empty command")

    env = None
    if env_extra:
        env = dict(os.environ)
        env.update(env_extra)

    try:
        proc = await asyncio.create_subprocess_exec(
            *argv,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=cwd,
            env=env,
        )
    except FileNotFoundError as exc:
        raise CommandError(f"executable not found: {argv[0]}") from exc
    except OSError as exc:
        raise CommandError(f"failed to start {argv[0]}: {exc}") from exc

    try:
        stdout_b, stderr_b = await asyncio.wait_for(
            proc.communicate(), timeout=timeout
        )
    except asyncio.TimeoutError as exc:
        _kill(proc)
        # Reap the killed process so it does not linger as a zombie.
        try:
            await asyncio.wait_for(proc.wait(), timeout=5)
        except asyncio.TimeoutError:
            pass
        raise CommandTimeout(
            f"{argv[0]} timed out after {timeout}s"
        ) from exc

    return CommandResult(
        argv0=argv[0],
        returncode=proc.returncode if proc.returncode is not None else -1,
        stdout=stdout_b.decode("utf-8", errors="replace"),
        stderr=stderr_b.decode("utf-8", errors="replace"),
    )


def _kill(proc: "asyncio.subprocess.Process") -> None:
    try:
        proc.kill()
    except ProcessLookupError:
        pass
