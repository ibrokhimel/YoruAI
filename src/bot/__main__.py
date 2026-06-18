"""Entry point: `python -m bot`."""
from __future__ import annotations

import logging
import sys

from .app import build_application
from .config import ConfigError, load_config


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        config = load_config()
    except ConfigError as exc:
        # Never print env values; only the validation message.
        print(f"Configuration error: {exc}", file=sys.stderr)
        return 2

    if not config.allowed_users:
        logging.warning(
            "TELEGRAM_ALLOWED_USERS is empty; no one will be able to use the bot."
        )

    application = build_application(config)
    logging.info("Starting %s (polling)...", config.bot_name)
    application.run_polling()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
