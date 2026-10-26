"""DATALOSS Z12: bytes that are not a JPEG, PNG or WebP image are refused by
POST /api/photos, and nothing is stored.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Source (rule R8): E2E check Z12 (TrueNestE2E docs/e2e-checks/X_Z.md:148-151),
run C:\\tmp\\e2e_run\\latest-report.json: "byte rác khai là image/jpeg phải
400 invalid_image, nhận 201".

Measured on main f030ddc: photos.prepare_photo_bytes (photos.py) opens the
bytes with PIL inside try/except Exception and, when PIL cannot read them,
logs "photo compression failed; storing original" and returns the bytes as
valid, so store_photo_bytes saves garbage as .jpg and the server answers 201.

The other half of Z12 ("error_vi missing in the photo error body") is a wrong
check: the mini app turns the code into a Vietnamese sentence with the
broker's word (webapp/static/v2/ui2.js ERROR_TEXT invalid_image and
photo_store_failed, errorText 503 -> server_error; the picker shows
UI.errorText, pages-forms.js:347-349).  Not in this lane (spec 5).
"""
import io

import pytest

from dl_harness import Harness, count_files



@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _image(fmt):
    from PIL import Image
    buf = io.BytesIO()
    Image.new("RGB", (32, 24), (40, 120, 200)).save(buf, fmt)
    return buf.getvalue()


def _upload(h, raw, ctype):
    return h.web("POST", "/api/photos", raw=raw, ctype=ctype)


@pytest.mark.parametrize("ctype", ["image/jpeg", "image/png", "image/webp"])
def test_garbage_bytes_are_refused(h, ctype):
    raw = b"this is not an image " * 40
    before = count_files(h.photo_dir)
    status, body = _upload(h, raw, ctype)
    assert status == 400, f"garbage declared {ctype}: want 400, got {status} {body}"
    assert isinstance(body, dict) and body.get("error") == "invalid_image"
    assert count_files(h.photo_dir) == before, "garbage bytes were written to the photo store"


def test_truncated_jpeg_is_refused(h):
    raw = _image("JPEG")[:40]
    status, body = _upload(h, raw, "image/jpeg")
    assert status == 400, (status, body)


def test_gif_bytes_declared_as_jpeg_are_refused(h):
    raw = _image("GIF")
    status, body = _upload(h, raw, "image/jpeg")
    assert status == 400, f"a GIF is not an accepted format even when declared jpeg: {status} {body}"


# ----------------------------------------------------------------- controls
# Not xfail: pass on main and must stay green.

@pytest.mark.parametrize("fmt,ctype", [("JPEG", "image/jpeg"), ("PNG", "image/png"), ("WEBP", "image/webp")])
def test_control_real_image_is_stored(h, fmt, ctype):
    status, body = _upload(h, _image(fmt), ctype)
    assert status == 201, (status, body)
    assert body.get("url")
    assert count_files(h.photo_dir) >= 1


def test_control_png_declared_as_jpeg_is_still_accepted(h):
    """A real accepted image under the wrong accepted type is not garbage."""
    status, body = _upload(h, _image("PNG"), "image/jpeg")
    assert status == 201, (status, body)


def test_control_gif_type_is_415(h):
    status, body = _upload(h, _image("GIF"), "image/gif")
    assert status == 415, (status, body)
