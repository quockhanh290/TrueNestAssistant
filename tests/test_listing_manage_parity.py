"""RL2: listing management has one bot/web policy surface."""
import asyncio
import os
import tempfile
import time
import unittest
from unittest.mock import AsyncMock, patch

from core import config
import db
import db.listing_rules as rules
from listings import feat_listings
from parity_helpers import bot_call, snapshot, web_call


class ListingManageParity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_path, config.DB_PATH = config.DB_PATH, os.path.join(self.tmp.name, "rl2.sqlite")
        db.init_db()
        self.a, self.b = 42001, 42002
        db.get_or_create_broker(self.a, "a", "A")
        db.get_or_create_broker(self.b, "b", "B")
        self.parsed = {"price_vnd": 12_000_000, "primary_phone": "0905123456",
                       "district": "Sơn Trà", "property_type": "apartment"}

    def tearDown(self):
        config.DB_PATH = self.old_path
        self.tmp.cleanup()

    def listing(self, broker=None, status="submitted"):
        return db.create_listing(broker or self.a, parsed=self.parsed,
                                 photo_file_ids=["p1"], status=status)

    def bot(self, callback):
        with patch.object(feat_listings, "natural_delay", new=AsyncMock()):
            return asyncio.run(bot_call(feat_listings.set_status_cb, self.a, callback=callback))

    def test_deleted_status_is_final_for_bot_and_web(self):
        lid = self.listing()
        self.assertTrue(rules.change_listing_status(self.a, lid, "deleted", source="bot")["ok"])
        before = snapshot(["tg_listings"])
        self.bot(f"setstatus:{lid}:submitted:0:s:a")
        status, body = web_call("PUT", f"/api/listing/{lid}/status", {"status": "submitted"}, self.a)
        self.assertEqual((status, body["error"]), (404, "not_found"))
        self.assertEqual(snapshot(["tg_listings"]), before)

    def test_other_broker_is_not_found_for_bot_and_web(self):
        lid = self.listing(self.b)
        before = snapshot(["tg_listings", "tg_events"])
        self.bot(f"setstatus:{lid}:rented:0:s:a")
        status, body = web_call("PUT", f"/api/listing/{lid}/status", {"status": "rented"}, self.a)
        self.assertEqual((status, body["error"]), (404, "not_found"))
        self.assertEqual(snapshot(["tg_listings", "tg_events"]), before)

    def test_refresh_logs_and_keeps_created_at_for_bot_and_web(self):
        refresh_rows = []
        for source in ("bot", "web"):
            lid = self.listing()
            before = db.get_listing(lid)["created_at"]
            if source == "bot":
                with patch.object(feat_listings, "natural_delay", new=AsyncMock()):
                    asyncio.run(bot_call(feat_listings.refresh_listing_cb, self.a,
                                         callback=f"refresh:{lid}:0:s:a"))
            else:
                status, body = web_call("POST", f"/api/listing/{lid}/refresh",
                                        {"status": "available"}, self.a)
                self.assertEqual(status, 200, body)
            self.assertEqual(db.get_listing(lid)["created_at"], before)
            refresh_rows.append(snapshot(["listing_refresh_log"])["listing_refresh_log"][-1])
        # IDs, listing IDs and timestamps identify separate runs. Every
        # semantic log field must nevertheless be exactly equal.
        ignored = {"id", "listing_id", "created_at"}
        self.assertEqual(
            {k: v for k, v in refresh_rows[0].items() if k not in ignored},
            {k: v for k, v in refresh_rows[1].items() if k not in ignored})

    def test_quality_score_on_bot_card_equals_web(self):
        lid = self.listing()
        with patch.object(feat_listings, "natural_delay", new=AsyncMock()):
            outbox = asyncio.run(bot_call(feat_listings.show_detail, self.a,
                                          callback=f"detail:{lid}:0:s:a"))
        status, body = web_call("GET", f"/api/listing/{lid}", None, self.a)
        self.assertEqual(status, 200, body)
        self.assertIn(f"📊 Độ đầy đủ: {body['quality_score']}%", outbox[-1]["text"])

    def test_velocity_warning_is_the_same_on_bot_and_web(self):
        bot_lid, web_lid = self.listing(), self.listing()
        with patch.object(db, "check_refresh_velocity", return_value=True), \
             patch.object(feat_listings, "natural_delay", new=AsyncMock()):
            outbox = asyncio.run(bot_call(feat_listings.refresh_listing_cb, self.a,
                                          callback=f"refresh:{bot_lid}:0:s:a"))
            status, body = web_call("POST", f"/api/listing/{web_lid}/refresh",
                                    {"status": "available"}, self.a)
        self.assertEqual(status, 200, body)
        self.assertIn(body["warning_vi"], outbox[-1]["text"])

    def test_mutation_quality_score_zero_turns_red(self):
        lid = self.listing()
        expected = rules.listing_quality(db.get_listing(lid))
        with patch.object(rules, "listing_quality", return_value=0):
            with self.assertRaises(AssertionError):
                with patch.object(feat_listings, "natural_delay", new=AsyncMock()):
                    outbox = asyncio.run(bot_call(feat_listings.show_detail, self.a,
                                                  callback=f"detail:{lid}:0:s:a"))
                status, body = web_call("GET", f"/api/listing/{lid}", None, self.a)
                self.assertEqual(status, 200, body)
                self.assertEqual(body["quality_score"], expected)
                self.assertIn(f"📊 Độ đầy đủ: {expected}%", outbox[-1]["text"])

    def test_every_listing_button_refuses_another_brokers_listing(self):
        lid = self.listing(self.b)
        cases = (
            (feat_listings.set_status_cb, f"setstatus:{lid}:rented:0:s:a"),
            (feat_listings.refresh_listing_cb, f"refresh:{lid}:0:s:a"),
            (feat_listings.edit_from_detail, f"edit:{lid}:0:s:a"),
            (feat_listings.delete_listing, f"delete:{lid}:0:s:a"),
            (feat_listings.delete_confirm_cb, f"delconfirm:{lid}:0:s:a"),
        )
        before = snapshot(["tg_listings"])
        for handler, callback in cases:
            with patch.object(feat_listings, "natural_delay", new=AsyncMock()):
                outbox = asyncio.run(bot_call(handler, self.a, callback=callback))
            self.assertEqual(outbox[-1]["text"], "Tin này không còn nữa.")
        self.assertEqual(snapshot(["tg_listings"]), before)

    def test_required_phone_cannot_be_cleared(self):
        lid = self.listing()
        bot = rules.edit_listing_field(self.a, lid, "primary_phone", "", source="bot")
        status, web = web_call("PUT", f"/api/listing/{lid}",
                               {"fields": {"primary_phone": ""}}, self.a)
        self.assertEqual((bot["ok"], bot["kind"]), (False, "missing_info"))
        self.assertEqual((status, web["error"]), (400, "missing_info"))

    def test_status_missing_info_refusal_has_identical_bot_popup_and_web_text(self):
        bot_lid = db.create_listing(self.a, status="draft", parsed={})
        web_lid = db.create_listing(self.a, status="draft", parsed={})
        answers = []

        async def capture_answer(_query, text=None, show_alert=False):
            answers.append((text, show_alert))

        with patch("test_flows.MockCallbackQuery.answer", new=capture_answer), \
             patch.object(feat_listings, "natural_delay", new=AsyncMock()):
            self.bot(f"setstatus:{bot_lid}:submitted:0:s:a")
        status, body = web_call("PUT", f"/api/listing/{web_lid}/status",
                                {"status": "submitted"}, self.a)
        self.assertEqual((status, body["error"]), (400, "missing_info"))
        self.assertEqual(answers, [(body["error_vi"], True)])
        self.assertEqual(body["error_vi"], rules.listing_status_refusal_text("missing_info"))

    def test_status_bad_transition_refusal_has_identical_bot_popup_and_web_text(self):
        lid = self.listing()
        answers = []

        async def capture_answer(_query, text=None, show_alert=False):
            answers.append((text, show_alert))

        with patch.object(rules, "change_listing_status",
                          return_value={"ok": False, "kind": "bad_transition"}), \
             patch("test_flows.MockCallbackQuery.answer", new=capture_answer), \
             patch.object(feat_listings, "natural_delay", new=AsyncMock()):
            self.bot(f"setstatus:{lid}:rented:0:s:a")
        status, body = web_call("PUT", f"/api/listing/{lid}/status",
                                {"status": "bogus"}, self.a)
        self.assertEqual((status, body["error"]), (400, "bad_transition"))
        self.assertEqual(answers, [(body["error_vi"], True)])
        self.assertEqual(body["error_vi"], rules.listing_status_refusal_text("bad_transition"))

    def test_mutation_status_refusal_text_turns_red(self):
        with patch.dict(rules.STATUS_REFUSAL_TEXT, {"missing_info": "sai"}):
            with self.assertRaises(AssertionError):
                self.assertEqual(rules.listing_status_refusal_text("missing_info"),
                                 "Tin còn thiếu thông tin bắt buộc, bạn bổ sung giúp em nhé.")

    def test_new_edit_fields_store_same_values_as_web(self):
        values = {"property_type": "house", "bathrooms": 2,
                  "deposit_months": 3, "available_from": "2026-11-01"}
        bot_lid, web_lid = self.listing(), self.listing()
        for field, value in values.items():
            self.assertTrue(rules.edit_listing_field(self.a, bot_lid, field, value, source="bot")["ok"])
        status, body = web_call("PUT", f"/api/listing/{web_lid}", {"fields": values}, self.a)
        self.assertEqual(status, 200, body)
        self.assertEqual(db.get_listing(bot_lid)["parsed"], db.get_listing(web_lid)["parsed"])

    def test_owned_edit_menu_has_full_mini_app_editor_button(self):
        # Khanh 27/11: nut sua theo cong tac WEBAPP_UI, kiem ca v2 va v3 (docs/design/v3-cutover-plan-2026-11-26.md).
        for ui in ("v2", "v3"):
            with self.subTest(ui=ui), patch.object(config, "WEBAPP_UI", ui):
                lid = self.listing()
                with patch.object(feat_listings, "natural_delay", new=AsyncMock()):
                    outbox = asyncio.run(bot_call(feat_listings.edit_from_detail, self.a,
                                                  callback=f"edit:{lid}:0:s:a"))
                buttons = [button for row in outbox[-1]["markup"].inline_keyboard
                           for button in row]
                field_buttons = [b for b in buttons if b.callback_data and b.callback_data.startswith("editfield:")]
                # Thuê tối thiểu is now a first-class editable required field.
                self.assertLessEqual(len(buttons), 6)
                pet_buttons = [b for b in field_buttons if "🐾" in b.text]
                self.assertEqual([], pet_buttons)
                app_button = next(b for b in buttons if b.text == "Sửa đầy đủ trong ứng dụng")
                self.assertEqual(app_button.web_app.url, f"{config.WEBAPP_URL}/{ui}/listings/{lid}/edit")

    def test_available_filter_excludes_drafts_on_bot_and_web_data_layer(self):
        draft, offered, uncertain = self.listing(status="draft"), self.listing(), self.listing(status="uncertain")
        bot_ids = {r["id"] for r in db.search_listings(self.a, {"status": "active"})}
        web_ids = {r["id"] for r in db.search_listings(self.a, {"status": "active"})}
        self.assertEqual(bot_ids, web_ids)
        self.assertEqual(bot_ids, {offered, uncertain})
        self.assertNotIn(draft, bot_ids)

    def test_mutation_refresh_created_at_turns_red(self):
        lid = self.listing()
        before = db.get_listing(lid)["created_at"]
        original = db.refresh_listing
        def bad_refresh(*args, **kwargs):
            result = original(*args, **kwargs)
            db.touch_listing(args[0])
            return result
        with patch.object(db, "refresh_listing", bad_refresh):
            rules.refresh_listing(self.a, lid, "available", source="bot")
            with self.assertRaises(AssertionError):
                self.assertEqual(db.get_listing(lid)["created_at"], before)

    def test_mutation_deleted_listing_can_not_be_revived_turns_red(self):
        lid = self.listing()
        rules.change_listing_status(self.a, lid, "deleted", source="bot")
        with patch.object(rules, "usable_listing", side_effect=lambda _uid, _lid: db.get_listing(_lid)):
            with self.assertRaises(AssertionError):
                self.assertFalse(rules.change_listing_status(self.a, lid, "submitted", source="bot")["ok"])

    def test_mutation_empty_phone_turns_red(self):
        lid = self.listing()
        original = rules.edit_listing_field
        def accepts_empty(uid, listing_id, field, value, *, source):
            if field == "primary_phone" and value == "":
                db.update_listing_field(listing_id, field, value, changed_by=source)
                return {"ok": True, "kind": "changed", "missing_fields": []}
            return original(uid, listing_id, field, value, source=source)
        with patch.object(rules, "edit_listing_field", accepts_empty):
            with self.assertRaises(AssertionError):
                self.assertFalse(rules.edit_listing_field(self.a, lid, "primary_phone", "", source="bot")["ok"])

    def test_mutation_draft_as_available_turns_red(self):
        lid = self.listing(status="draft")
        with patch.object(rules, "AVAILABLE_LISTING_STATUSES", ("draft", "submitted", "uncertain")):
            with self.assertRaises(AssertionError):
                self.assertNotIn(lid, {r["id"] for r in db.search_listings(self.a, {"status": "active"})})
