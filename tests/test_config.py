"""Config parsing tests using explicit env mappings (no .env file)."""
import pytest

from bot.config import Config, ConfigError, load_config


def _base_env(**overrides):
    env = {
        "TELEGRAM_BOT_TOKEN": "123:abc",
        "TELEGRAM_ALLOWED_USERS": "1,2,3",
    }
    env.update(overrides)
    return env


def test_minimal_config_defaults():
    cfg = load_config(_base_env())
    assert cfg.bot_token == "123:abc"
    assert cfg.allowed_users == frozenset({1, 2, 3})
    assert cfg.default_mode == "hermes"
    assert cfg.hermes_profile == "default"
    assert cfg.hermes_toolsets is None
    assert cfg.claude_max_turns == 8
    assert cfg.claude_workdir is None
    assert cfg.shell_allowed_prefixes == ()
    assert cfg.shell_enabled is False
    assert cfg.max_output_chars == 3500


def test_missing_token_raises():
    with pytest.raises(ConfigError):
        load_config({"TELEGRAM_ALLOWED_USERS": "1"})


def test_blank_token_raises():
    with pytest.raises(ConfigError):
        load_config(_base_env(TELEGRAM_BOT_TOKEN="   "))


def test_allowed_users_parsing_ignores_blanks():
    cfg = load_config(_base_env(TELEGRAM_ALLOWED_USERS=" 10 , ,20 ,"))
    assert cfg.allowed_users == frozenset({10, 20})


def test_empty_allowed_users_is_allowed_but_empty():
    cfg = load_config(_base_env(TELEGRAM_ALLOWED_USERS=""))
    assert cfg.allowed_users == frozenset()
    assert cfg.is_user_allowed(1) is False


def test_non_integer_allowed_users_raises():
    with pytest.raises(ConfigError):
        load_config(_base_env(TELEGRAM_ALLOWED_USERS="1,bob"))


def test_invalid_default_mode_raises():
    with pytest.raises(ConfigError):
        load_config(_base_env(DEFAULT_MODE="grok"))


def test_default_mode_normalized():
    cfg = load_config(_base_env(DEFAULT_MODE="CLAUDE"))
    assert cfg.default_mode == "claude"


def test_optional_fields_loaded():
    cfg = load_config(
        _base_env(
            HERMES_PROFILE="work",
            HERMES_TOOLSETS="fs,web",
            CLAUDE_WORKDIR="/tmp/x",
            CLAUDE_MAX_TURNS="3",
            SHELL_ALLOWED_PREFIXES="git status, ls",
        )
    )
    assert cfg.hermes_profile == "work"
    assert cfg.hermes_toolsets == "fs,web"
    assert cfg.claude_workdir == "/tmp/x"
    assert cfg.claude_max_turns == 3
    assert cfg.shell_allowed_prefixes == ("git status", "ls")
    assert cfg.shell_enabled is True


def test_blank_toolsets_and_workdir_become_none():
    cfg = load_config(_base_env(HERMES_TOOLSETS="  ", CLAUDE_WORKDIR=""))
    assert cfg.hermes_toolsets is None
    assert cfg.claude_workdir is None


def test_non_integer_numeric_field_raises():
    with pytest.raises(ConfigError):
        load_config(_base_env(CLAUDE_MAX_TURNS="lots"))


def test_max_output_chars_capped_below_telegram_limit():
    cfg = load_config(_base_env(MAX_OUTPUT_CHARS="999999"))
    assert cfg.max_output_chars <= 4000


def test_token_excluded_from_repr():
    cfg = load_config(_base_env(TELEGRAM_BOT_TOKEN="super-secret-token"))
    assert "super-secret-token" not in repr(cfg)


def test_is_user_allowed():
    cfg = load_config(_base_env(TELEGRAM_ALLOWED_USERS="5,6"))
    assert cfg.is_user_allowed(5) is True
    assert cfg.is_user_allowed(7) is False
    assert cfg.is_user_allowed(None) is False


def test_bot_name_default_and_override():
    assert load_config(_base_env()).bot_name == "YoruAI"
    assert load_config(_base_env(BOT_NAME="Hermes Jr")).bot_name == "Hermes Jr"


def test_windows_disabled_by_default():
    cfg = load_config(_base_env())
    assert cfg.windows_enabled is False
    assert cfg.windows_ssh_host is None
    assert cfg.windows_ssh_port == 22


def test_windows_enabled_needs_host_and_prefixes():
    # host alone is not enough
    cfg = load_config(_base_env(WINDOWS_SSH_HOST="10.0.0.5"))
    assert cfg.windows_enabled is False
    cfg = load_config(
        _base_env(
            WINDOWS_SSH_HOST="10.0.0.5",
            WINDOWS_SSH_USER="owner",
            WINDOWS_ALLOWED_PREFIXES="dir, ipconfig",
            WINDOWS_SSH_PORT="2222",
        )
    )
    assert cfg.windows_enabled is True
    assert cfg.windows_ssh_user == "owner"
    assert cfg.windows_allowed_prefixes == ("dir", "ipconfig")
    assert cfg.windows_ssh_port == 2222


def test_tg_user_disabled_by_default():
    cfg = load_config(_base_env())
    assert cfg.tg_user_enabled is False
    assert cfg.tg_api_id is None
    assert cfg.tg_session == "yoruai_user"


def test_tg_user_enabled_with_credentials():
    cfg = load_config(
        _base_env(
            TELEGRAM_API_ID="123456",
            TELEGRAM_API_HASH="deadbeef",
            TELEGRAM_SESSION="mysession",
        )
    )
    assert cfg.tg_user_enabled is True
    assert cfg.tg_api_id == 123456
    assert cfg.tg_session == "mysession"


def test_tg_api_id_non_integer_raises():
    with pytest.raises(ConfigError):
        load_config(_base_env(TELEGRAM_API_ID="abc"))


def test_api_hash_excluded_from_repr():
    cfg = load_config(_base_env(TELEGRAM_API_HASH="super-secret-hash"))
    assert "super-secret-hash" not in repr(cfg)
