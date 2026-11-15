"""Thumbnail generation and R2 thumbnail backfill safeguards."""
from io import BytesIO
import sqlite3

from PIL import Image
import pytest

from media import photos
from scripts import backfill_thumbs


def _image_bytes(size=(840, 420), orientation=None):
    image = Image.new("RGB", size, "red")
    output = BytesIO()
    if orientation:
        exif = Image.Exif()
        exif[274] = orientation
        image.save(output, "JPEG", exif=exif)
    else:
        image.save(output, "JPEG")
    return output.getvalue()


def _r2_url(key="broker/source.jpg"):
    return photos._r2_public_url(key)


def _thumb_db(path, urls):
    conn = sqlite3.connect(path)
    conn.execute("CREATE TABLE tg_listings (id TEXT, photo_urls TEXT)")
    import json
    conn.execute("INSERT INTO tg_listings VALUES (?, ?)", ("tg:1", json.dumps(urls)))
    conn.commit()
    conn.close()


def test_make_thumb_has_width_aspect_orientation_and_no_metadata(tmp_path):
    source = tmp_path / "source.jpg"
    destination = tmp_path / "thumb.jpg"
    source.write_bytes(_image_bytes((840, 420), orientation=6))

    assert photos.make_thumb(source, destination) is None

    with Image.open(destination) as thumb:
        assert thumb.size == (420, 840)  # R10: thumbnail long edge is about 480px.
        assert thumb.format == "JPEG"
        assert not thumb.getexif()


def test_make_thumb_does_nothing_when_pil_is_missing(tmp_path, monkeypatch):
    source = tmp_path / "source.jpg"
    destination = tmp_path / "thumb.jpg"
    source.write_bytes(b"not an image")
    monkeypatch.setattr(photos, "_pil_ok", lambda: False)

    assert photos.make_thumb(source, destination) is None
    assert not destination.exists()


def test_make_thumb_never_upscales_a_narrow_source(tmp_path):
    source = tmp_path / "source.jpg"
    destination = tmp_path / "thumb.jpg"
    source.write_bytes(_image_bytes((120, 60)))

    photos.make_thumb(source, destination)

    with Image.open(destination) as thumb:
        assert thumb.size == (120, 60)


def test_local_photo_save_creates_best_effort_sibling_thumb(tmp_path, monkeypatch):
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "photos"))
    monkeypatch.setattr(photos.uuid, "uuid4",
                        lambda: type("Id", (), {"hex": "a" * 32})())

    url = photos._store_local_photo(_image_bytes(), ".jpg")

    assert url == "/media/" + "a" * 32 + ".jpg"
    thumb = tmp_path / "photos" / ("a" * 32 + ".jpg.thumb.jpg")
    assert thumb.is_file()
    with Image.open(thumb) as image:
        assert image.size == (480, 240)  # R10: list/detail thumbnails use ~480px.


def test_r2_upload_adds_best_effort_thumb_without_breaking_main_upload(
        tmp_path, monkeypatch):
    monkeypatch.setattr(photos, "R2_ENABLED", True)
    monkeypatch.setattr(photos, "_store_local_photo", lambda *_: None)
    monkeypatch.setattr(photos, "_get_file_path", lambda *_: "source.jpg")
    monkeypatch.setattr(photos, "_download_file", lambda *_: _image_bytes())
    monkeypatch.setattr(photos, "compute_dhash", lambda *_: None)
    monkeypatch.setattr(photos, "compute_phash", lambda *_: None)
    uploaded = []

    def fake_put(key, path, **_kwargs):
        uploaded.append(key)
        return not key.endswith(".thumb.jpg")

    monkeypatch.setattr(photos, "_r2_put", fake_put)

    url, _, _ = photos.upload_photo_sync("file-id", "token")

    assert url and url.endswith(".jpg")
    assert len(uploaded) == 2
    assert uploaded[1] == uploaded[0] + ".thumb.jpg"


def test_thumb_url_only_maps_local_and_truenest_r2_urls(monkeypatch):
    monkeypatch.delenv("R2_PUBLIC_BASE", raising=False)
    url = _r2_url("broker/example.png")
    assert photos.thumb_url(url) == _r2_url("broker/example.png.thumb.jpg")
    name = "a" * 32 + ".jpg"
    assert photos.thumb_url("/media/" + name) == "/media/" + name + ".thumb.jpg"
    assert photos.thumb_url("telegram:file-id") is None
    assert photos.thumb_url("https://other.example/broker/example.png") is None
    assert photos.thumb_url("/media/example.jpg") is None


def test_backfill_dry_run_never_downloads_or_writes(tmp_path, monkeypatch, capsys):
    path = tmp_path / "listings.db"
    _thumb_db(path, [_r2_url(), "/media/local.jpg"])
    calls = []
    monkeypatch.setattr(backfill_thumbs, "_download_source",
                        lambda *_: calls.append("download"))
    monkeypatch.setattr(photos, "_r2_put", lambda *_: calls.append("put"))

    assert backfill_thumbs.backfill(str(path), apply=False) == (1, 0)
    assert calls == []
    assert "1 photos would get a thumb" in capsys.readouterr().out


def test_backfill_refuses_legacy_bucket_before_any_work(tmp_path, monkeypatch):
    path = tmp_path / "listings.db"
    _thumb_db(path, [_r2_url()])
    monkeypatch.setenv("R2_BUCKET", photos._LEGACY_R2_BUCKET)

    with pytest.raises(RuntimeError, match="legacy bucket"):
        backfill_thumbs.backfill(str(path), apply=False)


def test_backfill_skips_existing_thumbs_idempotently(tmp_path, monkeypatch):
    path = tmp_path / "listings.db"
    url = _r2_url()
    _thumb_db(path, [url])
    downloaded = []
    uploaded = []
    monkeypatch.setattr(photos, "_r2_exists", lambda key: key.endswith(".thumb.jpg"))
    monkeypatch.setattr(backfill_thumbs, "_download_source",
                        lambda *_: downloaded.append(True))
    monkeypatch.setattr(photos, "_r2_put",
                        lambda key, source: uploaded.append(key) or True)

    assert backfill_thumbs.backfill(str(path), apply=True) == (1, 0)
    assert downloaded == []
    assert uploaded == []


def test_backfill_local_media_dry_run_apply_and_idempotence(tmp_path, monkeypatch):
    path = tmp_path / "listings.db"
    name = "b" * 32 + ".jpg"
    _thumb_db(path, ["/media/" + name])
    folder = tmp_path / "photos"
    folder.mkdir()
    (folder / name).write_bytes(_image_bytes())
    monkeypatch.setenv("PHOTO_DIR", str(folder))

    assert backfill_thumbs.backfill(str(path), apply=False) == (1, 0)
    assert not (folder / (name + ".thumb.jpg")).exists()
    assert backfill_thumbs.backfill(str(path), apply=True) == (1, 1)
    assert (folder / (name + ".thumb.jpg")).is_file()
    assert backfill_thumbs.backfill(str(path), apply=False) == (0, 0)
