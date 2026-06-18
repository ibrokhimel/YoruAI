"""Small pure helpers shared across the bot."""
from __future__ import annotations

# Telegram hard limit per message is 4096 characters.
TELEGRAM_MAX_MESSAGE = 4096


def truncate(text: str, limit: int) -> str:
    """Truncate ``text`` to ``limit`` characters, appending a marker if cut.

    The returned string is guaranteed to be at most ``limit`` characters so it
    can be sent to Telegram without tripping the 4096-char message limit.
    """
    if limit <= 0:
        return ""
    if text is None:
        return ""
    if len(text) <= limit:
        return text
    marker = "\n…[truncated]"
    if limit <= len(marker):
        return text[:limit]
    return text[: limit - len(marker)] + marker


def parse_int_csv(raw: str) -> "list[int]":
    """Parse a comma-separated list of integers, ignoring blanks.

    Raises ``ValueError`` if any non-blank entry is not an integer.
    """
    result = []
    for part in (raw or "").split(","):
        part = part.strip()
        if not part:
            continue
        result.append(int(part))
    return result


def parse_str_csv(raw: str) -> "list[str]":
    """Parse a comma-separated list of strings, trimming and dropping blanks."""
    return [p.strip() for p in (raw or "").split(",") if p.strip()]
