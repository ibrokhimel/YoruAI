---
name: telegram-user
description: Send Telegram messages as the owner's user account (not the bot), via Telethon. Use only when the owner explicitly asks to message a contact.
---

# Telegram user-account messaging

YoruAI can speak in two voices: the **bot** account (default replies) and the
**owner's user account**. This skill covers the latter.

## When to use

The owner explicitly says something like "tell <person> that …" or "message
<contact>". Never initiate outreach on your own.

## How

- From Telegram: `/dm <@username|user_id> <message>`.
- The recipient is a numeric id or a username (a leading `@` is optional).
- A one-time login created the `.session` file (see
  `scripts/install_telegram_session.py`). If the session is missing or
  unauthorised, tell the owner to run that script.

## Boundaries

- Legitimate, owner-intended communication only. **No deception or
  impersonation to mislead a third party.**
- Confirm before sending to many recipients or sending anything irreversible.
- Never paste tokens, the api hash, or the session file into a chat.
