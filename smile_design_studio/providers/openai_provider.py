# Copyright 2026 Farzaneh Hoseinkhezri
# SPDX-License-Identifier: Apache-2.0
"""OpenAI Images API (``images.edit``) provider."""

from __future__ import annotations

import base64

from PIL import Image

from ..imaging import ImageValidationError, from_bytes
from .base import EditRequest, ImageEditProvider, ProviderError


class OpenAIProvider(ImageEditProvider):
    name = "openai"
    label = "OpenAI"

    def _client(self, timeout: float):
        from openai import OpenAI

        return OpenAI(api_key=self._api_key.reveal(), timeout=timeout, max_retries=1)

    def edit(self, request: EditRequest) -> Image.Image:
        client = self._client(request.timeout)
        try:
            response = client.images.edit(
                model=request.model,
                image=("input.png", request.image_png, "image/png"),
                prompt=request.prompt,
                size="auto",
                output_format="png",
                n=1,
            )
        except Exception as exc:  # noqa: BLE001 - SDK raises several error types
            raise ProviderError(
                "The OpenAI request failed. Check the API key, model name, organization "
                "verification status and network connection.",
                detail=type(exc).__name__,
            ) from exc

        data = getattr(response, "data", None) or []
        if not data or not getattr(data[0], "b64_json", None):
            raise ProviderError("No image was returned from the API.")
        try:
            return from_bytes(base64.b64decode(data[0].b64_json))
        except (ValueError, ImageValidationError) as exc:
            raise ProviderError("The API returned an invalid image.") from exc
