# Copyright 2026 Farzaneh Hoseinkhezri
# SPDX-License-Identifier: Apache-2.0
import io

import pytest
from PIL import Image

from smile_design_studio.imaging import (
    MAX_SIDE, ImageValidationError, download_filename, from_bytes, normalize_image, to_png_bytes,
)


def test_exif_and_metadata_removed(smile):
    exif = Image.Exif()
    exif[0x010E] = "Synthetic test description"  # ImageDescription
    exif[0x0112] = 6  # Orientation: rotate 90 degrees
    buf = io.BytesIO()
    smile.save(buf, format="JPEG", exif=exif)
    src = Image.open(io.BytesIO(buf.getvalue()))
    out = normalize_image(src)
    assert out.size == (smile.height, smile.width)  # orientation applied
    reloaded = Image.open(io.BytesIO(to_png_bytes(out)))
    assert not reloaded.getexif()
    assert "exif" not in reloaded.info and "icc_profile" not in reloaded.info


def test_rgba_flattened_and_resized():
    img = Image.new("RGBA", (4000, 1000), (10, 20, 30, 0))
    out = normalize_image(img)
    assert out.mode == "RGB"
    assert max(out.size) == MAX_SIDE
    assert out.getpixel((0, 0)) == (255, 255, 255)


def test_from_bytes_rejects_garbage():
    with pytest.raises(ImageValidationError):
        from_bytes(b"not an image")


def test_from_bytes_accepts_png(smile):
    assert from_bytes(to_png_bytes(smile)).size == smile.size


@pytest.mark.parametrize(
    "pid, expected",
    [
        (None, "smile-simulation.png"),
        ("", "smile-simulation.png"),
        ("Jane Doe", "smile-simulation-Jane_Doe.png"),
        ("  A  B ", "smile-simulation-A_B.png"),
        ("../../etc/passwd", "smile-simulation-etcpasswd.png"),
        ("<>", "smile-simulation.png"),
    ],
)
def test_download_filename(pid, expected):
    assert download_filename(pid) == expected
