# Incoming-DM watcher (Hermes reads your Telegram DMs)

The Hermes gateway uses the **bot** account, which cannot see DMs sent to your
**personal** account. This watcher closes that gap: a small Telethon service
listens on your user account for new incoming private messages and relays each
one into the gateway, so Hermes automatically reads every DM and can act on it.

```
contact ──DM──▶ your personal Telegram account
                        │  (Telethon user session)
                ┌───────▼────────┐
                │ tg_dm_watcher  │  launchd: com.yoruai.dmwatcher
                └───────┬────────┘
                        │ "📩 New Telegram DM — Name (@user): …"
                        ▼
                  @yoruaibot  ──▶ Hermes gateway reads + acts
```

## Setup

1. Authorise a Telethon session once (`scripts/install_telegram_session.py`).
2. Put `tg_dm_watcher.py`, the `.venv` (with `telethon`), the `.session`, and a
   `.env` in one dir (the "watcher home"), e.g. `~/.hermes/yoruai-watcher/`.
3. `.env` keys:
   ```
   TELEGRAM_API_ID=...
   TELEGRAM_API_HASH=...
   TELEGRAM_SESSION=<watcher_home>/yoruai_user
   RELAY_BOT=@yourbot          # the Hermes gateway bot
   ALLOW_IDS=                  # allowlist: if set, ONLY these sender ids relay (empty = everyone)
   IGNORE_IDS=<bot_numeric_id> # denylist + loop guard: never relay these (takes precedence)
   PRIVATE_ONLY=true           # true = 1:1 DMs only; false = also groups
   ```
4. Install the launchd service from `deploy/com.yoruai.dmwatcher.plist.example`.

## Behaviour & safety

- Only **incoming** messages are relayed; your own outgoing messages are ignored.
- The bot's own id is in `IGNORE_IDS`, and relay messages are tagged and skipped,
  so there's no feedback loop.
- **Allow/deny:** `IGNORE_IDS` (denylist) is always skipped and wins over the
  allowlist. `ALLOW_IDS`, when non-empty, switches to allowlist mode — only the
  listed sender ids are relayed; leave it empty to relay everyone (minus the
  denylist). Narrow further with `PRIVATE_ONLY`.

## Operate

```bash
launchctl kickstart -k gui/$(id -u)/com.yoruai.dmwatcher   # restart
tail -f ~/.hermes/yoruai-watcher/watcher.err.log           # logs
```
