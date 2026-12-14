# Copyright 2026 Farzaneh Hoseinkhezri
# SPDX-License-Identifier: Apache-2.0
import logging

import pytest

from smile_design_studio.config import (
    PROVIDERS, AppConfig, MissingAPIKeyError, SecretKey, redact, resolve_key,
)

FAKE = "sk-test-0000000000000000"


def test_secret_never_renders(caplog):
    key = SecretKey(FAKE)
    assert FAKE not in repr(key) and FAKE not in str(key) and FAKE not in f"{key}"
    with caplog.at_level(logging.INFO):
        logging.getLogger("t").info("key=%s", key)
    assert FAKE not in caplog.text
    assert key.reveal() == FAKE


def test_empty_secret_rejected():
    with pytest.raises(ValueError):
        SecretKey("   ")


def test_env_key_used(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", FAKE)
    assert resolve_key("openai", None, True).reveal() == FAKE


def test_ui_key_overrides_env(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "env-key")
    assert resolve_key("gemini", " ui-key ", True).reveal() == "ui-key"


def test_ui_key_ignored_when_disabled(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "env-key")
    assert resolve_key("gemini", "ui-key", False).reveal() == "env-key"


def test_missing_key_message_names_variable_not_value():
    with pytest.raises(MissingAPIKeyError, match="GEMINI_API_KEY"):
        resolve_key("gemini", "", True)


def test_redact():
    key = SecretKey(FAKE)
    assert redact(f"bad key {FAKE}!", key) == "bad key ********!"


def test_model_override(monkeypatch):
    assert PROVIDERS["openai"].model() == PROVIDERS["openai"].default_model
    monkeypatch.setenv("SDS_OPENAI_MODEL", "custom-model")
    assert PROVIDERS["openai"].model() == "custom-model"


def test_config_from_env(monkeypatch, tmp_path):
    env = tmp_path / ".env"
    env.write_text("SDS_DEFAULT_PROVIDER=openai\nSDS_ALLOW_UI_KEYS=false\n")
    monkeypatch.delenv("SDS_HOST", raising=False)
    cfg = AppConfig.from_env(env)
    assert cfg.default_provider == "openai"
    assert cfg.allow_ui_keys is False
    assert cfg.host == "127.0.0.1"
    assert cfg.auth is None
