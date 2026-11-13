"""Local listing photo storage, serving, backup, and backfill tests."""
import asyncio
from io import BytesIO
import os
from pathlib import Path
import re
import threading
from http.client import HTTPConnection

from PIL import Image

from core import config
import db
from media import photos
from scripts import backup_db, backfill_photos
from webapp import server


def image_bytes():
    image = Image.new("RGB", (16, 16))
    image.putdata([(x * 16, y * 16, (x + y) * 8)
                   for y in range(16) for x in range(16)])
    out = BytesIO()
    image.save(out, "PNG")
    return out.getvalue()


def fake_telegram(monkeypatch, data):
    monkeypatch.setattr(photos, "_get_file_path", lambda *_: "photo.png")
    monkeypatch.setattr(photos, "_download_file", lambda *_: data)


def test_upload_stores_local_file_and_store_callback_uses_media_url(tmp_path, monkeypatch):
    data = image_bytes()
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "photos"))
    monkeypatch.setattr(photos, "R2_ENABLED", False)
    fake_telegram(monkeypatch, data)

    url, dhash, phash = photos.upload_photo_sync("file-id", "fake-token")

    assert re.fullmatch(r"/media/[0-9a-f]{32}\.png", url)
    assert (tmp_path / "photos" / url.rsplit("/", 1)[1]).read_bytes() == data
    assert dhash and phash
    stored = []
    asyncio.run(photos.upload_listing_photos(
        "listing", ["file-id-2"], "fake-token",
        lambda *values: stored.append(values)))
    assert stored[0][1].startswith("/media/")
    assert stored[0][2] and stored[0][3]
    assert photos.is_public_photo_url(stored[0][1])
    assert not photos.is_public_photo_url("telegram:file-id-2")
    monkeypatch.setattr(config, "WEBAPP_URL", "https://photos.example/")
    assert photos.photo_absolute_url(stored[0][1]).startswith(
        "https://photos.example/media/")


def test_media_route_returns_bytes_and_rejects_unsafe_names(tmp_path, monkeypatch):
    data = image_bytes()
    folder = tmp_path / "photos"
    monkeypatch.setenv("PHOTO_DIR", str(folder))
    fake_telegram(monkeypatch, data)
    url, _, _ = photos.upload_photo_sync("file-id", "fake-token")
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    try:
        conn = HTTPConnection("127.0.0.1", srv.server_address[1], timeout=5)
        conn.request("GET", url)
        response = conn.getresponse()
        assert response.status == 200
        assert response.read() == data
        assert response.getheader("Content-Type") == "image/png"
        assert response.getheader("Cache-Control") == "public, max-age=604800"
        for path in ("/media/../broker_bot.db", "/media/a/b.png",
                     "/media/" + "0" * 32 + ".gif",
                     "/media/" + "0" * 32 + ".png"):
            conn.request("GET", path)
            rejected = conn.getresponse()
            assert rejected.status == 404
            rejected.read()
        # A safe-looking filename may still escape through a filesystem
        # symlink.  The resolved-parent check is what blocks this case.
        outside = tmp_path / "outside.png"
        outside.write_bytes(data)
        escaped_name = "f" * 32 + ".png"
        try:
            os.symlink(outside, folder / escaped_name)
        except OSError as exc:
            import pytest
            pytest.skip("symlink creation unavailable: " + str(exc))
        conn.request("GET", "/media/" + escaped_name)
        rejected = conn.getresponse()
        assert rejected.status == 404
        rejected.read()
    finally:
        srv.shutdown()
        srv.server_close()
        thread.join(timeout=5)


def test_save_failure_preserves_hashes(tmp_path, monkeypatch):
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "photos"))
    fake_telegram(monkeypatch, image_bytes())
    monkeypatch.setattr(photos, "R2_ENABLED", False)
    monkeypatch.setattr(photos, "_store_local_photo", lambda *_: None)

    url, dhash, phash = photos.upload_photo_sync("file-id", "fake-token")

    assert url is None
    assert dhash and phash


def test_backup_mirrors_photos_incrementally_and_dry_run_writes_nothing(tmp_path, monkeypatch):
    source = tmp_path / "photos"
    destination = tmp_path / "backups" / "photos"
    monkeypatch.setenv("PHOTO_DIR", str(source))
    source.mkdir()
    first = source / ("a" * 32 + ".jpg")
    first.write_bytes(b"first")

    assert backup_db.mirror_photo_folder(source, destination) == (1, 1)
    assert (destination / first.name).read_bytes() == b"first"
    assert backup_db.mirror_photo_folder(source, destination) == (0, 1)
    second = source / ("b" * 32 + ".webp")
    second.write_bytes(b"second")
    assert backup_db.mirror_photo_folder(source, destination, dry_run=True) == (1, 2)
    assert not (destination / second.name).exists()


def test_backfill_dry_run_is_read_only_and_apply_fills_urls(tmp_path, monkeypatch):
    path = tmp_path / "backfill.db"
    db.init_db(str(path))
    db.get_or_create_broker(77, "test", "Test", path=str(path))
    listing_id = db.create_listing(77, photo_file_ids=["tg-photo"], path=str(path))
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "photos"))
    fake_telegram(monkeypatch, image_bytes())

    assert backfill_photos.backfill(str(path), apply=False, bot_token="fake") == (1, 0)
    assert db.get_listing(listing_id, path=str(path))["photo_urls"] == []
    assert backfill_photos.backfill(str(path), apply=True, bot_token="fake") == (1, 1)
    row = db.get_listing(listing_id, path=str(path))
    assert len(row["photo_urls"]) == 1
    assert row["photo_urls"][0].startswith("/media/")
    assert row["photo_hashes"] or row["photo_phashes"]
