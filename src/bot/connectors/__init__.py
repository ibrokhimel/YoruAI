"""Connectors that shell out to external tools (hermes, claude, shell)."""

from .base import CommandResult, CommandError, CommandTimeout, run_command

__all__ = ["CommandResult", "CommandError", "CommandTimeout", "run_command"]
