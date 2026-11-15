"""RL3: post rules are identical through Telegram callbacks and HTTP."""
import asyncio
import os
import tempfile
import unittest
from unittest.mock import AsyncMock, patch

from core import config
import db
import db.listing_rules as rules
from listings import feat_write
from parity_helpers import bot_call, snapshot, web_call


class PostParity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_path, config.DB_PATH = config.DB_PATH, os.path.join(self.tmp.name, "rl3.sqlite")
        db.init_db()
        self.a, self.b = 43001, 43002
        db.get_or_create_broker(self.a, "a", "A")
        db.get_or_create_broker(self.b, "b", "B")
        self.parsed = {"price_vnd": 12_000_000, "primary_phone": "0905123456",
                       "district": "Sơn Trà", "property_type": "apartment"}

    def tearDown(self):
        config.DB_PATH = self.old_path
        self.tmp.cleanup()

    def listing(self, broker=None):
        return db.create_listing(broker or self.a, parsed=self.parsed,
                                 photo_file_ids=["p1"], status="submitted")

    def bot_edit(self, listing_id, lang, text):
        async def handler(update, ctx):
            return await feat_write.handle_edit_post(
                update, ctx, {"listing_id": listing_id, "lang": lang,
                              "chat_id": self.a}, text)
        return asyncio.run(bot_call(handler, self.a, text=text))

    def test_empty_post_is_refused_and_keeps_old_row_on_bot_and_web(self):
        lid = self.listing()
        db.save_post(lid, "bản cũ", "vi")
        before = snapshot(["tg_listings"])
        outbox = self.bot_edit(lid, "vi", "   ")
        status, body = web_call("PUT", f"/api/post/{lid}",
                                {"lang": "vi", "text": "   "}, self.a)
        self.assertEqual(outbox[-1]["text"], body["error_vi"])
        self.assertEqual((status, body["error"]), (400, "empty"))
        self.assertEqual(snapshot(["tg_listings"]), before)

    def test_free_korean_edit_is_tier_refusal_on_bot_and_web(self):
        lid = self.listing()
        outbox = self.bot_edit(lid, "ko", "한국어")
        status, body = web_call("PUT", f"/api/post/{lid}",
                                {"lang": "ko", "text": "한국어"}, self.a)
        self.assertEqual((status, body["error"]), (400, "tier_required"))
        self.assertEqual(outbox[-1]["text"], body["error_vi"])

    def test_vietnamese_edit_retranslates_existing_languages_on_both_paths(self):
        bot_lid, web_lid = self.listing(), self.listing()
        for lid in (bot_lid, web_lid):
            db.save_post(lid, "cũ", "vi")
            db.save_post(lid, "old", "en")
        calls = []
        def fake_retranslate(listing_id, langs):
            calls.append((listing_id, tuple(langs)))
            db.save_post(listing_id, "new-en", "en")
            return {"translated": ["en"], "generated": []}
        with patch.object(feat_write.translate, "retranslate_posts", fake_retranslate), \
             patch("ai.translate.retranslate_posts", fake_retranslate):
            self.bot_edit(bot_lid, "vi", "mới")
            status, body = web_call("PUT", f"/api/post/{web_lid}",
                                    {"lang": "vi", "text": "mới"}, self.a)
        self.assertEqual(status, 200, body)
        self.assertEqual(calls, [(bot_lid, ("en",)), (web_lid, ("en",))])
        self.assertEqual(db.get_saved_post(bot_lid, "en"), db.get_saved_post(web_lid, "en"))

    def test_unknown_language_is_refused_on_bot_and_web(self):
        lid = self.listing()
        outbox = self.bot_edit(lid, "fr", "bonjour")
        status, body = web_call("GET", f"/api/post/{lid}?lang=fr", None, self.a)
        self.assertEqual((status, body["error"]), (400, "bad_lang"))
        self.assertEqual(outbox[-1]["text"], body["error_vi"])

    def test_generate_bot_and_route_store_the_same_post_row(self):
        bot_lid, web_lid = self.listing(), self.listing()
        with patch.object(feat_write, "generate_post", return_value="generated post"), \
             patch.object(feat_write, "natural_delay", new=AsyncMock()):
            asyncio.run(bot_call(feat_write.on_write_gen_lang, self.a,
                                 callback=f"writegenlang:{bot_lid}:en"))
            status, body = web_call("POST", f"/api/post/{web_lid}/generate",
                                    {"lang": "en"}, self.a)
        self.assertEqual(status, 200, body)
        self.assertEqual(db.get_saved_post(bot_lid, "en"), db.get_saved_post(web_lid, "en"))

    def test_generate_route_refuses_another_brokers_listing(self):
        lid = self.listing(self.b)
        status, body = web_call("POST", f"/api/post/{lid}/generate", {"lang": "vi"}, self.a)
        self.assertEqual((status, body["error"]), (404, "not_found"))

    def test_mutation_accepting_empty_post_turns_red(self):
        lid = self.listing()
        original = rules.save_post_edit
        def bad_save(broker_id, listing_id, lang, text):
            if not text.strip():
                db.save_post(listing_id, text, lang)
                return {"ok": True, "kind": "saved", "retranslate": []}
            return original(broker_id, listing_id, lang, text)
        with patch.object(rules, "save_post_edit", bad_save):
            with self.assertRaises(AssertionError):
                status, body = web_call("PUT", f"/api/post/{lid}",
                                        {"lang": "vi", "text": ""}, self.a)
                self.assertEqual(status, 400, body)

    def test_mutation_web_without_retranslation_turns_red(self):
        lid = self.listing()
        db.save_post(lid, "cũ", "vi")
        db.save_post(lid, "old", "en")
        with patch("ai.translate.retranslate_posts",
                   return_value={"translated": [], "generated": []}):
            with self.assertRaises(AssertionError):
                status, body = web_call("PUT", f"/api/post/{lid}",
                                        {"lang": "vi", "text": "mới"}, self.a)
                self.assertEqual(status, 200, body)
                self.assertEqual(db.get_saved_post(lid, "en"), "new-en")

    def test_mutation_generate_route_without_ownership_turns_red(self):
        lid = self.listing(self.b)
        import sys
        webapp = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "webapp")
        if webapp not in sys.path:
            sys.path.insert(0, webapp)
        import server
        with patch.object(server, "_ownership_ok", return_value=True), \
             patch.object(server.api, "generate_post",
                          return_value=({"lang": "vi", "text": "generated post", "langs": ["vi"]}, 200)):
            with self.assertRaises(AssertionError):
                status, body = web_call("POST", f"/api/post/{lid}/generate",
                                        {"lang": "vi"}, self.a)
                self.assertEqual(status, 404, body)
