"""FWDFIX round 3 acceptance tests (Sonnet, 31/10; gate rules G10-G12: meaning, not sentences).

Source: .coord/brokersim/rootcause-2026-10-31.md, section "Loi 2", plus the album findings of the
broker simulation (late album photos, text arriving inside an album).
Every test enters through the real handlers (bot.on_text / feat_intake.on_photo) with the
harness of tests/acceptance/fwdfix/test_fwdfix.py. Time is one fake clock on time.time and
nothing is sped up, so no boundary noise: a gap is either clearly inside or clearly past the
album window. No test pins a sentence; they check whether a listing was produced, which
photos it holds, and how many rows exist.

Every test is red on the FWDFIX diff except the ones whose name starts with test_guard_
(those pass today and must keep passing).

Run it from a copy of the tree, with this file placed beside test_fwdfix.py:
    LISTING_AI=0 BOT_DB_PATH=<temp file> python -m pytest <this file>
"""
import json
import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
for _p in (_HERE, _HERE.parent / "tests"):
    if (_p / "test_fwdfix.py").exists() and str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

os.environ["LISTING_AI"] = "0"

import test_fwdfix as base  # noqa: E402  (sets up the repo paths and the temp DB first)
from test_fwdfix import FwdCase, CORPUS, tf  # noqa: E402

feat_intake = tf.feat_intake
listing_parser = __import__("intake.parser", fromlist=["x"])

# --------------------------------------------------------------------------------------
# Posts that are NOT rentals: someone selling a thing and saying "nha" to be friendly.
# Written by hand from the owner's description (iPhone, SH scooter, car, laptop).
# --------------------------------------------------------------------------------------
SALE_POSTS = {
    "iphone": "Bán iPhone 14 Pro Max 256GB còn bảo hành, giá 15tr, quý khách nha. LH 0905123456",
    "xe_sh": "Bán xe SH 150i đời 2020 chính chủ giá 60tr, ai cần liên hệ nha 0905123456",
    "oto": "Bán ô tô Vios 2018 số tự động giá 350tr, quý khách nha. LH 0905123456",
    "laptop": "Bán laptop Dell XPS 13 cấu hình mạnh giá 12tr, quý khách nha 0905123456",
}
# Rentals written without accents, with the bare word "nha" meaning the house. Must still pass.
RENTAL_NO_ACCENT = [
    "cho thue nha 2 tang gia 15tr khu Son Tra lien he 0905123456",
    "cho thue nha 2 tang",
]
RENTAL_ACCENT = "Cho thuê nhà 2 tầng 15tr/tháng Sơn Trà liên hệ 0905123456"

GOLD_POSTS = Path(r"D:\TrueNest\TrueNestPARSEGOLD\gold_posts.json")
# Gold posts that is_rental_relevant rejects TODAY (measured 31/10 on the FWDFIX diff).
# Decision for the lane: the change must not move any gold post, so the allowed exceptions are none.
GOLD_REJECTED_TODAY = {
    "rid:grp:28675697515417117", "rid:grp:28603263622660507", "nt:134698397", "nt:134842140",
}
GOLD_ALLOWED_EXCEPTIONS = set()


class R3Case(FwdCase):
    def produced(self, uid):
        ud = self.ctx(uid).user_data
        return bool(self.rows(uid) or self.kept(uid) or ud.get("confirming") or ud.get("confirming_queue"))

    async def hand_text(self, uid, text):
        await self.text(uid, text)
        await self.fire_flush(uid)

    async def album_with_gaps(self, uid, ids, mg, caption, gap, source=base.CHANNEL):
        """Forward an album whose photos arrive `gap` seconds apart (clock only, no speed-up).
        The album window is 2 s: inside it the flush task is pushed back by the next photo (so no
        drain), past it the flush has already happened (so drain) before the next photo."""
        window = float(feat_intake.MEDIA_GROUP_WINDOW)
        past = gap > window
        for i, fid in enumerate(ids):
            if i:
                self.clock.advance(gap)
            await feat_intake.on_photo(
                self._forward(uid, source, 3600, photo_ids=[fid], caption=caption if i == 0 else None,
                              media_group_id=mg), self.ctx(uid))
            if past:
                await self.drain()
        await self.drain()


# ======================================================================================
# A. Not-a-rental filter: bare "nha" must stop meaning "house"
# ======================================================================================
class TestA_SaleFilter(R3Case):

    def test_a1_verdict_rejects_every_sale_post(self):
        passed = [k for k, v in SALE_POSTS.items() if listing_parser.is_rental_relevant(v)[0]]
        self.assertEqual(passed, [], f"sale posts judged as rentals: {passed}")

    async def test_a2_hand_paste_refuses_sale_posts(self):
        made = []
        for k, v in SALE_POSTS.items():
            uid = self.broker()
            await self.hand_text(uid, v)
            if self.produced(uid):
                made.append(k)
        self.assertEqual(made, [], f"hand paste turned sale posts into listings: {made}")

    async def test_a3_forward_text_refuses_sale_posts(self):
        made = []
        for k, v in SALE_POSTS.items():
            uid = self.broker()
            await self.fwd_text(uid, v, source="Kênh Chợ")
            if self.produced(uid):
                made.append(k)
        self.assertEqual(made, [], f"forwarded sale text became a listing: {made}")

    async def test_a4_forward_photo_caption_refuses_sale_posts(self):
        made = []
        for k, v in SALE_POSTS.items():
            uid = self.broker()
            await self.fwd_photo(uid, f"ph-{k}", caption=v, source="Kênh Chợ")
            if self.produced(uid):
                made.append(k)
        self.assertEqual(made, [], f"forwarded captioned photo became a listing: {made}")

    async def test_a5_forward_album_caption_refuses_sale_posts(self):
        made = []
        for i, (k, v) in enumerate(SALE_POSTS.items()):
            uid = self.broker()
            await self.fwd_album(uid, [f"al-{k}-1", f"al-{k}-2"], caption=v, mg_id=f"mgA{i}", source="Kênh Chợ")
            if self.produced(uid):
                made.append(k)
        self.assertEqual(made, [], f"forwarded sale album became a listing: {made}")

    async def test_a6_refused_sale_post_still_tells_the_broker(self):
        """Meaning check only: the broker is not left in silence (some message was sent)."""
        uid = self.broker()
        await self.fwd_text(uid, SALE_POSTS["iphone"], source="Kênh Chợ")
        self.assertFalse(self.produced(uid), self.shape(uid))
        self.assertTrue(any(m["kind"] == "send" for m in self.outbox), "no reply to the broker")

    # ---- guards: pass today, must keep passing ----
    def test_guard_gold_300_verdicts_do_not_move(self):
        if not GOLD_POSTS.exists():
            self.skipTest("PARSEGOLD gold_posts.json not on this machine")
        posts = json.loads(GOLD_POSTS.read_text(encoding="utf-8"))
        self.assertEqual(len(posts), 300)
        rejected = {p["id"] for p in posts if not listing_parser.is_rental_relevant(p["text"])[0]}
        moved = (rejected ^ GOLD_REJECTED_TODAY) - GOLD_ALLOWED_EXCEPTIONS
        self.assertEqual(moved, set(), f"gold posts whose verdict changed: {sorted(moved)}")

    def test_guard_unaccented_rentals_with_bare_nha_still_pass(self):
        bad = [t for t in RENTAL_NO_ACCENT + [RENTAL_ACCENT] if not listing_parser.is_rental_relevant(t)[0]]
        self.assertEqual(bad, [], f"rentals wrongly refused: {bad}")

    async def test_guard_unaccented_rental_survives_hand_paste_and_forward(self):
        text = RENTAL_NO_ACCENT[0]
        hand, fwd = self.broker(), self.broker()
        await self.hand_text(hand, text)
        await self.fwd_text(fwd, text)
        self.assertTrue(self.produced(hand), "hand paste dropped an unaccented rental")
        self.assertTrue(self.produced(fwd), "forward dropped an unaccented rental")

    def test_guard_real_corpus_motorbike_and_rentals_keep_verdict(self):
        self.assertFalse(listing_parser.is_rental_relevant(CORPUS[9])[0])
        stopped = [n for n in sorted(set(CORPUS) - {9}) if not listing_parser.is_rental_relevant(CORPUS[n])[0]]
        self.assertEqual(stopped, [])


# ======================================================================================
# B. The gate also guards the photo-first path and the hand captioned photo
# ======================================================================================
class TestB_PhotoPathsGate(R3Case):

    async def test_b1_hand_photo_then_motorbike_text_makes_no_listing(self):
        uid = self.broker()
        await self.photo(uid, "bike-p")
        await self.hand_text(uid, CORPUS[9])
        self.assertEqual(self.rows(uid), [], f"photo first + sale text became a listing: {self.shape(uid)}")
        self.assertIsNone(self.ctx(uid).user_data.get("confirming"), self.shape(uid))

    async def test_b2_hand_photo_with_motorbike_caption_makes_no_listing(self):
        uid = self.broker()
        await self.photo(uid, "bike-c", caption=CORPUS[9])
        await self.fire_flush(uid)
        self.assertEqual(self.rows(uid), [], f"captioned sale photo became a listing: {self.shape(uid)}")
        self.assertIsNone(self.ctx(uid).user_data.get("confirming"), self.shape(uid))

    async def test_b3_hand_photo_then_each_sale_post_makes_no_listing(self):
        made = []
        for k, v in SALE_POSTS.items():
            uid = self.broker()
            await self.photo(uid, f"sp-{k}")
            await self.hand_text(uid, v)
            if self.rows(uid):
                made.append(k)
        self.assertEqual(made, [], f"photo-first sale posts became listings: {made}")

    async def test_b4_hand_photo_with_each_sale_caption_makes_no_listing(self):
        made = []
        for k, v in SALE_POSTS.items():
            uid = self.broker()
            await self.photo(uid, f"sc-{k}", caption=v)
            await self.fire_flush(uid)
            if self.rows(uid):
                made.append(k)
        self.assertEqual(made, [], f"captioned sale photos became listings: {made}")

    async def test_b5_forward_photo_then_sale_text_makes_no_listing(self):
        made = []
        for k, v in SALE_POSTS.items():
            uid = self.broker()
            await self.fwd_photo(uid, f"fp-{k}", source="Kênh Chợ")
            await self.fwd_text(uid, v, source="Kênh Chợ")
            if self.rows(uid):
                made.append(k)
        self.assertEqual(made, [], f"forward photo then sale text became listings: {made}")

    # ---- guards ----
    async def test_guard_hand_photo_then_real_rental_text_still_makes_one_listing(self):
        uid = self.broker()
        await self.photo(uid, "okp")
        await self.hand_text(uid, base.TEXT_A)
        rows = self.rows(uid)
        self.assertEqual(len(rows), 1, self.shape(uid))
        self.assertEqual(rows[0]["photo_file_ids"], ["okp"])

    async def test_guard_hand_photo_with_real_rental_caption_still_makes_one_listing(self):
        uid = self.broker()
        await self.photo(uid, "okc", caption=base.TEXT_A)
        await self.fire_flush(uid)
        rows = self.rows(uid)
        self.assertEqual(len(rows), 1, self.shape(uid))
        self.assertEqual(rows[0]["photo_file_ids"], ["okc"])


# ======================================================================================
# C. Late photos of one album (same media_group_id) join the listing made from the album
# ======================================================================================
class TestC_LateAlbumPhotos(R3Case):

    def _assert_one_complete(self, uid, ids):
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ids, self.shape(uid))
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
        self.assertEqual(self.kept(uid), [], f"stray draft: {self.shape(uid)}")
        self.assert_no_listing_without_text(uid)

    async def test_c1_photos_2_1_seconds_apart_all_land_in_one_listing(self):
        uid = self.broker()
        await self.album_with_gaps(uid, ["l1", "l2", "l3"], "mgL", base.TEXT_A, gap=2.1)
        self._assert_one_complete(uid, ["l1", "l2", "l3"])

    async def test_c2_photos_4_seconds_apart_all_land_in_one_listing(self):
        uid = self.broker()
        await self.album_with_gaps(uid, ["l1", "l2", "l3"], "mgL", base.TEXT_A, gap=4.0)
        self._assert_one_complete(uid, ["l1", "l2", "l3"])

    async def test_c3_late_photo_goes_to_its_own_album_not_to_a_newer_one(self):
        """Album A is made, album B is made, then one more photo of A arrives: it belongs to A."""
        uid = self.broker()
        await self.album_with_gaps(uid, ["x1", "x2"], "mgA", base.TEXT_A, gap=0.5)
        await self.album_with_gaps(uid, ["y1", "y2"], "mgB", base.TEXT_B, gap=0.5)
        self.clock.advance(base.OUTSIDE)
        await feat_intake.on_photo(self._forward(uid, base.CHANNEL, 3600, photo_ids=["x3"], media_group_id="mgA"),
                                   self.ctx(uid))
        await self.drain()
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["x1", "x2", "x3"], self.shape(uid))
        self.assertEqual(self.listing_with(uid, "3PN")["photo_file_ids"], ["y1", "y2"], self.shape(uid))
        self.assertEqual(self.kept(uid), [], self.shape(uid))

    async def test_c4_several_late_photos_all_join(self):
        uid = self.broker()
        await self.album_with_gaps(uid, ["s1", "s2"], "mgL", base.TEXT_A, gap=0.5)
        for fid in ("s3", "s4"):
            self.clock.advance(3.0)
            await feat_intake.on_photo(self._forward(uid, base.CHANNEL, 3600, photo_ids=[fid], media_group_id="mgL"),
                                       self.ctx(uid))
            await self.drain()
        self._assert_one_complete(uid, ["s1", "s2", "s3", "s4"])

    # ---- guards ----
    async def test_guard_photos_1_9_seconds_apart_are_one_listing(self):
        uid = self.broker()
        await self.album_with_gaps(uid, ["l1", "l2", "l3"], "mgL", base.TEXT_A, gap=1.9)
        self._assert_one_complete(uid, ["l1", "l2", "l3"])

    async def test_guard_two_albums_with_different_group_ids_stay_two_listings(self):
        uid = self.broker()
        await self.album_with_gaps(uid, ["x1", "x2"], "mgA", base.TEXT_A, gap=0.5)
        self.clock.advance(base.OUTSIDE)
        await self.album_with_gaps(uid, ["y1", "y2", "y3"], "mgB", base.TEXT_B, gap=0.5)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["x1", "x2"], self.shape(uid))
        self.assertEqual(self.listing_with(uid, "3PN")["photo_file_ids"], ["y1", "y2", "y3"], self.shape(uid))
        self.assertEqual(len(self.rows(uid)), 2)


# ======================================================================================
# D. Text arriving in the middle of an album
# ======================================================================================
class TestD_TextInsideAlbum(R3Case):

    async def _scenario(self, uid, mg="mgD", text=base.TEXT_A, ids=("d1", "d2", "d3")):
        """photo 1, photo 2, the post text (forwarded, no group id), photo 3 - each 0.5 s apart,
        so all of it sits inside the 2 s album window (no drain until the end)."""
        def send(fid):
            return feat_intake.on_photo(
                self._forward(uid, base.CHANNEL, 3600, photo_ids=[fid], media_group_id=mg), self.ctx(uid))
        await send(ids[0])
        self.clock.advance(0.5)
        await send(ids[1])
        self.clock.advance(0.5)
        await tf.bot.on_text(self._forward(uid, base.CHANNEL, 3600, text=text), self.ctx(uid))
        self.clock.advance(0.5)
        await send(ids[2])
        await self.drain()

    async def test_guard_d1_text_in_the_middle_gives_one_listing_with_three_photos(self):
        uid = self.broker()
        await self._scenario(uid)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["d1", "d2", "d3"], self.shape(uid))
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))

    async def test_guard_d2_text_in_the_middle_leaves_no_stray_draft(self):
        uid = self.broker()
        await self._scenario(uid)
        self.assertEqual(self.kept(uid), [], f"stray draft: {self.shape(uid)}")
        self.assert_no_listing_without_text(uid)

    async def test_guard_d3_text_in_the_middle_then_a_different_post_keeps_posts_apart(self):
        """Album A has its text in the middle; a later, different post B stays its own listing."""
        uid = self.broker()
        await self._scenario(uid)
        await self.fwd_text(uid, base.TEXT_B, gap=base.OUTSIDE)
        await self.fwd_photo(uid, "pB", gap=1.0)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["d1", "d2", "d3"], self.shape(uid))
        self.assertEqual(self.listing_with(uid, "3PN")["photo_file_ids"], ["pB"], self.shape(uid))

    async def test_d4_text_arrives_then_third_photo_comes_after_the_album_window(self):
        """photo 1, photo 2, text 1 s later (album flushes after the text), photo 3 of the same
        group 1.5 s after the text. Still one listing with three photos, nothing stray."""
        uid = self.broker()
        send = lambda fid: feat_intake.on_photo(
            self._forward(uid, base.CHANNEL, 3600, photo_ids=[fid], media_group_id="mgD"), self.ctx(uid))
        await send("d1")
        self.clock.advance(0.5)
        await send("d2")
        self.clock.advance(1.0)
        await tf.bot.on_text(self._forward(uid, base.CHANNEL, 3600, text=base.TEXT_A), self.ctx(uid))
        await self.drain()
        self.clock.advance(1.5)
        await send("d3")
        await self.drain()
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["d1", "d2", "d3"], self.shape(uid))
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
        self.assertEqual(self.kept(uid), [], f"stray draft: {self.shape(uid)}")

    async def test_d5_album_closed_then_text_then_late_photo_of_same_group(self):
        """The album (no caption) closes by itself, the post text follows, then one more photo of the
        same group arrives. One listing, three photos, no stray draft."""
        uid = self.broker()
        send = lambda fid: feat_intake.on_photo(
            self._forward(uid, base.CHANNEL, 3600, photo_ids=[fid], media_group_id="mgD"), self.ctx(uid))
        await send("d1")
        self.clock.advance(0.5)
        await send("d2")
        await self.drain()
        self.clock.advance(2.5)
        await tf.bot.on_text(self._forward(uid, base.CHANNEL, 3600, text=base.TEXT_A), self.ctx(uid))
        await self.drain()
        self.clock.advance(0.5)
        await send("d3")
        await self.drain()
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["d1", "d2", "d3"], self.shape(uid))
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
        self.assertEqual(self.kept(uid), [], f"stray draft: {self.shape(uid)}")

    # ---- guards ----
    async def test_guard_photos_without_group_id_still_join_the_text(self):
        """Hand (not forwarded) photos with no group id, then the text: one listing holds them."""
        uid = self.broker()
        await self.photo(uid, "h1")
        await self.photo(uid, "h2")
        await self.hand_text(uid, base.TEXT_A)
        rows = self.rows(uid)
        self.assertEqual(len(rows), 1, self.shape(uid))
        self.assertEqual(sorted(rows[0]["photo_file_ids"]), ["h1", "h2"])

    async def test_guard_album_text_in_caption_is_one_listing(self):
        uid = self.broker()
        await self.fwd_album(uid, ["c1", "c2", "c3"], caption=base.TEXT_A, mg_id="mgC")
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["c1", "c2", "c3"])
        self.assertEqual(len(self.rows(uid)), 1)
