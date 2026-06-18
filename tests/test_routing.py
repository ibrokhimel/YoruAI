"""ModeStore behavior and connector dispatch."""
import pytest

from bot.connectors import claude as claude_connector
from bot.connectors import hermes as hermes_connector
from bot.routing import ModeStore, connector_for, is_valid_mode


def test_is_valid_mode():
    assert is_valid_mode("hermes") is True
    assert is_valid_mode("claude") is True
    assert is_valid_mode("shell") is False
    assert is_valid_mode("") is False


def test_mode_store_default():
    store = ModeStore("hermes")
    assert store.get(1) == "hermes"
    assert store.get(999) == "hermes"


def test_mode_store_default_claude():
    store = ModeStore("claude")
    assert store.get(1) == "claude"


def test_mode_store_set_and_get():
    store = ModeStore("hermes")
    store.set(1, "claude")
    assert store.get(1) == "claude"
    # other users still default
    assert store.get(2) == "hermes"


def test_mode_store_per_user_isolation():
    store = ModeStore("hermes")
    store.set(1, "claude")
    store.set(2, "hermes")
    assert store.get(1) == "claude"
    assert store.get(2) == "hermes"


def test_mode_store_rejects_invalid():
    store = ModeStore("hermes")
    with pytest.raises(ValueError):
        store.set(1, "shell")


def test_connector_for_returns_expected_callables():
    assert connector_for("hermes") is hermes_connector.run
    assert connector_for("claude") is claude_connector.run


def test_connector_for_unknown_raises():
    with pytest.raises(ValueError):
        connector_for("nope")
