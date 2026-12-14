# Derived from Smile Design Studio by manfye (https://github.com/manfye/-Smile-Design-Studio)
# Copyright 2026 Farzaneh Hoseinkhezri (Python/Gradio port and modifications)
# SPDX-License-Identifier: Apache-2.0
"""Prompt construction, ported verbatim from ``buildPrompt`` in legacy/web/index.tsx."""

from __future__ import annotations

from dataclasses import dataclass

LOADING_MESSAGES = (
    "Analyzing smile structure...",
    "Calibrating virtual tools...",
    "Applying aesthetic enhancements...",
    "Finalizing your new smile...",
)


@dataclass(frozen=True)
class Procedure:
    key: str
    title: str
    description: str
    prompt_fragment: str


# Order matters: the upstream prompt lists veneers before orthodontics.
PROCEDURES: tuple[Procedure, ...] = (
    Procedure(
        key="veneers",
        title="Veneer Simulation",
        description="Brighten and perfect tooth shape.",
        prompt_fragment="whitening, as if with porcelain veneers",
    ),
    Procedure(
        key="ortho",
        title="Orthodontic Alignment",
        description="Virtually straighten and align teeth.",
        prompt_fragment="perfectly aligned and straight, simulating an orthodontic procedure",
    ),
)

# UI display order matches upstream (orthodontics first).
UI_ORDER = ("ortho", "veneers")
_BY_KEY = {p.key: p for p in PROCEDURES}


def procedure(key: str) -> Procedure:
    return _BY_KEY[key]


def build_prompt(selected: set[str] | frozenset[str] | list[str]) -> str:
    """Return the edit instruction for the selected procedure keys.

    Output is byte-for-byte identical to the upstream implementation.
    """
    chosen = set(selected)
    unknown = chosen - _BY_KEY.keys()
    if unknown:
        raise ValueError(f"Unknown procedure(s): {sorted(unknown)}")

    parts = [p.prompt_fragment for p in PROCEDURES if p.key in chosen]
    if not parts:
        return (
            "Make the teeth in this photo look professionally improved. "
            "Ensure the rest of the image remains natural and unchanged."
        )
    prompt = f"Simulate a dental procedure on the teeth in this photo to make them look {' and '.join(parts)}."
    prompt += " The final result should look realistic and natural. Do not alter any other part of the face or background."
    return prompt
