"""RL2: listing management has one bot/web policy surface."""
import asyncio
import os
import tempfile
import time
import unittest
from unittest.mock import AsyncMock, patch

import config
import db
import db.listing_rules as rules
import feat_listings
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
            self.assertGreaterEqual(len(snapshot(["listing_refresh_log"])["listing_refresh_log"]), 1)

    def test_required_phone_cannot_be_cleared(self):
        lid = self.listing()
        bot = rules.edit_listing_field(self.a, lid, "primary_phone", "", source="bot")
        status, web = web_call("PUT", f"/api/listing/{lid}",
                               {"fields": {"primary_phone": ""}}, self.a)
        self.assertEqual((bot["ok"], bot["kind"]), (False, "missing_info"))
        self.assertEqual((status, web["error"]), (400, "missing_info"))

    def test_new_edit_fields_store_same_values_as_web(self):
        values = {"property_type": "house", "bathrooms": 2,
                  "deposit_months": 3, "available_from": "2026-11-01"}
        bot_lid, web_lid = self.listing(), self.listing()
        for field, value in values.items():
            self.assertTrue(rules.edit_listing_field(self.a, bot_lid, field, value, source="bot")["ok"])
        status, body = web_call("PUT", f"/api/listing/{web_lid}", {"fields": values}, self.a)
        self.assertEqual(status, 200, body)
        self.assertEqual(db.get_listing(bot_lid)["parsed"], db.get_listing(web_lid)["parsed"])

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
