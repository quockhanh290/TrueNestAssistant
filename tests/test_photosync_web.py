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
    lid = db.create_listing(BROKER, path=path, status="submitted", parsed={
        "price_vnd": 12_000_000, "primary_phone": "0905123456", "district": "Sơn Trà",
        "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-10-20", "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask"}, photos=[{
        "id": "both", "telegram_file_id": "telegram-file", "web_url": "https://img.example/a.jpg",
    }])

    body, status = api.delete_listing_photo(BROKER, lid, "both")

    assert status == 400
    assert body["reason"] == "required"
    row = db.get_listing(lid, path=path)
    assert len(row["photos"]) == 1
    assert [telegram_media(entry) for entry in row["photos"]] == ["telegram-file"]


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


def test_web_delete_one_of_two_photos_syncs_remaining_photo_to_bot(monkeypatch, tmp_path):
    path = _db(monkeypatch, tmp_path)
    lid = db.create_listing(BROKER, path=path, status="submitted", parsed={
        "price_vnd": 12_000_000, "primary_phone": "0905123456", "district": "Sơn Trà",
        "bedrooms": 2, "bathrooms": 1, "property_type": "apartment", "furnishing": "full",
        "available_from": "2026-10-20", "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask"}, photos=[
        {"id": "one", "telegram_file_id": "tg-one", "web_url": "https://img.example/one.jpg"},
        {"id": "two", "telegram_file_id": "tg-two", "web_url": "https://img.example/two.jpg"},
    ])
    body, status = api.delete_listing_photo(BROKER, lid, "one")
    assert status == 200
    assert [telegram_media(x) for x in db.get_listing(lid, path=path)["photos"]] == ["tg-two"]
