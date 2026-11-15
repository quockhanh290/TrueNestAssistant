"""Behavioural regressions for strict amenity/highlight list handling."""
import asyncio
import os
import tempfile
from unittest.mock import AsyncMock, patch

from core import config
import db
import db.listing_rules as rules
from intake import feat_intake
from listings import feat_write
from webapp import api


def _fields(**extra):
    value = {"price_vnd": 12_000_000, "district": "Sơn Trà",
             "primary_phone": "0900000001",
             "photo_urls": ["/media/" + "a" * 32 + ".jpg"]}
    value.update({"bedrooms": 2, "bathrooms": 1, "property_type": "apartment",
                  "furnishing": "full", "available_from": __import__("datetime").date.today().isoformat(),
                  "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask"})
    value.update(extra)
    return value


def _db():
    path = os.path.join(tempfile.mkdtemp(), "amenity-rules.sqlite")
    old_path, config.DB_PATH = config.DB_PATH, path
    db.init_db()
    broker = 991001
    db.get_or_create_broker(broker, "amenity-rules", "Amenity Rules")
    return old_path, broker


def test_web_create_refuses_long_amenity_and_saves_nothing():
    old_path, broker = _db()
    try:
        try:
            api.create_listing(broker, {"fields": _fields(amenities=["x" * 41])})
        except db.FieldError as exc:
            assert (exc.field, exc.reason) == ("amenities", "bad_text")
            assert exc.fields == [{"field": "amenities", "reason": "bad_text"}]
        else:
            raise AssertionError("invalid amenity was accepted")
        assert db.count_broker_listings(broker) == 0
    finally:
        config.DB_PATH = old_path


def test_web_create_refuses_more_than_twenty_highlights_and_saves_nothing():
    old_path, broker = _db()
    try:
        with __import__("pytest").raises(db.FieldError) as caught:
            api.create_listing(broker, {"fields": _fields(
                highlights=[f"Điểm {i}" for i in range(21)])})
        assert (caught.value.field, caught.value.reason) == ("highlights", "out_of_range")
        assert db.count_broker_listings(broker) == 0
    finally:
        config.DB_PATH = old_path


def test_duplicates_merge_silently_on_web_create_and_edit():
    old_path, broker = _db()
    try:
        body, status = api.create_listing(broker, {"fields": _fields(
            amenities=[" Hồ bơi ", "hồ bơi", "", "Phòng gym"] )})
        assert status == 201
        listing_id = body["id"]
        assert db.get_listing(listing_id)["parsed"]["amenities"] == ["Hồ bơi", "Phòng gym"]
        result = rules.edit_listing_field(
            broker, listing_id, "amenities", [" Phòng gym", "phòng GYM", ""], source="webapp")
        assert result["ok"]
        assert db.get_listing(listing_id)["parsed"]["amenities"] == ["Phòng gym"]
    finally:
        config.DB_PATH = old_path


class _Bot:
    def __init__(self):
        self.messages = []

    async def send_message(self, chat_id, text, **kwargs):
        self.messages.append(text)

    async def send_chat_action(self, *args, **kwargs):
        return None


class _Ctx:
    def __init__(self):
        self.bot = _Bot()
        self.user_data = {}


def test_bot_intake_rejects_long_highlight_and_keeps_listing_unsaved():
    old_path, broker = _db()
    try:
        ctx = _Ctx()
        parsed = {"fields": {"highlights": ["x" * 41]}, "missing": []}
        buf = {"chat_id": broker, "texts": ["raw"], "photos": ["photo-1"]}
        with patch.object(feat_intake.listing_parser, "parse_listing", return_value=parsed), \
             patch.object(feat_intake.random, "uniform", return_value=0), \
             patch.object(feat_intake, "maybe_send_hint_to_chat", new_callable=AsyncMock):
            asyncio.run(feat_intake._process_buffer(broker, buf, ctx))
        assert any("40" in message for message in ctx.bot.messages)
        assert db.count_broker_listings(broker) == 0
    finally:
        config.DB_PATH = old_path


def test_post_generation_skips_legacy_non_text_amenity():
    listing = {"status": "submitted", "parsed": {
        "amenities": ["Hồ bơi", 17], "district": "Sơn Trà",
    }}
    result = feat_write.generate_post(listing, "vi")
    assert isinstance(result, str)
    assert "Hồ bơi" in result
