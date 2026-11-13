"""Lane B policy rules must consume canonical listing photo entries."""
from pathlib import Path

from broker_clients import feat_match
from media import photo_rules
from listings import write_core
from core.utils import _confirm_summary


ROOT = Path(__file__).resolve().parents[1]
POLICY_FILES = (
    "media/photo_rules.py", "db/listing_rules.py", "db/matching.py",
    "db/send_rules.py", "listings/write_core.py", "broker_clients/feat_match.py", "core/utils.py",
)


def _listing(*, telegram=None, web=None):
    return {
        "id": "tg:photo-rule", "status": "submitted",
        "photos": [{"id": "p1", "telegram_file_id": telegram, "web_url": web}],
        "parsed": {"price_vnd": 12_000_000, "district": "Hai Chau", "bedrooms": 2},
    }


def test_policy_sources_do_not_read_legacy_photo_columns():
    for relative in POLICY_FILES:
        source = (ROOT / relative).read_text(encoding="utf-8")
        assert "photo_file_ids" not in source, relative
        assert "photo_urls" not in source, relative


def test_web_only_photo_is_counted_sent_and_summarised():
    listing = _listing(web="https://images.example/photo.jpg")
    assert photo_rules.photo_count(listing) == 1
    assert photo_rules.can_save(listing) == (True, None)
    assert photo_rules.sendable("submitted", listing)
    assert photo_rules.photo_badge("submitted", listing) is None
    text, _ = _confirm_summary(listing)
    assert "📸 Ảnh: 1 ảnh" in text


def test_web_only_photo_gets_the_existing_three_photo_match_bonus():
    client = {"bedrooms": 2, "budget_min": 10_000_000,
              "budget_max": 15_000_000, "district": "Hai Chau"}
    telegram = _listing(telegram="tg-file")
    web = _listing(web="https://images.example/photo.jpg")
    no_photo = _listing()
    for item in (telegram, web):
        item["photos"] = [
            {**item["photos"][0], "id": f"p{index}"}
            for index in range(1, 4)
        ]
    assert feat_match.score_match(web, client) == feat_match.score_match(telegram, client)
    assert feat_match.score_match(web, client) > feat_match.score_match(no_photo, client)


def test_attach_photos_adds_canonical_entries(monkeypatch):
    listing = _listing(telegram="old")
    seen = {}
    monkeypatch.setattr(write_core.gate, "usable_listing", lambda *_: listing)
    monkeypatch.setattr(write_core.db, "update_listing",
                        lambda _id, **fields: seen.update(fields))

    result = write_core.attach_photos(7, listing["id"], ["new"], source="bot")

    assert result["kind"] == "appended"
    assert [entry["telegram_file_id"] for entry in seen["photos"]] == ["old", "new"]
