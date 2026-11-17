"""FWDFIX round 4 acceptance tests (Sonnet, 31/10; gate rules G10-G12: meaning, not sentences).

Source: the gate probes of 31/10 on the FWDFIX diff (HEAD 652d98c + uncommitted diff).
Every test enters through the real handlers (bot.on_text / feat_intake.on_photo /
feat_listings.cmd_cancel_addphoto / bot.on_callback) with the harness of test_fwdfix.py.
Time is one fake clock on time.time. No test pins a sentence: they check which rows exist,
which photos each row holds, how many questions or refusals the broker received, and
whether a phrase is repeated inside one message.

Naming: test_guard_* passes on the FWDFIX diff today and must keep passing; every other test is
red on the diff for the reason in its docstring.
Cases 1, 3 and 4 of the coordinator's list are also green on HEAD 652d98c (checked by running this
file against `git archive HEAD`).

Run it with this file placed beside test_fwdfix.py:
    LISTING_AI=0 BOT_DB_PATH=<temp file> PYTHONIOENCODING=utf-8 python -m pytest <this file>
"""
import json
import os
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
import test_fwdfix_r3 as r3  # noqa: E402  (module object only; its tests are not collected from here)
from test_fwdfix import FwdCase, CORPUS, tf  # noqa: E402
import db  # noqa: E402
from db import paste_drafts as pd  # noqa: E402
from media.photo_rules import MAX_PHOTOS, REASON_MESSAGES  # noqa: E402
from core.utils import _media_groups, _buffers  # noqa: E402

feat_intake = tf.feat_intake
listing_parser = __import__("intake.parser", fromlist=["x"])
TA = base.TEXT_A
TB = base.TEXT_B
CH = base.CHANNEL


class R4Case(FwdCase):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        _media_groups.clear()

    # -- state readers --------------------------------------------------
    def holds(self, uid):
        with closing(pd.connect()) as conn:
            rows = conn.execute("SELECT photo_file_ids FROM paste_photo_holds WHERE broker_id = ?",
                                (uid,)).fetchall()
        return [json.loads(r["photo_file_ids"] or "[]") for r in rows]

    def kept_photos(self, uid):
        return [p for r in self.kept(uid) for p in (r.get("photo_file_ids") or [])]

    def replies(self, mark):
        return [m for m in self.outbox[mark:] if m["kind"] in ("send", "reply") and m.get("text")]

    def stray(self, uid):
        return self.ctx(uid).user_data.get("stray_photo")

    async def hand_text(self, uid, text):
        await self.text(uid, text)
        await self.fire_flush(uid)

    async def cancel(self, uid):
        upd = tf.MockUpdate(message=self._msg(uid, text="/huy"))
        await tf.feat_listings.cmd_cancel_addphoto(upd, self.ctx(uid))
        await self.drain()


def repeated_ngram(text, n=3):
    words = [w.strip(".,!?;:()").lower() for w in (text or "").split()]
    words = [w for w in words if w]
    seen = set()
    for i in range(len(words) - n + 1):
        gram = tuple(words[i:i + n])
        if gram in seen:
            return " ".join(gram)
        seen.add(gram)
    return None


# ======================================================================================
# 1. Typed (hand) album: late photo joins once, link dropped like HEAD, /huy stays silent
# ======================================================================================
class TestH1_TypedAlbum(R4Case):

    async def test_late_fourth_photo_after_typed_album_gives_exactly_four_photos(self):
        """Diff: the flushed typed album stays linked, the late photo re-flushes the old photos (t1 t2 t3 t1 t2 t3 t4)."""
        bad = []
        for gap, late in ((3, ["t4"]), (4, ["t4"]), (3, ["t4", "t5"])):
            uid = self.broker()
            mg = f"typed{gap}{len(late)}"
            await self.album(uid, ["t1", "t2", "t3"], mg_id=mg)
            self.clock.advance(gap)
            await self.album(uid, late, mg_id=mg)
            await self.fire_flush(uid)
            got = self.kept_photos(uid) + [p for r in self.rows(uid) for p in r["photo_file_ids"]]
            want = ["t1", "t2", "t3"] + late
            self.assertTrue(got, f"no photos anywhere: {self.shape(uid)}")
            if sorted(got) != sorted(want):
                bad.append((gap, late, got))
        self.assertEqual(bad, [], f"typed album with late photo: wrong photo set {bad}")

    async def test_typed_album_drops_its_group_link_after_the_flush(self):
        """Diff: the entry stays in _media_groups for 60 s on the typed branch (HEAD pops it)."""
        uid = self.broker()
        await self.album(uid, ["t1", "t2", "t3"], mg_id="typedL")
        self.assertEqual([k for k in _media_groups if k.startswith(f"{uid}:")], [],
                         f"typed album left a group link: {list(_media_groups)}")

    async def test_web_target_album_drops_its_group_link_after_the_flush(self):
        """Diff: same stale link on the web_target branch."""
        uid = self.broker()
        target = self.listing(uid)
        self.ctx(uid).user_data["web_photo_target"] = {
            "listing_id": target["id"], "expires_at": self.clock.now + 600}
        await self.album(uid, ["w1", "w2"], mg_id="webL")
        self.assertEqual([k for k in _media_groups if k.startswith(f"{uid}:")], [],
                         f"web_target album left a group link: {list(_media_groups)}")
        await self.fire_flush(uid)
        self.assertEqual(sorted(db.get_listing(target["id"])["photo_file_ids"]), ["ph1", "w1", "w2"])

    async def test_guard_cancel_with_nothing_pending_does_not_say_cancelled(self):
        bad = []
        for _ in range(2):
            uid = self.broker()
            mark = len(self.outbox)
            await self.cancel(uid)
            # Owner 1/11 rule 4: one sentence saying nothing is pending is right; "cancelled" is not.
            said = [m["text"] for m in self.replies(mark)]
            if any(w in t.lower() for t in said for w in ("đã hủy", "đã hủy")):
                bad.append(said)
        self.assertEqual(bad, [], f"/huy reported a cancel with nothing to cancel: {bad}")


# ======================================================================================
# 2. A loose kept photo survives a typed line that is not a post
# ======================================================================================
NOT_A_POST = ["ok", "12tr", "2PN", "cảm ơn em", "tìm căn 2PN Sơn Trà", "thêm 2 câu của bạn"]


class TestH2_PhotoSurvivesChatter(R4Case):

    async def test_forwarded_kept_photo_stays_after_each_non_post_line_with_one_reply(self):
        """Diff: the kept photo row is deleted by a refused line (photo lost)."""
        bad = []
        for line in NOT_A_POST:
            uid = self.broker()
            await self.fwd_photo(uid, "k1", gap=6)
            self.assertEqual(self.kept_photos(uid), ["k1"], self.shape(uid))
            mark = len(self.outbox)
            await self.hand_text(uid, line)
            n = len(self.replies(mark))
            if self.kept_photos(uid) != ["k1"] or n != 1:
                bad.append((line, self.shape(uid)["kept"], n))
        self.assertEqual(bad, [], f"photo lost or reply count != 1: {bad}")

    async def test_typed_kept_photo_stays_after_each_non_post_line_with_one_reply(self):
        """Same with a hand-sent photo that was kept by the buffer. A hand note may make a listing, as on HEAD."""
        bad = []
        for line in NOT_A_POST:
            uid = self.broker()
            await self.photo(uid, "tk")
            await self.fire_flush(uid)
            before = self.kept_photos(uid) + [p for r in self.rows(uid) for p in r["photo_file_ids"]]
            self.assertEqual(before, ["tk"], self.shape(uid))
            mark = len(self.outbox)
            await self.hand_text(uid, line)
            after = self.kept_photos(uid) + [p for r in self.rows(uid) for p in r["photo_file_ids"]]
            n = len(self.replies(mark))
            if after != ["tk"] or (n != 1 and not self.rows(uid)):
                bad.append((line, after, n))
        self.assertEqual(bad, [], f"photo lost or a refusal sent more than one reply: {bad}")


# ======================================================================================
# 3. A short note with a photo behaves like HEAD: a listing, not a refusal
# ======================================================================================
SHORT_NOTES = ["giá 12 triệu", "Lô 12 Hồ Xuân Hương", "view biển đẹp, full đồ", "An Thượng 3"]


class TestH3_ShortNoteWithPhoto(R4Case):

    async def test_photo_then_short_note_makes_a_listing_with_the_photo(self):
        """Diff: the photo-first path refuses each short note and drops the photo."""
        bad = []
        for note in SHORT_NOTES:
            uid = self.broker()
            await self.photo(uid, "hp")
            await self.hand_text(uid, note)
            rows = self.rows(uid)
            if len(rows) != 1 or rows[0]["photo_file_ids"] != ["hp"]:
                bad.append((note, self.shape(uid)))
        self.assertEqual(bad, [], f"short note + photo not a listing: {bad}")

    async def test_photo_with_short_caption_makes_a_listing_with_the_photo(self):
        """Diff: the captioned photo path refuses the same notes."""
        bad = []
        for note in SHORT_NOTES:
            uid = self.broker()
            await self.photo(uid, "hc", caption=note)
            await self.fire_flush(uid)
            rows = self.rows(uid)
            if len(rows) != 1 or rows[0]["photo_file_ids"] != ["hc"]:
                bad.append((note, self.shape(uid)))
        self.assertEqual(bad, [], f"short caption + photo not a listing: {bad}")


# ======================================================================================
# 4. "bán" only as a whole word; unaccented monthly prices are rentals; bare "nha" is not "house"
# ======================================================================================
def rental_with(word):
    return f"Cho thuê căn hộ 2PN {word} 12tr/tháng Sơn Trà liên hệ 0905123456"


COMPOUNDS = {
    "ban dao": rental_with("view bán đảo"),
    "ban kinh": "Cho thuê nhà 3PN trong bán kính 500m gần chợ 15tr/tháng Hải Châu lh 0905123456",
    "buon ban": "Cho thuê nhà mặt tiền buôn bán 20tr/tháng Hải Châu lh 0905123456",
    "ban ham": "Cho thuê nhà 3 tầng có bán hầm 18tr/tháng Sơn Trà lh 0905123456",
    "banh": "Cho thuê căn hộ gần tiệm bánh ngọt 9tr/tháng An Thượng lh 0905123456",
    "ban than": "Cho thuê phòng bán thân nội thất đẹp 6tr/tháng Hải Châu lh 0905123456",
    "ban nguyet": "Cho thuê căn hộ hồ bơi bán nguyệt 10tr/tháng Sơn Trà lh 0905123456",
}
SALE_REAL = ["Bán xe SH 60tr", "Bán nhà 3 tỷ Hải Châu lh 0905123456", "bán nhà 3 tỷ",
             "Bán xe máy Vision 2021 giá 25tr lh 0905123456"]
UNACCENTED_RENTAL = ["Nha 3 tang Hai Chau 15tr/thang", "Can ho 2pn 8tr/thang",
                     "nha 2 tang son tra 12tr/thang", "can ho 1pn 6tr/thang lien he 0905123456"]
NHA_PER_MONTH = ["Nha nguyen can 20tr/thang", "nha 4 tang 25tr/thang Hai Chau"]
VEHICLE_NHA = ["xe SH mới 90% quý khách nha", "iPhone 14 giá tốt nha",
               "Honda Vision 2021 giá 25tr liên hệ 0905123456 nha",
               "Macbook Air M1 giá 15tr quý khách nha 0905123456",
               "xe Exciter 150 đời 2019 giá 22tr nha"]


class TestH4_SaleWord(R4Case):

    def test_guard_compound_words_with_ban_do_not_refuse_a_rental(self):
        """Green on the diff (whole-word match); pins it against a substring match of 'bán'."""
        refused = [k for k, t in COMPOUNDS.items() if not listing_parser.is_rental_relevant(t)[0]]
        self.assertEqual(refused, [], f"rentals refused because of a compound with 'bán': {refused}")

    async def test_guard_rental_with_compound_survives_forward_and_hand_paste(self):
        made = []
        for k, t in COMPOUNDS.items():
            hand, fwd = self.broker(), self.broker()
            await self.hand_text(hand, t)
            await self.fwd_text(fwd, t)
            if not (self.kept(hand) or self.rows(hand) or self.ctx(hand).user_data.get("confirming")):
                made.append(("hand", k))
            if not (self.kept(fwd) or self.rows(fwd) or self.ctx(fwd).user_data.get("confirming")):
                made.append(("fwd", k))
        self.assertEqual(made, [], f"rental dropped by the gate: {made}")

    def test_guard_real_sale_posts_are_still_refused(self):
        passed = [t for t in SALE_REAL if listing_parser.is_rental_relevant(t)[0]]
        self.assertEqual(passed, [], f"sale posts judged as rentals: {passed}")

    def test_unaccented_monthly_price_posts_are_rentals(self):
        """Diff: without accents there is no property word that counts, so these are refused."""
        refused = [t for t in UNACCENTED_RENTAL if not listing_parser.is_rental_relevant(t)[0]]
        self.assertEqual(refused, [], f"unaccented rentals refused: {refused}")

    def test_slash_thang_with_house_word_is_a_rental_signal(self):
        refused = [t for t in NHA_PER_MONTH if not listing_parser.is_rental_relevant(t)[0]]
        self.assertEqual(refused, [], f"'/thang' + house word not accepted: {refused}")

    def test_guard_vehicle_and_phone_posts_with_bare_nha_are_refused(self):
        """Green on the diff. Pins the removal of the bare 'nha' as a property word: with
        has_rental_house = _has_keyword(folded, 'nha') (no rental-intent condition) all 5 posts pass."""
        passed = [t for t in VEHICLE_NHA if listing_parser.is_rental_relevant(t)[0]]
        self.assertEqual(passed, [], f"vehicle/phone posts judged as rentals via 'nha': {passed}")

    def test_guard_gold_300_still_rejects_exactly_the_four_known_posts(self):
        if not r3.GOLD_POSTS.exists():
            self.skipTest("PARSEGOLD gold_posts.json not on this machine")
        posts = json.loads(r3.GOLD_POSTS.read_text(encoding="utf-8"))
        self.assertEqual(len(posts), 300)
        rejected = {p["id"] for p in posts if not listing_parser.is_rental_relevant(p["text"])[0]}
        self.assertEqual(rejected, r3.GOLD_REJECTED_TODAY, "gold verdicts moved")

    def test_guard_real_corpus_keeps_its_verdicts(self):
        self.assertFalse(listing_parser.is_rental_relevant(CORPUS[9])[0])
        stopped = [n for n in sorted(set(CORPUS) - {9}) if not listing_parser.is_rental_relevant(CORPUS[n])[0]]
        self.assertEqual(stopped, [])


# ======================================================================================
# 5-6. The "Ảnh này cho tin X?" question: no photo lost, album stays together
# ======================================================================================
class TestH5_StrayQuestionKeepsEveryPhoto(R4Case):
    # (second photo gap, second photo source): past the window, and another source
    CASES = [(6, CH), (1, "Kênh B"), (6, "Kênh B")]

    async def _ask_then_more(self, gap, source, third=True):
        uid = self.broker()
        old = self.listing(uid)
        await self.fwd_photo(uid, "s1", source=CH, gap=1)
        await self.fwd_photo(uid, "s2", source=source, gap=gap)
        if third:
            await self.fwd_photo(uid, "s3", source=source, gap=1)
        return uid, old

    async def test_answer_yes_puts_every_photo_into_the_listing(self):
        """Diff: a second question overwrites the first, so s1 is lost."""
        bad = []
        for gap, source in self.CASES:
            uid, old = await self._ask_then_more(gap, source)
            await self.cb(uid, "stray:yes")
            got = db.get_listing(old["id"])["photo_file_ids"]
            if sorted(got) != ["ph1", "s1", "s2", "s3"]:
                bad.append((gap, source, got, self.shape(uid)["kept"]))
        self.assertEqual(bad, [], f"photos missing after 'Đúng rồi': {bad}")

    async def test_answer_new_keeps_every_photo_in_new_rows(self):
        """Diff: same overwrite; with 'Tin mới' the lost photo is gone for good."""
        bad = []
        for gap, source in self.CASES:
            uid, old = await self._ask_then_more(gap, source)
            await self.cb(uid, "stray:new")
            await self.drain()
            await self.fire_flush(uid)
            elsewhere = self.kept_photos(uid) + [
                p for r in self.rows(uid) if r["id"] != old["id"] for p in r["photo_file_ids"]]
            if sorted(elsewhere) != ["s1", "s2", "s3"] or "s1" in db.get_listing(old["id"])["photo_file_ids"]:
                bad.append((gap, source, elsewhere, db.get_listing(old["id"])["photo_file_ids"]))
        self.assertEqual(bad, [], f"photos missing after 'Tin mới': {bad}")


class TestH6_AlbumUnderStrayQuestion(R4Case):

    async def _asked_album(self):
        uid = self.broker()
        old = self.listing(uid)
        await self.fwd_album(uid, ["a1", "a2"], mg_id="mgS", source="Kênh A")
        self.assertTrue(self.stray(uid), "album did not raise the question")
        return uid, old

    async def test_late_album_photo_does_not_enter_the_listing_before_the_answer(self):
        """Diff: the late member (same group id) is attached straight to listing X."""
        bad = []
        for late, delay in ((["a3"], 3), (["a3", "a4"], 4)):
            uid, old = await self._asked_album()
            self.clock.advance(delay)
            for i, fid in enumerate(late):
                await feat_intake.on_photo(
                    self._forward(uid, "Kênh A", 3600, photo_ids=[fid], media_group_id="mgS"), self.ctx(uid))
            await self.drain()
            if db.get_listing(old["id"])["photo_file_ids"] != ["ph1"]:
                bad.append((late, db.get_listing(old["id"])["photo_file_ids"]))
        self.assertEqual(bad, [], f"late album photo reached listing X unasked: {bad}")

    async def test_late_album_photo_follows_the_album_on_each_answer(self):
        bad = []
        for answer in ("stray:yes", "stray:new"):
            uid, old = await self._asked_album()
            self.clock.advance(3)
            await feat_intake.on_photo(
                self._forward(uid, "Kênh A", 3600, photo_ids=["a3"], media_group_id="mgS"), self.ctx(uid))
            await self.drain()
            await self.cb(uid, answer)
            await self.drain()
            await self.fire_flush(uid)
            into_old = sorted(db.get_listing(old["id"])["photo_file_ids"])
            elsewhere = sorted(self.kept_photos(uid) + [
                p for r in self.rows(uid) if r["id"] != old["id"] for p in r["photo_file_ids"]])
            if answer == "stray:yes":
                ok = into_old == ["a1", "a2", "a3", "ph1"] and elsewhere == []
            else:
                ok = into_old == ["ph1"] and elsewhere == ["a1", "a2", "a3"]
            if not ok:
                bad.append((answer, into_old, elsewhere))
        self.assertEqual(bad, [], f"album split by the question: {bad}")


# ======================================================================================
# 7. A late photo that arrives while the album is being processed
# ======================================================================================
class TestH7_LatePhotoDuringProcessing(R4Case):

    async def _during(self, uid, wrapped, ids, caption, delay, mg):
        orig = getattr(feat_intake, wrapped)
        fired = {"n": 0}

        async def wrapper(*a, **kw):
            fired["n"] += 1
            if fired["n"] == 1:
                self.clock.advance(delay)
                await feat_intake.on_photo(
                    self._forward(uid, CH, 3600, photo_ids=["late"], media_group_id=mg), self.ctx(uid))
            return await orig(*a, **kw)
        with patch.object(feat_intake, wrapped, wrapper):
            await self.fwd_album(uid, ids, caption=caption, mg_id=mg)
            await self.drain(20)
        return fired["n"]

    async def test_late_photo_during_a_captioned_album_gives_one_listing_with_every_photo(self):
        """Diff: two listings (c1 c2 late) and (c1 c2)."""
        bad = []
        for delay in (1.0, 2.5, 4.0):
            uid = self.broker()
            mg = f"mgC{int(delay * 10)}"
            n = await self._during(uid, "_process_buffer", ["c1", "c2"], TA, delay, mg)
            rows = self.rows(uid)
            photos = sorted(p for r in rows for p in r["photo_file_ids"])
            self.assertGreaterEqual(n, 1, "the injection point never ran")
            if len(rows) != 1 or photos != ["c1", "c2", "late"] or self.kept(uid):
                bad.append((delay, self.shape(uid)))
        self.assertEqual(bad, [], f"late photo during processing: {bad}")

    async def test_late_photo_during_a_loose_album_gives_one_kept_row_with_every_photo(self):
        """Diff: two kept rows (d1 d2 late) and (d1 d2)."""
        bad = []
        for delay in (1.0, 2.5, 4.0):
            uid = self.broker()
            mg = f"mgD{int(delay * 10)}"
            n = await self._during(uid, "_keep_and_tell", ["d1", "d2"], None, delay, mg)
            self.assertGreaterEqual(n, 1, "the injection point never ran")
            kept = self.kept(uid)
            photos = sorted(self.kept_photos(uid))
            if len(kept) != 1 or photos != ["d1", "d2", "late"] or self.rows(uid):
                bad.append((delay, self.shape(uid)))
        self.assertEqual(bad, [], f"late photo during keeping: {bad}")


# ======================================================================================
# 8. Merge refused at the hourly cap keeps both rows
# ======================================================================================
class TestH8_MergeAtCap(R4Case):

    async def _merge_refused(self, photos, mg_id=None):
        uid = self.broker()
        if mg_id:
            await self.fwd_album(uid, photos, mg_id=mg_id, gap=6)
        else:
            await self.fwd_photo(uid, photos[0], gap=6)
        mark = len(self.outbox)
        await self.fwd_text(uid, TA, gap=6)
        btn = self.button("paste:merge:", mark=mark)
        with patch.object(feat_intake.listing_rules, "listing_rate_limit_attempt",
                          lambda *a, **k: {"text_vi": "HET HAN MUC"}):
            mark2 = len(self.outbox)
            await self.cb(uid, btn)
        await self.drain()
        return uid, mark2

    async def test_merge_refused_at_cap_keeps_text_row_and_photo_row_and_tells_the_broker(self):
        """Diff: the photo row is deleted before the cap is checked (photo lost)."""
        bad = []
        for photos, mg in ((["m1"], None), (["m1", "m2"], "mgM")):
            uid, mark2 = await self._merge_refused(photos, mg)
            kept = self.kept(uid)
            has_text = [r for r in kept if "2PN" in (r.get("raw_text") or "")]
            has_photos = sorted(self.kept_photos(uid))
            told = any("HET HAN MUC" in (m.get("text") or "") for m in self.outbox[mark2:])
            if len(has_text) != 1 or has_photos != sorted(photos) or self.rows(uid) or not told:
                bad.append((photos, self.shape(uid), told))
        self.assertEqual(bad, [], f"merge at cap lost something: {bad}")


# ======================================================================================
# 9. Held / rejected / over-cap / wording / reply target
# ======================================================================================
class TestH9_Misc(R4Case):

    async def test_9a_late_photo_of_an_album_under_a_paste_question_joins_the_hold(self):
        """Diff: the late photo becomes its own kept row (h3), the hold keeps only h1 h2."""
        uid = self.broker()
        await self.fwd_text(uid, TA, gap=6)
        mark = len(self.outbox)
        await self.fwd_album(uid, ["h1", "h2"], mg_id="mgH", gap=6)
        self.assertEqual(self.question_count(mark), 1)
        self.clock.advance(3)
        await feat_intake.on_photo(
            self._forward(uid, CH, 3600, photo_ids=["h3"], media_group_id="mgH"), self.ctx(uid))
        await self.drain()
        self.assertEqual(self.question_count(mark), 1, "a second question was asked")
        self.assertEqual([r for r in self.kept(uid) if not (r.get("raw_text") or "").strip()], [],
                         f"late photo made its own row: {self.shape(uid)}")
        self.assertEqual([sorted(h) for h in self.holds(uid)], [["h1", "h2", "h3"]])
        await self.cb(uid, self.button("paste:pick:", mark=mark))
        self.assertEqual(sorted(self.listing_with(uid, "2PN")["photo_file_ids"]), ["h1", "h2", "h3"])

    async def test_9b_late_photo_of_a_refused_album_leaves_no_row_and_asks_no_description(self):
        """Diff: the late member becomes a kept photo row and the bot asks for a description."""
        bad = []
        for k, caption in (("moto", CORPUS[9]), ("iphone", r3.SALE_POSTS["iphone"])):
            for delay in (2.5, 4.0):
                uid = self.broker()
                mg = f"mgR{k}{int(delay)}"
                await feat_intake.on_photo(
                    self._forward(uid, CH, 3600, photo_ids=["r1"], caption=caption, media_group_id=mg),
                    self.ctx(uid))
                await self.drain()
                mark = len(self.outbox)
                self.clock.advance(delay)
                await feat_intake.on_photo(
                    self._forward(uid, CH, 3600, photo_ids=["r2"], media_group_id=mg), self.ctx(uid))
                await self.drain()
                asked = [m["text"] for m in self.replies(mark) if "mô tả" in m["text"] or "text" in m["text"].lower()]
                if self.kept(uid) or self.rows(uid) or asked:
                    bad.append((k, delay, self.shape(uid), asked))
        self.assertEqual(bad, [], f"late photo of a refused album: {bad}")

    async def test_9c_over_the_photo_cap_the_refusal_is_sent_once_per_burst(self):
        """Diff: one refusal per photo (3 photos, 3 refusals)."""
        bad = []
        for burst in (3, 5):
            uid = self.broker()
            await self.fwd_photo(uid, "c0", caption=TA)
            for i in range(1, MAX_PHOTOS):
                await self.fwd_photo(uid, f"c{i}")
            self.assertEqual(len(self.listing_with(uid, "2PN")["photo_file_ids"]), MAX_PHOTOS)
            mark = len(self.outbox)
            for i in range(burst):
                await self.fwd_photo(uid, f"over{i}")
            refusals = [m for m in self.replies(mark) if m["text"] == REASON_MESSAGES["too_many"]]
            if len(refusals) != 1:
                bad.append((burst, len(refusals)))
        self.assertEqual(bad, [], f"over-cap refusals per burst: {bad}")

    async def test_9d_a_refusal_message_does_not_repeat_a_phrase(self):
        """Diff: 'không giống tin cho thuê, không giống tin cho thuê nhà'."""
        bad = []
        cases = [("fwd", r3.SALE_POSTS["iphone"]), ("fwd", CORPUS[9]), ("hand", "tìm căn 2PN Sơn Trà"),
                 ("hand", "Bán xe SH 60tr nha"), ("hand", "ok"), ("fwd", "Bán ô tô Vios 2018 giá 350tr nha")]
        for how, text in cases:
            uid = self.broker()
            mark = len(self.outbox)
            if how == "fwd":
                await self.fwd_text(uid, text)
            else:
                await self.hand_text(uid, text)
            msgs = self.replies(mark)
            self.assertTrue(msgs, f"no refusal sent for {text!r}")
            for m in msgs:
                rep = repeated_ngram(m["text"])
                if rep:
                    bad.append((how, text, rep))
        self.assertEqual(bad, [], f"refusal repeats a phrase: {bad}")

    async def test_9e_photo_then_forward_text_summary_replies_to_the_forwarded_text(self):
        """Diff: the confirmation summary of a photo-first join has no reply target."""
        uid = self.broker()
        await self.fwd_photo(uid, "pf", gap=6)
        mark = len(self.outbox)
        upd = self._forward(uid, CH, 3600, text=TA)
        want = upd.message.message_id
        self.clock.advance(1)
        await tf.bot.on_text(upd, self.ctx(uid))
        await self.drain()
        summaries = [m for m in self.outbox[mark:]
                     if any((b.callback_data or "").startswith("cfm:save")
                            for row in getattr(m.get("markup"), "inline_keyboard", []) for b in row)]
        self.assertEqual(len(summaries), 1, self.shape(uid))
        self.assertEqual(summaries[0].get("reply_to"), want)


# ======================================================================================
# 10. /huy inside the collection window (guard: the code is right today)
# ======================================================================================
class TestH10_CancelInsideWindow(R4Case):

    async def test_guard_cancel_inside_the_album_window_leaves_nothing_behind(self):
        bad = []
        variants = {
            "loose_fwd": dict(fwd=True, caption=None),
            "captioned_fwd": dict(fwd=True, caption=TA),
            "typed": dict(fwd=False, caption=None),
        }
        for name, v in variants.items():
            uid = self.broker()
            self.clock.advance(1)
            mg = f"mgHu{name}"
            if v["fwd"]:
                upd = self._forward(uid, CH, 3600, photo_ids=["hu1"], caption=v["caption"], media_group_id=mg)
            else:
                upd = tf.MockUpdate(message=self._msg(uid, photo_ids=["hu1"], media_group_id=mg))
            await feat_intake.on_photo(upd, self.ctx(uid))
            mark = len(self.outbox)
            await self.cancel(uid)
            await self.drain(20)
            await self.fire_flush(uid)
            told = bool(self.replies(mark))
            leftovers = [k for k in _media_groups if k.startswith(f"{uid}:")]
            if (self.kept(uid) or self.rows(uid) or leftovers or _buffers.get(uid)
                    or self.ctx(uid).user_data.get("confirming") or not told):
                bad.append((name, self.shape(uid), leftovers, told))
        self.assertEqual(bad, [], f"/huy inside the window left state: {bad}")


NO_RENT_WORD = (
    "Căn hộ 2PN view bán đảo Sơn Trà 12tr/tháng",
    "Studio gần tiệm bánh mì 6tr/tháng",
    "Mặt bằng buôn bán đường Lê Duẩn 25tr/tháng",
    "Studio bán kính 1km tới biển 6tr/tháng",
    "Nhà 2 tầng có bán hầm Hải Châu 15tr/tháng",
    "Can ho 2pn ban dao Son Tra 12tr/thang",
)


def test_monthly_price_with_a_home_word_passes_without_the_word_rent():
    """Most gold posts never say rent: a compound of ban must not refuse them."""
    assert NO_RENT_WORD
    refused = [t for t in NO_RENT_WORD if not listing_parser.is_rental_relevant(t)[0]]
    assert refused == []
