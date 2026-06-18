"""Configuration loading from environment / .env.

No secret values are ever placed in ``repr`` or logged.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional

from dotenv import load_dotenv

from .utils import parse_int_csv, parse_str_csv

VALID_MODES = ("hermes", "claude")


class ConfigError(Exception):
    """Raised when required configuration is missing or invalid."""


def _get_int(env: "dict[str, str]", key: str, default: int) -> int:
    raw = env.get(key, "").strip()
    if not raw:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ConfigError(f"{key} must be an integer, got {raw!r}") from exc


@dataclass
class Config:
    """Immutable-ish runtime configuration for the bot."""

    # token is excluded from repr so it never leaks into logs/tracebacks.
    bot_token: str = field(repr=False)
    allowed_users: "frozenset[int]"
    default_mode: str = "hermes"

    # Cosmetic identity used in greetings / status (the "brain" persona).
    bot_name: str = "YoruAI"

    hermes_bin: str = "hermes"
    hermes_profile: str = "default"
    hermes_toolsets: Optional[str] = None
    hermes_timeout: int = 300

    claude_bin: str = "claude"
    claude_max_turns: int = 8
    claude_workdir: Optional[str] = None
    claude_timeout: int = 600

    shell_allowed_prefixes: "tuple[str, ...]" = ()
    shell_timeout: int = 60

    # --- Windows control over SSH (/win) ---
    windows_ssh_host: Optional[str] = None
    windows_ssh_user: Optional[str] = None
    windows_ssh_key: Optional[str] = None
    windows_ssh_port: int = 22
    windows_allowed_prefixes: "tuple[str, ...]" = ()
    windows_timeout: int = 120
    ssh_bin: str = "ssh"

    # --- Telegram user-account sending via Telethon (/dm) ---
    tg_api_id: Optional[int] = None
    tg_api_hash: Optional[str] = field(default=None, repr=False)
    tg_session: str = "yoruai_user"

    max_output_chars: int = 3500

    @property
    def shell_enabled(self) -> bool:
        return bool(self.shell_allowed_prefixes)

    @property
    def windows_enabled(self) -> bool:
        """Windows control needs a host and at least one allowlisted prefix."""
        return bool(self.windows_ssh_host and self.windows_allowed_prefixes)

    @property
    def tg_user_enabled(self) -> bool:
        """User-account sending needs Telethon API credentials configured."""
        return bool(self.tg_api_id and self.tg_api_hash)

    def is_user_allowed(self, user_id: Optional[int]) -> bool:
        return user_id is not None and user_id in self.allowed_users


def load_config(env: "Optional[dict[str, str]]" = None) -> Config:
    """Build a :class:`Config` from a mapping (defaults to ``os.environ``).

    When ``env`` is None, ``.env`` is loaded into the process environment first.
    Passing an explicit mapping keeps this fully testable without real files.
    """
    if env is None:
        load_dotenv()
        env = dict(os.environ)

    token = env.get("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise ConfigError("TELEGRAM_BOT_TOKEN is required")

    try:
        allowed = frozenset(parse_int_csv(env.get("TELEGRAM_ALLOWED_USERS", "")))
    except ValueError as exc:
        raise ConfigError(
            "TELEGRAM_ALLOWED_USERS must be comma-separated integers"
        ) from exc

    default_mode = env.get("DEFAULT_MODE", "hermes").strip().lower() or "hermes"
    if default_mode not in VALID_MODES:
        raise ConfigError(
            f"DEFAULT_MODE must be one of {VALID_MODES}, got {default_mode!r}"
        )

    toolsets = env.get("HERMES_TOOLSETS", "").strip() or None
    workdir = env.get("CLAUDE_WORKDIR", "").strip() or None

    max_output = _get_int(env, "MAX_OUTPUT_CHARS", 3500)
    # Keep well below Telegram's 4096 hard limit.
    if max_output > 4000:
        max_output = 4000
    if max_output < 1:
        max_output = 1

    tg_api_id_raw = env.get("TELEGRAM_API_ID", "").strip()
    tg_api_id: Optional[int] = None
    if tg_api_id_raw:
        try:
            tg_api_id = int(tg_api_id_raw)
        except ValueError as exc:
            raise ConfigError(
                f"TELEGRAM_API_ID must be an integer, got {tg_api_id_raw!r}"
            ) from exc

    return Config(
        bot_token=token,
        allowed_users=allowed,
        default_mode=default_mode,
        bot_name=env.get("BOT_NAME", "YoruAI").strip() or "YoruAI",
        hermes_bin=env.get("HERMES_BIN", "hermes").strip() or "hermes",
        hermes_profile=env.get("HERMES_PROFILE", "default").strip() or "default",
        hermes_toolsets=toolsets,
        hermes_timeout=_get_int(env, "HERMES_TIMEOUT", 300),
        claude_bin=env.get("CLAUDE_BIN", "claude").strip() or "claude",
        claude_max_turns=_get_int(env, "CLAUDE_MAX_TURNS", 8),
        claude_workdir=workdir,
        claude_timeout=_get_int(env, "CLAUDE_TIMEOUT", 600),
        shell_allowed_prefixes=tuple(
            parse_str_csv(env.get("SHELL_ALLOWED_PREFIXES", ""))
        ),
        shell_timeout=_get_int(env, "SHELL_TIMEOUT", 60),
        windows_ssh_host=env.get("WINDOWS_SSH_HOST", "").strip() or None,
        windows_ssh_user=env.get("WINDOWS_SSH_USER", "").strip() or None,
        windows_ssh_key=env.get("WINDOWS_SSH_KEY", "").strip() or None,
        windows_ssh_port=_get_int(env, "WINDOWS_SSH_PORT", 22),
        windows_allowed_prefixes=tuple(
            parse_str_csv(env.get("WINDOWS_ALLOWED_PREFIXES", ""))
        ),
        windows_timeout=_get_int(env, "WINDOWS_TIMEOUT", 120),
        ssh_bin=env.get("SSH_BIN", "ssh").strip() or "ssh",
        tg_api_id=tg_api_id,
        tg_api_hash=env.get("TELEGRAM_API_HASH", "").strip() or None,
        tg_session=env.get("TELEGRAM_SESSION", "yoruai_user").strip()
        or "yoruai_user",
        max_output_chars=max_output,
    )
