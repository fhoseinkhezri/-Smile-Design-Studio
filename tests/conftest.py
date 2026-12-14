# Copyright 2026 Farzaneh Hoseinkhezri
# SPDX-License-Identifier: Apache-2.0
"""Shared fixtures. All images are synthetic; no patient data is used."""

from __future__ import annotations

import io
import socket

import pytest
from PIL import Image, ImageDraw


def synthetic_smile(size=(640, 480), tooth_color=(220, 205, 160)) -> Image.Image:
    """Draw a simple cartoon mouth with uneven, off-white teeth."""
    img = Image.new("RGB", size, (236, 196, 170))
    d = ImageDraw.Draw(img)
    w, h = size
    d.ellipse((w * 0.2, h * 0.35, w * 0.8, h * 0.75), fill=(150, 40, 50))
    x = w * 0.27
    for i in range(8):
        jitter = (i % 3 - 1) * 6
        d.rectangle((x, h * 0.42 + jitter, x + w * 0.055, h * 0.55 + jitter), fill=tooth_color, outline=(120, 100, 80))
        x += w * 0.058
    return img


def png_bytes(img: Image.Image) -> bytes:
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def smile() -> Image.Image:
    return synthetic_smile()


@pytest.fixture
def whitened() -> Image.Image:
    return synthetic_smile(tooth_color=(250, 250, 245))


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for var in ("GEMINI_API_KEY", "OPENAI_API_KEY", "SDS_GEMINI_MODEL", "SDS_OPENAI_MODEL",
                "SDS_ALLOW_UI_KEYS", "SDS_DEFAULT_PROVIDER", "SDS_AUTH_USERNAME", "SDS_AUTH_PASSWORD"):
        monkeypatch.delenv(var, raising=False)


@pytest.fixture(autouse=True)
def block_network(monkeypatch):
    """Fail any test that tries to reach a remote host (for example a paid API)."""
    for var in ("HTTPS_PROXY", "HTTP_PROXY", "ALL_PROXY", "https_proxy", "http_proxy", "all_proxy"):
        monkeypatch.delenv(var, raising=False)
    real_connect = socket.socket.connect

    def guarded(sock, address):
        host = address[0] if isinstance(address, tuple) else address
        if host not in ("127.0.0.1", "::1", "localhost"):
            raise RuntimeError(f"Network access is disabled in tests (attempted {host!r})")
        return real_connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", guarded)
