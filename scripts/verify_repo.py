#!/usr/bin/env python3
"""Pre-publish safety check: make sure no real secrets are about to be shared.

Scans the repository for committed secret files and obvious credential patterns,
and confirms the expected sanitized templates exist. Exit code is non-zero if
anything looks unsafe, so it can gate a push.

    python scripts/verify_repo.py
"""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Files that must never be committed (real secrets / sessions).
FORBIDDEN_NAMES = (".env",)
FORBIDDEN_GLOBS = ("*.session", "*.session-journal")

# Templates that should be present and sanitized.
REQUIRED_FILES = (".env.example", "README.md", "pyproject.toml")

# Heuristic secret patterns scanned across tracked text files.
SECRET_PATTERNS = {
    "telegram bot token": re.compile(r"\b\d{8,10}:[A-Za-z0-9_-]{30,}\b"),
    "private key block": re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----"),
}

SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist", ".pytest_cache"}
TEXT_SUFFIXES = {".py", ".md", ".txt", ".yaml", ".yml", ".toml", ".json", ".cfg", ".ini", ".sh", ".example", ""}


def _tracked_files():
    """Files git would publish, or None if this isn't a git repo yet."""
    try:
        out = subprocess.run(
            ["git", "ls-files"],
            cwd=ROOT,
            capture_output=True,
            text=True,
            check=True,
        )
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None
    return [ROOT / line for line in out.stdout.splitlines() if line]


def _iter_files():
    """All on-disk files (fallback when not in a git repo)."""
    for path in ROOT.rglob("*"):
        if any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.is_file():
            yield path


def main() -> int:
    problems: list[str] = []

    tracked = _tracked_files()
    # Prefer what git will actually publish; the local .env can exist on disk as
    # long as it isn't tracked.
    candidates = tracked if tracked is not None else list(_iter_files())
    if tracked is None:
        print("note: not a git repo — scanning the working tree instead.")

    for path in candidates:
        if not path.exists():
            continue
        rel = path.relative_to(ROOT)
        if path.name in FORBIDDEN_NAMES:
            problems.append(f"forbidden file tracked: {rel}")
        for pat in FORBIDDEN_GLOBS:
            if path.match(pat):
                problems.append(f"forbidden file tracked: {rel}")

    for required in REQUIRED_FILES:
        if not (ROOT / required).exists():
            problems.append(f"missing required template: {required}")

    for path in candidates:
        if not path.exists():
            continue
        rel = path.relative_to(ROOT)
        if rel.name == ".env.example":
            continue  # placeholders live here on purpose
        if path.suffix not in TEXT_SUFFIXES:
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="ignore")
        except Exception:  # noqa: BLE001
            continue
        for label, pat in SECRET_PATTERNS.items():
            if pat.search(text):
                problems.append(f"possible {label} in {rel}")

    if problems:
        print("UNSAFE — fix before sharing:", file=sys.stderr)
        for p in problems:
            print(f"  - {p}", file=sys.stderr)
        return 1

    print("OK — no secrets detected; required templates present.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
