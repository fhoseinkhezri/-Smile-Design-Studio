# Copyright 2026 Farzaneh Hoseinkhezri
# SPDX-License-Identifier: Apache-2.0
"""Image normalization helpers shared by all providers."""

from __future__ import annotations

import io
import re

from PIL import Image, ImageOps

MAX_INPUT_BYTES = 20 * 1024 * 1024
MAX_SIDE = 2048
ALLOWED_FORMATS = {"PNG", "JPEG", "WEBP"}


class ImageValidationError(ValueError):
    """Raised when an input image is unsupported or malformed."""


def normalize_image(image: Image.Image) -> Image.Image:
    """Apply EXIF orientation, drop metadata, convert to RGB and cap the size."""
    image = ImageOps.exif_transpose(image)
    if image.mode not in ("RGB", "RGBA"):
        image = image.convert("RGB")
    if image.mode == "RGBA":
        background = Image.new("RGB", image.size, (255, 255, 255))
        background.paste(image, mask=image.split()[3])
        image = background
    if max(image.size) > MAX_SIDE:
        image = image.copy()
        image.thumbnail((MAX_SIDE, MAX_SIDE), Image.LANCZOS)
    # Rebuild from raw pixels so no EXIF, GPS or ICC metadata survives.
    clean = Image.new("RGB", image.size)
    clean.paste(image)
    return clean


def to_png_bytes(image: Image.Image) -> bytes:
    buf = io.BytesIO()
    image.save(buf, format="PNG")
    return buf.getvalue()


def from_bytes(data: bytes) -> Image.Image:
    """Decode bytes returned by a provider and validate the format."""
    if len(data) > MAX_INPUT_BYTES * 2:
        raise ImageValidationError("Returned image is unexpectedly large.")
    try:
        image = Image.open(io.BytesIO(data))
        image.load()
    except Exception as exc:  # noqa: BLE001 - Pillow raises many types
        raise ImageValidationError("Provider returned data that is not a valid image.") from exc
    if image.format not in ALLOWED_FORMATS:
        raise ImageValidationError(f"Unsupported image format: {image.format}")
    return normalize_image(image)


def download_filename(patient_id: str | None) -> str:
    """Mirror upstream naming (``smile-simulation-<id>.png``) with a safe character set."""
    pid = (patient_id or "").strip()
    if not pid:
        return "smile-simulation.png"
    pid = re.sub(r"\s+", "_", pid)
    pid = re.sub(r"[^A-Za-z0-9_.-]", "", pid).strip("._-")[:64]
    return f"smile-simulation-{pid}.png" if pid else "smile-simulation.png"
