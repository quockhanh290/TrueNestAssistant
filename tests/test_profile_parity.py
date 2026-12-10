"""RP profile and premium parity rules."""
import asyncio
import os
import tempfile
from unittest.mock import AsyncMock, patch

import pytest

from core import config
import db
import db.brokers as brokers
from account import feat_premium
import bot
from core import utils
from parity_helpers import bot_call, snapshot, web_call
from webapp.api_clients_deals import (premium_status_api, request_premium_api,
                                      update_profile_api)


def setup_function():
    global PATH, OLD, OLD_ENV
    PATH = os.path.join(tempfile.mkdtemp(), "profile.sqlite")
    OLD = config.DB_PATH
    OLD_ENV = os.environ.get("BOT_DB_PATH")
    config.DB_PATH = PATH
    os.environ["BOT_DB_PATH"] = PATH
    db.init_db()
    db.get_or_create_broker(71001, "profile", "Old")


def teardown_function():
    config.DB_PATH = OLD
    if OLD_ENV is None:
        os.environ.pop("BOT_DB_PATH", None)
    else:
        os.environ["BOT_DB_PATH"] = OLD_ENV


def test_name_updates_both_columns():
    body, status = update_profile_api(71001, {"display_name": "Khanh"})
    assert (body, status) == ({"ok": True}, 200)
    row = db.get_broker(71001)
    assert row["name"] == row["display_name"] == "Khanh"


def test_bot_profile_counts_match_web_with_deleted_listing_present():
    db.create_listing(71001, status="submitted", parsed={"price_vnd": 10_000_000})
    db.create_listing(71001, status="deleted", parsed={"price_vnd": 11_000_000})
    status, web = web_call("GET", "/api/profile", None, 71001)
    assert status == 200
    assert (web["stats"]["active_listings"], web["stats"]["total_listings"]) == (1, 1)
    score = utils.broker_profile_score(71001)
    assert (score["active_listings"], score["total_listings"]) == (
        web["stats"]["active_listings"], web["stats"]["total_listings"])
    with patch.object(bot, "natural_delay", new=AsyncMock()):
        outbox = asyncio.run(bot_call(bot.show_profile, 71001, callback="menu:profile"))
    text = outbox[-1]["text"]
    assert "1/1 tin" in text


def test_zalo_and_facebook_invalid_are_refused_on_web():
    for fields in ({"zalo": "abc"}, {"facebook": "x" * 201}):
        body, status = update_profile_api(71001, fields)
        assert status == 400
        assert body["error"] == "bad_field"
        assert body["error_vi"]


def test_profile_get_returns_saved_zalo_and_facebook_or_empty_strings():
    db.update_broker(71001, zalo="0905000000", facebook="facebook.com/khanh")
    status, body = web_call("GET", "/api/profile", None, 71001)
    assert status == 200
    assert (body["zalo"], body["facebook"]) == ("0905000000", "facebook.com/khanh")
    db.update_broker(71001, zalo=None, facebook=None)
    status, body = web_call("GET", "/api/profile", None, 71001)
    assert status == 200
    assert (body["zalo"], body["facebook"]) == ("", "")


def test_bot_and_web_profile_refusals_have_identical_field_reason_text_and_no_write():
    for field, value in (("phone", "abc"), ("name", "")):
        before = snapshot(["brokers"])

        async def edit_contact(update, ctx):
            await bot._handle_contact_edit(update, ctx, field, value)

        outbox = asyncio.run(bot_call(edit_contact, 71001, text=value))
        status, body = web_call("PUT", "/api/profile", {"fields": {field: value}}, 71001)
        assert status == 400
        assert outbox[-1]["text"] == body["error_vi"] == brokers.contact_refusal_text(
            body["field"], body["reason"])
        assert snapshot(["brokers"]) == before


def test_mutation_profile_refusal_text_turns_red(monkeypatch):
    monkeypatch.setitem(brokers.CONTACT_REFUSAL_TEXT, ("phone", "bad_phone"), "sai")
    with pytest.raises(AssertionError):
        assert brokers.contact_refusal_text("phone", "bad_phone") == (
            "SĐT này chưa đúng định dạng, bạn kiểm tra lại giúp em nhé? 📱")


def test_max_cannot_request_pro():
    db.set_tier(71001, "max")
    body, status = request_premium_api(71001, "pro")
    assert status == 409
    assert body["error"] == "already_premium"
    assert body["error_vi"] == brokers.premium_request_refusal(71001, "pro")["text_vi"]


def test_bot_and_web_premium_refusal_have_identical_text():
    db.set_tier(71001, "max")
    web, _ = request_premium_api(71001, "pro")
    seen = []
    class Query:
        data = "premium:paid:pro"
        from_user = type("User", (), {"id": 71001})()
        async def answer(self): pass
        async def edit_message_text(self, text, **kwargs): seen.append(text)
    ctx = type("Ctx", (), {"user_data": {}, "bot": type("Bot", (), {})()})()
    asyncio.run(feat_premium.premium_paid_cb(type("Update", (), {"callback_query": Query()})(), ctx))
    assert seen == [web["error_vi"]]


def test_pending_status_uses_tier_requested_and_cards():
    db.create_premium_request(71001, "pro")
    body, status = premium_status_api(71001)
    assert status == 200
    assert body["pending"]["tier_requested"] == "premium"
    assert {card["tier"] for card in body["plans"]} == {"free", "premium"}
    assert all({"tier", "price_vnd", "benefits_vi", "transfer_info"} <= set(card)
               for card in body["plans"])


def test_plan_cards_free_is_unlimited_and_missing_transfer_is_explicit(monkeypatch):
    monkeypatch.setattr(config, "PAYMENT_BANK", "")
    monkeypatch.setattr(config, "PAYMENT_MOMO", "")
    cards = brokers.plan_cards()
    assert cards[0]["benefits_vi"][0] == "Không giới hạn tổng số tin quản lý"
    assert cards[0]["transfer_info"] == "Chưa cài thông tin chuyển khoản"


def test_paying_max_attaches_max_not_pro():
    class Query:
        data = "premium:paid:max"
        from_user = type("User", (), {"id": 71001})()
        async def answer(self): pass
        async def edit_message_text(self, *args, **kwargs): pass
    class Ctx:
        user_data = {}
        bot = type("Bot", (), {})()
    asyncio.run(feat_premium.premium_paid_cb(type("Update", (), {"callback_query": Query()})(), Ctx()))
    assert db.get_pending_premium_request(71001)["tier_requested"] == "premium"


def test_menu_back_buttons_are_dispatched():
    import bot
    from reminders import feat_notify
    from account import feat_referral
    assert feat_notify._prefs_kb(71001).inline_keyboard[-1][0].callback_data == "menu:back"
    assert feat_referral._moi_kb(71001).inline_keyboard[-1][0].callback_data == "menu:back"
    assert 'data == "menu:back"' in open(bot.__file__, encoding="utf-8").read()


def test_profile_get_carries_pilot_summary():   # TRIALPROFILE 10/12
    status, body = web_call("GET", "/api/profile", None, 71001)
    assert status == 200 and isinstance(body.get("pilot"), dict)
