"""Telegram user-account connector: send a message AS the owner via Telethon.

This is distinct from the bot account. The owner authorises a Telethon session
once (see ``scripts/install_telegram_session.py``); after that the bot can be
directed to message any of the owner's contacts. Telethon is imported lazily so
the rest of the bot runs even when it (or the session) is absent.
"""
from __future__ import annotations

from typing import Union

from ..config import Config
from .base import CommandError, CommandResult


class TelegramUserDisabledError(CommandError):
    """Raised when user-account sending is invoked without API credentials."""


class TelegramUserNotAuthorized(CommandError):
    """Raised when no valid Telethon session exists yet."""


def parse_recipient(raw: str) -> Union[int, str]:
    """Normalise a recipient token.

    A bare integer is treated as a numeric user/chat id; anything else is a
    username (a leading ``@`` is stripped — Telethon accepts it either way).
    """
    token = (raw or "").strip()
    if not token:
        raise ValueError("empty recipient")
    if token.lstrip("-").isdigit():
        return int(token)
    return token.lstrip("@")


async def send(config: Config, recipient: str, message: str) -> CommandResult:
    """Send ``message`` to ``recipient`` from the owner's user account."""
    if not config.tg_user_enabled:
        raise TelegramUserDisabledError(
            "telegram user account is disabled (set TELEGRAM_API_ID and "
            "TELEGRAM_API_HASH, then run scripts/install_telegram_session.py)"
        )
    if not message.strip():
        raise CommandError("refusing to send an empty message")

    try:
        target = parse_recipient(recipient)
    except ValueError as exc:
        raise CommandError(str(exc)) from exc

    try:
        from telethon import TelegramClient  # lazy: optional dependency
    except ImportError as exc:  # pragma: no cover - exercised only without telethon
        raise CommandError(
            "telethon is not installed; run `pip install telethon`"
        ) from exc

    client = TelegramClient(config.tg_session, config.tg_api_id, config.tg_api_hash)
    await client.connect()
    try:
        if not await client.is_user_authorized():
            raise TelegramUserNotAuthorized(
                "no authorised session; run scripts/install_telegram_session.py"
            )
        entity = await client.get_entity(target)
        sent = await client.send_message(entity, message)
    finally:
        await client.disconnect()

    name = getattr(entity, "username", None) or getattr(entity, "title", None) or target
    return CommandResult(
        argv0="telegram-user",
        returncode=0,
        stdout=f"Sent to {name} (message id {sent.id}).",
        stderr="",
    )
