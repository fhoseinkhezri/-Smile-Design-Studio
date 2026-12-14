# Differences from upstream

Upstream: [manfye/-Smile-Design-Studio](https://github.com/manfye/-Smile-Design-Studio),
commit `1e923cc` (tagged `upstream-typescript-final` in this repository).

## Preserved

| Area | Upstream (TypeScript/React) | This project (Python/Gradio) |
|---|---|---|
| Workflow | Capture → configure → before/after | Same three steps |
| Photo input | Webcam (mirrored, front camera) or PNG/JPEG upload | Same; WebP also accepted |
| Patient name/ID | Optional; shown on result; used in file name | Same |
| Procedures | Orthodontic alignment, veneer simulation (both on by default; Run disabled when none selected) | Same |
| Prompt text | `buildPrompt()` | Byte-identical output (verified by tests) |
| Gemini call | `generateContent` with image + text, `responseModalities: [IMAGE, TEXT]` | Same request shape via `google-genai` |
| Loading messages | Four rotating status messages | Same messages in the progress indicator |
| Result | Draggable before/after slider, download, new simulation | Same (`gr.ImageSlider`, download button) |
| Error text | "Sorry, the simulation could not be completed. Please try again." | Same, plus a short reason |

## Changed

| Area | Change | Reason |
|---|---|---|
| Stack | React 19 + Vite → Python 3.10+ + Gradio 6 | Requested port |
| Gemini model | `gemini-2.5-flash-image-preview` → `gemini-3.1-flash-image` (configurable) | The preview model was shut down on January 15, 2026 |
| API key handling | Key injected into the browser bundle at build time (`process.env.API_KEY` via Vite `define`) | Keys stay on the server; see README |
| Image MIME type | Uploaded JPEGs were sent labeled as `image/png` | Images are decoded and re-encoded as PNG |
| Image metadata | Sent as captured | EXIF/GPS/ICC metadata stripped; orientation applied; long side capped at 2048 px |
| Download file name | Whitespace replaced with `_` | Also restricted to `[A-Za-z0-9_.-]`, max 64 characters |
| Footer | "Powered by Gemini AI" | Names the selected provider |
| Layout | Separate screens for steps 1 and 2 | Steps 1 and 2 on one screen; "Retake" clears the photo |

## Added

- OpenAI provider using the Images API `images.edit` endpoint (default model
  `gpt-image-2.5-sunburst`, configurable)
- Provider selector and per-request model override in the UI
- Optional per-session API key field (can be disabled)
- Optional HTTP basic authentication; localhost-only binding by default
- Request timeouts and provider-specific error messages
- Automated test suite using synthetic images
- `LICENSE` (Apache-2.0 full text) and `NOTICE`

## Removed

- Node.js toolchain at the repository root (`package.json`, Vite and TypeScript
  configuration). These files remain unmodified in `legacy/web/`.
- AI Studio project metadata at the root (`metadata.json`, retained in `legacy/web/`).

## Licensing note

The upstream repository has no `LICENSE` file; its source file `index.tsx` carries the
header `SPDX-License-Identifier: Apache-2.0` with no copyright line. This project relies
on that declaration, includes the full Apache-2.0 text, keeps the original files and
history intact, and records modifications in this document and in `NOTICE`.
