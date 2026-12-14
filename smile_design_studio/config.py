# Copyright 2026 Farzaneh Hoseinkhezri
# SPDX-License-Identifier: Apache-2.0
"""Runtime configuration and API key handling.

Keys are resolved in this order:

1. A key typed into the UI for the current request (only if
   ``SDS_ALLOW_UI_KEYS`` is enabled). It is used for that request only and is
   never stored, logged or written to disk.
2. Environment variables (``GEMINI_API_KEY`` / ``OPENAI_API_KEY``), which may
   be loaded from a local ``.env`` file excluded from version control.

Keys are wrapped in :class:`SecretKey` so they do not appear in ``repr`` or
log output by accident.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

try:
    from dotenv import load_dotenv
except ImportError:  # pragma: no cover - optional dependency
    load_dotenv = None


class SecretKey:
    """An API key that refuses to render itself."""

    __slots__ = ("_value",)

    def __init__(self, value: str) -> None:
        value = (value or "").strip()
        if not value:
            raise ValueError("Empty API key")
        self._value = value

    def reveal(self) -> str:
        return self._value

    def __repr__(self) -> str:
        return "SecretKey('********')"

    __str__ = __repr__

    def __eq__(self, other: object) -> bool:
        return isinstance(other, SecretKey) and other._value == self._value

    def __hash__(self) -> int:
        return hash(self._value)


def _env_bool(name: str, default: bool) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class ProviderSettings:
    name: str
    label: str
    env_key: str
    env_model: str
    default_model: str

    def model(self) -> str:
        return os.getenv(self.env_model, "").strip() or self.default_model

    def env_secret(self) -> SecretKey | None:
        value = os.getenv(self.env_key, "").strip()
        return SecretKey(value) if value else None


PROVIDERS: dict[str, ProviderSettings] = {
    "gemini": ProviderSettings(
        name="gemini",
        label="Google Gemini",
        env_key="GEMINI_API_KEY",
        env_model="SDS_GEMINI_MODEL",
        default_model="gemini-3.1-flash-image",
    ),
    "openai": ProviderSettings(
        name="openai",
        label="OpenAI",
        env_key="OPENAI_API_KEY",
        env_model="SDS_OPENAI_MODEL",
        default_model="gpt-image-2.5-sunburst",
    ),
}


@dataclass(frozen=True)
class AppConfig:
    host: str = "127.0.0.1"
    port: int = 7860
    allow_ui_keys: bool = True
    default_provider: str = "gemini"
    request_timeout: float = 120.0
    auth: tuple[str, str] | None = field(default=None, repr=False)

    @classmethod
    def from_env(cls, env_file: str | Path | None = ".env") -> "AppConfig":
        if load_dotenv is not None and env_file and Path(env_file).is_file():
            load_dotenv(env_file, override=False)
        default_provider = os.getenv("SDS_DEFAULT_PROVIDER", "gemini").strip().lower()
        if default_provider not in PROVIDERS:
            default_provider = "gemini"
        user, password = os.getenv("SDS_AUTH_USERNAME", ""), os.getenv("SDS_AUTH_PASSWORD", "")
        return cls(
            host=os.getenv("SDS_HOST", "127.0.0.1"),
            port=int(os.getenv("SDS_PORT", "7860")),
            allow_ui_keys=_env_bool("SDS_ALLOW_UI_KEYS", True),
            default_provider=default_provider,
            request_timeout=float(os.getenv("SDS_REQUEST_TIMEOUT", "120")),
            auth=(user, password) if user and password else None,
        )


class MissingAPIKeyError(RuntimeError):
    pass


def resolve_key(provider: str, ui_value: str | None, allow_ui_keys: bool) -> SecretKey:
    settings = PROVIDERS[provider]
    if allow_ui_keys and ui_value and ui_value.strip():
        return SecretKey(ui_value)
    env = settings.env_secret()
    if env is not None:
        return env
    hint = " or enter one in the API key field" if allow_ui_keys else ""
    raise MissingAPIKeyError(f"No {settings.label} API key configured. Set {settings.env_key}{hint}.")


def redact(message: str, *secrets: SecretKey | None) -> str:
    """Remove any secret values from a message before it is displayed or logged."""
    for secret in secrets:
        if secret is not None:
            message = message.replace(secret.reveal(), "********")
    return message
