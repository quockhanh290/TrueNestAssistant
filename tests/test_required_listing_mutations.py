"""Mutation checks for the shared required-listing gate.

Each test removes one real rule entry in-process and then runs the behaviour
assertion that must fail.  This protects the tests from becoming green while
the shared rule is accidentally bypassed.
"""
import asyncio
import datetime as dt
import os
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from core import config
import db
import db.listing_rules as rules
from intake import feat_intake
from listings import feat_listings
from listings import write_core
from intake import parser
from webapp import api


def _complete_parsed_for_outbox():
    return {**_values(), "availability_note": "available"}


def test_handoff_web_save_writes_one_outbox_row_and_normal_web_save_writes_none():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 992803; db.get_or_create_broker(uid, "outbox", "Outbox")
        db.pop_unsent_notifications()
        handoff = db.create_listing(uid, raw_text="handoff", parsed=_complete_parsed_for_outbox(),
                                    photo_file_ids=["p"], status="draft")
        db.update_listing(handoff, private_note="[bot_handoff_pending]")
        _, status = api.update_listing(uid, handoff, {"price_vnd": 12000001})
        assert status == 200
        rows = db.pop_unsent_notifications()
        assert [row["ntype"] for row in rows].count("web_draft_saved") == 1
        for row in rows:
            db.mark_notification_sent(row["id"])
        normal = db.create_listing(uid, raw_text="normal", parsed=_complete_parsed_for_outbox(),
                                   photo_file_ids=["p"], status="draft")
        api.update_listing(uid, normal, {"price_vnd": 12000002})
        assert not any(row["ntype"] == "web_draft_saved"
                       for row in db.pop_unsent_notifications())


def test_web_draft_saved_handler_clears_waiting_and_dispatches_next_draft():
    sent = []
    state = {"awaiting": {"listing_id": "tg:one"}, "confirming_queue": []}
    class Bot:
        async def send_message(self, chat_id, text, **kwargs):
            sent.append((chat_id, text))
    ctx = SimpleNamespace(application=SimpleNamespace(user_data={77: state}),
                           user_data=state, bot=Bot())
    asyncio.run(feat_intake.handle_web_draft_saved(
        ctx, {"broker_id": 77, "listing_id": "tg:one"}))
    assert "awaiting" not in state
    assert any("mini app" in text for _, text in sent)


def test_web_draft_saved_outbox_dispatches_the_real_bot_handler():
    from broker_clients import feat_match
    sent = []
    state = {"awaiting": {"listing_id": "tg:one"}, "confirming_queue": []}
    class Bot:
        async def send_message(self, chat_id, text, **kwargs):
            sent.append(text)
    ctx = SimpleNamespace(application=SimpleNamespace(user_data={78: state}),
                           user_data=state, bot=Bot())
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); db.get_or_create_broker(78, "dispatch", "Dispatch")
        db.queue_notification("web_draft_saved", payload={"broker_id": 78, "listing_id": "tg:one"})
        asyncio.run(feat_match.process_outbox_notifications(ctx))
    assert "awaiting" not in state
    assert any("mini app" in text for text in sent)


def _values():
    return {
        "price_vnd": 12000000, "primary_phone": "0905123456",
        "district": "Son Tra", "bedrooms": 2, "bathrooms": 1,
        "property_type": "apartment", "furnishing": "full",
        "available_from": rules.vntime.today().isoformat(),
        "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask",
    }


def _web_required_behaviour(field):
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db()
        uid = 992801
        db.get_or_create_broker(uid, "mutation", "Mutation")
        fields = _values()
        if field == "photos":
            # Isolate the shared listing rule from the upload endpoint rule.
            with patch.object(api.photo_rules, "can_save", return_value=(True, None)):
                result, status = api.create_listing(uid, {"fields": fields})
            assert result["status"] != "submitted", "photos bá»‹ bá» khá»i shared rule nhÆ°ng tin váº«n Ä‘Æ°á»£c Ä‘Äƒng"
            return
        fields.pop(field)
        try:
            api.create_listing(uid, {"fields": {**fields, "photo_urls": ["/media/" + "a" * 32 + ".jpg"]}})
        except db.FieldError as error:
            assert error.field == field
            return
        raise AssertionError(f"web khÃ´ng tá»« chá»‘i trÆ°á»ng báº¯t buá»™c {field}")


@pytest.mark.parametrize("field", rules.REQUIRED_LISTING_FIELDS)
def test_web_gate_mutation_dropping_each_required_field_goes_red(monkeypatch, field):
    original = tuple(rules.REQUIRED_LISTING_FIELDS)
    monkeypatch.setattr(rules, "REQUIRED_LISTING_FIELDS",
                        tuple(item for item in original if item != field))
    with pytest.raises(AssertionError):
        _web_required_behaviour(field)


class _Message:
    def __init__(self, sink): self.sink = sink
    async def reply_text(self, text, reply_markup=None, **kwargs):
        self.sink.append((text, reply_markup))


class _Bot:
    def __init__(self, sink): self.sink = sink
    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        self.sink.append((text, reply_markup))
        return SimpleNamespace(message_id=len(self.sink))
    async def send_chat_action(self, *args, **kwargs): return None


def test_after_saved_soft_prompt_new_post_creates_new_draft_not_fee_value():
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 992802; db.get_or_create_broker(uid, "paste", "Paste")
        lid = db.create_listing(uid, parsed=_values(), photo_file_ids=["p"])
        sent = []
        ctx = SimpleNamespace(user_data={}, bot=_Bot(sent))
        update = SimpleNamespace(effective_user=SimpleNamespace(id=uid),
                                 effective_chat=SimpleNamespace(id=uid),
                                 message=_Message(sent))
        with patch("listings.feat_write._maybe_write_post_finish", new=AsyncMock(return_value=False)), \
             patch.object(feat_intake.asyncio, "sleep", new=AsyncMock()):
            asyncio.run(feat_intake._try_final_submit(update, ctx, uid, lid, uid, "anh", False))
        before = {row["id"] for row in db.list_broker_listings(uid)}
        asyncio.run(feat_intake._handle_answer(
            update, ctx, ctx.user_data["awaiting"], "cáº£m Æ¡n em"))
        after = db.list_broker_listings(uid)
        new_rows = [row for row in after if row["id"] not in before]
        assert not new_rows
        assert not (db.get_listing(lid)["parsed"] or {}).get("electricity_price")


def test_mutation_typed_date_to_today_goes_red_through_real_answer_handler(monkeypatch):
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")), \
         patch.object(rules.vntime, "today", return_value=dt.date(2031, 10, 21)):
        db.init_db(); uid = 992804; db.get_or_create_broker(uid, "date", "Date")
        values = _values(); values.pop("available_from")
        lid = db.create_listing(uid, parsed=values, photo_file_ids=["p"], status="pending_info")
        ctx = SimpleNamespace(user_data={}, bot=_Bot([]))
        update = SimpleNamespace(effective_user=SimpleNamespace(id=uid), effective_chat=SimpleNamespace(id=uid), message=_Message([]))
        monkeypatch.setattr(feat_intake.listing_rules, "normalize_available_from", lambda value: rules.vntime.today().isoformat())
        with pytest.raises(AssertionError):
            asyncio.run(feat_intake._handle_answer(update, ctx,
                {"listing_id": lid, "field": "available_from", "remaining": []}, "15/11"))
            assert db.get_listing(lid)["parsed"]["available_from"] == "2031-11-15"


def test_mutation_unaccented_fraction_match_goes_red(monkeypatch):
    original = parser._strip_accents
    monkeypatch.setattr(parser, "_strip_accents",
                        lambda value: original(value) + " trong" if "2/3" in value else original(value))
    with pytest.raises(AssertionError):
        assert parser.parse_availability("trong 2/3 phòng")[0] is None


def test_mutation_disabling_year_lease_rule_goes_red(monkeypatch):
    original = parser._strip_accents
    monkeypatch.setattr(parser, "_strip_accents",
                        lambda value: original(value).replace("hop dong", "noi that"))
    with pytest.raises(AssertionError):
        value = parser.parse_deposit_lease("hợp đồng 1 năm").get("min_lease_months")
        assert value is not None and value[0] == 12


def test_mutation_missing_intake_marker_goes_red_through_real_keyboard(monkeypatch):
    original = feat_intake.InlineKeyboardButton
    def without_marker(*args, **kwargs):
        if kwargs.get("callback_data"):
            kwargs["callback_data"] = kwargs["callback_data"].replace(":i", "")
        return original(*args, **kwargs)
    monkeypatch.setattr(feat_intake, "InlineKeyboardButton", without_marker)
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 992805; db.get_or_create_broker(uid, "marker", "Marker")
        lid = db.create_listing(uid, parsed=_values(), photo_file_ids=["p"], status="draft")
        button = feat_intake._missing_keyboard(lid, "deposit_months").inline_keyboard[0][0]
        query = SimpleNamespace(data=button.callback_data, from_user=SimpleNamespace(id=uid),
                                answer=AsyncMock(), edit_message_text=AsyncMock())
        with pytest.raises(AssertionError):
            asyncio.run(feat_listings.edit_value_cb(SimpleNamespace(callback_query=query), SimpleNamespace(user_data={})))
            assert db.get_listing(lid)["parsed"]["deposit_months"] == 1


@pytest.mark.parametrize("status", ("active", "draft"))
def test_mutation_removing_saved_or_restarted_intake_guard_goes_red(monkeypatch, status):
    monkeypatch.setattr(feat_listings, "_intake_button_refusal",
                        lambda listing, active_listing_id: None)
    with tempfile.TemporaryDirectory() as td, patch.object(config, "DB_PATH", os.path.join(td, "x.sqlite")):
        db.init_db(); uid = 992806; db.get_or_create_broker(uid, "guard", "Guard")
        lid = db.create_listing(uid, parsed=_values(), photo_file_ids=["p"], status=status)
        button = feat_intake._missing_keyboard(lid, "deposit_months").inline_keyboard[0][0]
        query = SimpleNamespace(data=button.callback_data, from_user=SimpleNamespace(id=uid),
                                answer=AsyncMock(), edit_message_text=AsyncMock())
        with pytest.raises(AssertionError):
            asyncio.run(feat_listings.edit_value_cb(
                SimpleNamespace(callback_query=query), SimpleNamespace(user_data={})))
            assert db.get_listing(lid)["parsed"]["deposit_months"] == 1
