# Copyright 2026 Farzaneh Hoseinkhezri
# SPDX-License-Identifier: Apache-2.0
import pytest
from PIL import Image

from smile_design_studio.config import AppConfig
from smile_design_studio.prompts import build_prompt
from smile_design_studio.providers import ProviderError
from smile_design_studio.service import SimulationError, run_simulation

CFG = AppConfig()


class FakeProvider:
    def __init__(self, result=None, exc=None):
        self.result, self.exc, self.requests, self.keys = result, exc, [], []

    def factory(self, name, key):
        self.keys.append((name, key))
        return self

    def edit(self, request):
        self.requests.append(request)
        if self.exc:
            raise self.exc
        return self.result


@pytest.mark.parametrize("provider", ["gemini", "openai"])
def test_end_to_end(provider, smile, whitened):
    fake = FakeProvider(result=whitened)
    res = run_simulation(smile, ["ortho", "veneers"], provider, config=CFG,
                         ui_api_key="k", patient_id="Test 01", provider_factory=fake.factory)
    req = fake.requests[0]
    assert req.prompt == build_prompt({"ortho", "veneers"})
    assert req.image_png.startswith(b"\x89PNG")
    assert res.download_path.name == "smile-simulation-Test_01.png"
    assert Image.open(res.download_path).size == whitened.size
    assert fake.keys[0][0] == provider


def test_model_override(smile, whitened):
    fake = FakeProvider(result=whitened)
    run_simulation(smile, ["ortho"], "openai", config=CFG, ui_api_key="k",
                   model_override="my-model", provider_factory=fake.factory)
    assert fake.requests[0].model == "my-model"


def test_requires_image_and_procedure(smile):
    with pytest.raises(SimulationError, match="photo"):
        run_simulation(None, ["ortho"], "gemini", config=CFG, ui_api_key="k")
    with pytest.raises(SimulationError, match="procedure"):
        run_simulation(smile, [], "gemini", config=CFG, ui_api_key="k")


def test_missing_key(smile):
    with pytest.raises(SimulationError, match="GEMINI_API_KEY"):
        run_simulation(smile, ["ortho"], "gemini", config=CFG)


def test_provider_error_is_redacted(smile):
    secret = "sk-very-secret-value"
    fake = FakeProvider(exc=ProviderError(f"rejected {secret}"))
    with pytest.raises(SimulationError) as info:
        run_simulation(smile, ["ortho"], "openai", config=CFG, ui_api_key=secret,
                       provider_factory=fake.factory)
    assert secret not in str(info.value)
    assert str(info.value).startswith("Sorry, the simulation could not be completed.")


def test_unexpected_error_is_generic(smile, caplog):
    fake = FakeProvider(exc=KeyError("sk-leak"))
    with pytest.raises(SimulationError) as info:
        run_simulation(smile, ["ortho"], "gemini", config=CFG, ui_api_key="sk-leak",
                       provider_factory=fake.factory)
    assert "sk-leak" not in str(info.value)
    assert "sk-leak" not in caplog.text
