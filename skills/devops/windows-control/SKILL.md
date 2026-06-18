---
name: windows-control
description: Run allowlisted commands on the owner's Windows PC over SSH. Use for status checks, restarts, and maintenance the owner requests.
---

# Windows control over SSH

YoruAI controls a Windows PC on the local subnet through its OpenSSH server,
using key-based auth.

## When to use

The owner asks to check on or operate the Windows machine — e.g. "is the PC
up?", "restart it", "what's its IP?".

## How

- From Telegram: `/win <command>`.
- Only commands matching `WINDOWS_ALLOWED_PREFIXES` run; everything else is
  rejected. Widen the allowlist deliberately, never blanket-allow.
- Examples (depending on allowlist): `dir`, `ipconfig /all`,
  `shutdown /r /t 0`, `tasklist`.

## Boundaries

- Confirm before destructive or disruptive actions (reboot, shutdown, killing
  processes, deleting files).
- Key-based auth only; no passwords in commands or chat.
- If the host is unreachable or auth fails, report the error plainly — do not
  retry blindly.
