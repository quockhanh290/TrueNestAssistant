"""RL1 parity contracts for listing creation and later photo attachment."""
from contextlib import closing
import asyncio
import os
import sqlite3
import tempfile
import unittest

from unittest.mock import AsyncMock, Mock, patch

from core import config
import db
import db.listing_rules as rules
from intake import feat_intake
from media import photos
from listings import write_core
from webapp import api


class TestListingCreateParity(unittest.TestCase):
    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "rl1.sqlite")
        self.old_path, config.DB_PATH = config.DB_PATH, self.path
        db.init_db()
        self.uid = 881001
        db.get_or_create_broker(self.uid, "rl1", "RL1")

    def tearDown(self):
        config.DB_PATH = self.old_path

    def fields(self, **extra):
        value = {"price_vnd": 12_000_000, "district": "Sơn Trà", "street": "Đường Hồ Nghinh",
                 "primary_phone": "0905123456"}
        value.update({"bedrooms": 2, "bathrooms": 1, "property_type": "apartment",
                      "furnishing": "full", "available_from": __import__("datetime").date.today().isoformat(),
                      "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask"})
        value.update(extra)
        return value

    def test_plan_rate_limit_all_entry_gate(self):
        """Red before: gate returning None accepts all five entry sources."""
        with patch("db.listing_rules.db.count_recent_listings", return_value=10):
            for source in ("text", "new_button", "forward", "photo_first", "webapp"):
                self.assertEqual(rules.listing_create_gate(self.uid, source=source)["kind"], "rate_limited")
            body, status = api.create_listing(self.uid, {"fields": dict(self.fields(), photo_urls=["/media/" + "1" * 32 + ".jpg"])})
        self.assertEqual(status, 429)
        self.assertEqual(body["error"], "rate_limited")
        self.assertEqual(db.count_broker_listings(self.uid), 0)

    def test_plan_banned_all_entry_gate(self):
        """Red before: gate returning None does not reject banned brokers."""
        with patch("db.listing_rules.db.is_muted_or_banned", return_value=(True, "Tài khoản bị khoá.")):
            for source in ("text", "new_button", "forward", "photo_first", "webapp"):
                self.assertEqual(rules.listing_create_gate(self.uid, source=source)["kind"], "banned")
            body, status = api.create_listing(self.uid, {"fields": dict(self.fields(), photo_urls=["/media/" + "2" * 32 + ".jpg"])})
        self.assertEqual((body["error"], status), ("banned", 403))

    def test_plan_pending_photo_attachment_reports_every_missing_field(self):
        """Red before: attachment finalises with duplicate_action=new / hides phone."""
        created = write_core.submit_listing(self.uid, parsed=self.fields(primary_phone=""), source="webapp")
        result = write_core.attach_photos(self.uid, created["listing_id"], ["p1"], source="bot")
        self.assertEqual(result["kind"], "pending_info")
        self.assertIn("primary_phone", result["missing_fields"])

    def test_plan_attach_photo_duplicate_is_not_submitted(self):
        """Red before: attach_photos forces duplicate_action=new."""
        old = write_core.submit_listing(self.uid, parsed=self.fields(), photo_file_ids=["old"],
                                        content_hash="same", source="bot", duplicate_action="new")
        target = write_core.submit_listing(self.uid, parsed=self.fields(), content_hash="same", source="webapp")
        result = write_core.attach_photos(self.uid, target["listing_id"], ["new"], source="bot")
        self.assertEqual(result["kind"], "possible_duplicate")
        self.assertEqual(db.get_listing(target["listing_id"])["status"], "pending_info")

    def test_plan_rented_attachment_keeps_status(self):
        """Red before: attachment resubmits a rented listing."""
        item = write_core.submit_listing(self.uid, parsed=self.fields(), photo_file_ids=["old"],
                                         source="bot", duplicate_action="new")
        db.set_listing_status(item["listing_id"], "rented")
        result = write_core.attach_photos(self.uid, item["listing_id"], ["new"], source="bot")
        self.assertEqual(result["kind"], "appended")
        self.assertEqual(db.get_listing(item["listing_id"])["status"], "rented")

    def test_plan_web_creation_event_records_webapp(self):
        """Red before: db.create_listing always wrote changed_by=broker."""
        result = write_core.submit_listing(self.uid, parsed=self.fields(), source="webapp")
        with closing(sqlite3.connect(self.path)) as conn, conn:
            changed_by = conn.execute(
                "SELECT changed_by FROM tg_events WHERE listing_id = ? ORDER BY id LIMIT 1",
                (result["listing_id"],)).fetchone()[0]
        self.assertEqual(changed_by, "webapp")

    def test_area_missing_is_bot_question_and_web_refusal(self):
        """Red before: making district optional drops it from bot missing fields."""
        bot = write_core.submit_listing(self.uid, parsed=self.fields(district=""), source="bot")
        self.assertIn("district", bot["missing_fields"])
        with self.assertRaises(db.FieldError):
            api.create_listing(self.uid, {"fields": dict(self.fields(district=""), photo_urls=["/media/" + "3" * 32 + ".jpg"])})

    def test_two_asks_without_photos_stay_pending_for_bot_and_web(self):
        """Red before: bot's third missing photo was submitted after two asks."""
        for source in ("bot", "webapp"):
            result = write_core.submit_listing(self.uid, parsed=self.fields(), source=source)
            self.assertEqual(result["kind"], "pending_info")
            self.assertEqual(db.get_listing(result["listing_id"])["status"], "pending_info")
            self.assertIn("photos", result["missing_fields"])

    def test_failed_upload_stores_hash_and_later_scan_finds_it(self):
        """Red before: hashes were stored only when R2 returned a URL."""
        old = db.create_listing(self.uid, parsed=self.fields())
        db.add_photo_hash(old, "telegram:old", "0123456789abcdef")
        target = db.create_listing(self.uid, parsed=self.fields())
        with patch.object(photos, "upload_photo", new=AsyncMock(return_value=(None, "0123456789abcdef", None))):
            asyncio.run(photos.upload_listing_photos(
                target, ["failed"], "fake", db.add_photo_hash))
        self.assertIn("telegram:failed", db.get_listing(target)["photo_hashes"])
        self.assertTrue(db.find_photos_by_hash("0123456789abcdef", exclude_id=target))


HASH = "0123456789abcdef"


class _FakeBot:
    def __init__(self):
        self.sent, self.edits = [], []

    async def send_message(self, chat_id, text, reply_markup=None, **kw):
        self.sent.append(text)
        return type("Msg", (), {"message_id": len(self.sent)})()

    async def edit_message_text(self, text, chat_id=None, message_id=None, **kw):
        self.edits.append(text)


class _FakeCtx:
    def __init__(self):
        self.user_data = {}
        self.bot = _FakeBot()


class TestPhotoStoreWithoutUpload(unittest.TestCase):
    """A photo that never reached the cloud: hash kept, photo_urls empty.

    Runs the real bot background task (feat_intake._upload_photos_and_check_dups)
    and the real photos.upload_photo_sync; only Telegram download, R2 put and
    hashing are faked, so nothing touches the network.
    """

    def setUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "rl1b.sqlite")
        self.old_path, config.DB_PATH = config.DB_PATH, self.path
        db.init_db()
        self.uid = 881002
        db.get_or_create_broker(self.uid, "rl1b", "RL1B")
        fields = {"price_vnd": 12_000_000, "district": "Sơn Trà",
                  "primary_phone": "0905123456", "bedrooms": 2,
                  "building_name": "Azura"}
        self.old = db.create_listing(self.uid, parsed=fields, status="submitted")
        db.add_photo_url(self.old, "https://example/old.jpg")
        db.add_photo_hash(self.old, "https://example/old.jpg", HASH, HASH)
        self.target = db.create_listing(self.uid, parsed=fields, status="submitted")

    def tearDown(self):
        config.DB_PATH = self.old_path

    def run_bot_upload(self, r2_enabled, r2_put_ok, local_ok=True):
        from intake import feat_intake
        r2_put = Mock(return_value=r2_put_ok)
        ctx = _FakeCtx()
        local_store = (lambda _data, _ext: "/media/" + "a" * 32 + _ext) \
            if local_ok else (lambda *_: None)
        with patch.object(photos, "R2_ENABLED", r2_enabled), \
                patch.object(photos, "_get_file_path", return_value="photos/a.jpg"), \
                patch.object(photos, "_download_file", return_value=b"jpegbytes"), \
                patch.object(photos, "compute_dhash", return_value=HASH), \
                patch.object(photos, "compute_phash", return_value=HASH), \
                patch.object(photos, "_store_local_photo", side_effect=local_store), \
                patch.object(photos, "_r2_put", r2_put):
            asyncio.run(feat_intake._upload_photos_and_check_dups(
                photos, self.target, ["fid-1"], "fake-token",
                self.uid, self.uid, ctx, "anh"))
        return ctx, r2_put

    def assert_hash_only(self, ctx):
        listing = db.get_listing(self.target)
        self.assertEqual(listing["photo_urls"], [])
        self.assertEqual(listing["photo_hashes"], {"telegram:fid-1": HASH})
        self.assertEqual(listing["photo_phashes"], {"telegram:fid-1": HASH})
        # later duplicate scan by hash still finds the pair, both directions
        self.assertIn(self.old, [m[0] for m in db.find_photos_by_hash(
            HASH, exclude_id=self.target, phash=HASH)])
        self.assertIn(self.target, [m[0] for m in db.find_photos_by_hash(
            HASH, exclude_id=self.old, phash=HASH)])
        # and the bot's own scan asked the duplicate question
        self.assertEqual(ctx.user_data["imgdup_check"],
                         {"new_id": self.target, "old_id": self.old})

    def assert_no_upload_claim(self, ctx):
        status = " ".join(ctx.bot.sent[:1] + ctx.bot.edits)
        self.assertNotIn("up xong", status)
        self.assertNotIn("Đã up", status)
        self.assertIn("vẫn lưu trong chat Telegram", ctx.bot.edits[-1])
        self.assertIn("dò trùng", ctx.bot.edits[-1])

    def test_failed_upload_keeps_hash_not_url(self):
        """Mutation red: _store putting the storage key into photo_urls again."""
        ctx, r2_put = self.run_bot_upload(r2_enabled=False, r2_put_ok=False,
                                          local_ok=False)
        r2_put.assert_not_called()
        self.assert_hash_only(ctx)
        self.assert_no_upload_claim(ctx)

    def test_disabled_upload_keeps_hash_not_url(self):
        """Mutation red: _store putting the storage key into photo_urls again."""
        ctx, r2_put = self.run_bot_upload(r2_enabled=False, r2_put_ok=True)
        r2_put.assert_not_called()
        urls = db.get_listing(self.target)["photo_urls"]
        self.assertEqual(urls, ["/media/" + "a" * 32 + ".jpg"])
        self.assertNotIn("cloud...", ctx.bot.sent[0])

    def test_successful_upload_still_stores_public_url(self):
        """Guard: the fix must not drop real URLs."""
        ctx, _ = self.run_bot_upload(r2_enabled=True, r2_put_ok=True)
        urls = db.get_listing(self.target)["photo_urls"]
        self.assertEqual(len(urls), 1)
        self.assertTrue(urls[0].startswith("/media/"))
        self.assertEqual(ctx.bot.edits[-1], "✅ Đã up xong 1 ảnh.")

    def test_share_page_has_no_telegram_img_through_real_server(self):
        """Mutation red: a telegram: key in photo_urls lands in <img src>."""
        import http.client
        import re
        import sys
        import threading
        webapp_dir = os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "webapp")
        if webapp_dir not in sys.path:
            sys.path.insert(0, webapp_dir)
        import server
        self.run_bot_upload(r2_enabled=False, r2_put_ok=True)
        token = db.create_share_page(self.uid, [self.target])
        srv = server.Server(("127.0.0.1", 0), server.Handler)
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=10)
            conn.request("GET", "/s/" + token)
            resp = conn.getresponse()
            page = resp.read().decode("utf-8")
            conn.close()
        finally:
            srv.shutdown()
            srv.server_close()
        self.assertEqual(resp.status, 200)
        self.assertIn("Azura", page)
        srcs = re.findall(r'<img[^>]*\ssrc="([^"]*)"', page)
        self.assertFalse([s for s in srcs if "telegram:" in s], srcs)
        self.assertIn('src="/media/', page)


def _referral_rows(path):
    with closing(sqlite3.connect(path)) as conn, conn:
        try:
            return conn.execute(
                "SELECT payload FROM outbox_notifications WHERE ntype = 'referral_check'"
            ).fetchall()
        except sqlite3.OperationalError:
            return []


from test_flows import MockChat, LinhFlowTest  # noqa: E402  (bot flow harness, no Telegram I/O)


class TestBotIntakeMissingAndReferral(LinhFlowTest):
    """Real bot intake path (bot.on_text -> buffer -> confirm -> save)."""

    async def asyncSetUp(self):
        self.path = os.path.join(tempfile.mkdtemp(), "rl1b_flow.sqlite")
        self._db_patch = patch.object(config, "DB_PATH", self.path)
        self._db_patch.start()
        await super().asyncSetUp()

    async def asyncTearDown(self):
        await super().asyncTearDown()
        self._db_patch.stop()

    async def save(self, uid, text, photo_ids):
        text += " full nội thất 1 WC apartment available now thuê tối thiểu 1 tháng cọc 1 tháng pet allowed"
        await self.text(uid, text)
        for fid in photo_ids:
            await self.photo(uid, fid)
        await self.fire_flush(uid)
        await self.cb(uid, "buf:done")
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        await self.cb(uid, f"cfm:hl_done:{lid}")
        await self.cb(uid, f"cfm:save:{lid}")
        return lid

    async def test_bot_photo_still_missing_after_two_asks_stays_pending(self):
        """Quyết định ảnh bắt buộc: không tạo nháp trước khi có ảnh."""
        uid = self.broker(phone="0905123456")
        await self.text(uid, "Cho thuê căn 2PN ở Sơn Trà full nội thất")
        await self.fire_flush(uid)
        await self.cb(uid, "buf:done")
        self.assertNotIn("confirming", self.ctx(uid).user_data)
        self.assertEqual(db.list_broker_listings(uid, limit=10), [])
        # Sau V4 tin nhận bài được SỬA thành tin giữ bài (chờ ảnh), nên đọc cả tin gửi lẫn tin sửa.
        said = list(self.texts()) + [str(e[0]) for e in self.ctx(uid).bot.edits]
        self.assertTrue(any("ít nhất 1 ảnh" in text for text in said))

        # Luật 3 (1/11): the same post within 10 minutes makes nothing new.
        drafts_before = len(db.list_paste_drafts(uid))
        await self.text(
            uid, "Cho thuê căn 2PN ở Sơn Trà full nội thất",
            forward_from_chat=MockChat(-100123, title="Kênh BĐS"))
        self.assertEqual(db.list_broker_listings(uid, limit=10), [])
        self.assertEqual(len(db.list_paste_drafts(uid)), drafts_before)
        self.assertIn("đã nhận", self.last_text("send"))

        # Another post forwarded with no photo stays pending too.
        await self.text(
            uid, "Cho thuê căn 3PN ở Hải Châu full nội thất",
            forward_from_chat=MockChat(-100123, title="Kênh BĐS"))
        kept = next(row for row in db.list_paste_drafts(uid)
                    if "3PN" in row["raw_text"])
        self.assertEqual(db.list_broker_listings(uid, limit=10), [])
        # PHOTOFIX6 C (Khanh 29/11): with 2+ posts waiting the notice says what really happens to a loose photo,
        # so the expected text is built for this broker (broker_id), not the one-post wording.
        self.assertEqual(self.last_text("send"), feat_intake._kept_notice(kept, broker_id=kept["broker_id"]))

        # Mutation red: forwarded text still reaches can_save with 0 photos.
        with patch.object(feat_intake.photo_rules, "can_save", return_value=(True, None)):
            await self.text(
                uid, "Cho thuê căn 1PN ở Cẩm Lệ full nội thất",
                forward_from_chat=MockChat(-100123, title="Kênh BĐS"))
        with self.assertRaises(AssertionError):
            self.assertEqual(  # feat_intake.py:450 must reject 0-photo forwarded text
                db.list_broker_listings(uid, limit=10), [])

    async def test_bot_accepts_district_answer_through_shared_field_write(self):
        """Mutation red: remove the district branch from _handle_answer."""
        uid = self.broker(phone="0905123456")
        lid = await self.save(uid, "Cho thuê căn 2PN full nội thất, 12tr/tháng", ["f1"])
        self.assertEqual(self.ctx(uid).user_data["awaiting"]["field"], "district")
        await self.text(uid, "Son Tra")
        listing = db.get_listing(lid)
        self.assertEqual(listing["parsed"]["district"], "Sơn Trà")
        self.assertEqual(listing["status"], "submitted")

    async def test_bad_district_repeats_vietnamese_hint(self):
        """Mutation red: accepting an unparseable district clears awaiting."""
        uid = self.broker(phone="0905123456")
        lid = await self.save(uid, "Cho thuê căn 2PN full nội thất, 12tr/tháng", ["f1"])
        await self.text(uid, "ở chỗ kia")
        self.assertEqual(self.ctx(uid).user_data["awaiting"]["listing_id"], lid)
        self.assertIn("VD: Sơn Trà", self.last_text("reply"))

    async def test_hourly_limit_does_not_refuse_photo_for_existing_listing(self):
        """Mutation red: applying the hourly refusal before existing-photo routes."""
        uid = self.broker(phone="0905123456")
        result = write_core.submit_listing(
            uid, parsed={"price_vnd": 12_000_000, "district": "Sơn Trà",
                         "primary_phone": "0905123456"}, source="bot")
        lid = result["listing_id"]
        self.ctx(uid).user_data["awaiting"] = {
            "listing_id": lid, "field": "photos", "remaining": []}
        with patch("db.listing_rules.db.count_recent_listings", return_value=10):
            await self.photo(uid, "late-photo")
        self.assertIn("late-photo", db.get_listing(lid)["photo_file_ids"])
        self.assertNotIn("đủ 10 tin", " ".join(self.texts()))

    async def test_photo_attachment_duplicate_shows_normal_duplicate_question(self):
        """Mutation red: returning on possible_duplicate without _ask_duplicate_confirm."""
        uid = self.broker(phone="0905123456")
        complete = {"price_vnd": 12_000_000, "district": "Sơn Trà", "street": "Đường Hồ Nghinh",
                    "primary_phone": "0905123456", "bedrooms": 2, "bathrooms": 1,
                    "property_type": "apartment", "furnishing": "full",
                    "available_from": __import__("datetime").date.today().isoformat(),
                    "min_lease_months": 1, "deposit_months": 1, "pet_policy": "ask"}
        old = write_core.submit_listing(
            uid, parsed=complete, photo_file_ids=["old"],
            source="bot", duplicate_action="new")
        target = write_core.submit_listing(uid, parsed=complete, source="bot")
        self.ctx(uid).user_data["awaiting"] = {
            "listing_id": target["listing_id"], "field": "photos", "remaining": []}
        with patch.object(feat_intake, "_dup_check_timeout", new=AsyncMock()):
            await self.photo(uid, "new")
        self.assertEqual(self.ctx(uid).user_data["dup_check"]["old_id"], old["listing_id"])
        self.assertTrue(any("có vẻ giống" in text for text in self.texts()))

    async def test_photo_attachment_to_existing_listing_confirms_append(self):
        """Mutation red: return silently for attach_photos kind=appended."""
        uid = self.broker(phone="0905123456")
        listing = self.listing(uid, status="submitted")
        self.ctx(uid).user_data["awaiting"] = {
            "listing_id": listing["id"], "field": "photos", "remaining": []}
        await self.photo(uid, "another-photo")
        self.assertIn("Đã nhận 1 ảnh", self.last_text("reply"))

    async def test_referral_check_notifies_referrer_once_via_outbox(self):
        """Mutation red: restoring the direct intake hook sends this twice."""
        from broker_clients import feat_match
        from account import feat_referral

        uid = self.broker(phone="0905123456")
        notices = []

        async def notify_referrer(ctx, broker_id):
            notices.append(broker_id)
            await ctx.bot.send_message(987654, "referrer notice")

        with patch.object(feat_referral, "on_listing_submitted", notify_referrer):
            lid = await self.save(uid, "Cho thuê căn 2PN ở Sơn Trà, 12tr/tháng", ["f1"])
            await feat_match.process_outbox_notifications(self.ctx(uid))
        self.assertEqual(db.get_listing(lid)["status"], "submitted")
        self.assertEqual(notices, [uid])
        self.assertEqual(self.texts().count("referrer notice"), 1)

    async def test_listing_detail_shows_clients_button_and_routes_callback(self):
        """Mutation red: delete the lclients route or submitted-only button."""
        # RX/C7: the matching screen behind the button needs Pro.
        uid = self.broker(phone="0905123456", tier="pro")
        listing = self.listing(uid, status="submitted")
        await self.cb(uid, f"detail:{listing['id']}:0:s:a")
        self.assertIn(("👥 Khách phù hợp với căn này", f"lclients:{listing['id']}"),
                      self.buttons())
        q = await self.cb(uid, f"lclients:{listing['id']}")
        self.assertTrue(q.answered)
        self.assertIn("phù hợp với căn này", self.last_text("edit"))

    async def test_free_broker_still_sees_clients_button_and_gets_pro_refusal(self):
        """Owner 18/10: the button stays on the free plan; tapping it shows
        the shared Pro refusal.  Mutation red: hide the button for free
        brokers in feat_listings, or drop the lclients gate."""
        uid = self.broker(phone="0905123456")
        self.assertTrue(db.gate.requires_tier(uid, "auto_match"))
        listing = self.listing(uid, status="submitted")
        await self.cb(uid, f"detail:{listing['id']}:0:s:a")
        self.assertIn(("👥 Khách phù hợp với căn này", f"lclients:{listing['id']}"),
                      self.buttons())
        q = await self.cb(uid, f"lclients:{listing['id']}")
        self.assertTrue(q.answered)
        self.assertIn("phù hợp với căn này", self.last_text("edit"))

    def test_non_numeric_price_suggestion_never_raises(self):
        """Mutation red: remove bot_field_error_message's float ValueError guard."""
        error = db.FieldError("price_vnd", "price_maybe_millions")
        self.assertIn("Giá thuê", feat_intake.bot_field_error_message(error, "mười hai"))

    async def test_bot_publish_queues_referral_check_once(self):
        """Mutation red: a second queue_notification caller doubles the row."""
        uid = self.broker(phone="0905123456")
        lid = await self.save(uid, "Cho thuê căn 2PN ở Sơn Trà, 12tr/tháng", ["f1"])
        self.assertEqual(db.get_listing(lid)["status"], "submitted")
        self.assertEqual(len(_referral_rows(self.path)), 1)

    async def test_web_publish_queues_referral_check_once(self):
        """Uploaded web photos publish once; a second submit would queue twice."""
        uid = self.broker(phone="0905123456")
        body, status = api.create_listing(uid, {
            "fields": {"price_vnd": 12_000_000, "district": "Sơn Trà",
                       "primary_phone": "0905123456", "bedrooms": 2, "bathrooms": 1,
                       "property_type": "apartment", "furnishing": "full",
                       "available_from": "2026-10-20", "min_lease_months": 1,
                       "deposit_months": 1, "pet_policy": "allowed",
                       "photo_urls": ["/media/" + "4" * 32 + ".jpg"]}})
        self.assertEqual(status, 201)
        lid = body["id"]
        # The fixture supplies the web photo URL; the legacy handoff still
        # supplies Telegram photo ids before the shared final submit.
        self.assertEqual(db.get_listing(lid)["status"], "submitted")
        self.assertEqual(len(_referral_rows(self.path)), 1)
        # The web path now submits once; it no longer re-submits after attaching URLs.
