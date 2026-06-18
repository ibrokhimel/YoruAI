# YoruAI — Security

YoruAI can run commands on two machines and send messages as you. Treat it like
the powerful tool it is.

## Never commit these

- `.env` (real tokens, ids, hostnames, paths)
- `*.session` / `*.session-journal` (Telethon user-account sessions — full
  account access)
- Private keys, Hermes config with real model keys

`.gitignore` already excludes them. Run `python scripts/verify_repo.py` before
any push — it fails if a secret or session is about to be shared.

## Access control

- Only numeric ids in `TELEGRAM_ALLOWED_USERS` can use the bot; everyone else
  is rejected before any handler runs. Keep this list tight.
- The bot token is excluded from `repr`/logs; the api hash too.

## Command allowlists (defense in depth)

- `/shell` and `/win` only run commands whose prefix is explicitly allowlisted,
  matched on token boundaries (`rm` never matches `rmdir`). Commands are
  executed as an argv list — never through a shell — so input can't be
  reinterpreted.
- Start with the narrowest prefixes. Avoid allowing `bash -c`, `sh -c`,
  `powershell`, or anything that re-opens a shell.

## SSH to Windows

- Key-based auth only (`BatchMode=yes` — the bot never blocks on a password).
- Restrict the key to the local subnet / specific host where possible.

## User-account messaging

- Legitimate, owner-directed communication only. Impersonating you to deceive
  or harm a third party is out of scope and a misuse of the session.
- The `.session` file equals login access to your account — guard it like a
  password and revoke the session (in Telegram → Devices) if it leaks.

## Boundaries enforced by the brain

The SOUL persona instructs the brain to act only on owner instructions, confirm
irreversible actions, prefer least privilege, and never reveal secrets. Keep
those clauses intact when you customize it.
