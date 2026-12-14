# Copyright 2026 Farzaneh Hoseinkhezri
# SPDX-License-Identifier: Apache-2.0
"""Provider registry."""

from __future__ import annotations

from ..config import SecretKey
from .base import EditRequest, ImageEditProvider, ProviderError
from .gemini import GeminiProvider
from .openai_provider import OpenAIProvider

REGISTRY: dict[str, type[ImageEditProvider]] = {
    GeminiProvider.name: GeminiProvider,
    OpenAIProvider.name: OpenAIProvider,
}


def get_provider(name: str, api_key: SecretKey) -> ImageEditProvider:
    try:
        cls = REGISTRY[name]
    except KeyError as exc:
        raise ValueError(f"Unknown provider: {name}") from exc
    return cls(api_key)


__all__ = ["EditRequest", "ImageEditProvider", "ProviderError", "REGISTRY", "get_provider"]
