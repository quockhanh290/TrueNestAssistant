from contextlib import closing
import json
import os
import sqlite3

import pytest

import db
from media.listing_photos import (add_entry, delete_entry, legacy_columns, list_entries,
                            normalize_entries, photo_count, set_web_url,
                            telegram_media, web_url)


def test_entry_lifecycle_derives_legacy_columns_and_hashes_to_drop():
    entries = add_entry([], telegram_file_id="tg-1")
    entry_id = entries[0]["id"]
    entries = set_web_url(entries, entry_id, "https://images.example/a.jpg")
    assert legacy_columns(entries) == (["tg-1"], ["https://images.example/a.jpg"])
    remaining, hashes = delete_entry(entries, entry_id)
    assert remaining == []
    assert hashes == {"telegram:tg-1", "https://images.example/a.jpg"}


def test_legacy_pairing_keeps_unpaired_values_and_marks_only_misaligned_pairs():
    entries = list_entries({"photo_file_ids": ["f1", "f2", "f3"],
                            "photo_urls": ["https://x/1", "https://x/3"]})
    assert [(e.get("telegram_file_id"), e.get("web_url"), e.get("legacy_pairing"))
            for e in entries] == [
                ("f1", "https://x/1", True),
                ("f2", "https://x/3", True),
                ("f3", None, None),
            ]


def test_data_url_counts_but_cannot_be_sent_to_telegram():
    entries = normalize_entries([{"id": "data", "telegram_file_id": None,
                                  "web_url": "data:image/jpeg;base64,AA"}])
    assert photo_count(entries) == 1
    assert telegram_media(entries[0]) is None
    assert web_url(entries[0]).startswith("data:")


def test_telegram_media_prioritizes_file_id_then_https_then_safe_local_path(tmp_path, monkeypatch):
    monkeypatch.setenv("PHOTO_DIR", str(tmp_path / "media"))
    assert telegram_media({"telegram_file_id": "tg-file", "web_url": "https://x/a.jpg"}) == "tg-file"
    assert telegram_media({"telegram_file_id": None, "web_url": "https://x/a.jpg"}) == "https://x/a.jpg"
    name = "a" * 32 + ".jpg"
    assert telegram_media({"telegram_file_id": None, "web_url": "/media/" + name}) == str((tmp_path / "media" / name).resolve())
    assert telegram_media({"telegram_file_id": None, "web_url": "/media/../secret.jpg"}) is None


@pytest.mark.real_init_db
def test_db_reader_builds_legacy_entries_until_migration_and_db_writes_derivatives(tmp_path, monkeypatch):
    path = tmp_path / "photosync.sqlite"
    monkeypatch.setenv("BOT_DB_PATH", str(path))
    db.init_db(str(path))
    db.get_or_create_broker(1, "one", path=str(path))
    listing_id = db.create_listing(1, photo_file_ids=["fresh"], path=str(path))
    fresh = db.get_listing(listing_id, path=str(path))
    assert fresh["photos"][0]["telegram_file_id"] == "fresh"
    assert fresh["photo_file_ids"] == ["fresh"]
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE tg_listings SET photos='[]', photo_file_ids=?, photo_urls=? WHERE id=?",
                     (json.dumps(["old-file"]), json.dumps(["https://x/old.jpg"]), listing_id))
    legacy = db.get_listing(listing_id, path=str(path))
    assert [(e["telegram_file_id"], e["web_url"]) for e in legacy["photos"]] == [("old-file", "https://x/old.jpg")]
    db.update_listing(listing_id, path=str(path), photos=[{"id": "p1", "telegram_file_id": None,
                                                            "web_url": "https://x/new.jpg"}])
    updated = db.get_listing(listing_id, path=str(path))
    assert updated["photo_file_ids"] == []
    assert updated["photo_urls"] == ["https://x/new.jpg"]


def test_telegram_storage_key_is_not_saved_or_read_as_a_web_photo(tmp_path, monkeypatch):
    path = tmp_path / "photosync.sqlite"
    monkeypatch.setenv("BOT_DB_PATH", str(path))
    db.init_db(str(path))
    db.get_or_create_broker(1, "one", path=str(path))
    listing_id = db.create_listing(1, path=str(path))
    assert not db.add_photo_url(listing_id, "telegram:legacy-file", path=str(path))
    assert db.get_listing(listing_id, path=str(path))["photo_urls"] == []
    with closing(sqlite3.connect(path)) as conn, conn:
        conn.execute("UPDATE tg_listings SET photos='[]', photo_urls=? WHERE id=?",
                     (json.dumps(["telegram:legacy-file"]), listing_id))
    legacy = db.get_listing(listing_id, path=str(path))
    assert legacy["photo_urls"] == []
    assert legacy["photos"] == []
