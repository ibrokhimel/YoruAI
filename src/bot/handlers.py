"""Telegram command and message handlers.

Handlers are thin wrappers; the testable logic lives in security/routing/jobs.
Plain text is handed to the Hermes "brain", which orchestrates (and delegates
to Claude under the hood) — there is no per-message mode to pick.
"""
from __future__ import annotations

import functools
import logging
from typing import Optional

from telegram import Update
from telegram.ext import ContextTypes

from .connectors import hermes as hermes_connector
from .connectors import shell as shell_connector
from .connectors import telegram_user as tg_user_connector
from .connectors import windows as windows_connector
from .jobs import Job
from .services import Services
from .utils import truncate

log = logging.getLogger(__name__)


def _help_text(svc: "Services") -> str:
    name = svc.config.bot_name
    lines = [
        f"{name} — your always-on agent.",
        "",
        "Just send a message and I'll act on it (Hermes brain).",
        "",
        "Commands:",
        "/start - greet and show your access",
        "/help - this message",
        "/status - show bot status",
        "/jobs - list jobs",
        "/job <id> - show a job's result",
        "/stop <id> - cancel a running job",
    ]
    if svc.config.shell_enabled:
        lines.append("/shell <command> - run an allowlisted command on the Mac")
    if svc.config.windows_enabled:
        lines.append("/win <command> - run an allowlisted command on the Windows PC")
    if svc.config.tg_user_enabled:
        lines.append("/dm <@user|id> <message> - message a contact as you")
    return "\n".join(lines)


def _services(context: ContextTypes.DEFAULT_TYPE) -> Services:
    return context.application.bot_data["services"]


def _user_id(update: Update) -> Optional[int]:
    return update.effective_user.id if update.effective_user else None


async def _reply(update: Update, text: str, svc: Services) -> None:
    if update.effective_message is None:
        return
    await update.effective_message.reply_text(
        truncate(text, svc.config.max_output_chars)
    )


def require_auth(handler):
    """Decorator: reject users not on the allowlist before running handler."""

    @functools.wraps(handler)
    async def wrapper(update: Update, context: ContextTypes.DEFAULT_TYPE):
        svc = _services(context)
        uid = _user_id(update)
        if not svc.config.is_user_allowed(uid):
            log.warning("denied access to user_id=%s", uid)
            if update.effective_message is not None:
                await update.effective_message.reply_text(
                    "Access denied. Your user ID is not allowlisted."
                )
            return None
        return await handler(update, context)

    return wrapper


def _arg_text(update: Update, context: ContextTypes.DEFAULT_TYPE) -> str:
    """Everything after the command, preserving the original spacing."""
    msg = update.effective_message
    if msg is None or not msg.text:
        return ""
    parts = msg.text.split(maxsplit=1)
    return parts[1].strip() if len(parts) > 1 else ""


# --------------------------------------------------------------------------- #
# Job plumbing
# --------------------------------------------------------------------------- #

def _make_notifier(context: ContextTypes.DEFAULT_TYPE):
    bot = context.bot
    svc = _services(context)

    async def notifier(job: Job) -> None:
        if job.chat_id is None:
            return
        if job.status.value == "done":
            body = job.result or "(no output)"
            header = f"✅ Job #{job.id} ({job.kind}) finished"
        elif job.status.value == "cancelled":
            header = f"🛑 Job #{job.id} ({job.kind}) cancelled"
            body = ""
        else:
            header = f"❌ Job #{job.id} ({job.kind}) failed"
            body = job.error or "unknown error"
        text = header + ("\n\n" + body if body else "")
        await bot.send_message(
            chat_id=job.chat_id,
            text=truncate(text, svc.config.max_output_chars),
        )

    return notifier


async def _submit_job(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    *,
    kind: str,
    label: str,
    factory,
) -> None:
    svc = _services(context)
    svc.jobs.set_notifier(_make_notifier(context))
    chat_id = update.effective_chat.id if update.effective_chat else None
    job = svc.jobs.submit(
        kind=kind,
        label=truncate(label, 60).replace("\n", " "),
        chat_id=chat_id,
        coro_factory=factory,
    )
    await _reply(
        update,
        f"Started {kind} job #{job.id}. You'll be notified when it finishes.",
        svc,
    )


async def _submit_connector_job(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    *,
    kind: str,
    payload: str,
    runner,
) -> None:
    svc = _services(context)

    async def factory() -> str:
        result = await runner(svc.config, payload)
        return result.combined()

    await _submit_job(update, context, kind=kind, label=payload, factory=factory)


# --------------------------------------------------------------------------- #
# Command handlers
# --------------------------------------------------------------------------- #

@require_auth
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    svc = _services(context)
    await _reply(update, _help_text(svc), svc)


@require_auth
async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    svc = _services(context)
    await _reply(update, _help_text(svc), svc)


@require_auth
async def shell_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    svc = _services(context)
    command = _arg_text(update, context)
    if not command:
        await _reply(update, "Usage: /shell <command>", svc)
        return
    if not svc.config.shell_enabled:
        await _reply(update, "Shell is disabled on this bot.", svc)
        return
    from .security import is_shell_command_allowed

    if not is_shell_command_allowed(command, svc.config.shell_allowed_prefixes):
        await _reply(update, "Command is not allowlisted.", svc)
        return
    await _submit_connector_job(
        update, context, kind="shell", payload=command, runner=shell_connector.run
    )


@require_auth
async def win_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    svc = _services(context)
    command = _arg_text(update, context)
    if not command:
        await _reply(update, "Usage: /win <command>", svc)
        return
    if not svc.config.windows_enabled:
        await _reply(update, "Windows control is not configured on this bot.", svc)
        return
    from .security import is_shell_command_allowed

    if not is_shell_command_allowed(command, svc.config.windows_allowed_prefixes):
        await _reply(update, "Remote command is not allowlisted.", svc)
        return
    await _submit_connector_job(
        update, context, kind="windows", payload=command, runner=windows_connector.run
    )


@require_auth
async def dm_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    svc = _services(context)
    arg = _arg_text(update, context)
    parts = arg.split(maxsplit=1)
    if len(parts) < 2:
        await _reply(update, "Usage: /dm <@user|id> <message>", svc)
        return
    if not svc.config.tg_user_enabled:
        await _reply(update, "Telegram user account is not configured.", svc)
        return
    recipient, message = parts[0], parts[1]

    async def factory() -> str:
        result = await tg_user_connector.send(svc.config, recipient, message)
        return result.combined()

    await _submit_job(
        update, context, kind="dm", label=f"{recipient}: {message}", factory=factory
    )


@require_auth
async def status_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    svc = _services(context)
    active = svc.jobs.active()
    lines = [
        f"Brain: hermes (profile {svc.config.hermes_profile})",
        f"Shell enabled: {svc.config.shell_enabled}",
        f"Windows control: {svc.config.windows_enabled}",
        f"Telegram user account: {svc.config.tg_user_enabled}",
        f"Active jobs: {len(active)}",
        f"Total jobs: {len(svc.jobs.list())}",
    ]
    await _reply(update, "\n".join(lines), svc)


@require_auth
async def jobs_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    svc = _services(context)
    jobs = svc.jobs.list()
    if not jobs:
        await _reply(update, "No jobs yet.", svc)
        return
    lines = [j.summary() for j in jobs[-20:]]
    await _reply(update, "\n".join(lines), svc)


@require_auth
async def job_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    svc = _services(context)
    job_id = _arg_text(update, context)
    if not job_id:
        await _reply(update, "Usage: /job <id>", svc)
        return
    job = svc.jobs.get(job_id)
    if job is None:
        await _reply(update, f"No job #{job_id}.", svc)
        return
    body = job.summary()
    if job.status.value == "done" and job.result:
        body += "\n\n" + job.result
    elif job.error:
        body += "\n\n" + job.error
    await _reply(update, body, svc)


@require_auth
async def stop_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    svc = _services(context)
    job_id = _arg_text(update, context)
    if not job_id:
        await _reply(update, "Usage: /stop <id>", svc)
        return
    if svc.jobs.stop(job_id):
        await _reply(update, f"Cancellation requested for job #{job_id}.", svc)
    else:
        await _reply(update, f"Job #{job_id} is not running.", svc)


@require_auth
async def text_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    svc = _services(context)
    msg = update.effective_message
    if msg is None or not msg.text:
        return
    prompt = msg.text.strip()
    if not prompt:
        return
    # Plain text always goes to the Hermes brain (it delegates as needed).
    await _submit_connector_job(
        update, context, kind="hermes", payload=prompt, runner=hermes_connector.run
    )
