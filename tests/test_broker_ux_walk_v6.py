"""V6 muc 3 (Khanh 17/11): can nhap da doi 'da thue' roi 'con trong' ma van thieu thong tin -> ve nhap, khong thanh 'dang trong'."""
import asyncio
from unittest.mock import AsyncMock, patch

import db
from core import config
from db import listing_rules
from listings import feat_listings
from test_flows import MockCallbackQuery, MockChat, MockContext, MockMessage, MockUpdate, MockUser


def _setup(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", str(tmp_path / "walk6.db"))
    db.init_db()
    uid = 7761
    db.get_or_create_broker(uid, "walker6", "Walker6")
    draft = db.create_listing(uid, status="draft", photo_file_ids=["d6"], raw_text="x",
                              parsed={"district": "Hải Châu", "bedrooms": 1.0}, missing_fields=["price_vnd"])
    full = db.create_listing(uid, status="submitted", photo_file_ids=["f6"], raw_text="y",
                             parsed={"district": "Sơn Trà", "ward": "Phước Mỹ", "bedrooms": 1.0, "bathrooms": 1.0,
                                     "area_m2": 40.0, "price_vnd": 9_000_000.0, "furnishing": "full",
                                     "pet_policy": "allowed", "primary_phone": "0911222333", "building_name": "V6X"},
                             missing_fields=[])
    return uid, draft, full


def test_rented_draft_goes_back_to_draft_when_info_missing(tmp_path, monkeypatch):
    uid, draft, _ = _setup(tmp_path, monkeypatch)
    assert listing_rules.change_listing_status(uid, draft, "rented", source="bot")["ok"]
    res = listing_rules.change_listing_status(uid, draft, "submitted", source="bot")
    assert res["kind"] == "missing_info" and not res["ok"], res
    assert db.get_listing(draft)["status"] == "draft"


def test_complete_listing_rented_to_available_still_submitted(tmp_path, monkeypatch):
    uid, _, full = _setup(tmp_path, monkeypatch)
    listing_rules.change_listing_status(uid, full, "rented", source="bot")
    res = listing_rules.change_listing_status(uid, full, "submitted", source="bot")
    assert res["ok"] and db.get_listing(full)["status"] == "submitted", res


def test_bot_button_shows_refusal_and_listing_stays_draft(tmp_path, monkeypatch):
    uid, draft, _ = _setup(tmp_path, monkeypatch)
    listing_rules.change_listing_status(uid, draft, "rented", source="bot")
    outbox, answers = [], []
    q = MockCallbackQuery(outbox, f"setstatus:{draft}:submitted:0:s:a", MockUser(uid),
                          MockMessage(outbox, MockChat(uid), MockUser(uid), text="x"))
    orig = q.answer
    async def spy(*a, **k):
        answers.append((a, k)); return await orig(*a, **k)
    q.answer = spy
    with patch.object(feat_listings, "natural_delay", new=AsyncMock()):
        asyncio.run(feat_listings.set_status_cb(MockUpdate(callback_query=q), MockContext(outbox)))
    assert db.get_listing(draft)["status"] == "draft"
    assert any("thiếu thông tin" in str(a) for a in answers), answers
