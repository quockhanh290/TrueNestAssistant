"""FWDFIX round 5 acceptance tests (Sonnet, 31/10; gate rules G10-G12: meaning, not sentences).

Source: the round-5 gate probes on the FWDFIX diff (HEAD 652d98c + uncommitted diff).
Decisions fixed by the owner: the photo path refuses a note only on a clear sale or junk sign, every
other note behaves like HEAD (a listing with the photo); there is one sale rule.
Every test enters through the real handlers with the harness of test_fwdfix.py and checks STATE
(which rows exist, which photos each row holds, how many messages the broker got), never a refusal
sentence.

Naming: test_guard_* is green on the diff today and must stay green; every other test is red on the
diff for the reason in its docstring. Section 1 notes (not the sale notes) are also green on
`git archive HEAD` (the point of the owner's decision).

Run it with this file beside test_fwdfix.py:
    LISTING_AI=0 BOT_DB_PATH=<temp file> PYTHONIOENCODING=utf-8 PYTHONUTF8=1 python -m pytest <this file>
"""
import json
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

_HERE = Path(__file__).resolve().parent
for _p in (_HERE, _HERE.parent / "tests"):
    if (_p / "test_fwdfix.py").exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

os.environ["LISTING_AI"] = "0"

import test_fwdfix as base  # noqa: E402  (sets up the repo paths and the temp DB first)
from test_fwdfix import FwdCase, tf  # noqa: E402
import db  # noqa: E402
from db import paste_drafts as pd  # noqa: E402
from media.photo_rules import MAX_PHOTOS, REASON_MESSAGES  # noqa: E402
from core.utils import _media_groups  # noqa: E402

feat_intake = tf.feat_intake
listing_parser = __import__("intake.parser", fromlist=["x"])
TA = base.TEXT_A
TB = base.TEXT_B
CH = base.CHANNEL

PULSE_DB = Path("D:/TrueNest/TrueNestRID150/pulse_rid150_work.db")
RENTAL_DB = Path("D:/RentInDanang/rental-leads/rental.db")


class R5Case(FwdCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        _media_groups.clear()

    # -- state readers --------------------------------------------------
    def holds(self, uid):
        with closing(pd.connect()) as conn:
            rows = conn.execute("SELECT photo_file_ids FROM paste_photo_holds WHERE broker_id = ?",
                                (uid,)).fetchall()
        return [p for r in rows for p in json.loads(r["photo_file_ids"] or "[]")]

    def kept_photos(self, uid):
        return [p for r in self.kept(uid) for p in (r.get("photo_file_ids") or [])]

    def stray(self, uid):
        return self.ctx(uid).user_data.get("stray_photo")

    def all_photos(self, uid):
        """Every photo the broker still has anywhere: listings, kept posts, holds, a pending question."""
        stored = self.ctx(uid).user_data.get("stray_photos") or {}
        questions = list(stored.values()) or [self.stray(uid) or {}]
        pending = [p for sp in questions
                   for p in (sp.get("file_ids") or ([sp["file_id"]] if sp.get("file_id") else []))]
        return (self.kept_photos(uid) + self.holds(uid) + pending
                + [p for r in self.rows(uid) for p in r["photo_file_ids"]])

    def replies(self, mark):
        return [m for m in self.outbox[mark:] if m["kind"] in ("send", "reply") and m.get("text")]

    async def hand_text(self, uid, text):
        await self.text(uid, text)
        await self.fire_flush(uid)

    def spam_events(self, uid):
        return db.count_recent_spam_events(uid, "spam_content", hours=1)

    async def many_old_listings(self, uid, n):
        ids = []
        for i in range(n):
            lid, _ = db.create_listing(uid, raw_text=f"old {i}", photos=[], parsed={"price_vnd": 9000000},
                                       missing_fields=[], status="submitted", content_hash=f"h{uid}{i}",
                                       lenient=True)
            ids.append(lid)
            self.clock.advance(1)
        return ids


# ======================================================================================
# 1. A note with a photo is a listing like HEAD; only a clear sale sign is refused
# ======================================================================================
NOTES_WITH_PROPERTY_WORDS = ["Monarchy tầng 12", "12tr", "2PN", "Căn góc tầng 5", "Trống từ 1/11",
                             "LH Hà 0905123456"]
# own notes: no rental word, no price, no property word in any of them
NOTES_PLAIN = ["Hướng Đông Nam, gần biển", "Nam Việt Á", "Nuôi mèo được", "Có thang máy, chỗ để xe",
               "Gần chợ Hàn, đi bộ 5 phút", "Ưu tiên khách nữ ở lâu dài"]
ALL_NOTES = NOTES_WITH_PROPERTY_WORDS + NOTES_PLAIN
SALE_NOTES = ["Bán xe SH 90%", "Bán nhà 3 tỷ", "thanh lý laptop"]


class TestN1_NoteWithPhoto(R5Case):

    async def test_photo_kept_then_note_after_the_window_makes_a_listing(self):
        """Gate round 5: a hand note reaching a kept hand photo is refused (HEAD 6 of 6 listings, tree 0 of 6)."""
        bad = []
        for note in ("12tr", "2PN", "Monarchy tầng 12", "Chủ nhà dễ tính", "Trống từ 1/11", "cọc 1 tháng"):
            uid = self.broker()
            await self.photo(uid, "kp")
            await self.fire_flush(uid)
            await self.drain()
            self.clock.advance(30)
            await self.text(uid, note)
            await self.fire_flush(uid)
            await self.drain()
            if not self.rows(uid):
                bad.append((note, self.shape(uid)))
        self.assertEqual(bad, [], f"note after the window made no listing: {bad}")

    async def test_photo_then_note_makes_a_listing_holding_the_photo(self):
        """Diff: the photo-first path refuses short or plain notes and drops the photo (HEAD makes a listing)."""
        self.assertTrue(ALL_NOTES)
        bad = []
        for note in ALL_NOTES:
            uid = self.broker()
            await self.photo(uid, "hp")
            await self.hand_text(uid, note)
            rows = self.rows(uid)
            if len(rows) != 1 or rows[0]["photo_file_ids"] != ["hp"]:
                bad.append((note, self.shape(uid)))
        self.assertEqual(bad, [], f"note + photo is not a listing with the photo: {bad}")

    async def test_photo_with_caption_note_makes_a_listing_holding_the_photo(self):
        """Diff: same refusal on the captioned photo path."""
        self.assertTrue(ALL_NOTES)
        bad = []
        for note in ALL_NOTES:
            uid = self.broker()
            await self.photo(uid, "hc", caption=note)
            await self.fire_flush(uid)
            rows = self.rows(uid)
            if len(rows) != 1 or rows[0]["photo_file_ids"] != ["hc"]:
                bad.append((note, self.shape(uid)))
        self.assertEqual(bad, [], f"captioned photo is not a listing with the photo: {bad}")

    async def test_guard_clear_sale_note_with_photo_is_refused_and_photo_does_not_leak(self):
        """Green on the diff. A sale note makes no row and its photo never reaches the next post."""
        self.assertTrue(SALE_NOTES)
        bad = []
        for how in ("note", "caption"):
            for note in SALE_NOTES:
                uid = self.broker()
                if how == "note":
                    await self.photo(uid, "sp")
                    await self.hand_text(uid, note)
                else:
                    await self.photo(uid, "sp", caption=note)
                    await self.fire_flush(uid)
                if self.rows(uid) or self.kept(uid) or "sp" in self.all_photos(uid):
                    bad.append((how, note, "kept something", self.shape(uid)))
                    continue
                await self.hand_text(uid, TA)
                if "sp" in self.all_photos(uid):
                    bad.append((how, note, "photo leaked to the next post", self.shape(uid)))
        self.assertEqual(bad, [], f"sale note handling wrong: {bad}")


# ======================================================================================
# 2. One sale rule: a rental that merely mentions selling is a rental; real sales still stop
# ======================================================================================
RENTALS_WITH_SELLING_WORDS = [
    "Căn hộ 1PN full nội thất 8tr/tháng, gần chợ bán đồ ăn",
    "Phòng trọ 3tr/tháng, tầng dưới bán cafe",
    "Nhà mặt tiền 20tr/tháng, tiện bán hàng online",
    "Mặt bằng 30tr/tháng, đang bán quần áo",
    "Căn 1PN 7tr, nhiều quán bán đồ ăn quanh đây",
]
SALE_POSTS = [
    "Bán nhà 3 tầng Hải Châu 5 tỷ",
    "ban nha 3 tang hai chau 5 ty",
    "Bán đất Hòa Xuân 100m2 giá 2 tỷ 5 sổ đỏ",
    "Cần bán căn hộ 2PN 68m2 FPT Plaza giá 2 tỷ 3 sổ hồng sẵn, liên hệ 0905123456",
    "BÁN VILLA HỒ BƠI Mân Thái, chủ cần bán gấp, giá bán 10 tỷ",
    "Bán xe SH 60tr",
]
REAL_PULSE_IDS = ("2259377048023287", "2258705951423730", "2387244078780605", "1886417879111363")


def real_posts():
    """The 4 pulse posts and the Ho Huan Nghiep rental posts, read from the lead databases (read only)."""
    out = []
    # The pulse work DB is gone; the 4 posts were copied here with phones masked (owner popup 07/11).
    fixture = Path(__file__).with_name("real_pulse_posts.json")
    if fixture.exists():
        import json
        for post in json.loads(fixture.read_text(encoding="utf-8")):
            out.append((f"pulse {post['post_id']}", post["text"]))
    elif PULSE_DB.exists():
        with closing(sqlite3.connect(f"file:{PULSE_DB.as_posix()}?mode=ro", uri=True)) as c:
            for pid in REAL_PULSE_IDS:
                row = c.execute("SELECT text FROM pulse_posts WHERE post_id = ?", (pid,)).fetchone()
                if row and row[0]:
                    out.append((f"pulse {pid}", row[0]))
    if RENTAL_DB.exists():
        with closing(sqlite3.connect(f"file:{RENTAL_DB.as_posix()}?mode=ro", uri=True)) as c:
            for row in c.execute("SELECT id, excerpt FROM listings WHERE excerpt LIKE '%Huân Nghiệp%' LIMIT 3"):
                out.append((f"rental {row[0]}", row[1]))
    return out


class TestN2_OneSaleRule(R5Case):

    def test_rental_that_mentions_selling_something_else_is_a_rental(self):
        """Diff: 'bán đồ ăn', 'bán cafe', 'bán hàng', 'bán quần áo' turn a monthly-priced rental into a sale post."""
        self.assertTrue(RENTALS_WITH_SELLING_WORDS)
        refused = [t for t in RENTALS_WITH_SELLING_WORDS if not listing_parser.is_rental_relevant(t)[0]]
        self.assertEqual(refused, [], f"rentals judged as sale: {refused}")

    def test_real_posts_from_the_lead_databases_are_rentals(self):
        """Diff: 3 of the 4 pulse posts are judged 'sale' and the 4th 'not enough property signs'."""
        posts = real_posts()
        if not posts:
            self.skipTest("lead databases not on this machine")
        self.assertGreaterEqual(len(posts), 4, f"expected the 4 pulse posts, found {[n for n, _ in posts]}")
        refused = [name for name, text in posts if not listing_parser.is_rental_relevant(text)[0]]
        self.assertEqual(refused, [], f"real rentals refused: {refused}")

    def test_guard_clear_sale_posts_are_still_refused(self):
        self.assertTrue(SALE_POSTS)
        passed = [t for t in SALE_POSTS if listing_parser.is_rental_relevant(t)[0]]
        self.assertEqual(passed, [], f"sale posts judged as rentals: {passed}")

    async def test_real_rental_typed_by_hand_adds_no_spam_event_and_is_kept(self):
        """Diff: each refused rental logs a spam_content event (three in an hour strike the broker)."""
        self.assertTrue(RENTALS_WITH_SELLING_WORDS)
        bad = []
        for text in RENTALS_WITH_SELLING_WORDS:
            uid = self.broker()
            await self.hand_text(uid, text)
            took = self.kept(uid) or self.rows(uid) or self.ctx(uid).user_data.get("confirming")
            if self.spam_events(uid) != 0 or not took:
                bad.append((text, self.spam_events(uid), bool(took)))
        self.assertEqual(bad, [], f"hand-typed rental counted as spam or dropped: {bad}")

    async def test_sale_post_typed_by_hand_is_refused_and_keeps_the_spam_event(self):
        """Hand paste keeps its strike (.coord/fwdfix/_decisions.md 6): a sale post counts as rubbish."""
        self.assertTrue(SALE_POSTS)
        bad = []
        for text in SALE_POSTS:
            uid = self.broker()
            await self.hand_text(uid, text)
            if self.rows(uid) or self.kept(uid) or self.spam_events(uid) != 1:
                bad.append((text, self.shape(uid), self.spam_events(uid)))
        self.assertEqual(bad, [], f"sale post kept, or typed by hand without a spam event: {bad}")


# ======================================================================================
# 3. Photo refused at the hourly cap must not stick to an old listing
# ======================================================================================
def photo_refusing(real):
    def fn(*a, **k):
        return {"text_vi": "HET HAN MUC"} if k.get("subject") == "Ảnh" else real(*a, **k)
    return fn


class TestN3_RefusedPhotoAndOldListings(R5Case):

    async def _forward_text_then_refused_photo(self, uid):
        old = await self.many_old_listings(uid, 60)
        self.clock.advance(8000)
        await self.fwd_text(uid, TA)
        real = feat_intake.listing_rules.listing_rate_limit_attempt
        mark = len(self.outbox)
        with patch.object(feat_intake.listing_rules, "listing_rate_limit_attempt", photo_refusing(real)):
            await self.fwd_photo(uid, "x1")
        return old, mark

    def photos_on(self, ids):
        return {i: db.get_listing(i)["photo_file_ids"] for i in ids if db.get_listing(i)["photo_file_ids"]}

    async def test_next_forwarded_photo_after_a_refused_one_does_not_attach_to_an_old_listing(self):
        """Diff: with 60 listings the refused photo leaves the join state on the 10th oldest listing, and the next photo lands there."""
        uid = self.broker()
        old, mark = await self._forward_text_then_refused_photo(uid)
        self.assertTrue(any("HET HAN MUC" in (m.get("text") or "") for m in self.outbox[mark:]),
                        "the broker was not told about the refusal")
        state = self.ctx(uid).user_data.get("forward_join") or {}
        self.assertNotIn(state.get("listing_id"), old, f"join state points at an old listing: {state}")
        await self.fwd_photo(uid, "x2")
        await self.drain()
        self.assertEqual(self.photos_on(old), {}, "a photo was attached to an old listing")
        self.assertIn("x2", self.all_photos(uid), f"the second photo vanished: {self.shape(uid)}")

    async def test_guard_after_a_refused_photo_a_new_listing_gets_its_own_followup_photo(self):
        """Green on the diff (a captioned forward makes the new listing and its join state). Pins that a refusal does not break it."""
        uid = self.broker()
        old, _ = await self._forward_text_then_refused_photo(uid)
        await self.fwd_photo(uid, "cap1", caption=TB, gap=6)
        new = [r for r in self.rows(uid) if r["id"] not in old]
        self.assertEqual(len(new), 1, f"new listing not made: {self.shape(uid)}")
        state = self.ctx(uid).user_data.get("forward_join") or {}
        self.assertEqual(state.get("listing_id"), new[0]["id"], f"join state not on the new listing: {state}")
        await self.fwd_photo(uid, "x3")
        await self.drain()
        self.assertEqual(sorted(db.get_listing(new[0]["id"])["photo_file_ids"]), ["cap1", "x3"])
        self.assertEqual(self.photos_on(old), {}, "a photo was attached to an old listing")

    async def test_listing_made_from_the_web_meanwhile_is_not_mistaken_for_the_joined_one(self):
        """Diff: the listing the join state follows is 'newest row not seen before', so a web listing saved at the same time is picked."""
        uid = self.broker()
        await self.fwd_text(uid, TA)
        real = feat_intake._complete_kept_photo
        web = {}

        async def with_web_listing(*a, **k):
            result = await real(*a, **k)
            self.clock.advance(1)
            web["id"], _ = db.create_listing(uid, raw_text="web made", photos=[], parsed={"price_vnd": 9000000},
                                             missing_fields=[], status="submitted",
                                             content_hash=f"web{uid}", lenient=True)
            return result

        with patch.object(feat_intake, "_complete_kept_photo", with_web_listing):
            await self.fwd_photo(uid, "w1")
        self.assertIn("id", web, "the injection point never ran")
        mine = self.listing_with(uid, "2PN")
        state = self.ctx(uid).user_data.get("forward_join") or {}
        self.assertEqual(state.get("listing_id"), mine["id"], f"join state follows the wrong listing: {state}")
        await self.fwd_photo(uid, "w2")
        await self.drain()
        self.assertEqual(sorted(db.get_listing(mine["id"])["photo_file_ids"]), ["w1", "w2"])
        self.assertEqual(db.get_listing(web["id"])["photo_file_ids"], [], "photo went to the web listing")


# ======================================================================================
# 4. An exception while an album is processed must not leave a stuck entry
# ======================================================================================
async def _boom(*a, **k):
    raise RuntimeError("telegram sap")


class TestN4_ExceptionWhileProcessingAlbum(R5Case):

    async def _check_cleanup(self, uid, mg, mark, expect_photoack=False):
        key = f"{uid}:{mg}"
        self.assertNotIn(key, _media_groups, "the album entry stays after the failure")
        told = self.replies(mark)
        # đổi theo PHOTOACK 5/11: the receipt is separate from the one error
        # response whose cardinality this cleanup assertion protects.
        photoacks = [m for m in told if m["text"].startswith("Đã nhận ảnh")]
        remaining = [m for m in told if not m["text"].startswith("Đã nhận ảnh")]
        if expect_photoack:
            self.assertEqual(len(photoacks), 1, f"want exactly one PHOTOACK: {[m['text'] for m in told]}")
        self.assertEqual(len(remaining), 1, f"the broker got {len(remaining)} non-PHOTOACK messages, want exactly one: {[m['text'] for m in told]}")
        for late, gap in (("late1", 3), ("late2", 4000)):
            self.clock.advance(gap)
            await feat_intake.on_photo(
                self._forward(uid, CH, 3600, photo_ids=[late], media_group_id=mg), self.ctx(uid))
            await self.drain(10)
            self.assertIn(late, self.all_photos(uid), f"{late} was swallowed: {self.shape(uid)}")

    async def test_captioned_album_that_fails_releases_the_entry_and_tells_the_broker_once(self):
        """Diff: the entry stays 'processing' forever, the broker hears nothing and later photos of the group vanish."""
        uid = self.broker()
        mark = len(self.outbox)
        with patch.object(feat_intake, "_process_buffer", _boom):
            await self.fwd_album(uid, ["e1", "e2"], caption=TA, mg_id="mgE")
            await self.drain(20)
        await self._check_cleanup(uid, "mgE", mark, expect_photoack=True)

    async def test_plain_album_that_fails_releases_the_entry_and_tells_the_broker_once(self):
        """Diff: same stuck entry on the album that joins a kept text."""
        uid = self.broker()
        await self.fwd_text(uid, TA)
        mark = len(self.outbox)
        with patch.object(feat_intake, "_process_buffer", _boom):
            await self.fwd_album(uid, ["f1", "f2"], mg_id="mgF")
            await self.drain(20)
        await self._check_cleanup(uid, "mgF", mark)


# ======================================================================================
# 5. The "this photo for listing X?" question keeps every photo
# ======================================================================================
class TestN5_StrayQuestion(R5Case):

    def new_listing(self, uid):
        before = {r["id"] for r in self.rows(uid)}
        self.listing(uid)
        fresh = [r["id"] for r in self.rows(uid) if r["id"] not in before]
        self.assertEqual(len(fresh), 1, self.shape(uid))
        return fresh[0]

    def photos_of(self, uid, listing_id):
        return [p for r in self.rows(uid) if r["id"] == listing_id
                for p in r["photo_file_ids"] if p != "ph1"]

    def stray_buttons(self):
        return [b.callback_data for m in self.outbox
                for row in getattr(m.get("markup"), "inline_keyboard", []) for b in row
                if (b.callback_data or "").startswith("stray:")]

    async def two_questions(self, uid):
        a = self.new_listing(uid)
        await self.fwd_photo(uid, "s1", source="Kênh A")
        await self.fwd_photo(uid, "s2", source="Kênh A", gap=6)
        self.assertTrue(self.stray(uid), "the first question was not asked")
        self.clock.advance(1)
        b = self.new_listing(uid)
        await self.fwd_photo(uid, "s3", source="Kênh B", gap=6)
        return a, b

    async def test_second_listing_between_two_questions_keeps_each_photo_on_its_listing(self):
        """Owner 31/10: photos of listing A must not join the question about listing B."""
        uid = self.broker()
        a, b = await self.two_questions(uid)
        buttons = self.stray_buttons()
        for data in (f"stray:yes:{a}", f"stray:new:{a}", f"stray:yes:{b}", f"stray:new:{b}"):
            self.assertIn(data, buttons)
        await self.cb(uid, f"stray:yes:{b}")
        await self.drain()
        self.assertEqual(self.photos_of(uid, b), ["s3"], self.shape(uid))
        self.assertEqual(self.photos_of(uid, a), [], self.shape(uid))
        await self.cb(uid, f"stray:yes:{a}")
        await self.drain()
        self.assertEqual(self.photos_of(uid, a), ["s1", "s2"], self.shape(uid))
        self.assertEqual(self.photos_of(uid, b), ["s3"], self.shape(uid))

    async def test_answering_one_question_new_leaves_the_other_question_alive(self):
        """Diff guard: Tin moi on A must take only A's photos, and B's button still works."""
        uid = self.broker()
        a, b = await self.two_questions(uid)
        await self.cb(uid, f"stray:new:{a}")
        await self.drain()
        await self.fire_flush(uid)
        await self.cb(uid, f"stray:yes:{b}")
        await self.drain()
        self.assertEqual(self.photos_of(uid, b), ["s3"], self.shape(uid))
        got = [p for r in self.rows(uid) for p in r["photo_file_ids"]] + self.kept_photos(uid)
        self.assertEqual([p for p in ("s1", "s2", "s3") if p not in got], [], self.shape(uid))

    async def test_a_second_press_of_one_question_changes_nothing(self):
        """Guard: a repeated button says expired and does not add the photos twice."""
        uid = self.broker()
        a, b = await self.two_questions(uid)
        await self.cb(uid, f"stray:yes:{a}")
        await self.cb(uid, f"stray:yes:{a}")
        await self.drain()
        self.assertEqual(self.photos_of(uid, a), ["s1", "s2"], self.shape(uid))

    async def test_caption_on_a_photo_for_an_open_question_is_kept_and_answered(self):
        """Gate: the caption vanishes with no reply when a question for the same listing is open."""
        uid = self.broker()
        a = self.new_listing(uid)
        await self.fwd_photo(uid, "s1", source="Kênh A")
        self.assertTrue(self.stray(uid), "the question was not asked")
        self.clock.advance(6)
        mark = len(self.outbox)
        await self.photo(uid, "hand", caption="Cho thuê 3PN 18tr/tháng Sơn Trà liên hệ 0905123457")
        await self.drain()
        self.assertTrue(self.replies(mark), "no reply to a photo with a caption")
        await self.cb(uid, f"stray:new:{a}")
        await self.drain()
        await self.fire_flush(uid)
        await self.drain()
        hits = [r for r in self.rows(uid) if "Sơn Trà" in (r.get("raw_text") or "")]
        hits += [r for r in self.kept(uid) if "Sơn Trà" in (r.get("raw_text") or r.get("text") or "")]
        self.assertTrue(hits, f"caption lost: {self.shape(uid)}")

    async def test_tin_moi_on_two_questions_in_a_row_keeps_both_sets_of_photos_apart(self):
        """Gate: the second Tin moi overwrites the open buffer and s1 s2 are gone with no reply."""
        uid = self.broker()
        a, b = await self.two_questions(uid)
        await self.cb(uid, f"stray:new:{a}")
        await self.cb(uid, f"stray:new:{b}")
        await self.drain()
        await self.fire_flush(uid)
        await self.drain()
        got = self.all_photos(uid)
        self.assertEqual([p for p in ("s1", "s2", "s3") if p not in got], [], self.shape(uid))
        groups = [r["photo_file_ids"] for r in self.rows(uid)] + [
            r.get("photo_file_ids") or [] for r in self.kept(uid)]
        self.assertFalse([g for g in groups if "s3" in g and "s1" in g], self.shape(uid))

    async def test_failure_on_the_old_buffer_keeps_the_new_question_and_tells_the_broker(self):
        """Review: an error on the old buffer loses the question's photos with no reply.

        CANXEM Q4 8/11: [Tin moi] no longer opens a 5 s buffer (the photos become a kept post that
        waits for text), so there is no old buffer to fail; what stays true is that the photos
        survive a failing buffer path and the broker gets an answer to the tap."""
        uid = self.broker()
        a, b = await self.two_questions(uid)
        await self.cb(uid, f"stray:new:{a}")
        mark = len(self.outbox)

        async def fail(*_a, **_k):
            raise RuntimeError("boom")

        with patch.object(feat_intake, "_process_buffer", fail), \
                patch.object(feat_intake, "_keep_and_tell", fail):
            await self.cb(uid, f"stray:new:{b}")
            await self.drain()
        self.assertTrue([m for m in self.outbox[mark:] if m.get("text")], "broker not told")
        await self.fire_flush(uid)
        await self.drain()
        self.assertIn("s3", self.all_photos(uid), self.shape(uid))

    async def test_photo_arriving_while_the_old_buffer_is_processed_is_not_lost(self):
        """Review: the new buffer is assigned after the await and overwrites a photo sent meanwhile.

        CANXEM Q4 8/11: no 5 s buffer after [Tin moi] any more; the same intent is a photo sent
        right after the tap, which must not overwrite or lose the photos kept by it."""
        uid = self.broker()
        a, b = await self.two_questions(uid)
        await self.cb(uid, f"stray:new:{a}")
        await self.cb(uid, f"stray:new:{b}")
        await self.photo(uid, "late")
        await self.drain()
        await self.fire_flush(uid)
        await self.drain()
        got = self.all_photos(uid)
        self.assertEqual([p for p in ("s1", "s2", "s3", "late") if p not in got], [], self.shape(uid))

    async def test_hand_photo_after_a_forwarded_question_loses_no_photo(self):
        """Diff: the hand-sent photo replaces the pending list (s1 s2 lost)."""
        uid = self.broker()
        self.listing(uid)
        await self.fwd_photo(uid, "s1", source="Kênh A")
        await self.fwd_photo(uid, "s2", source="Kênh A", gap=6)
        self.assertTrue(self.stray(uid), "the question was not asked")
        self.clock.advance(6)
        await self.photo(uid, "hand")
        await self.cb(uid, "stray:yes")
        await self.drain()
        await self.fire_flush(uid)
        got = self.all_photos(uid)
        self.assertEqual([p for p in ("s1", "s2", "hand") if p not in got], [], f"photos lost: {self.shape(uid)}")

    async def test_answer_yes_past_the_photo_cap_tells_the_broker_some_were_left_out(self):
        """Diff: the listing is filled to the cap and the surplus photos are dropped without a word."""
        uid = self.broker()
        await self.fwd_photo(uid, "c0", caption=TA)
        for i in range(1, MAX_PHOTOS - 2):
            await self.fwd_photo(uid, f"c{i}")
        listing = self.listing_with(uid, "2PN")
        self.assertEqual(len(listing["photo_file_ids"]), MAX_PHOTOS - 2)
        await self.fwd_photo(uid, "o1", gap=6)
        await self.fwd_photo(uid, "o2")
        await self.fwd_photo(uid, "o3")
        self.assertTrue(self.stray(uid), "the question was not asked")
        mark = len(self.outbox)
        await self.cb(uid, "stray:yes")
        await self.drain()
        self.assertEqual(len(db.get_listing(listing["id"])["photo_file_ids"]), MAX_PHOTOS)
        said = [m for m in self.outbox[mark:] if REASON_MESSAGES["too_many"] in (m.get("text") or "")]
        self.assertTrue(said, f"nothing told the broker a photo was left out: {[m.get('text') for m in self.outbox[mark:]]}")
