"""Web boundary contracts for canonical listing photo entries."""
import db
import config
import photos
from listing_photos import telegram_media
from webapp import api


BROKER = 910041


def _db(monkeypatch, tmp_path):
    path = str(tmp_path / "photosync-web.sqlite")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db(path)
    db.get_or_create_broker(BROKER, "web", path=path)
    return path


def test_web_delete_entry_removes_bot_media_and_sendable_photo(monkeypatch, tmp_path):
    path = _db(monkeypatch, tmp_path)
    lid = db.create_listing(BROKER, path=path, status="submitted", photos=[{
        "id": "both", "telegram_file_id": "telegram-file", "web_url": "https://img.example/a.jpg",
    }])

    body, status = api.delete_listing_photo(BROKER, lid, "both")

    assert status == 200
    row = db.get_listing(lid, path=path)
    assert row["photos"] == []
    assert [telegram_media(entry) for entry in row["photos"]] == []
    assert body["listing"]["photo_count"] == 0


def test_web_response_has_entries_placeholder_and_entry_based_thumbnails(monkeypatch, tmp_path):
    path = _db(monkeypatch, tmp_path)
    lid = db.create_listing(BROKER, path=path, photos=[
        {"id": "tg", "telegram_file_id": "only-tg", "web_url": None},
        {"id": "web", "telegram_file_id": None, "web_url": "https://img.example/web.jpg"},
    ])

    body, status = api.get_listing(BROKER, lid)

    assert status == 200 and body["photo_count"] == 2
    assert [(p["id"], p["web_url"], p["thumbnail"]) for p in body["photos"]] == [
        ("tg", None, None),
        ("web", "https://img.example/web.jpg", photos.thumb_url("https://img.example/web.jpg")),
    ]
