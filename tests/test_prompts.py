# Copyright 2026 Farzaneh Hoseinkhezri
# SPDX-License-Identifier: Apache-2.0
import pytest

from smile_design_studio.prompts import build_prompt

# Expected strings reproduce buildPrompt() in legacy/web/index.tsx exactly.
BOTH = (
    "Simulate a dental procedure on the teeth in this photo to make them look "
    "whitening, as if with porcelain veneers and perfectly aligned and straight, "
    "simulating an orthodontic procedure. The final result should look realistic and "
    "natural. Do not alter any other part of the face or background."
)
VENEERS = (
    "Simulate a dental procedure on the teeth in this photo to make them look "
    "whitening, as if with porcelain veneers. The final result should look realistic and "
    "natural. Do not alter any other part of the face or background."
)
ORTHO = (
    "Simulate a dental procedure on the teeth in this photo to make them look "
    "perfectly aligned and straight, simulating an orthodontic procedure. The final result "
    "should look realistic and natural. Do not alter any other part of the face or background."
)
NONE = (
    "Make the teeth in this photo look professionally improved. "
    "Ensure the rest of the image remains natural and unchanged."
)


@pytest.mark.parametrize(
    "selected, expected",
    [({"ortho", "veneers"}, BOTH), (["ortho", "veneers"], BOTH), (["veneers", "ortho"], BOTH),
     ({"veneers"}, VENEERS), ({"ortho"}, ORTHO), (set(), NONE)],
)
def test_prompt_matches_upstream(selected, expected):
    assert build_prompt(selected) == expected


def test_unknown_procedure_rejected():
    with pytest.raises(ValueError):
        build_prompt({"implants"})
