# Smile Design Studio (Python / Gradio)

[![Tests](https://github.com/fhoseinkhezri/Smile-Design-Studio-Python/actions/workflows/tests.yml/badge.svg)](https://github.com/fhoseinkhezri/Smile-Design-Studio-Python/actions/workflows/tests.yml)

A visual consultation tool for dental professionals. Capture or upload a photo of a
smile, choose the procedures to simulate (orthodontic alignment and/or veneers), and
compare the original and simulated result with a before/after slider.

This repository is a Python port of [Smile Design Studio](https://github.com/manfye/-Smile-Design-Studio)
by **manfye**. It keeps the original workflow and Google Gemini integration and adds
OpenAI's image-editing API as a selectable alternative provider. The original
TypeScript/React implementation is kept unmodified in [`legacy/web/`](legacy/web/) and in
the Git history (upstream commit `1e923cc`).

> **Clinical use notice.** Simulations are illustrative only and are not a treatment
> plan or a guarantee of outcome. Photos are sent to the selected third-party AI
> provider. Do not use identifiable patient images unless your deployment, provider
> agreements (including any Business Associate Agreement) and patient consent meet
> HIPAA and other applicable requirements.

## Features

- Three-step workflow: capture or upload photo → select procedures → before/after comparison
- Webcam capture (mirrored, front camera preferred) or upload of PNG/JPEG/WebP files
- Optional patient name/ID shown on the result and used in the download file name
- Provider selection: **Google Gemini** (default, as upstream) or **OpenAI**
- Configurable model per provider
- Secure API key handling (environment/`.env`, optional per-session key that is never stored)
- Metadata stripping (EXIF, GPS, ICC) before images leave the machine
- Prompts identical to the upstream application

## Requirements

- Python 3.11 or newer
- An API key for at least one provider:
  - Gemini: [Google AI Studio](https://aistudio.google.com/apikey)
  - OpenAI: [platform.openai.com](https://platform.openai.com/api-keys) (GPT Image models may require organization verification)

## Installation

```bash
git clone https://github.com/fhoseinkhezri/Smile-Design-Studio-Python.git
cd Smile-Design-Studio-Python
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt    # or: pip install -e .
cp .env.example .env               # then add your key(s)
```

## Running

```bash
python app.py                      # or: python -m smile_design_studio, or: smile-design-studio
```

Open <http://127.0.0.1:7860>. By default the server listens only on the local machine.

## Configuration

All settings are environment variables; they can be placed in a `.env` file in the
project root (see [`.env.example`](.env.example)).

| Variable | Default | Purpose |
|---|---|---|
| `GEMINI_API_KEY` | – | Gemini API key |
| `OPENAI_API_KEY` | – | OpenAI API key |
| `SDS_DEFAULT_PROVIDER` | `gemini` | Provider preselected in the UI (`gemini` or `openai`) |
| `SDS_GEMINI_MODEL` | `gemini-3.1-flash-image` | Gemini image model |
| `SDS_OPENAI_MODEL` | `gpt-image-2.5-sunburst` | OpenAI image-editing model |
| `SDS_ALLOW_UI_KEYS` | `true` | Show the per-session API key field |
| `SDS_HOST` / `SDS_PORT` | `127.0.0.1` / `7860` | Bind address and port |
| `SDS_REQUEST_TIMEOUT` | `120` | Provider request timeout in seconds |
| `SDS_AUTH_USERNAME` / `SDS_AUTH_PASSWORD` | – | Enable login for the web UI |

Provider model catalogs change frequently. If a model is retired, set the
corresponding `SDS_*_MODEL` variable or enter a model name in the **AI provider**
panel; no code change is needed.

## API key security

- Keys are read from environment variables or a local `.env` file, which is excluded
  by `.gitignore`. Never commit keys.
- A key entered in the UI is used for that single request only. It is not saved to
  disk, not kept in session state and not written to logs.
- Keys are wrapped in a type that masks its value in `repr`, string formatting and logs,
  and any key text is removed from error messages before display.
- For shared deployments, set `SDS_ALLOW_UI_KEYS=false`, keep keys in the server
  environment or a secrets manager, enable `SDS_AUTH_USERNAME`/`SDS_AUTH_PASSWORD`,
  and serve behind HTTPS.
- Gradio usage analytics and public share links are disabled, and UI event handlers are
  not published as a programmatic API.

## Testing

```bash
pip install -r requirements-dev.txt
pytest
```

The test suite uses only synthetic, programmatically drawn images and stubbed provider
clients and blocks outbound network connections, so it needs no API keys and cannot
make paid API calls. The same suite runs in GitHub Actions on every push and pull
request (`.github/workflows/tests.yml`). It covers prompt parity with the
upstream code, key handling and redaction, image normalization, both provider adapters
and the end-to-end workflow.

## Project layout

```
app.py                        Entry point
smile_design_studio/
  app.py                      Gradio interface
  service.py                  UI-independent simulation workflow
  prompts.py                  Procedure definitions and prompt builder
  config.py                   Settings and API key handling
  imaging.py                  Image normalization and file naming
  providers/                  Gemini and OpenAI adapters
tests/                        Automated tests (synthetic images only)
legacy/web/                   Original TypeScript/React application
docs/DIFFERENCES.md           Changes relative to upstream
```

## Differences from upstream

See [docs/DIFFERENCES.md](docs/DIFFERENCES.md).

## License and attribution

Licensed under the [Apache License 2.0](LICENSE). This project is derived from
[Smile Design Studio](https://github.com/manfye/-Smile-Design-Studio) by manfye, whose
source is marked `SPDX-License-Identifier: Apache-2.0`. See [NOTICE](NOTICE) for
attribution details. Google Gemini and OpenAI are trademarks of their respective
owners; this project is not affiliated with or endorsed by them.
