"""Security: user allowlist and shell prefix allowlisting."""
import pytest

from bot.security import (
    is_shell_command_allowed,
    is_user_allowed,
    normalize_command,
    split_command,
)


def test_user_allowed():
    assert is_user_allowed(1, {1, 2}) is True
    assert is_user_allowed(3, {1, 2}) is False
    assert is_user_allowed(None, {1, 2}) is False


def test_user_allowed_empty_set():
    assert is_user_allowed(1, set()) is False


def test_normalize_command_collapses_whitespace():
    assert normalize_command("  git   status  ") == "git status"
    assert normalize_command("") == ""


def test_empty_prefix_list_disables_shell():
    assert is_shell_command_allowed("ls", []) is False
    assert is_shell_command_allowed("ls", [""]) is False


def test_exact_prefix_match():
    assert is_shell_command_allowed("ls", ["ls"]) is True


def test_prefix_with_args_allowed():
    assert is_shell_command_allowed("git status -s", ["git status"]) is True


def test_prefix_must_align_on_token_boundary():
    # "rm" must not allow "rmdir"
    assert is_shell_command_allowed("rmdir foo", ["rm"]) is False
    # "git" must not allow "gitfoo"
    assert is_shell_command_allowed("gitfoo", ["git"]) is False


def test_partial_prefix_not_allowed():
    assert is_shell_command_allowed("git push", ["git status"]) is False


def test_whitespace_is_normalized_before_match():
    assert is_shell_command_allowed("  git    status  ", ["git status"]) is True


def test_blank_command_not_allowed():
    assert is_shell_command_allowed("   ", ["ls"]) is False


def test_split_command_tokenizes():
    assert split_command("git commit -m 'hi there'") == [
        "git",
        "commit",
        "-m",
        "hi there",
    ]


def test_split_command_unbalanced_quotes_raises():
    with pytest.raises(ValueError):
        split_command("echo 'unterminated")
