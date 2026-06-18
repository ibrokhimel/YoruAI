"""Hermes connector: `hermes chat -Q -q <prompt>` (quiet/programmatic mode).

``-Q`` suppresses the banner, spinner, tool previews and the REPL box so we get
the assistant's reply rather than terminal decoration. We further strip the
trailing ``session_id:`` line and the harmless "Unknown toolsets" warning (that
toolset only loads inside ``hermes gateway``), leaving a clean message.
"""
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
    ``-Q`` (quiet) keeps the output to just the final response.
    """
    argv = [hermes_bin, "chat", "-Q", "-q", prompt, "--profile", profile]
    if toolsets:
        argv += ["--toolsets", toolsets]
    return argv


def strip_noise(text: str) -> str:
    """Remove Hermes' programmatic chrome so only the reply remains.

    ``-Q`` already drops the banner/box; what's left across the two streams is
    the ``session_id:`` line and the benign "Unknown toolsets: messaging"
    warning (that toolset only loads inside ``hermes gateway``). Both can land
    on either stream, so we filter both the same way.
    """
    keep = []
    for ln in text.splitlines():
        low = ln.strip().lower()
        if low.startswith("session_id:"):
            continue
        if "unknown toolsets" in low:
            continue
        keep.append(ln)
    return "\n".join(keep).strip()


async def run(config: Config, prompt: str) -> CommandResult:
    argv = build_argv(
        prompt, config.hermes_profile, config.hermes_toolsets, config.hermes_bin
    )
    result = await run_command(argv, timeout=config.hermes_timeout)
    return CommandResult(
        argv0=result.argv0,
        returncode=result.returncode,
        stdout=strip_noise(result.stdout),
        stderr=strip_noise(result.stderr),
    )
