# Derived from Smile Design Studio by manfye (https://github.com/manfye/-Smile-Design-Studio)
# Copyright 2026 Farzaneh Hoseinkhezri (Python/Gradio port and modifications)
# SPDX-License-Identifier: Apache-2.0
"""UI-independent simulation workflow."""

from __future__ import annotations

import logging
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Iterable

from PIL import Image

from .config import PROVIDERS, AppConfig, MissingAPIKeyError, redact, resolve_key
from .imaging import download_filename, normalize_image, to_png_bytes
from .prompts import build_prompt
from .providers import EditRequest, ProviderError, get_provider

log = logging.getLogger(__name__)

GENERIC_ERROR = "Sorry, the simulation could not be completed. Please try again."


class SimulationError(RuntimeError):
    """Raised with a message that is safe to display."""


@dataclass
class SimulationResult:
    before: Image.Image
    after: Image.Image
    download_path: Path
    provider_label: str
    model: str


ProviderFactory = Callable[[str, object], object]


def run_simulation(
    image: Image.Image | None,
    procedures: Iterable[str],
    provider: str,
    *,
    config: AppConfig,
    ui_api_key: str | None = None,
    model_override: str | None = None,
    patient_id: str | None = None,
    provider_factory: ProviderFactory = get_provider,
) -> SimulationResult:
    if image is None:
        raise SimulationError("Please capture or upload a photo first.")
    selected = set(procedures or [])
    if not selected:
        raise SimulationError("Select at least one procedure to simulate.")
    if provider not in PROVIDERS:
        raise SimulationError("Unknown provider selected.")

    settings = PROVIDERS[provider]
    model = (model_override or "").strip() or settings.model()

    try:
        key = resolve_key(provider, ui_api_key, config.allow_ui_keys)
    except MissingAPIKeyError as exc:
        raise SimulationError(str(exc)) from exc

    before = normalize_image(image)
    request = EditRequest(
        image_png=to_png_bytes(before),
        prompt=build_prompt(selected),
        model=model,
        timeout=config.request_timeout,
    )

    started = time.monotonic()
    try:
        after = provider_factory(provider, key).edit(request)
    except ProviderError as exc:
        log.warning("Provider %s failed (%s)", provider, exc.detail or "no detail")
        raise SimulationError(redact(f"{GENERIC_ERROR} {exc.public_message}", key)) from None
    except Exception as exc:  # noqa: BLE001
        log.warning("Provider %s raised %s", provider, type(exc).__name__)
        raise SimulationError(GENERIC_ERROR) from None
    log.info("Provider %s completed in %.1fs", provider, time.monotonic() - started)

    out_dir = Path(tempfile.mkdtemp(prefix="sds-"))
    path = out_dir / download_filename(patient_id)
    after.save(path, format="PNG")
    return SimulationResult(before=before, after=after, download_path=path, provider_label=settings.label, model=model)
