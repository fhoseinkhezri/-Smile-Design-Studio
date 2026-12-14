# Derived from Smile Design Studio by manfye (https://github.com/manfye/-Smile-Design-Studio)
# Copyright 2026 Farzaneh Hoseinkhezri (Python/Gradio port and modifications)
# SPDX-License-Identifier: Apache-2.0
"""Gradio user interface."""

from __future__ import annotations

import argparse
import html
import itertools
import logging
import os
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeout

# Disable Gradio usage analytics before Gradio is imported.
os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import gradio as gr  # noqa: E402

from . import __version__  # noqa: E402
from .config import PROVIDERS, AppConfig  # noqa: E402
from .prompts import LOADING_MESSAGES, UI_ORDER, procedure  # noqa: E402
from .service import GENERIC_ERROR, SimulationError, run_simulation  # noqa: E402

CSS = """
#sds-header { text-align: center; }
#sds-header h1 { margin-bottom: 0; }
#sds-footer { text-align: center; opacity: 0.7; font-size: 0.9em; }
.sds-error { color: #b42318; font-weight: 600; }
"""

PROCEDURE_CHOICES = [
    (f"{procedure(k).title} - {procedure(k).description}", k) for k in UI_ORDER
]
# Event handlers are UI-only; they are not published as a programmatic API.
PRIVATE = "private"

PROVIDER_CHOICES = [(s.label, name) for name, s in PROVIDERS.items()]


def _footer(provider: str) -> str:
    return f"<div id='sds-footer'>Powered by {PROVIDERS[provider].label}</div>"


def build_app(config: AppConfig | None = None, *, provider_factory=None) -> gr.Blocks:
    config = config or AppConfig.from_env()
    extra = {"provider_factory": provider_factory} if provider_factory else {}

    with gr.Blocks(title="Smile Design Studio", analytics_enabled=False, delete_cache=(1800, 3600)) as demo:
        gr.HTML(
            "<div id='sds-header'><h1>Smile Design Studio</h1>"
            "<p>A Visual Consultation Tool for Dental Professionals</p></div>"
        )

        with gr.Column(visible=True) as input_view:
            gr.Markdown("### Step 1: Capture Patient Photo")
            patient_id = gr.Textbox(label="Patient Name / ID (Optional)", placeholder="e.g., Jane Doe")
            photo = gr.Image(
                label="Patient photo",
                sources=["upload", "webcam"],
                type="pil",
                image_mode="RGB",
                format="png",
                webcam_options=gr.WebcamOptions(mirror=True, constraints={"video": {"facingMode": "user"}}),
                height=420,
            )
            gr.Markdown("Position the patient's smile in the center of the frame.")

            gr.Markdown("### Step 2: Configure Simulation")
            procedures = gr.CheckboxGroup(
                label="Select Procedures to Simulate",
                choices=PROCEDURE_CHOICES,
                value=list(UI_ORDER),
            )
            with gr.Accordion("AI provider", open=False):
                provider = gr.Dropdown(
                    label="Provider", choices=PROVIDER_CHOICES, value=config.default_provider
                )
                model = gr.Textbox(
                    label="Model (leave blank for the configured default)",
                    placeholder=PROVIDERS[config.default_provider].model(),
                )
                api_key = gr.Textbox(
                    label="API key for this session (optional)",
                    type="password",
                    placeholder="Uses the server's environment key when blank",
                    visible=config.allow_ui_keys,
                    info="Used only for the current request. It is not saved or logged.",
                )
            with gr.Row():
                retake_btn = gr.Button("Retake", variant="secondary")
                run_btn = gr.Button("Run Simulation", variant="primary", interactive=False)
            error_box = gr.HTML(visible=False)

        with gr.Column(visible=False) as result_view:
            gr.Markdown("### Simulation Complete")
            patient_banner = gr.Markdown()
            gr.Markdown("Drag the slider to reveal the potential outcome.")
            slider = gr.ImageSlider(label="Before / After", type="pil", interactive=False, max_height=600)
            with gr.Row():
                new_btn = gr.Button("New Simulation", variant="primary")
                download_btn = gr.DownloadButton("Download Result", variant="secondary")

        footer = gr.HTML(_footer(config.default_provider))

        # Event handlers ---------------------------------------------------
        def toggle_run(img, procs):
            return gr.update(interactive=img is not None and bool(procs))

        photo.change(toggle_run, [photo, procedures], run_btn, api_visibility=PRIVATE)
        procedures.change(toggle_run, [photo, procedures], run_btn, api_visibility=PRIVATE)

        def on_provider(name):
            return gr.update(placeholder=PROVIDERS[name].model(), value=""), _footer(name)

        provider.change(on_provider, provider, [model, footer], api_visibility=PRIVATE)

        def on_retake():
            return None, gr.update(visible=False)

        retake_btn.click(on_retake, None, [photo, error_box], api_visibility=PRIVATE)

        def on_run(img, procs, prov, mdl, key, pid, progress=gr.Progress()):
            messages = itertools.cycle(LOADING_MESSAGES)
            with ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(
                    run_simulation, img, procs, prov,
                    config=config, ui_api_key=key, model_override=mdl, patient_id=pid, **extra,
                )
                while True:
                    progress(None, desc=f"Generating Simulation - {next(messages)}")
                    try:
                        result = future.result(timeout=2)
                        break
                    except FutureTimeout:
                        continue
                    except Exception as exc:  # noqa: BLE001
                        message = str(exc) if isinstance(exc, SimulationError) else GENERIC_ERROR
                        return (
                            gr.update(visible=True), gr.update(visible=False),
                            gr.update(visible=True, value=f"<p class='sds-error'>{html.escape(message)}</p>"),
                            gr.update(), gr.update(), gr.update(),
                        )
            banner = f"Simulation for: **{pid.strip()}**" if pid and pid.strip() else ""
            return (
                gr.update(visible=False), gr.update(visible=True), gr.update(visible=False),
                banner, (result.before, result.after), gr.update(value=str(result.download_path)),
            )

        run_btn.click(
            on_run,
            [photo, procedures, provider, model, api_key, patient_id],
            [input_view, result_view, error_box, patient_banner, slider, download_btn],
            concurrency_limit=4,
            api_visibility=PRIVATE,
        )

        def on_new():
            return (
                gr.update(visible=True), gr.update(visible=False), "", None,
                list(UI_ORDER), gr.update(visible=False), None, gr.update(value=None), "",
            )

        new_btn.click(
            on_new, None,
            [input_view, result_view, patient_id, photo, procedures, error_box, slider, download_btn, api_key],
            api_visibility=PRIVATE,
        )

    return demo


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Smile Design Studio")
    parser.add_argument("--host", help="Interface to bind (default 127.0.0.1)")
    parser.add_argument("--port", type=int, help="Port (default 7860)")
    parser.add_argument("--version", action="version", version=__version__)
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    config = AppConfig.from_env()
    host = args.host or config.host
    if host not in ("127.0.0.1", "localhost") and config.auth is None:
        logging.warning("Binding to %s without SDS_AUTH_USERNAME/SDS_AUTH_PASSWORD set.", host)

    build_app(config).queue(default_concurrency_limit=4).launch(
        server_name=host,
        server_port=args.port or config.port,
        share=False,
        auth=config.auth,
        show_error=False,
        css=CSS,
        footer_links=[],
    )


if __name__ == "__main__":
    main()
