"""Cloudflare R2 configuration guards for TrueNest listing photos."""
import logging
from pathlib import Path

from media import photos


PUBLIC_BASE = "https://pub-78af535002834bdab20a530e0a35cf9d.r2.dev"


def _prepare_r2_upload(tmp_path, monkeypatch):
    image = tmp_path / "photo.jpg"
    image.write_bytes(b"jpeg-bytes")
    token_file = tmp_path / "r2-token"
    token_file.write_text("test-r2-token\n", encoding="utf-8")
    monkeypatch.setenv("R2_ACCOUNT_ID", "a" * 32)
    monkeypatch.setenv("R2_TOKEN_FILE", str(token_file))
    monkeypatch.delenv("R2_BUCKET", raising=False)
    monkeypatch.delenv("R2_PUBLIC_BASE", raising=False)
    return image


def test_photos_source_has_no_legacy_bucket_or_hard_coded_account():
    """Red before: photos.py hard-coded rental-images and its account ID."""
    source = Path(photos.__file__).read_text(encoding="utf-8")
    assert "rental-images" not in source
    assert not __import__("re").search(r'R2_ACCOUNT\s*=\s*["\'][0-9a-fA-F]+', source)


def test_default_bucket_is_truenest_images(monkeypatch):
    """Red before: the module default selected the legacy bucket."""
    monkeypatch.delenv("R2_BUCKET", raising=False)
    assert photos._r2_bucket() == "truenest-images"


def test_legacy_bucket_is_refused_without_request(tmp_path, monkeypatch, caplog):
    """Red before: the legacy bucket was accepted and passed to cf.py."""
    image = _prepare_r2_upload(tmp_path, monkeypatch)
    monkeypatch.setenv("R2_BUCKET", "rental-images")
    calls = []
    monkeypatch.setattr(photos.urllib.request, "urlopen",
                        lambda *args, **kwargs: calls.append((args, kwargs)))

    with caplog.at_level(logging.WARNING, logger=photos.__name__):
        assert not photos._r2_put("broker/photo.jpg", str(image))

    assert calls == []
    assert "legacy bucket" in caplog.text


def test_successful_upload_uses_put_bearer_and_truenest_public_url(
        tmp_path, monkeypatch, caplog):
    """Red before: upload used a subprocess instead of an HTTPS PUT."""
    image = _prepare_r2_upload(tmp_path, monkeypatch)
    seen = {}

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def read(self):
            return b""

    def fake_urlopen(request, timeout):
        seen["request"] = request
        seen["timeout"] = timeout
        return Response()

    monkeypatch.setattr(photos.urllib.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(photos, "R2_ENABLED", True)
    monkeypatch.setattr(photos, "_get_file_path", lambda *_: "photo.jpg")
    monkeypatch.setattr(photos, "_download_file", lambda *_: b"jpeg-bytes")
    monkeypatch.setattr(photos, "_store_local_photo", lambda *_: None)
    monkeypatch.setattr(photos, "compute_dhash", lambda *_: None)
    monkeypatch.setattr(photos, "compute_phash", lambda *_: None)
    monkeypatch.setattr(photos.uuid, "uuid4",
                        lambda: type("Id", (), {"hex": "b" * 32})())
    with caplog.at_level(logging.WARNING, logger=photos.__name__):
        url, _, _ = photos.upload_photo_sync("file-id", "fake-token")

    request = seen["request"]
    assert request.get_method() == "PUT"
    assert request.full_url == (
        "https://api.cloudflare.com/client/v4/accounts/" + "a" * 32 +
        "/r2/buckets/truenest-images/objects/broker/" + "b" * 32 + ".jpg")
    assert request.get_header("Authorization") == "Bearer test-r2-token"
    assert request.get_header("Content-type") == "image/jpeg"
    assert request.data == b"jpeg-bytes"
    assert seen["timeout"] > 0
    assert url == PUBLIC_BASE + "/broker/" + "b" * 32 + ".jpg"
    assert "test-r2-token" not in caplog.text


def test_start_script_loads_account_file_and_gitignores_it():
    """Red before: startup neither loaded nor ignored r2_account.txt."""
    root = Path(photos.__file__).parent.parent
    start_script = (root / "start-all.ps1").read_text(encoding="utf-8")
    gitignore = (root / ".gitignore").read_text(encoding="utf-8")
    assert 'Join-Path $PSScriptRoot "r2_account.txt"' in start_script
    assert "$env:R2_ACCOUNT_ID = $r2AccountId" in start_script
    assert "r2_account.txt" in gitignore.splitlines()
