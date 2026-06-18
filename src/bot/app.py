"""Application assembly: build the telegram Application and register handlers."""
from __future__ import annotations

import logging

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
)

from . import handlers
from .config import Config
from .services import Services

log = logging.getLogger(__name__)


def build_application(config: Config) -> Application:
    """Create the telegram Application with all handlers and services wired."""
    application = Application.builder().token(config.bot_token).build()
    application.bot_data["services"] = Services.create(config)

    application.add_handler(CommandHandler("start", handlers.start))
    application.add_handler(CommandHandler("help", handlers.help_cmd))
    application.add_handler(CommandHandler("shell", handlers.shell_cmd))
    application.add_handler(CommandHandler("win", handlers.win_cmd))
    application.add_handler(CommandHandler("dm", handlers.dm_cmd))
    application.add_handler(CommandHandler("status", handlers.status_cmd))
    application.add_handler(CommandHandler("jobs", handlers.jobs_cmd))
    application.add_handler(CommandHandler("job", handlers.job_cmd))
    application.add_handler(CommandHandler("stop", handlers.stop_cmd))
    application.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handlers.text_message)
    )
    return application
