"""REFWD inside the ten-minute window (Opus, 21/11/2026). Spec: .coord/refwd/spec.md (1, 2.1, 2.3) and
.coord/refwd/10min-spec.md. Harness: refwd_common.py (real handlers, temp DB, one fake clock, LISTING_AI=0,
real Nha Tot post POST_P with its three real pictures).

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything here; make the
tests pass by changing product code only.

The bug (Khanh 21/11, approved before prod): the broker sends again the post he made into home N1 a few
minutes ago, but with another set of photo file ids (pasted by hand as text only, photos after; or the album
forwarded again, which gives new file ids). paste_drafts.recent_same_intake returns kind 'different_photos',
route_intake returns 'duplicate_ask' with a dict that has no match_by, and the bot asks the old question
"💡 Tin này giống hệt tin ... còn trống?" with two answers instead of the REFWD question about N1
(spec 2.1: Còn trống / Đã thuê / Bỏ / Căn khác cùng toà / Xem căn). The other REFWD tests always advance the
clock by days, so they never reach this window.

Tests named test_control_* are green on 0929c393 and must stay green; the others are red on 0929c393.

    python -m pytest tests/acceptance/refwd/test_refwd_10min.py -q
Never import this file outside pytest.
"""
import datetime
import pathlib
import sys

_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from refwd_common import FULL_FIELDS, HASH, POST_P, RefwdCase, db, photos  # noqa: E402

OLD_SENTENCE = "giống hệt"


class TenMinuteCase(RefwdCase):
    async def fresh_n1(self, uid):
        """The broker forwards POST_P (album, tag 'a') for the first time: home N1, published now.
        The clock is NOT advanced afterwards: every later step is inside the ten-minute window."""
        mark = await self.forward(uid, tag="a")
        cfm = self.ud(uid).get("confirming")
        if cfm and f"cfm:save:{cfm['listing_id']}" in self.data_since(mark):
            await self.cb(uid, f"cfm:save:{cfm['listing_id']}")
            await self.drain(12)
        ids = self.live_ids(uid)
        self.assertEqual(len(ids), 1, f"fixture: first forward did not make one home: {self.shape(uid)}")
        n1 = ids[0]
        self.seed_hashes(n1, photos("a"))
        if db.get_listing(n1)["status"] != "submitted":
            self.complete(n1, uid)
        self.assertEqual(db.get_listing(n1)["photo_file_ids"], list(photos("a")), "fixture: N1 photos")
        return n1

    async def hand_paste_text(self, uid, text=POST_P):
        """Pasted by hand (no forward), text only. A summary card on the way is saved, as a broker would."""
        mark = len(self.outbox)
        await self.hand_text(uid, text)
        await self.drain(12)
        await self._save_card(uid, mark)
        return mark

    async def _save_card(self, uid, mark):
        cfm = self.ud(uid).get("confirming")
        if (cfm and f"cfm:save:{cfm['listing_id']}" in self.data_since(mark)
                and not [d for d in self.data_since(mark) if d.startswith("dup:")]):
            await self.cb(uid, f"cfm:save:{cfm['listing_id']}")
            await self.drain(12)

    def texts(self, mark):
        return [(m.get("text") or "") for m in self.messages(mark)]

    def assert_not_old_question(self, mark, why):
        old = [t[:200] for t in self.texts(mark) if OLD_SENTENCE in t]
        self.assertEqual(old, [], f"{why}: the old 'Tin này giống hệt ...' question is still asked")

    def assert_refwd(self, uid, mark, n1, before, why):
        self.assert_not_old_question(mark, why)
        self.assert_same_post_notice(mark, n1, why)
        self.assertEqual(len(self.message_with_button_for(mark, n1)), 1,
                         f"{why}: more than one message about N1: {[t[:120] for t in self.texts(mark)]}")
        self.assertEqual(self.live_ids(uid), before, f"{why}: a home was made: {self.shape(uid)}")


class TestInsideTenMinutes(TenMinuteCase):
    async def test_t1_hand_pasted_text_30_seconds_later_asks_about_n1(self):
        """Red on 0929c393: route_intake -> recent_same_intake kind 'different_photos' (N1 has 3 file ids,
        the paste none) -> 'duplicate_ask' without match_by -> 'Tin này giống hệt tin ...' + 2 answers."""
        uid = self.broker(phone="0905123456")
        n1 = await self.fresh_n1(uid)
        before = self.live_ids(uid)
        self.clock.advance(30)
        mark = await self.hand_paste_text(uid)
        self.assert_refwd(uid, mark, n1, before, "hand text +30 s")

    async def test_t2_hand_pasted_text_9_minutes_50_later_asks_about_n1(self):
        """Red on 0929c393: as t1, at the far edge of the window (590 s < 600 s)."""
        uid = self.broker(phone="0905123456")
        n1 = await self.fresh_n1(uid)
        before = self.live_ids(uid)
        self.clock.advance(9 * 60 + 50)
        mark = await self.hand_paste_text(uid)
        self.assert_refwd(uid, mark, n1, before, "hand text +9 min 50 s")

    async def test_t3_album_forwarded_again_with_new_file_ids_asks_about_n1(self):
        """Red on 0929c393: a re-forwarded album has NEW file ids with the SAME pictures (same dHash/pHash).
        Spec 1 rule 4 compares pictures by hash, never by Telegram file id, so this is the same content;
        recent_same_intake compares file ids -> 'different_photos', match_by None (measured: route_intake
        forwarded=True -> duplicate_ask) -> 'Tin này có vẻ giống tin ... +3 ảnh mới' with Vẫn tạo mới."""
        uid = self.broker(phone="0905123456")
        n1 = await self.fresh_n1(uid)
        before = self.live_ids(uid)
        self.clock.advance(120)
        mark = await self.forward(uid, tag="b")
        self.assert_refwd(uid, mark, n1, before, "album again, new file ids, +2 min")

    async def test_t4_text_first_then_its_photos_20_seconds_later_is_one_question(self):
        """Red on 0929c393: the text alone gets the old 'giống hệt' question (as t1). Expected: one REFWD
        question about N1; the photos that follow (same pictures, new file ids) make no home and no second
        question."""
        uid = self.broker(phone="0905123456")
        n1 = await self.fresh_n1(uid)
        before = self.live_ids(uid)
        self.clock.advance(30)
        mark = len(self.outbox)
        await self.hand_text(uid, POST_P)
        await self.drain(12)
        self.clock.advance(20)
        await self.album(uid, list(photos("c")), caption=None, mg_id="late-hand")
        await self.fire_media(uid)
        await self.drain(12)
        await self._save_card(uid, mark)
        self.assert_refwd(uid, mark, n1, before, "text then photos 20 s later")
        self.assertEqual([d for d in self.dup_buttons(mark) if d.startswith("dup:save")], [],
                         "the late photos opened a usual duplicate question")


    # 01/12 (INTAKE2 tests): the 10-minute REFWD question at the two doors t1-t4 did not cover, so the four doors of
    # tests/acceptance/intake2/test_intake_matrix_taps.py (forward album t3, hand text t1/t2, forward text t5,
    # hand album t6) are all covered inside the window.
    async def test_t5_text_only_forward_60_seconds_later_asks_about_n1(self):
        uid = self.broker(phone="0905123456")
        n1 = await self.fresh_n1(uid)
        before = self.live_ids(uid)
        self.clock.advance(60)
        mark = await self.forward(uid, door="text")
        await self._save_card(uid, mark)
        self.assert_refwd(uid, mark, n1, before, "forward text +60 s")

    async def test_t6_hand_album_with_caption_60_seconds_later_asks_about_n1(self):
        uid = self.broker(phone="0905123456")
        n1 = await self.fresh_n1(uid)
        before = self.live_ids(uid)
        self.clock.advance(60)
        mark = await self.forward(uid, tag="b", door="hand_album")
        self.assert_refwd(uid, mark, n1, before, "hand album +60 s, new file ids")


class TestControlsTenMinutes(TenMinuteCase):
    async def test_control_same_file_ids_inside_ten_minutes_is_still_a_repeat(self):
        """Green on 0929c393 and must stay green (spec 1 table, row '10 phút, cùng file_id'): N1 published,
        the same forward with the SAME file ids 30 s later -> 'đã gửi nội dung này rồi', no question."""
        uid = self.broker(phone="0905123456")
        await self.fresh_n1(uid)
        before = self.live_ids(uid)
        self.clock.advance(30)
        mark = len(self.outbox)
        await self.fwd_album(uid, list(photos("a")), caption=POST_P, mg_id="again-same-ids")
        await self.fire_media(uid)
        await self.drain(12)
        self.assertEqual(self.dup_buttons(mark), [], f"repeat asked a question: {self.dup_buttons(mark)}")
        self.assertTrue(any("đã gửi nội dung này rồi" in t for t in self.texts(mark)),
                        [t[:120] for t in self.texts(mark)])
        self.assertEqual(self.live_ids(uid), before, self.shape(uid))

    async def test_control_web_create_with_pasted_text_inside_ten_minutes_is_409_same_post(self):
        """Web does not go through route_intake / recent_same_intake (docstring of recent_same_intake):
        api.create_listing -> write_core.submit_listing -> db.find_same_post, no time window. So inside
        ten minutes the mini app already gets 409 same_post naming N1; must stay so after the bot fix."""
        from db import listings as db_listings
        from webapp import api
        uid = self.broker(phone="0905123456")
        n1 = await self.fresh_n1(uid)
        before = self.live_ids(uid)
        self.clock.advance(60)
        parsed = {k: v for k, v in (db.get_listing(n1)["parsed"] or {}).items()
                  if k in ("price_vnd", "bedrooms", "area_m2", "district", "street", "property_type",
                           "primary_phone")}
        url = "/media/" + "f" * 32 + ".jpg"
        db_listings.save_web_photo_hash(url, uid, *HASH["a0"])
        fields = dict(parsed, **FULL_FIELDS, available_from=datetime.date.today().isoformat(),
                      photo_add_urls=[url])
        body, status = api.create_listing(uid, {"fields": fields, "raw_text": POST_P})
        self.assertEqual(status, 409, body)
        self.assertEqual(body.get("error"), "same_post", body)
        self.assertEqual((body.get("same_post") or {}).get("id"), n1, body)
        self.assertEqual(self.live_ids(uid), before, "web saved a home")
