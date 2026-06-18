"""Claude connector: `claude -p <prompt> --max-turns <N>`."""
from __future__ import annotations

from ..config import Config
from .base import CommandResult, run_command


def build_argv(
    prompt: str, max_turns: int, claude_bin: str = "claude"
) -> "list[str]":
    """Build the argv for a non-interactive claude invocation."""
    return [claude_bin, "-p", prompt, "--max-turns", str(max_turns)]


async def run(config: Config, prompt: str) -> CommandResult:
    argv = build_argv(prompt, config.claude_max_turns, config.claude_bin)
    return await run_command(
        argv,
        timeout=config.claude_timeout,
        cwd=config.claude_workdir,
    )
