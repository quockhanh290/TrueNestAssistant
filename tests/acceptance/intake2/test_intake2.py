"""INTAKE2 acceptance tests (Opus, 31/10; gate rules G1, G10-G12: meaning, not sentences).

Spec: .coord/intake2/_task_intake2.md. Source: .coord/brokersim/rootcause-2026-10-31.md (Loi 1,
the rest of Loi 2, Loi 3) and the owner decisions of 31/10, both rounds.
Every test enters through the real handlers (bot.on_text, feat_intake.on_photo, bot.on_callback)
with the FWDFIX harness and its one fake clock. The only rule-level tests call the three shared
functions the spec names, because bot and web must use one function.
No test pins a sentence. The one fixed phrase is the owner's own word for the warning, nhieu gia.

Every test is red on the tree before INTAKE2 except those named test_guard_ and test_d1, which FWDFIX already
satisfies through is_rental_relevant.
Rule numbers come from measure.md; this file is a dev set for the rules, not a gate for them.

Place at tests/acceptance/intake2/test_intake2.py, next to tests/acceptance/fwdfix, then:
    LISTING_AI=0 BOT_DB_PATH=<temp file> python -m pytest tests/acceptance/intake2/test_intake2.py
"""
import json
import os
import sys
from pathlib import Path
from unittest.mock import patch

_HERE = Path(__file__).resolve().parent
_FWD = _HERE.parent / "fwdfix"
if str(_FWD) not in sys.path:
    sys.path.insert(0, str(_FWD))

os.environ["LISTING_AI"] = "0"

import test_fwdfix as base  # noqa: E402  (sets up the repo paths and the temp DB first)
from test_fwdfix import TEXT_A, TEXT_B, TEXT_C  # noqa: E402
from test_fwdfix_r3 import R3Case  # noqa: E402

tf = base.tf
db = base.db
feat_intake = tf.feat_intake
listing_parser = __import__("intake.parser", fromlist=["x"])
GOLD = Path(os.environ.get("GOLD_POSTS_JSON") or r"D:\TrueNest\TrueNestPARSEGOLD\gold_posts.json")

A_PRICE, B_PRICE = 12_000_000.0, 18_000_000.0

# Long enough to be a full post, ordinary wording, nothing shaped to fit a pattern.
RENTER_POSTS = {
    "vi": "Em cần tìm căn hộ 2PN ở Sơn Trà, ngân sách 10-12tr, dọn vào đầu tháng sau. LH 0905111222",
    "broker_for_client": "Khách mình cần thuê studio gần biển Mỹ Khê, tầm 7tr, ở 6 tháng. 0905111223",
    "en": "Hi everyone, I am looking for a 1 bedroom apartment in An Thuong, budget 9M, from December.",
    "plain": "Cần thuê nhà nguyên căn 3PN Hải Châu tầm 15tr, ở lâu dài, gia đình 4 người",
    "ai_co_can": "Ai có căn 2PN Hải Châu 10tr/tháng cho em thuê không ạ, LH 0905111250",
    "priced_ask": "Cần thuê nhà 3PN Hải Châu 15tr/tháng, ở lâu dài. LH 0905111251",
}
SALE_POSTS = {
    "short": "Bán nhà 3 tỷ",
    "apartment": "Bán căn hộ 2PN Sơn Trà giá 2,9 tỷ, sổ hồng chính chủ. LH 0905111224",
    "land": "Cần bán lô đất 100m2 Hòa Xuân, giá 3 tỷ 2, đường 7m5",
    "no_marks": "ban nha 2 tang hai chau gia 4 ty 5",
    "english": "House for sale in Son Tra, 3 floors, 6 billion, full legal papers",
    # Owner, 31/10: a sale with a sitting tenant is refused like any sale.
    "tenant": "Bán căn hộ 2PN Hải Châu 2,9 tỷ, đang cho thuê 12tr/tháng, hợp đồng còn 8 tháng",
    "tenant_short": "Bán 2,9 tỷ, đang cho thuê 12tr",
    "tenant_english": "Apartment for sale in Son Tra, currently rented 11M/month, 3 billion",
    # The pair of a price in billions and a sale word decides, wherever the word sits.
    "mid_sentence": "Nhà đang cho thuê văn phòng 30tr/tháng, chủ muốn bán 7,8 tỷ, Nguyễn Văn Linh. 0905111252",
    "gia_ban": "Căn hộ có sẵn dòng tiền: Panoma 2PN, đang thuê 12tr5, giá bán 3,8 tỷ. LH 0905111253",
    "selling": "Selling a condo currently rented out for 11M VND/month, asking 2.6 billion, 0905111254",
    "buy_with_lease": "Mua nhà tặng luôn hợp đồng thuê: căn 3 tầng gần cầu Rồng, 6,2 tỷ, 0905111255",
    # Next to the both-ways posts below: a tenant in place or a sale and lease back is still a sale.
    "tenant_joined": "Bán căn hộ 2PN Sơn Trà 3 tỷ và đang cho thuê 12tr/tháng. LH 0905111268",
    "lease_back": "Bán nhà 3 tầng Hải Châu 5 tỷ + cho thuê lại 20tr/tháng. LH 0905111269",
    # Gate of 01/11, M29: without the guard against "cho thuê lại" these two read as offered both ways.
    "lease_back_price": "Bán 5 tỷ + cho thuê lại 20tr/tháng, căn 3 tầng Hải Châu. LH 0905111270",
    "lease_back_word": "Bán và cho thuê lại căn 2PN Sơn Trà, giá 3,5 tỷ, thuê lại 12tr/tháng. 0905111273",
}
# Owner, 31/10: one home offered both ways counts as a rental. The first is the real post that raised it.
BOTH_WAYS = {
    "golden_bay": "✨ CĂN HỘ GOLDEN BAY | BÁN & CHO THUÊ | 01 LÊ VĂN DUYỆT, ĐÀ NẴNG ✨\nCăn hộ 2PN, giá bán 3 tỷ, thuê 12tr/tháng. LH 0905111259",
    "ampersand": "BÁN & CHO THUÊ nhà 3PN Hải Châu 5 tỷ, thuê 15tr/tháng. LH 0905111260",
    "and_word": "BÁN VÀ CHO THUÊ 3PN An Thượng, giá bán 4,5 tỷ, giá thuê 18tr. 0905111263",
    "mid_sentence": "Căn hộ 2PN Sơn Trà cần bán & cho thuê, bán 3,2 tỷ, thuê 14tr/tháng. 0905111265",
    "price_between": "Căn hộ 2PN Sơn Trà bán 3,2 tỷ & cho thuê 14tr/tháng, ai cần liên hệ 0905111266",
    "or_price_between": "Nhà 4 tầng Thanh Khê bán 6,2 tỷ, hoặc cho thuê 28tr/tháng. LH 0905111267",
}
# Rent price with bedrooms and no billion: "bán" describes the street. The exception in is_rental_relevant.
NEAR_SHOP = {
    "market": "Nhà nguyên căn 3PN Hải Châu, 15tr, gần chợ có bán đủ thứ, tiện mua bán. LH 0905111271",
    "shop": "2PN Sơn Trà 12tr nội thất đầy đủ, đối diện cửa hàng bán điện thoại. LH 0905111272",
    "food": "Phòng 1PN Mỹ Khê 8 triệu, hẻm có nhiều quán bán đồ ăn. LH 0905111274",
}
SEARCH_WORD_POSTS = ("ai_dang_tim",)
RENTER_WITH_SEARCH_WORD = "Anh chị tìm giúp em căn 2PN Sơn Trà tầm 10tr/tháng, em dọn vào đầu tháng sau ạ"
# Rentals that mention a seeker, a sale or the word for "need"; they stay listings.
OFFERS = {
    "seeks_tenant": "Cần tìm khách thuê căn 2PN Sơn Trà 12tr/tháng, full nội thất. LH 0905111225",
    "ad_question": "Bạn đang tìm căn hộ gần biển? Cho thuê 1PN Mỹ Khê 8tr/tháng, 0905111226",
    "not_for_sale": "Cho thuê nhà 3PN Hải Châu 15tr/tháng, chủ không bán, ở lâu dài. 0905111227",
    "sold_word": "Cho thuê căn hộ gần chợ, tiện mua bán, 2PN Thanh Khê 9tr/tháng. 0905111228",
    # Owner, 31/10: the seeker here is the reader, the writer offers a home.
    "ai_dang_tim": "Ai đang tìm phòng trọ gần Duy Tân thì xem tin này nè: phòng mới, 2tr8/tháng, 0905111238",
    "ai_can_tim": "Ai cần tìm phòng gấp khu Ngũ Hành Sơn thì còn 1 phòng 3tr, mới trống hôm nay. 0905111239",
    "many_seek": "Em thấy nhiều bạn đang tìm phòng Hòa Khánh, em có phòng trọ 2tr2 mới. 0905111240",
    "if_you": "If you are looking for a quiet studio in Da Nang, I have one in Hoa Xuan, 5.5M. 0905111241",
    # A described home at a fixed rent, whoever the opening speaks to.
    "ai_nhu_cau": "Ai có nhu cầu thuê nhà inbox mình nhé: nhà nguyên căn 3PN An Thượng, 18tr/tháng, có sân",
    "ai_can_xem": "Ai đang cần thuê căn hộ cao cấp thì xem: Panoma 3PN, nội thất nhập khẩu, 28tr/tháng. LH 0905111256",
    "ai_no_contact": "Ai tìm phòng cho sinh viên nữ thì xem: phòng sạch có camera, 2tr/người, gần ĐH Sư Phạm.",
    "looking_headline": "Looking for an apartment? Brand new 1BR in An Thuong, 550 USD/month, fully furnished. Contact 0905111257",
    "rent_first": "Cho thuê nhà 4 tầng 28 triệu/tháng Nguyễn Văn Linh, cũng nhận bán 11 tỷ. LH 0905111258",
    "own_a_spot": "Cho thuê mặt bằng 2 tầng 60tr/tháng, cơ hội sở hữu vị trí đẹp, doanh thu 2 tỷ. LH 0905111259",
    "both_ways": "Cho thuê hoặc bán nhà 3PN Hải Châu, thuê 15tr/tháng, bán 5 tỷ. LH 0905111243",
    "ad_headline": "Searching for a family home? Spacious 4BR house in Cam Le, 13M/month. Please call 0905111242",
}
SEVERAL_PRICES = {
    "list": "Cho thuê căn hộ Sơn Trà LH 0905111229\nStudio 6tr/tháng\n1PN 8tr/tháng\n2PN 12tr/tháng",
    "english": "Rooms for rent in Hai Chau, 0905111230\n1BR 7 million/month\n2BR 11 million/month",
    "same_line": "Cho thuê 2 căn An Thượng: căn 1PN giá 8tr, căn 2PN giá 13tr, LH 0905111231",
    # Owner, 31/10: one flat priced by client type or by term still warns.
    "by_client": "Cho thuê căn hộ Sơn Trà 0905111236, khách Việt 9tr/tháng, khách nước ngoài 11tr/tháng",
    "by_term": "Cho thuê 1PN An Thượng LH 0905111237, hợp đồng 6 tháng 10tr, hợp đồng 12 tháng 9tr",
}
# SPLIT70 (6cebcaee): these posts list several home types, so they get the split question, not the warning.
SPLIT_TYPES = ("list", "english")
ONE_PRICE = {
    "deposit": "Cho thuê 2PN An Thượng 12tr/tháng, cọc 24tr, điện 3k5, nước 100k/người. 0905111232",
    "service_fee": "Cho thuê studio Sơn Trà 7tr/tháng, phí quản lý 300k, wifi 100k. LH 0905111233",
    "size": "Cho thuê nhà ngang 5m dài 20m, 3PN Cẩm Lệ, giá 10 triệu/tháng. 0905111234",
    "old_price": "Cho thuê 1PN Hải Châu giảm từ 9tr còn 8tr/tháng, full đồ. LH 0905111235",
}
# Real corrections from the root cause report; "2PN Hải Châu" is the owner's named case.
CORRECTIONS = [
    "giá 13tr", "13tr", "giá 13tr, 2PN", "2PN", "2PN 70m2", "cọc 1 tháng", "đổi quận Hải Châu",
    "Hải Châu", "sđt 0905123456", "2PN Hải Châu", "70m2 2PN giá 13tr", "đường Trần Phú",
    "toà Monarchy, 2PN", "giá 13tr, sđt 0905123456",
]
LONG_POST = ("Căn hộ cao cấp view sông Hàn, nội thất mới hoàn toàn, có hồ bơi và phòng gym, "
             "bảo vệ 24/7, tiện đi lại, phù hợp gia đình nhỏ hoặc chuyên gia nước ngoài ở lâu dài")


class IntakeCase(R3Case):
    def ud(self, uid):
        return self.ctx(uid).user_data

    def confirming_id(self, uid):
        cfm = self.ud(uid).get("confirming")
        self.assertIsNotNone(cfm, f"no summary waiting: {self.shape(uid)}")
        return cfm["listing_id"]

    async def summary_waiting(self, uid, text=TEXT_A, photo="pa"):
        """Hand-paste text and a photo, and let the window close: the summary is now waiting."""
        await self.text(uid, text)
        self.clock.advance(1)
        await self.photo(uid, photo)
        await self.fire_flush(uid)
        lid = self.confirming_id(uid)
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], [photo])
        return lid

    def assert_a_untouched(self, lid, photo="pa"):
        row = db.get_listing(lid)
        self.assertEqual(row["parsed"]["price_vnd"], A_PRICE, "price of the waiting listing changed")
        self.assertEqual(row["photo_file_ids"], [photo], "photos of the waiting listing changed")
        self.assertEqual(row["raw_text"].strip(), TEXT_A, "text of the waiting listing changed")

    def all_records(self, uid):
        """Everything the broker now owns, as raw text and photos, in any state."""
        return [(r.get("raw_text") or "", r.get("photo_file_ids") or [])
                for r in self.rows(uid) + self.kept(uid)]

    def assert_no_hybrid(self, uid):
        for raw, _ in self.all_records(uid):
            self.assertFalse("2PN" in raw and "3PN" in raw, f"hybrid: {self.shape(uid)}")
            self.assertFalse("An Thượng" in raw and "Sơn Trà" in raw, f"hybrid: {self.shape(uid)}")

    def record_with(self, uid, phrase):
        hits = [r for r in self.all_records(uid) if phrase in r[0]]
        self.assertEqual(len(hits), 1, f"want one record with {phrase!r}: {self.shape(uid)}")
        return hits[0]

    def warned(self, mark=0):
        return any("nhiều giá" in (m.get("text") or "").lower() for m in self.outbox[mark:])

    def offers_client(self, mark=0):
        return any(d.startswith("clients:frompost") for d in self.data_since(mark))

    def nothing_made(self, uid):
        self.assertFalse(self.produced(uid), f"something was created: {self.shape(uid)}")

    async def door(self, door, uid, text):
        """Send one post through one entry path, then let every window close."""
        if door == "hand_text":
            await self.hand_text(uid, text)
        elif door == "forward_text":
            await self.fwd_text(uid, text)
            await self.fire_flush(uid)
        elif door == "hand_caption":
            await self.photo(uid, "pz", caption=text)
            await self.fire_flush(uid)
        elif door == "forward_caption":
            await self.fwd_photo(uid, "pz", caption=text)
            await self.fire_flush(uid)
        elif door == "hand_album":
            await self.album(uid, ["z1", "z2"], caption=text, mg_id="z")
            await self.fire_media(uid)
        elif door == "forward_album":
            await self.fwd_album(uid, ["z1", "z2"], caption=text, mg_id="z")
            await self.fire_media(uid)
        else:
            self.fail(door)

    async def fire_media(self, uid):
        """Album windows close by a real short sleep in the task; the harness drains them."""
        await self.drain()
        await self.fire_flush(uid)


DOORS = ["hand_text", "forward_text", "hand_caption", "forward_caption", "hand_album", "forward_album"]


# ======================================================================================
# A. A full post while the summary waits, past the 5 second window
# ======================================================================================
class TestA_PostWhileSummaryWaits(IntakeCase):

    async def test_a1_full_text_keeps_a_and_b_is_kept_as_a_draft(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.hand_text(uid, TEXT_B)
        self.assert_a_untouched(lid)
        self.assertEqual(self.confirming_id(uid), lid, "the summary must stay on A")
        self.assertEqual(len(self.kept(uid)), 1, self.shape(uid))
        self.assertIn("3PN", self.kept(uid)[0]["raw_text"])

    async def test_a2_no_time_limit_on_the_rule(self):
        for gap in (6, 20, 120, 3600):
            with self.subTest(gap=gap):
                uid = self.broker()
                lid = await self.summary_waiting(uid)
                self.clock.advance(gap)
                await self.hand_text(uid, TEXT_B)
                self.assert_a_untouched(lid)
                self.record_with(uid, "3PN")

    async def test_a3_caption_photo_queues_b_behind_a(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.photo(uid, "pb", caption=TEXT_B)
        await self.fire_flush(uid)
        self.assert_a_untouched(lid)
        self.assertEqual(self.confirming_id(uid), lid)
        queue = self.ud(uid).get("confirming_queue") or []
        self.assertEqual(len(queue), 1, self.shape(uid))
        b = db.get_listing(queue[0]["listing_id"])
        self.assertIn("3PN", b["raw_text"])
        self.assertEqual(b["photo_file_ids"], ["pb"])

    async def test_a4_hand_album_with_caption_queues_b_with_all_its_photos(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.album(uid, ["b1", "b2", "b3"], caption=TEXT_B, mg_id="B")
        await self.fire_media(uid)
        self.assert_a_untouched(lid)
        self.assertEqual(sorted(self.record_with(uid, "3PN")[1]), ["b1", "b2", "b3"])

    async def test_a5_b_text_then_b_photo_each_keep_their_own(self):
        """Text and photo of B, the pair repeated at several gaps: two records, nothing crossed."""
        for gap in (6, 20, 120):
            with self.subTest(gap=gap):
                uid = self.broker()
                lid = await self.summary_waiting(uid)
                self.clock.advance(gap)
                await self.text(uid, TEXT_B)
                self.clock.advance(1)
                await self.photo(uid, "pb")
                await self.fire_flush(uid)
                self.assert_a_untouched(lid)
                self.assertEqual(self.record_with(uid, "3PN")[1], ["pb"])

    async def test_a6_full_post_is_not_swallowed_as_highlights(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.ud(uid)["confirming"]["awaiting_highlights"] = True
        self.clock.advance(6)
        await self.hand_text(uid, TEXT_B)
        self.assert_a_untouched(lid)
        self.record_with(uid, "3PN")

    async def test_a7_full_post_is_not_swallowed_as_the_area_answer(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.ud(uid)["confirming"]["awaiting_area"] = True
        self.clock.advance(6)
        await self.hand_text(uid, TEXT_B)
        self.assert_a_untouched(lid)
        self.record_with(uid, "3PN")

    async def test_a8_three_posts_in_a_row_stay_in_order(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.photo(uid, "pb", caption=TEXT_B)
        await self.fire_flush(uid)
        self.clock.advance(6)
        await self.photo(uid, "pc", caption=TEXT_C)
        await self.fire_flush(uid)
        self.assert_a_untouched(lid)
        queue = [db.get_listing(e["listing_id"])["raw_text"] for e in self.ud(uid).get("confirming_queue") or []]
        self.assertEqual(len(queue), 2, self.shape(uid))
        self.assertIn("3PN", queue[0])
        self.assertIn("studio", queue[1])

    async def test_a9_a_long_post_with_no_fields_is_still_a_post(self):
        """The 19 gold posts the field check misses look like this; length alone decides."""
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.hand_text(uid, LONG_POST)
        self.assert_a_untouched(lid)
        self.record_with(uid, "hồ bơi")

    async def asked_area(self, uid):
        """The bot is asking A's next field, not the price."""
        lid = await self.summary_waiting(uid)
        ud = self.ud(uid)
        ud.pop("confirming")
        ud["awaiting"] = {"listing_id": lid, "field": "area_m2", "remaining": [],
                          "optional_followup": True}
        return lid

    async def test_a13_full_post_while_asked_another_field_queues_too(self):
        uid = self.broker()
        lid = await self.asked_area(uid)
        self.clock.advance(6)
        await self.hand_text(uid, TEXT_B)
        self.assert_a_untouched(lid)
        self.record_with(uid, "3PN")
        self.assertIsNone(self.ud(uid).get("awaiting"), "bot still waits for the answer")

    async def test_a14_caption_post_while_asked_another_field_queues_too(self):
        uid = self.broker()
        lid = await self.asked_area(uid)
        self.clock.advance(6)
        await self.photo(uid, "pb", caption=TEXT_B)
        await self.fire_flush(uid)
        self.assert_a_untouched(lid)
        self.assertEqual(self.record_with(uid, "3PN")[1], ["pb"])
        self.assertIsNone(self.ud(uid).get("awaiting"), "bot still waits for the answer")

    async def test_guard_a15_short_answer_stays_on_a(self):
        uid = self.broker()
        lid = await self.asked_area(uid)
        await self.text(uid, "70")
        self.assertEqual(len(self.all_records(uid)), 1, self.shape(uid))
        self.assertEqual(db.get_listing(lid)["raw_text"].strip(), TEXT_A)

    async def test_guard_a10_short_corrections_still_correct_the_summary(self):
        for fix in CORRECTIONS:
            with self.subTest(fix=fix):
                uid = self.broker()
                lid = await self.summary_waiting(uid)
                self.clock.advance(6)
                await self.text(uid, fix)
                self.assertEqual(self.confirming_id(uid), lid)
                self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
                self.assertEqual(self.kept(uid), [])
                self.assertEqual(self.ud(uid).get("confirming_queue") or [], [])

    # đổi theo quyết định Khanh 4/11: mọi mâu thuẫn, kể cả có chữ "nhầm", đều hỏi Đổi/Giữ.
    async def test_guard_a11_correction_changes_the_field(self):
        for correction in ("giá 13tr", "nhầm, giá 13tr"):
            with self.subTest(correction=correction):
                uid = self.broker()
                lid = await self.summary_waiting(uid)
                self.clock.advance(6)
                mark = len(self.outbox)
                await self.text(uid, correction)
                self.assertEqual(
                    db.get_listing(lid)["parsed"]["price_vnd"], A_PRICE)
                # feat_intake.py:_send_supplement_result is the public conflict template.
                # BWFIX G 28/11: câu hỏi nói rõ giá cũ → giá mới.
                self.assertRegex(
                    self.outbox[mark:][-1]["text"],
                    r"^Giá thuê trên thẻ đang là \S+, tin mới ghi \S+ \(\S+ → \S+\)\. Bạn muốn Đổi hay Giữ ạ\?$")
                callbacks = self.data_since(mark)
                self.assertTrue(any(
                    data.startswith("paste:conflict-change:")
                    for data in callbacks))
                self.assertTrue(any(
                    data.startswith("paste:conflict-keep:")
                    for data in callbacks))


# ======================================================================================
# B. Inside 5 seconds: a full post must not join the basket that already holds a post
# ======================================================================================
class TestB_InsideTheWindow(IntakeCase):

    async def basket(self, uid):
        await self.text(uid, TEXT_A)
        self.clock.advance(1)
        await self.photo(uid, "pa")

    async def test_b1_full_text_after_text_and_photo_makes_two(self):
        uid = self.broker()
        await self.basket(uid)
        self.clock.advance(1)
        await self.text(uid, TEXT_B)
        await self.fire_flush(uid)
        self.assert_no_hybrid(uid)
        self.assertEqual(self.record_with(uid, "2PN")[1], ["pa"])
        self.assertEqual(self.record_with(uid, "3PN")[1], [])

    async def test_b2_caption_photo_after_text_and_photo_makes_two(self):
        uid = self.broker()
        await self.basket(uid)
        self.clock.advance(1)
        await self.photo(uid, "pb", caption=TEXT_B)
        await self.fire_flush(uid)
        self.assert_no_hybrid(uid)
        self.assertEqual(self.record_with(uid, "2PN")[1], ["pa"])
        self.assertEqual(self.record_with(uid, "3PN")[1], ["pb"])

    async def test_b3_album_with_caption_after_text_and_photo_makes_two(self):
        uid = self.broker()
        await self.basket(uid)
        self.clock.advance(1)
        await self.album(uid, ["b1", "b2"], caption=TEXT_B, mg_id="B")
        await self.fire_media(uid)
        self.assert_no_hybrid(uid)
        self.assertEqual(self.record_with(uid, "2PN")[1], ["pa"])
        self.assertEqual(sorted(self.record_with(uid, "3PN")[1]), ["b1", "b2"])

    async def test_b4_second_text_then_its_photo_inside_the_window(self):
        uid = self.broker()
        await self.basket(uid)
        self.clock.advance(1)
        await self.text(uid, TEXT_B)
        self.clock.advance(1)
        await self.photo(uid, "pb")
        await self.fire_flush(uid)
        self.assert_no_hybrid(uid)
        self.assertEqual(self.record_with(uid, "2PN")[1], ["pa"])
        self.assertEqual(self.record_with(uid, "3PN")[1], ["pb"])

    async def test_guard_b5_short_correction_inside_the_window_joins(self):
        for fix in ("2PN Hải Châu", "giá 13tr"):
            with self.subTest(fix=fix):
                uid = self.broker()
                await self.basket(uid)
                self.clock.advance(1)
                await self.text(uid, fix)
                await self.fire_flush(uid)
                self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
                self.assertIn(fix, self.rows(uid)[0]["raw_text"])

    async def test_guard_b6_text_with_no_photo_yet_then_more_text_is_one_post(self):
        uid = self.broker()
        await self.text(uid, "Cho thuê 2PN An Thượng")
        self.clock.advance(1)
        await self.text(uid, "giá 12tr/tháng, liên hệ 0905123456")
        await self.fire_flush(uid)
        await self.photo(uid, "pa")
        await self.fire_flush(uid)
        self.assertEqual(len(self.all_records(uid)), 1, self.shape(uid))


# ======================================================================================
# C. A person looking for a home: no listing, one tap to a client
# ======================================================================================
class TestC_RenterRequest(IntakeCase):

    async def test_c1_every_door_offers_add_client_and_creates_nothing(self):
        for door in DOORS:
            for name, post in RENTER_POSTS.items():
                with self.subTest(door=door, post=name):
                    uid = self.broker()
                    mark = len(self.outbox)
                    await self.door(door, uid, post)
                    self.nothing_made(uid)
                    self.assertTrue(self.offers_client(mark), f"no add-client button: {self.outbox[mark:]}")

    async def test_c2_button_opens_the_client_form_filled_from_the_post(self):
        uid = self.broker()
        await self.hand_text(uid, RENTER_POSTS["vi"])
        await self.cb(uid, self.button("clients:frompost"))
        addc = self.ud(uid).get("adding_client")
        self.assertIsNotNone(addc, "client form did not open")
        self.assertEqual(addc.get("step"), "paste_confirm")
        self.assertEqual(addc["parsed"].get("phone"), "0905111222")
        self.assertEqual(addc["parsed"]["requirements"].get("bedrooms"), 2)

    async def test_c3_stale_button_creates_nothing_and_does_not_fail(self):
        uid = self.broker()
        await self.hand_text(uid, RENTER_POSTS["vi"])
        data = self.button("clients:frompost")
        self.ud(uid).clear()
        await self.cb(uid, data)
        self.assertIsNone(self.ud(uid).get("adding_client"))
        self.nothing_made(uid)

    async def test_c4_never_counts_toward_the_spam_strike(self):
        uid = self.broker()
        with patch.object(db, "maybe_strike_for_repeated_event", return_value=None) as strike:
            for post in RENTER_POSTS.values():
                await self.hand_text(uid, post)
        self.assertEqual(strike.call_count, 0)
        self.assertTrue(self.offers_client())

    async def test_c5_while_a_summary_waits_a_is_unchanged_and_the_button_shows(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        mark = len(self.outbox)
        await self.hand_text(uid, RENTER_POSTS["vi"])
        self.assert_a_untouched(lid)
        self.assertEqual(self.confirming_id(uid), lid)
        self.assertEqual(self.kept(uid), [])
        self.assertTrue(self.offers_client(mark))

    async def test_c6_inside_the_window_a_keeps_its_text(self):
        uid = self.broker()
        await self.text(uid, TEXT_A)
        self.clock.advance(1)
        await self.photo(uid, "pa")
        self.clock.advance(1)
        mark = len(self.outbox)
        await self.text(uid, RENTER_POSTS["vi"])
        await self.fire_flush(uid)
        self.assertEqual(self.record_with(uid, "2PN")[0].strip(), TEXT_A)
        self.assertTrue(self.offers_client(mark))

    async def test_c7_offers_that_mention_a_seeker_stay_listings(self):
        for name, post in OFFERS.items():
            with self.subTest(post=name):
                self.assertEqual(listing_parser.intake_verdict(post)[0], "listing")

    async def test_c11_a_home_offered_both_ways_is_a_rental(self):
        for name, post in BOTH_WAYS.items():
            with self.subTest(post=name):
                self.assertEqual(listing_parser.intake_verdict(post)[0], "listing")
                uid = self.broker()
                await self.hand_text(uid, post)
                self.assertTrue(self.produced(uid), f"rental refused: {post}")

    async def test_c12_a_shop_on_the_street_does_not_make_it_a_sale(self):
        for name, post in NEAR_SHOP.items():
            with self.subTest(post=name):
                self.assertEqual(listing_parser.intake_verdict(post)[0], "listing")

    async def test_guard_c8_offer_with_a_seeker_word_still_makes_a_record(self):
        for name, post in OFFERS.items():
            if name in SEARCH_WORD_POSTS:
                continue                  # see test_c9
            with self.subTest(post=name):
                uid = self.broker()
                await self.hand_text(uid, post)
                self.assertTrue(self.produced(uid), f"rental refused: {post}")

    async def test_c9_a_full_post_with_a_search_word_is_not_a_search(self):
        """Step 4 of on_text matches xem tin, tim giup: a long post must not stop there."""
        for name in SEARCH_WORD_POSTS:
            with self.subTest(post=name):
                uid = self.broker()
                await self.hand_text(uid, OFFERS[name])
                self.assertTrue(self.produced(uid), f"rental taken as a search: {self.outbox[-1:]}")
        uid = self.broker()
        mark = len(self.outbox)
        await self.hand_text(uid, RENTER_WITH_SEARCH_WORD)
        self.nothing_made(uid)
        self.assertTrue(self.offers_client(mark), self.outbox[mark:])

    async def test_guard_c10_a_short_search_stays_a_search(self):
        uid = self.broker()
        mark = len(self.outbox)
        await self.hand_text(uid, "tìm tin 2PN Sơn Trà dưới 12 triệu")
        self.nothing_made(uid)
        self.assertFalse(self.offers_client(mark))


# ======================================================================================
# D. Selling a home: refused like rubbish
# ======================================================================================
class TestD_Sale(IntakeCase):

    async def test_d1_every_door_refuses_and_offers_no_client(self):
        for door in DOORS:
            for name, post in SALE_POSTS.items():
                with self.subTest(door=door, post=name):
                    uid = self.broker()
                    mark = len(self.outbox)
                    await self.door(door, uid, post)
                    self.nothing_made(uid)
                    self.assertFalse(self.offers_client(mark))

    async def test_guard_d2_counts_as_rubbish_for_the_strike(self):
        uid = self.broker()
        with patch.object(db, "maybe_strike_for_repeated_event", return_value=None) as strike:
            await self.hand_text(uid, SALE_POSTS["apartment"])
        strike.assert_called_once_with(uid, "spam_content")

    async def test_d3_while_a_summary_waits_a_is_unchanged(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        with patch.object(db, "maybe_strike_for_repeated_event", return_value=None) as strike:
            await self.hand_text(uid, SALE_POSTS["apartment"])
        self.assert_a_untouched(lid)
        self.assertEqual(self.confirming_id(uid), lid)
        self.assertEqual(self.kept(uid), [])
        strike.assert_called_once_with(uid, "spam_content")

    async def test_guard_d5_a_forward_never_strikes(self):
        """A broker forwards what others wrote, so a sale or rubbish forward earns no strike."""
        for post in (SALE_POSTS["apartment"], "Thanh lý tủ lạnh 3 triệu nha, ai cần ib"):
            with self.subTest(post=post):
                uid = self.broker()
                with patch.object(db, "maybe_strike_for_repeated_event", return_value=None) as strike:
                    await self.door("forward_text", uid, post)
                self.assertEqual(strike.call_count, 0)
                self.nothing_made(uid)

    async def test_d4_sale_verdict_is_shared(self):
        for name, post in SALE_POSTS.items():
            with self.subTest(post=name):
                self.assertEqual(listing_parser.intake_verdict(post)[0], "not_rental")


# ======================================================================================
# E. Several prices: one listing and a warning, never a false warning
# ======================================================================================
class TestE_SeveralPrices(IntakeCase):

    async def test_e1_warns_on_a_summary_and_keeps_one_listing(self):
        for name, post in SEVERAL_PRICES.items():
            with self.subTest(post=name):
                uid = self.broker()
                mark = len(self.outbox)
                await self.text(uid, post)
                self.clock.advance(1)
                await self.photo(uid, "pa")
                await self.fire_flush(uid)
                self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
                if name in SPLIT_TYPES:
                    # SPLIT70 (6cebcaee, Khanh 22/11): several home types -> the one split question (b70:)
                    # replaces the several-prices warning (intake/feat_intake.py _ask_bundle).
                    self.assertTrue(any(d.startswith("b70:") for d in self.data_since(mark)), self.data_since(mark))
                    self.assertFalse(self.warned(mark))
                else:
                    self.assertTrue(self.warned(mark))

    async def test_e2_warns_when_there_is_no_photo_yet(self):
        uid = self.broker()
        mark = len(self.outbox)
        edits0 = len(self.ctx(uid).bot.edits)
        await self.hand_text(uid, SEVERAL_PRICES["list"])
        self.assertEqual(len(self.all_records(uid)), 1, self.shape(uid))
        # V4 (51831bc4, staging 17/11): the "em đã giữ bài" notice EDITS the receipt message instead of sending a
        # second one; the harness keeps bot edits out of the outbox, so the warning is read from both places.
        edited = [t for t, _chat, _mid in self.ctx(uid).bot.edits[edits0:]]
        self.assertTrue(self.warned(mark) or any("nhiều giá" in (t or "").lower() for t in edited),
                        (self.outbox[mark:], edited))

    async def test_e3_warns_on_a_forward(self):
        uid = self.broker()
        mark = len(self.outbox)
        await self.fwd_photo(uid, "pa", caption=SEVERAL_PRICES["same_line"])
        await self.fire_flush(uid)
        self.assertTrue(self.warned(mark))

    async def test_e4_warns_once_when_the_queued_post_comes_up(self):
        uid = self.broker()
        await self.summary_waiting(uid)
        self.clock.advance(6)
        # SPLIT70: "list" now gets the split question; one home type with several prices still warns.
        await self.photo(uid, "pb", caption=SEVERAL_PRICES["by_term"])
        await self.fire_flush(uid)
        mark = len(self.outbox)
        self.ud(uid).pop("confirming")   # the broker finished A
        await feat_intake._promote_next_confirming(self.ctx(uid), uid, uid)
        await self.drain()
        self.assertEqual(sum("nhiều giá" in (m.get("text") or "").lower() for m in self.outbox[mark:]), 1)

    async def test_guard_e5_one_price_posts_never_warn(self):
        for name, post in ONE_PRICE.items():
            with self.subTest(post=name):
                uid = self.broker()
                mark = len(self.outbox)
                await self.text(uid, post)
                self.clock.advance(1)
                await self.photo(uid, "pa")
                await self.fire_flush(uid)
                self.assertFalse(self.warned(mark))

    def test_e6_web_warns_with_the_same_function(self):
        from db import listing_rules
        from webapp import api_clients_deals as web
        for name, post in SEVERAL_PRICES.items():
            with self.subTest(post=name):
                out, status = web.parse_text_api("listing", post, broker_id=None)
                self.assertEqual(status, 200)
                if name in SPLIT_TYPES:
                    # SPLIT70 (webapp/api_clients_deals.py): >= 2 home types -> unit_question, no several-prices line.
                    self.assertGreaterEqual(len(out.get("unit_options") or []), 2, out)
                    self.assertTrue(out.get("unit_question"), out)
                    self.assertNotIn("nhiều giá", (out.get("notice_vi") or "").lower())
                    continue
                self.assertIn("nhiều giá", (out.get("notice_vi") or "").lower())
                self.assertIn(listing_rules.several_prices_notice(post), out["notice_vi"])

    def test_e7_web_keeps_the_area_notice_when_both_apply(self):
        from db import listing_rules
        from webapp import api_clients_deals as web
        with patch.object(listing_rules, "listing_area_notice", lambda f, b: (f, "AREA")):
            # SPLIT70: a one-type post, since "list" (3 types) gets the split question instead of the warning.
            out, _ = web.parse_text_api("listing", SEVERAL_PRICES["by_term"], broker_id=None)
        self.assertIn("AREA", out["notice_vi"])
        self.assertIn("nhiều giá", out["notice_vi"].lower())

    def test_e8_web_says_what_the_text_is(self):
        from webapp import api_clients_deals as web
        for post, kind in ((RENTER_POSTS["vi"], "renter_request"), (SALE_POSTS["short"], "not_rental"),
                           (TEXT_A, "listing")):
            with self.subTest(kind=kind):
                out, _ = web.parse_text_api("listing", post, broker_id=None)
                self.assertEqual(out.get("intake_kind"), kind)


# ======================================================================================
# G. A photo with no caption after B became a kept draft, while A's summary waits.
# Khanh 01/12 (docs/design/photo-latest-post-2026-12-01.md): a captionless photo within 10 minutes of the latest
# post goes to that post AT ONCE, even with a summary card waiting -> B (g1, g2, g4).  The old one-tap question
# (31/10) now comes only past 10 minutes, after the FIX5b quiet hold runs out (g3, g5, g6, g8).
# ======================================================================================
class TestG_LatePhoto(IntakeCase):

    async def b_kept(self, uid):
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.hand_text(uid, TEXT_B)
        self.assertEqual(len(self.kept(uid)), 1, self.shape(uid))
        self.clock.advance(6)
        return lid, self.kept(uid)[0]

    async def late_photo_question(self, uid):
        """Past 10 minutes since B (the latest post): the photo is held quietly (FIX5b), the hold runs out and the
        A-or-B question comes.  Returns the outbox mark before the photo."""
        lid, b = await self.b_kept(uid)
        self.clock.now = b["created_at"] + 601
        mark = len(self.outbox)
        await self.photo(uid, "late")
        await self.fire_flush(uid)
        held = feat_intake._quiet_photos.get(uid)
        if held is not None:
            self.clock.advance(feat_intake.QUIET_PHOTO_WINDOW + 1)
            await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain()
        return lid, b, mark

    def no_question_no_quiet_hold(self, uid, mark):
        self.assertEqual(self.question_count(mark), 0, self.data_since(mark))
        self.assertEqual(self.question_count(mark, "paste:cur:"), 0, self.data_since(mark))
        self.assertFalse([m.get("text") for m in self.outbox[mark:] if "5 phút" in (m.get("text") or "")],
                         "held quietly for 5 minutes")
        self.assertNotIn(uid, feat_intake._quiet_photos)

    async def test_g1_goes_to_b_at_once_and_asks_nothing(self):
        uid = self.broker()
        lid, b = await self.b_kept(uid)
        mark = len(self.outbox)
        await self.photo(uid, "late")
        await self.fire_flush(uid)
        self.no_question_no_quiet_hold(uid, mark)
        self.assert_a_untouched(lid)
        self.assertEqual(self.record_with(uid, "3PN")[1], ["late"])

    async def test_g2_b_gets_it_with_no_tap_and_still_waits_behind_a(self):
        uid = self.broker()
        lid, b = await self.b_kept(uid)
        mark = len(self.outbox)
        await self.photo(uid, "late")
        await self.fire_flush(uid)
        self.assert_a_untouched(lid)
        self.assertEqual(self.record_with(uid, "3PN")[1], ["late"])
        self.assertEqual(self.confirming_id(uid), lid, "B must wait behind A")
        # LATEPHOTO 5/11: the automatic attach carries "Không phải bài này" to undo it
        self.assertTrue(any(d.startswith("paste:notthis:") for d in self.data_since(mark)), self.data_since(mark))

    async def test_g3_past_ten_minutes_one_tap_to_a(self):
        uid = self.broker()
        lid, b, mark = await self.late_photo_question(uid)
        await self.cb(uid, self.button("paste:cur:", mark=mark))
        await self.drain()
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pa", "late"])
        self.assertEqual(db.get_listing(lid)["parsed"]["price_vnd"], A_PRICE)
        self.assertEqual(self.record_with(uid, "3PN")[1], [])

    async def test_g4_an_album_with_no_caption_goes_to_b_whole_at_once(self):
        uid = self.broker()
        lid, b = await self.b_kept(uid)
        mark = len(self.outbox)
        await self.album(uid, ["l1", "l2", "l3"], mg_id="late")
        await self.fire_media(uid)
        self.no_question_no_quiet_hold(uid, mark)
        self.assert_a_untouched(lid)
        self.assertEqual(sorted(self.record_with(uid, "3PN")[1]), ["l1", "l2", "l3"])

    async def test_g5_past_ten_minutes_a_button_pressed_after_a_finished_changes_nothing(self):
        uid = self.broker()
        lid, b, mark = await self.late_photo_question(uid)
        data = self.button("paste:cur:", mark=mark)
        # Khanh 01/12 (popup, spec mục 6): A is SAVED after the question; a late tap asks Có/Không, nothing added yet.
        await self.cb(uid, f"cfm:save:{lid}")
        await self.drain()
        mark = len(self.outbox)
        await self.cb(uid, data)
        await self.drain()
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pa"])
        labels = [b.text.strip() for m in self.outbox[mark:]
                  for row in (getattr(m.get("markup"), "inline_keyboard", None) or []) for b in row]
        self.assertTrue(any(t.startswith("Có") for t in labels) and any(t.startswith("Không") for t in labels),
                        f"no Có/Không question: {[(m.get('text') or '')[:60] for m in self.outbox[mark:]]}")

    async def test_g6_past_ten_minutes_another_broker_cannot_press_it(self):
        uid, other = self.broker(), self.broker()
        lid, b, mark = await self.late_photo_question(uid)
        data = self.button("paste:cur:", mark=mark)
        theirs = await self.summary_waiting(other, photo="po")     # a summary of their own, so only the owner check can stop it
        await self.cb(other, data)
        await self.drain()
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pa"])
        self.assertEqual(db.get_listing(theirs)["photo_file_ids"], ["po"])

    async def test_g8_past_ten_minutes_every_late_photo_button_fits_telegram(self):
        uid = self.broker()
        _lid, _b, mark = await self.late_photo_question(uid)
        data = self.data_since(mark)
        self.assertTrue(any(d.startswith("paste:cur:") for d in data), data)
        self.assertEqual([d for d in data if len(d.encode()) > 64], [])

    async def test_guard_g7_with_no_kept_post_the_photo_still_goes_to_a(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.photo(uid, "more")
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pa", "more"])


# ======================================================================================
# F. The shared functions against the owner's 300 labelled rentals
# ======================================================================================
class TestF_SharedRules(IntakeCase):

    def gold(self):
        self.assertTrue(GOLD.exists(), f"missing {GOLD}")
        posts = [p["text"] for p in json.loads(GOLD.read_text(encoding="utf-8"))]
        self.assertEqual(len(posts), 300)
        return posts

    def test_f1_every_gold_post_is_a_full_post(self):
        from db import listing_rules
        self.assertEqual([p[:50] for p in self.gold() if not listing_rules.post_is_full_post(p)], [])

    def test_f2_no_correction_is_a_full_post(self):
        from db import listing_rules
        self.assertEqual([c for c in CORRECTIONS if listing_rules.post_is_full_post(c)], [])

    def test_f3_gold_verdicts(self):
        """Measured: two gold posts really are people looking for a home. Only the four that
        is_rental_relevant already rejects are refused, because its verdicts must not move."""
        from test_fwdfix_r3 import GOLD_REJECTED_TODAY
        rows = json.loads(GOLD.read_text(encoding="utf-8"))
        verdicts = {p["id"]: (listing_parser.intake_verdict(p["text"])[0], p["text"]) for p in rows}
        renters = [t[:12] for v, t in verdicts.values() if v == "renter_request"]
        self.assertEqual(sorted(renters), sorted(["Hi everyone!", "Cần thuê vil"]))
        self.assertEqual({i for i, (v, _) in verdicts.items() if v == "not_rental"}, GOLD_REJECTED_TODAY)

    def test_f4_verdict_gives_a_reason_for_every_refusal(self):
        for post in (RENTER_POSTS["vi"], SALE_POSTS["short"]):
            kind, reason = listing_parser.intake_verdict(post)
            self.assertNotEqual(kind, "listing")
            self.assertTrue(reason)

    def test_f5_is_renter_request_is_not_the_gate(self):
        """is_renter_request flags 91 of the 300 gold posts; the verdict must not depend on it."""
        from broker_clients import client_request
        with patch.object(client_request, "is_renter_request", return_value=True):
            self.assertEqual(listing_parser.intake_verdict(TEXT_A)[0], "listing")

    def test_f6_old_rubbish_keeps_its_verdict(self):
        kind, _ = listing_parser.intake_verdict("Thanh lý tủ lạnh 3 triệu nha, ai cần ib")
        self.assertEqual(kind, "not_rental")

    def test_f7_a_note_with_a_photo_keeps_its_verdict(self):
        """A photo supplies the property: _process_buffer asks with photo_context, the verdict must too."""
        for note in ("căn mới nhé", "ảnh căn hôm qua", "Thanh lý tủ lạnh", "thanh lý nội thất"):
            with self.subTest(note=note):
                kind = listing_parser.intake_verdict(note, photo_context=True)[0]
                relevant = listing_parser.is_rental_relevant(note, photo_context=True)[0]
                self.assertEqual(kind == "listing", relevant)


