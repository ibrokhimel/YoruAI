#!/usr/bin/env python3
"""One-time Telethon login to create the user-account ``.session`` file.

Run this once on the Mac that hosts YoruAI:

    python scripts/install_telegram_session.py

It reads ``TELEGRAM_API_ID`` / ``TELEGRAM_API_HASH`` / ``TELEGRAM_SESSION`` from
the environment (or a local ``.env``), then walks you through Telegram's phone
number + login-code prompts. The resulting ``<session>.session`` file lets the
bot send messages as you via ``/dm``. Never commit that file.
"""
from __future__ import annotations

import os
import sys


def main() -> int:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except Exception:  # noqa: BLE001 - dotenv is optional here
        pass

    api_id = os.environ.get("TELEGRAM_API_ID", "").strip()
    api_hash = os.environ.get("TELEGRAM_API_HASH", "").strip()
    session = os.environ.get("TELEGRAM_SESSION", "yoruai_user").strip() or "yoruai_user"

    if not api_id or not api_hash:
        print(
            "TELEGRAM_API_ID and TELEGRAM_API_HASH must be set (see .env.example).\n"
            "Get them from https://my.telegram.org -> API development tools.",
            file=sys.stderr,
        )
        return 2
    try:
        api_id_int = int(api_id)
    except ValueError:
        print(f"TELEGRAM_API_ID must be an integer, got {api_id!r}", file=sys.stderr)
        return 2

    try:
        from telethon.sync import TelegramClient
    except ImportError:
        print("telethon is not installed; run `pip install telethon`", file=sys.stderr)
        return 2

    print(f"Creating session '{session}'. Follow the prompts...")
    with TelegramClient(session, api_id_int, api_hash) as client:
        me = client.get_me()
        name = getattr(me, "username", None) or getattr(me, "first_name", "user")
        print(f"Authorised as {name}. Session file '{session}.session' is ready.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
