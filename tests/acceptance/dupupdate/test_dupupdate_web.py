"""DUPUPDATE-WEB acceptance tests: the mini app update path. Owner Q2 (5/11/2026): a separate
round after the bot round DUPUPDATE, so these are skipped unless DUPUPDATE_WEB=1.

The bot round already ships the shared function db.update_listing_from_duplicate and the web
409 (test_dupupdate.py::TestSharedAndWebAsk). This round adds duplicate_action "update" on
POST /api/listings, api.resolve_listing_conflict for Đổi/Giữ, and the "Cập nhật căn này" button
on /listings/new. Spec: .coord/dupupdate/spec.md section 4.

    DUPUPDATE_WEB=1 LISTING_AI=0 BOT_DB_PATH=C:/tmp/dupupdate.sqlite python -m pytest tests/acceptance/dupupdate/test_dupupdate_web.py -q
"""
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import test_dupupdate as base  # noqa: E402

db = base.db
POST = base.POST

WEB_ROUND = os.environ.get("DUPUPDATE_WEB") == "1"


@unittest.skipUnless(WEB_ROUND, "lượt DUPUPDATE-WEB (Khanh Q2 5/11): bật bằng DUPUPDATE_WEB=1")
class TestWebUpdate(base.WebFixture, base.DupCase):
    async def test_w2_web_update_gives_the_bot_result(self):
        """Red on main: duplicate_action 'update' is refused (not_allowed)."""
        from webapp import api
        uid = self.broker(phone="0905123456")
        old_id = self.web_old(uid)
        body, status = api.create_listing(uid, {
            "fields": self.web_fields(area_m2=65), "duplicate_action": "update",
            "duplicate_of": old_id})
        self.assertEqual(status, 200, body)
        old = db.get_listing(old_id)
        self.assertEqual(old["status"], "submitted", "web update did not make it available")
        self.assertEqual(float(old["parsed"].get("area_m2") or 0), 65.0, "empty area not filled")
        self.assertEqual(old["parsed"]["price_vnd"], 12_000_000, "price changed without Đổi")
        conflicts = body.get("conflicts") or []
        self.assertEqual([c.get("field") for c in conflicts], ["price_vnd"], body)
        token = conflicts[0].get("token")
        self.assertTrue(token, "web conflict has no token to answer")
        res, st = api.resolve_listing_conflict(uid, token, {"change": True})
        self.assertEqual(st, 200, res)
        self.assertEqual(db.get_listing(old_id)["parsed"]["price_vnd"], 12_500_000)
        from media.listing_photos import photo_count
        self.assertEqual(photo_count(db.get_listing(old_id)), 2, "web photo not added")
        self.assert_no_new_home(uid, old_id, "web update")

    async def test_w3_web_reaches_the_same_shared_function(self):
        """Red on main: no shared function. Web and bot both call db.update_listing_from_duplicate."""
        from webapp import api
        fn = getattr(db, "update_listing_from_duplicate", None)
        self.assertTrue(callable(fn), "db.update_listing_from_duplicate missing")
        calls = []

        def spy(*a, **k):
            calls.append(k.get("source"))
            return fn(*a, **k)
        with patch.object(db, "update_listing_from_duplicate", spy):
            uid = self.broker(phone="0905123456")
            old_id = self.web_old(uid)
            api.create_listing(uid, {"fields": self.web_fields(), "duplicate_action": "update",
                                     "duplicate_of": old_id})
            uid2 = self.broker(phone="0905123499")
            await self.saved_original(uid2)
            await self.resend(uid2, photos=("n3",), text=POST)
            await self.tap_update(uid2)
        self.assertIn("webapp", calls, calls)
        self.assertIn("bot", calls, calls)
