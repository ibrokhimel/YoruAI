"""Connector argv construction (no subprocesses spawned)."""
import pytest

from bot.connectors import claude as claude_connector
from bot.connectors import hermes as hermes_connector
from bot.connectors import telegram_user as tg_user_connector
from bot.connectors import windows as windows_connector


def test_hermes_argv_basic():
    argv = hermes_connector.build_argv("hello world", "default")
    assert argv == [
        "hermes", "chat", "-Q", "-q", "hello world", "--profile", "default"
    ]


def test_hermes_argv_quiet_flag_present():
    # -Q keeps output to just the final response (no REPL box / footer).
    assert "-Q" in hermes_connector.build_argv("hi", "default")


def test_hermes_argv_with_toolsets():
    argv = hermes_connector.build_argv("hi", "work", "fs,web")
    assert argv == [
        "hermes",
        "chat",
        "-Q",
        "-q",
        "hi",
        "--profile",
        "work",
        "--toolsets",
        "fs,web",
    ]


def test_hermes_argv_omits_empty_toolsets():
    argv = hermes_connector.build_argv("hi", "work", "")
    assert "--toolsets" not in argv


def test_hermes_prompt_is_single_argument():
    # Spaces stay inside one argv element -> no shell splitting risk.
    argv = hermes_connector.build_argv("a b c", "default")
    assert "a b c" in argv


def test_hermes_strip_noise_removes_session_and_warning():
    raw = (
        "Warning: Unknown toolsets: messaging\n"
        "Hi there, friend\n"
        "session_id: 20260618_x"
    )
    assert hermes_connector.strip_noise(raw) == "Hi there, friend"


def test_hermes_strip_noise_keeps_real_content():
    raw = "real error line\nmore output"
    assert hermes_connector.strip_noise(raw) == "real error line\nmore output"


def test_claude_argv_basic():
    argv = claude_connector.build_argv("do the thing", 5)
    assert argv == ["claude", "-p", "do the thing", "--max-turns", "5"]


def test_claude_max_turns_stringified():
    argv = claude_connector.build_argv("x", 12)
    assert argv[-1] == "12"
    assert isinstance(argv[-1], str)


# --------------------------------------------------------------------------- #
# Windows (ssh) connector
# --------------------------------------------------------------------------- #

def test_windows_argv_basic():
    argv = windows_connector.build_argv(
        "ipconfig /all", host="10.0.0.5", user="owner", key="/k/id_ed25519", port=2222
    )
    assert argv[0] == "ssh"
    assert "-p" in argv and "2222" in argv
    assert "owner@10.0.0.5" in argv
    assert "-i" in argv and "/k/id_ed25519" in argv
    # The remote command is one argv element so local shell never splits it.
    assert argv[-1] == "ipconfig /all"


def test_windows_argv_batchmode_and_no_user():
    argv = windows_connector.build_argv("dir", host="winpc")
    assert "BatchMode=yes" in argv
    assert "winpc" in argv  # no user@ prefix when user is None
    assert "-i" not in argv  # no key flag when key is None


def test_windows_argv_remote_command_preserved_with_spaces():
    argv = windows_connector.build_argv('echo "hi there"', host="h")
    assert argv[-1] == 'echo "hi there"'


# --------------------------------------------------------------------------- #
# Telegram user-account connector
# --------------------------------------------------------------------------- #

def test_parse_recipient_numeric_id():
    assert tg_user_connector.parse_recipient("123456") == 123456
    assert tg_user_connector.parse_recipient("-100123") == -100123


def test_parse_recipient_username_strips_at():
    assert tg_user_connector.parse_recipient("@alice") == "alice"
    assert tg_user_connector.parse_recipient("bob") == "bob"


def test_parse_recipient_empty_raises():
    with pytest.raises(ValueError):
        tg_user_connector.parse_recipient("   ")
