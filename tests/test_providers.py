# Copyright 2026 Farzaneh Hoseinkhezri
# SPDX-License-Identifier: Apache-2.0
"""Provider adapters, exercised against stubbed SDK clients (no network)."""

import base64
from types import SimpleNamespace

import pytest

from smile_design_studio.config import SecretKey
from smile_design_studio.providers import EditRequest, ProviderError, get_provider

from .conftest import png_bytes


@pytest.fixture
def request_(smile):
    return EditRequest(image_png=png_bytes(smile), prompt="whiten", model="test-model", timeout=5)


class _GeminiModels:
    def __init__(self, response=None, exc=None):
        self.response, self.exc, self.calls = response, exc, []

    def generate_content(self, **kwargs):
        self.calls.append(kwargs)
        if self.exc:
            raise self.exc
        return self.response


def _gemini(monkeypatch, models):
    provider = get_provider("gemini", SecretKey("g-key"))
    monkeypatch.setattr(provider, "_client", lambda timeout: SimpleNamespace(models=models))
    return provider


def _gemini_response(parts):
    return SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=parts))])


def test_gemini_returns_image(monkeypatch, request_, whitened):
    parts = [SimpleNamespace(inline_data=None, text="ok"),
             SimpleNamespace(inline_data=SimpleNamespace(data=png_bytes(whitened)))]
    models = _GeminiModels(_gemini_response(parts))
    out = _gemini(monkeypatch, models).edit(request_)
    assert out.size == whitened.size
    call = models.calls[0]
    assert call["model"] == "test-model"
    image_part, prompt = call["contents"]
    assert image_part.inline_data.mime_type == "image/png"
    assert prompt == "whiten"
    assert list(call["config"].response_modalities) == ["IMAGE", "TEXT"]


def test_gemini_no_image(monkeypatch, request_):
    models = _GeminiModels(_gemini_response([SimpleNamespace(inline_data=None, text="refused")]))
    with pytest.raises(ProviderError, match="No image"):
        _gemini(monkeypatch, models).edit(request_)


def test_gemini_sdk_error_wrapped(monkeypatch, request_):
    models = _GeminiModels(exc=RuntimeError("401 bad key g-key"))
    with pytest.raises(ProviderError) as info:
        _gemini(monkeypatch, models).edit(request_)
    assert "g-key" not in info.value.public_message


class _OpenAIImages:
    def __init__(self, response=None, exc=None):
        self.response, self.exc, self.calls = response, exc, []

    def edit(self, **kwargs):
        self.calls.append(kwargs)
        if self.exc:
            raise self.exc
        return self.response


def _openai(monkeypatch, images):
    provider = get_provider("openai", SecretKey("o-key"))
    monkeypatch.setattr(provider, "_client", lambda timeout: SimpleNamespace(images=images))
    return provider


def test_openai_returns_image(monkeypatch, request_, whitened):
    b64 = base64.b64encode(png_bytes(whitened)).decode()
    images = _OpenAIImages(SimpleNamespace(data=[SimpleNamespace(b64_json=b64)]))
    out = _openai(monkeypatch, images).edit(request_)
    assert out.size == whitened.size
    call = images.calls[0]
    assert call["model"] == "test-model"
    assert call["prompt"] == "whiten"
    name, data, mime = call["image"]
    assert (name, mime) == ("input.png", "image/png") and data == request_.image_png


def test_openai_empty_response(monkeypatch, request_):
    images = _OpenAIImages(SimpleNamespace(data=[]))
    with pytest.raises(ProviderError, match="No image"):
        _openai(monkeypatch, images).edit(request_)


def test_openai_invalid_payload(monkeypatch, request_):
    images = _OpenAIImages(SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(b"x").decode())]))
    with pytest.raises(ProviderError, match="invalid image"):
        _openai(monkeypatch, images).edit(request_)


def test_real_clients_construct_without_network():
    """Construct the real SDK clients to catch API signature drift."""
    get_provider("gemini", SecretKey("g-key"))._client(5)
    get_provider("openai", SecretKey("o-key"))._client(5)


def test_unknown_provider():
    with pytest.raises(ValueError):
        get_provider("other", SecretKey("k"))


def test_network_is_blocked(request_):
    """A real SDK call must fail fast instead of reaching the provider."""
    with pytest.raises(ProviderError):
        get_provider("openai", SecretKey("sk-test")).edit(request_)
