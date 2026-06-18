#!/usr/bin/env python3
"""YoruAI incoming-DM watcher.

Listens on the owner's Telegram *user account* (Telethon) for new incoming
messages and relays each one into the Hermes gateway by sending it to the bot
(``RELAY_BOT``). That makes Hermes automatically "read" every new DM — the bot
account cannot see the owner's personal DMs, so this user-session listener is
the missing push trigger that complements Hermes' pull-style telegram MCP tools.

Config (env or a sibling ``.env``):
  TELEGRAM_API_ID / TELEGRAM_API_HASH   Telethon credentials
  TELEGRAM_SESSION                      session name/path (no .session suffix)
  RELAY_BOT                             @username (or id) of the Hermes bot
  ALLOW_IDS                             comma-separated sender ids; if set, ONLY
                                        these are relayed (allowlist). Empty = all.
  IGNORE_IDS                            comma-separated sender ids to skip (denylist /
                                        loop guard). Takes precedence over ALLOW_IDS.
  PRIVATE_ONLY                          "true" = only 1:1 DMs (default), else also groups

Run: python tg_dm_watcher.py   (session must already be authorised)
"""
from __future__ import annotations

import logging
import os
import sys

RELAY_PREFIX = "📩 New Telegram DM"


def _load_env() -> None:
    try:
        from dotenv import load_dotenv

        here = os.path.dirname(os.path.abspath(__file__))
        # Prefer a .env next to this script, else the cwd default.
        load_dotenv(os.path.join(here, ".env"))
        load_dotenv()
    except Exception:  # noqa: BLE001 - dotenv optional
        pass


def _sender_name(sender) -> str:
    if sender is None:
        return "Unknown"
    first = getattr(sender, "first_name", None) or ""
    last = getattr(sender, "last_name", None) or ""
    title = getattr(sender, "title", None)  # for chats/channels
    name = (first + " " + last).strip() or title or "Unknown"
    username = getattr(sender, "username", None)
    return f"{name} (@{username})" if username else name


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s yoruai-dmwatcher: %(message)s",
    )
    log = logging.getLogger("yoruai-dmwatcher")
    _load_env()

    api_id = os.environ.get("TELEGRAM_API_ID", "").strip()
    api_hash = os.environ.get("TELEGRAM_API_HASH", "").strip()
    session = os.environ.get("TELEGRAM_SESSION", "yoruai_user").strip()
    relay_bot = os.environ.get("RELAY_BOT", "").strip()
    private_only = os.environ.get("PRIVATE_ONLY", "true").strip().lower() != "false"

    def _parse_ids(name: str) -> "set[int]":
        return {
            int(x) for x in os.environ.get(name, "").replace(" ", "").split(",")
            if x.lstrip("-").isdigit()
        }

    ignore_ids = _parse_ids("IGNORE_IDS")  # denylist (also the loop guard)
    allow_ids = _parse_ids("ALLOW_IDS")    # allowlist; empty = allow everyone

    if not api_id or not api_hash:
        print("TELEGRAM_API_ID and TELEGRAM_API_HASH are required", file=sys.stderr)
        return 2
    if not relay_bot:
        print("RELAY_BOT is required (e.g. @yoruaibot)", file=sys.stderr)
        return 2

    try:
        from telethon import TelegramClient, events
    except ImportError:
        print("telethon is not installed; run `pip install telethon`", file=sys.stderr)
        return 2

    relay_target = int(relay_bot) if relay_bot.lstrip("-").isdigit() else relay_bot
    client = TelegramClient(session, int(api_id), api_hash)

    @client.on(events.NewMessage(incoming=True))
    async def handler(event):  # noqa: ANN001
        try:
            if private_only and not event.is_private:
                return
            sid = event.sender_id
            if sid is None or sid in ignore_ids:
                return  # denylist / loop guard: skip the bot + muted senders
            if allow_ids and sid not in allow_ids:
                return  # allowlist mode: only relay listed senders
            text = event.message.message or "(non-text message)"
            if text.startswith(RELAY_PREFIX):
                return  # never relay our own relay
            sender = await event.get_sender()
            relay = f"{RELAY_PREFIX} — {_sender_name(sender)}:\n{text}"
            await client.send_message(relay_target, relay)
            log.info("relayed DM from %s (%s chars)", sid, len(text))
        except Exception as exc:  # noqa: BLE001 - never let one message kill the loop
            log.warning("failed to relay a message: %s", exc)

    log.info(
        "Starting watcher (relay -> %s, private_only=%s, allowlist=%s, denylist=%s)",
        relay_bot,
        private_only,
        sorted(allow_ids) or "off (all senders)",
        sorted(ignore_ids) or "none",
    )
    with client:
        if not client.loop.run_until_complete(client.is_user_authorized()):
            print(
                "session is not authorised; run scripts/install_telegram_session.py",
                file=sys.stderr,
            )
            return 2
        log.info("Authorised. Listening for incoming messages...")
        client.run_until_disconnected()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
