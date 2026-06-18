# YoruAI — Operations

Day-to-day running once the bot is live.

## Talking to it

- **Plain text** → the Hermes brain plans and acts (delegating to Claude for
  code). No mode to pick.
- **/status** → brain profile, which capabilities are enabled, job counts.
- **/jobs**, **/job <id>**, **/stop <id>** → long-running work is tracked as
  jobs; you're notified when each finishes.
- **/shell <cmd>** → allowlisted Mac command.
- **/win <cmd>** → allowlisted Windows command over SSH.
- **/dm <@user|id> <msg>** → send as your user account.

## Jobs model

Every connector call runs as a background job so the chat never blocks. A job
ends in `done` / `failed` / `cancelled` and the bot DMs you the result
(truncated to `MAX_OUTPUT_CHARS`). Use `/stop <id>` to cancel a runaway job.

## Under Sentinel (recommended)

Sentinel keeps YoruAI alive via launchd and gives you fleet control from your
phone: `/status`, `/list`, `/logs yoruai`, `/update yoruai`, and Start/Stop/
Restart buttons. Crashes auto-restart; crash-loops alert you.

- Logs: `~/Library/Application Support/Sentinel/logs/<id>.{out,err}.log`
- Bot files: `~/Library/Application Support/Sentinel/bots/<dir>/`

## Manual launchd control

```bash
launchctl kickstart -k gui/$(id -u)/com.yoruai.bot   # restart
launchctl print gui/$(id -u)/com.yoruai.bot          # inspect
tail -f <bot-dir>/yoruai.err.log                     # follow logs
```

## Updating

1. `git pull` in the bot dir.
2. `pip install -e .` if dependencies changed.
3. Restart the agent (Sentinel does this for you, with rollback on crash-loop).

## Healthy-run checklist

- `/status` responds and shows the expected enabled capabilities.
- A trivial prompt returns a brain reply within the timeout.
- `.env` is `chmod 600`; no `.session` file is world-readable.
