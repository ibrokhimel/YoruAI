# YoruAI — Full Setup Guide

YoruAI is one always-on **brain** on a Mac, reachable from anywhere over
Telegram, able to run commands on the Mac and a Windows PC, message contacts as
you, and delegate coding to Claude.

> **One brain rule.** All sessions, memory, and skills live on a single Mac.
> Running a second instance elsewhere fragments memory — don't.

## 0. Prerequisites

- A Mac that stays on (24/7). Disable App Nap / sleep for best results.
- Python 3.9+ and the `claude` and `hermes` CLIs installed and on `PATH`.
- A Windows PC with OpenSSH Server enabled (optional, for `/win`).

## 1. Get the code

```bash
git clone https://github.com/ibrokhimel/YoruAI.git
cd YoruAI
python3 -m venv .venv && source .venv/bin/activate
pip install -e .
```

## 2. Configure secrets

```bash
cp .env.example .env       # then edit .env
chmod 600 .env
```

Fill at minimum:
- `TELEGRAM_BOT_TOKEN` — from @BotFather.
- `TELEGRAM_ALLOWED_USERS` — your numeric id (from @userinfobot).

Optional capability blocks (each is off until configured):
- **Mac shell** — `SHELL_ALLOWED_PREFIXES`.
- **Windows** — `WINDOWS_SSH_HOST`, `WINDOWS_SSH_USER`, `WINDOWS_SSH_KEY`,
  `WINDOWS_ALLOWED_PREFIXES`.
- **User account** — `TELEGRAM_API_ID`, `TELEGRAM_API_HASH` (from
  https://my.telegram.org).

## 3. Configure the Hermes brain

Copy the templates into your Hermes profile and fill placeholders:

```bash
cp configs/config.example.yaml ~/.hermes/config.yaml
cp configs/SOUL.example.md      ~/.hermes/SOUL.md
```

Set the orchestrator model + key, and point `delegate.claude.bin` at your
`claude` CLI.

## 4. One-time Telegram user login (optional, for `/dm`)

```bash
python scripts/install_telegram_session.py
```

Follow the phone-number + code prompts. This writes a `<session>.session` file
— keep it local, never commit it.

## 5. Run it

Foreground (for a first smoke test):

```bash
python -m bot          # or: yoruai
```

Message the bot `/start` on Telegram. Plain text goes to the brain; try
`/status`.

## 6. Keep it alive 24/7

**Easiest:** import the repo into [Sentinel](https://github.com/ibrokhimel),
which sets up the venv, collects secrets, walks the Telegram login, and installs
a self-healing launchd agent.

**Manual:** copy `deploy/com.yoruai.bot.plist.example` to
`~/Library/LaunchAgents/com.yoruai.bot.plist`, replace the `<ABS_PATH_TO_BOT>`
placeholders, then:

```bash
launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.yoruai.bot.plist
launchctl enable   gui/$(id -u)/com.yoruai.bot
```

## 7. Verify before sharing

```bash
python scripts/verify_repo.py
```

It fails if a `.env`, `.session`, or obvious secret is about to be shared.
