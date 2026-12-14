# Copyright 2026 Farzaneh Hoseinkhezri
# SPDX-License-Identifier: Apache-2.0
"""Provider interface for image-editing backends."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass

from PIL import Image

from ..config import SecretKey


class ProviderError(RuntimeError):
    """A provider call failed. ``public_message`` is safe to show to users."""

    def __init__(self, public_message: str, *, detail: str | None = None) -> None:
        super().__init__(public_message)
        self.public_message = public_message
        self.detail = detail


@dataclass(frozen=True)
class EditRequest:
    image_png: bytes
    prompt: str
    model: str
    timeout: float = 120.0


class ImageEditProvider(ABC):
    name: str
    label: str

    def __init__(self, api_key: SecretKey) -> None:
        self._api_key = api_key

    @abstractmethod
    def edit(self, request: EditRequest) -> Image.Image:
        """Return the edited image or raise :class:`ProviderError`."""
