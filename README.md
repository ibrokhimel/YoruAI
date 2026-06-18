# YoruAI

> One always-on **brain** on a Mac, reachable from anywhere over Telegram —
> able to run commands on the Mac and a Windows PC, message your contacts as
> you, and delegate coding to Claude.

YoruAI is a [python-telegram-bot](https://python-telegram-bot.org/) front end
over a **Hermes** orchestrator. You message it; the brain plans, acts, and
delegates code-writing to the Claude CLI. Long jobs run in the background and
report back when done.

## What it does

- **Brain.** Plain text → the Hermes brain (no mode to pick). It orchestrates
  and delegates to Claude under the hood.
- **Mac control.** `/shell <cmd>` — allowlisted host commands.
- **Windows control.** `/win <cmd>` — allowlisted commands on a Windows PC over
  SSH.
- **Message as you.** `/dm <@user|id> <msg>` — send from your Telegram user
  account (Telethon), for legitimate owner-directed messages only.
- **Jobs.** `/jobs`, `/job <id>`, `/stop <id>`, `/status`.

Every capability except the brain is **off until you configure it**, and `/dm`,
`/shell`, `/win` are all allowlist-gated.

## Architecture

```
            Telegram (phone / desktop)
                     │
              ┌──────▼───────┐
              │   YoruAI bot  │  python-telegram-bot, allowlisted owner only
              └──────┬───────┘
        ┌────────────┼─────────────┬───────────────┐
        ▼            ▼             ▼               ▼
   Hermes brain   Mac shell    Windows PC      Telegram
   (orchestr.)   (allowlist)   (SSH/allowlist) user account
        │
        ▼
     Claude CLI (code delegation)
```

The Mac is the **single brain** — all sessions, memory, and skills live there.

## Quick start

```bash
git clone https://github.com/ibrokhimel/YoruAI.git && cd YoruAI
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
cp .env.example .env && chmod 600 .env   # fill TELEGRAM_BOT_TOKEN + ALLOWED_USERS
python -m bot                            # or: yoruai
```

Then message `/start` on Telegram. For the full walkthrough (Hermes config,
Windows SSH, user-account login, 24/7 launchd) see
**[docs/FULL_SETUP_GUIDE.md](docs/FULL_SETUP_GUIDE.md)**.

## Running 24/7

Import the repo into **[Sentinel](https://github.com/ibrokhimel)** (a macOS app
that supervises bots via launchd) for one-click setup, crash auto-restart, and
remote fleet control — or install the launchd agent manually from
`deploy/com.yoruai.bot.plist.example`.

## Layout

```
src/bot/              the bot (config, handlers, jobs, connectors, security)
src/bot/connectors/   hermes · claude · shell · windows · telegram_user
configs/              SOUL.example.md · config.example.yaml
deploy/               launchd plist template
docs/                 FULL_SETUP_GUIDE · OPERATIONS · SECURITY
scripts/              install_telegram_session.py · verify_repo.py
skills/               telegram-user · windows-control
tests/                pytest suite
```

## Security

Read **[docs/SECURITY.md](docs/SECURITY.md)**. In short: owner-allowlisted
access, token-boundary command allowlists, argv execution (never a shell),
key-based SSH, and secrets/`.session` files that must never be committed. Run
`python scripts/verify_repo.py` before sharing.

## Tests

```bash
pip install -e '.[dev]'
pytest
```

## License

MIT — see [LICENSE](LICENSE).
