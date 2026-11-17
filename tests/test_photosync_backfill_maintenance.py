"""Canonical-photo coverage for the three maintenance backfills."""
from contextlib import closing
import json
import sqlite3

import db
from media import photos
from media.listing_photos import add_entry
from scripts import backfill_phash, backfill_photos, backfill_thumbs


def _fixture(path):
    db.init_db(str(path))
    db.get_or_create_broker(1, "one", path=str(path))
    migrated = db.create_listing(
        1, photos=add_entry([], telegram_file_id="migrated-file"), path=str(path))
    legacy = db.create_listing(1, path=str(path))
    with closing(sqlite3.connect(path)) as conn, conn:
        # A fully migrated row may no longer have compatibility arrays.  The
        # maintenance scripts must still find its canonical entry.
        conn.execute("UPDATE tg_listings SET photo_file_ids='[]', photo_urls='[]' WHERE id=?",
                     (migrated,))
        conn.execute("UPDATE tg_listings SET photos='[]', photo_file_ids=?, photo_urls='[]' WHERE id=?",
                     (json.dumps(["legacy-file"]), legacy))
    return migrated, legacy


def _bytes(path):
    return path.read_bytes()


@__import__("pytest").mark.real_init_db
def test_photo_backfill_reads_migrated_and_legacy_entries_and_is_idempotent(
        tmp_path, monkeypatch):
    path = tmp_path / "photos.sqlite"
    migrated, legacy = _fixture(path)
    calls = []

    def fake_upload(file_id, _token):
        calls.append(file_id)
        return "https://img.example/" + file_id + ".jpg", "d-" + file_id, "p-" + file_id

    monkeypatch.setattr(backfill_photos.photos, "upload_photo_sync", fake_upload)
    before = _bytes(path)
    assert backfill_photos.backfill(str(path), apply=False, bot_token="fake") == (2, 0)
    assert _bytes(path) == before
    assert calls == []

    assert backfill_photos.backfill(str(path), apply=True, bot_token="fake") == (2, 2)
    assert set(calls) == {"legacy-file", "migrated-file"}
    for listing_id, file_id in ((migrated, "migrated-file"), (legacy, "legacy-file")):
        row = db.get_listing(listing_id, path=str(path))
        entry = next(item for item in row["photos"] if item["telegram_file_id"] == file_id)
        assert entry["web_url"] == "https://img.example/" + file_id + ".jpg"
        assert row["photo_hashes"][entry["web_url"]] == "d-" + file_id
        assert row["photo_phashes"][entry["web_url"]] == "p-" + file_id

    after = _bytes(path)
    assert backfill_photos.backfill(str(path), apply=True, bot_token="fake") == (0, 0)
    assert _bytes(path) == after


def test_thumbnail_backfill_reads_canonical_and_legacy_web_entries_without_db_writes(
        tmp_path, monkeypatch):
    path = tmp_path / "thumbs.sqlite"
    migrated, legacy = _fixture(path)
    url1 = photos._r2_public_url("broker/migrated.jpg")
    url2 = photos._r2_public_url("broker/legacy.jpg")
    db.update_listing(migrated, path=str(path), photos=add_entry([], web_url=url1))
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE tg_listings SET photo_file_ids='[]', photo_urls='[]' WHERE id=?",
                     (migrated,))
        conn.execute("UPDATE tg_listings SET photos='[]', photo_file_ids='[]', photo_urls=? WHERE id=?",
                     (json.dumps([url2]), legacy))
    made, uploaded, existing = [], [], set()
    monkeypatch.setattr(backfill_thumbs, "_download_source",
                        lambda _url, destination: open(destination, "wb").write(b"source"))
    monkeypatch.setattr(photos, "make_thumb",
                        lambda _source, destination: (made.append(destination), open(destination, "wb").write(b"thumb")))
    monkeypatch.setattr(photos, "_r2_exists", lambda key: key in existing)
    monkeypatch.setattr(photos, "_r2_put",
                        lambda key, _path: (uploaded.append(key), existing.add(key), True)[2])

    before = _bytes(path)
    assert backfill_thumbs.backfill(str(path), apply=False) == (2, 0)
    assert _bytes(path) == before
    assert made == uploaded == []
    assert backfill_thumbs.backfill(str(path), apply=True) == (2, 2)
    assert len(made) == len(uploaded) == 2
    assert backfill_thumbs.backfill(str(path), apply=True) == (2, 0)
    # Thumbnail generation never mutates listing rows.
    assert db.get_listing(migrated, path=str(path))["photos"][0]["web_url"] == url1


def test_phash_backfill_uses_entry_web_urls_and_dry_run_is_byte_identical(
        tmp_path, monkeypatch):
    path = tmp_path / "hashes.sqlite"
    migrated, legacy = _fixture(path)
    url1 = "https://img.example/migrated.jpg"
    url2 = "https://img.example/legacy.jpg"
    db.update_listing(migrated, path=str(path), photos=add_entry([], web_url=url1))
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE tg_listings SET photo_file_ids='[]', photo_urls='[]' WHERE id=?",
                     (migrated,))
        conn.execute("UPDATE tg_listings SET photos='[]', photo_file_ids='[]', photo_urls=? WHERE id=?",
                     (json.dumps([url2]), legacy))
    downloads = []
    monkeypatch.setattr(backfill_phash, "_download",
                        lambda url: downloads.append(url) or b"image")
    monkeypatch.setattr(backfill_phash, "compute_phash", lambda _path: "perceptual")

    before = _bytes(path)
    assert backfill_phash.backfill(str(path), apply=False) == (2, 2, 0)
    assert _bytes(path) == before
    assert downloads == []
    assert backfill_phash.backfill(str(path), apply=True) == (2, 2, 0)
    # created_at is time.time(): two listings made back to back can tie on a coarse Windows clock, so the order of
    # the two downloads is not a contract; the set is.
    assert sorted(downloads) == sorted([url1, url2]) and len(downloads) == 2
    assert db.get_listing(migrated, path=str(path))["photo_phashes"] == {url1: "perceptual"}
    assert db.get_listing(legacy, path=str(path))["photo_phashes"] == {url2: "perceptual"}
    after = _bytes(path)
    assert backfill_phash.backfill(str(path), apply=True) == (0, 0, 0)
    assert _bytes(path) == after
