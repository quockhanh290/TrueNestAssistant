"""Parity of web and public views with the canonical photo entry list."""
import db
from core import config
from media.listing_photos import list_entries
from webapp import api, share


BROKER = 910042


def _db(monkeypatch, tmp_path):
    path = str(tmp_path / "photosync-web-parity.sqlite")
    monkeypatch.setenv("BOT_DB_PATH", path)
    monkeypatch.setattr(config, "DB_PATH", path)
    db.init_db(path)
    db.get_or_create_broker(BROKER, "parity", path=path)
    return path


def test_api_keeps_canonical_ids_order_and_count_for_every_entry_kind(monkeypatch, tmp_path):
    path = _db(monkeypatch, tmp_path)
    entries = [
        {"id": "web", "telegram_file_id": None, "web_url": "https://img.example/one.jpg"},
        {"id": "telegram", "telegram_file_id": "tg-only", "web_url": None},
        {"id": "mixed", "telegram_file_id": "tg-mixed", "web_url": "https://img.example/two.jpg"},
    ]
    lid = db.create_listing(BROKER, path=path, photos=entries)

    body, status = api.get_listing(BROKER, lid)

    assert status == 200
    assert [p["id"] for p in body["photos"]] == [p["id"] for p in list_entries(db.get_listing(lid, path=path))]
    assert body["photo_count"] == 3


def test_public_share_uses_only_entry_web_urls(monkeypatch, tmp_path):
    path = _db(monkeypatch, tmp_path)
    row = {
        "id": "tg:public", "status": "submitted", "parsed": {"district": "Hải Châu"},
        "photos": [
            {"id": "tg", "telegram_file_id": "tg-only", "web_url": None},
            {"id": "web", "telegram_file_id": None, "web_url": "https://img.example/public.jpg"},
        ],
    }

    facts = share._facts(row, 1)

    assert facts["photos"] == ["https://img.example/public.jpg"]
