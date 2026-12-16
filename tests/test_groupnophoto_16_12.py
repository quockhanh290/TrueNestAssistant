"""GROUPNOPHOTO 16/12 + NOPHOTODUP 16/12: a group post WITHOUT photos, edited slightly and posted again in another group.

NOPHOTODUP 16/12 (Khanh): a text-only post that matches a home the broker already has on the existing field rule
(bedrooms, price, building or street) is ASKED with the existing question even if the photo that follows is
different; the broker decides.  Cases a, b: asked.  Case c (first card still open) and d (no building, no street:
the field rule has nothing to match) still pin "no question".  Below is the older text.  Real flow, real photo hashes for the first post (album of 3 pictures
from data/demo/img, as groupdup_env_16_12), AI off.

What the tests show (see each assertion):
- a text-only group post never makes a listing by itself: it is KEPT as a paste draft (db.paste_drafts) until a
  photo arrives; no duplicate question is asked at that moment (db/paste_drafts.route_intake runs
  find_same_post, i.e. identical text, and runs find_duplicate_listing only for a FORWARDED post);
- the repost with a changed word / price therefore adds one more paste draft and no hold;
- the field rule of find_duplicate_listing (db/listings.py) is reached only when the draft gets its photos
  (the listing is made) and at Luu / submit.

Cases (one test per file, about 16 s each): a = this file, b = _b (price 12tr -> 11tr), c = _c (first post
still a draft), d = _d (no building and no street), e = _e (the later photo is one of the first post's pictures).
Run: python -m pytest tests/test_groupnophoto_16_12*.py -q --timeout=120
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import groupdup_env_16_12 as env  # noqa: E402
import db  # noqa: E402

BLD = ("Cho thuê căn hộ 2PN Monarchy, đường Võ Nguyên Giáp, Sơn Trà, 12tr/tháng, full nội thất, hồ bơi.\n"
       "Liên hệ: 0905123456")
BLD_1WORD = BLD.replace("hồ bơi", "hồ bơi 🏊")
BLD_PRICE = BLD.replace("12tr/tháng", "11tr/tháng")
NOBLD = env.POST                      # 2PN Mỹ Khê, Sơn Trà, 12tr: ward + price + bedrooms only
NOBLD_PRICE = env.POST_PRICE


class NoPhotoBase(env.GroupDupBase):
    async def post_text(self, uid, text, chat, title):
        took = await self.group(uid, text=text, chat_id=chat, title=title)
        await self.settle()
        if uid in env.gi._buffers:
            await self.fire_flush(uid)
            await self.settle()
        return took

    async def first_album(self, uid, text, save):
        await self.galbum(uid, ["f-1-a", "f-2-a", "f-3-a"], text, "mg1", chat_id=env.G1, title="Nhom 1")
        await self.settle()
        lid = self.confirming_id(uid)
        if save:
            await self.cb(uid, f"cfm:save:{lid}")
            await self.settle()
            if db.get_listing(lid)["status"] != "submitted":
                db.set_listing_status(lid, "submitted", changed_by="bot")
        return lid

    def drafts(self, uid):
        return [r[0] for r in env.sql("SELECT duplicate_of FROM paste_drafts WHERE broker_id=?", (uid,))]

    async def case(self, first_text, second_text, *, save_first=True, later_photo="f-4-a"):
        uid = self.broker(phone="0905123456")
        lid = await self.first_album(uid, first_text, save_first)
        n0 = len(self.outbox)
        took = await self.post_text(uid, second_text, env.G2, "Nhom 2")
        asked = self.dup_questions(uid)
        self.assertTrue(took)
        out = {"uid": uid, "first": lid, "took": took,
               "listings": len(self.listings_of(uid)), "holds": self.holds_of(uid),
               "drafts": self.drafts(uid), "asked": asked,
               "bot": [(m["text"] or "")[:60] for m in self.outbox[n0:]]}
        # the broker now sends ONE new picture (not among the first post's three) to finish the kept post
        await self.photo(uid, later_photo)
        await self.settle()
        if uid in env.gi._buffers:
            await self.fire_flush(uid)
        await self.settle()
        out["after_photo"] = {"listings": len(self.listings_of(uid)), "holds": self.holds_of(uid),
                              "asked": self.dup_questions(uid), "drafts": self.drafts(uid)}
        cfm = self.ctx(uid).user_data.get("confirming")
        out["card"] = bool(cfm)
        if cfm and cfm["listing_id"] != lid:
            await self.cb(uid, f"cfm:save:{cfm['listing_id']}")
            await self.settle()
        out["after_save"] = {"listings": len(self.listings_of(uid)), "holds": self.holds_of(uid),
                             "asked": self.dup_questions(uid)}
        return out

    def pin_asks_once(self, out, *, first_card_open=False):
        """NOPHOTODUP 16/12 (Khanh): the text-only repost of a home the broker already has is asked at once, with
        the existing question ("Tin này có vẻ giống tin ..."), one hold, no new listing yet; a picture that comes
        later joins the held post and asks nothing more; the broker decides."""
        self.assertEqual((out["listings"], out["holds"], out["drafts"], out["asked"]),
                         (1, [("open", "duplicate")], [None], []), out)
        asked = [t for t in out["bot"] if "có vẻ giống tin" in t]
        self.assertEqual(len(asked), 1, out)
        self.assertEqual(out["after_photo"],
                         {"listings": 1, "holds": [("open", "duplicate")], "asked": [], "drafts": [None]}, out)
        self.assertEqual(out["after_save"],
                         {"listings": 1, "holds": [("open", "duplicate")], "asked": []}, out)

    def pin_no_question(self, out, *, first_card_open=False):
        """Cases that stay unasked (NOPHOTODUP 16/12): the field rule has nothing to match on (no building and
        no street), or the first post's card is still open (route_intake skips a post while a card is pending).
        One more kept draft, no hold; a different photo later makes a second listing, saving asks nothing."""
        self.assertEqual((out["listings"], out["holds"], out["drafts"], out["asked"]), (1, [], [None], []), out)
        self.assertEqual(out["after_photo"],
                         {"listings": 2, "holds": [], "asked": [], "drafts": []}, out)
        self.assertEqual(out["after_save"], {"listings": 2, "holds": [], "asked": []}, out)
        if first_card_open:
            self.assertTrue(any("Bạn gửi ảnh ngay sau tin này" in t or "giữ bài" in t for t in out["bot"]), out)
        else:
            self.assertEqual(out["bot"], ["Em nhận bài của bạn rồi 📥 Em đang đọc..."], out)


class GroupNoPhotoTest(NoPhotoBase):
    async def test_a_one_word_edit(self):
        self.pin_asks_once(await self.case(BLD, BLD_1WORD))

