"""Hermes connector: `hermes chat -q <prompt>`."""
from __future__ import annotations

from typing import Optional

from ..config import Config
from .base import CommandResult, run_command


def build_argv(
    prompt: str,
    profile: str,
    toolsets: Optional[str] = None,
    hermes_bin: str = "hermes",
) -> "list[str]":
    """Build the argv for a hermes chat invocation.

    ``-q`` is passed the prompt as a single argument so quoting/spaces are safe.
    """
    argv = [hermes_bin, "chat", "-q", prompt, "--profile", profile]
    if toolsets:
        argv += ["--toolsets", toolsets]
    return argv


async def run(config: Config, prompt: str) -> CommandResult:
    argv = build_argv(
        prompt, config.hermes_profile, config.hermes_toolsets, config.hermes_bin
    )
    return await run_command(argv, timeout=config.hermes_timeout)
