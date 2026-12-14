# Copyright 2026 Farzaneh Hoseinkhezri
# SPDX-License-Identifier: Apache-2.0
from smile_design_studio.app import build_app
from smile_design_studio.config import AppConfig


def _labels(demo):
    return {getattr(b, "label", None) for b in demo.blocks.values()} - {None}


def test_app_builds_with_key_field():
    demo = build_app(AppConfig())
    labels = _labels(demo)
    assert "Patient Name / ID (Optional)" in labels
    assert "Select Procedures to Simulate" in labels
    assert "Provider" in labels
    assert "API key for this session (optional)" in labels


def test_events_not_exposed_as_api():
    demo = build_app(AppConfig())
    info = demo.get_api_info()
    assert not info.get("named_endpoints") and not info.get("unnamed_endpoints")
