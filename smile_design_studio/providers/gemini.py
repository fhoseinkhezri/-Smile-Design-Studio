# Derived from Smile Design Studio by manfye (https://github.com/manfye/-Smile-Design-Studio)
# Copyright 2026 Farzaneh Hoseinkhezri (Python/Gradio port and modifications)
# SPDX-License-Identifier: Apache-2.0
"""Google Gemini image editing, ported from ``fixSmile`` in legacy/web/index.tsx."""

from __future__ import annotations

from PIL import Image

from ..imaging import ImageValidationError, from_bytes
from .base import EditRequest, ImageEditProvider, ProviderError


class GeminiProvider(ImageEditProvider):
    name = "gemini"
    label = "Google Gemini"

    def _client(self, timeout: float):
        from google import genai
        from google.genai import types

        return genai.Client(
            api_key=self._api_key.reveal(),
            http_options=types.HttpOptions(timeout=int(timeout * 1000)),
        )

    def edit(self, request: EditRequest) -> Image.Image:
        from google.genai import types

        client = self._client(request.timeout)
        try:
            response = client.models.generate_content(
                model=request.model,
                contents=[
                    types.Part.from_bytes(data=request.image_png, mime_type="image/png"),
                    request.prompt,
                ],
                config=types.GenerateContentConfig(response_modalities=["IMAGE", "TEXT"]),
            )
        except Exception as exc:  # noqa: BLE001 - SDK raises several error types
            raise ProviderError(
                "The Gemini request failed. Check the API key, model name and network connection.",
                detail=type(exc).__name__,
            ) from exc

        for candidate in getattr(response, "candidates", None) or []:
            content = getattr(candidate, "content", None)
            for part in getattr(content, "parts", None) or []:
                inline = getattr(part, "inline_data", None)
                if inline is not None and inline.data:
                    try:
                        return from_bytes(inline.data)
                    except ImageValidationError as exc:
                        raise ProviderError(str(exc)) from exc
        raise ProviderError("No image was returned from the API.")
