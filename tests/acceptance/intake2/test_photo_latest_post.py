"""Ảnh vào bài mới nhất (Khanh quyết 01/12/2026): luật mới và các ca biên.

Đặc tả: docs/design/photo-latest-post-2026-12-01.md.
Luật: ảnh KHÔNG kèm chữ (một ảnh hoặc album) tới trong 10 phút (<= 600 giây) sau bài mới nhất của môi giới thì tự
ghép NGAY vào bài đó, kể cả khi đang có thẻ tóm tắt chờ chốt.  Không giữ im 5 phút, không câu «Đã nhận ảnh ...
trong 5 phút», không hỏi «ghép vào căn/bài nào».  Quá 10 phút: luật cũ (FIX5b giữ im 5 phút, hết hạn thì hỏi ghép).
Luật này đảo phần «giữ im 5 phút khi có thẻ chờ» của FIX5b (7be3be96); các phần khác của FIX5b giữ nguyên.

Test ở đây đi qua handler thật (on_text / on_photo / on_callback) với đồng hồ giả của FWDFIX.  Test nào đỏ trên
code 20d51fc8 là đỏ đúng (luật mới chưa code); danh sách ở đặc tả.

Run: python -m pytest tests/acceptance/intake2/test_photo_latest_post.py -q --timeout=120
"""
import _layout  # noqa: F401  reorg: topic dirs on sys.path
import sys
from pathlib import Path
from unittest.mock import patch

_HERE = Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

import test_intake2 as t2  # noqa: E402  (brings the FWDFIX frame, repo paths and temp DB)
from test_intake2 import IntakeCase, TEXT_B, TEXT_C  # noqa: E402

db = t2.db
feat_intake = t2.feat_intake
MAX_PHOTOS = t2.base.MAX_PHOTOS

WINDOW = 600     # db/paste_drafts.py LATE_PHOTO_AUTO_WINDOW: "≤ 10 phút"
QUESTION = ("paste:pick:", "paste:cur:", "paste:list:", "paste:new:")
DEBT = {"count": 1, "total_vnd": 100000, "oldest_overdue_days": 3, "deal_ids": [1]}


class LatestCase(IntakeCase):
    def asked(self, mark):
        return [d for d in self.data_since(mark) if d.startswith(QUESTION)]

    def quiet_notice(self, mark):
        # feat_intake.PHOTO_HOLD_TEXT "first"/"more": "Đã nhận ảnh ... trong 5 phút ..."
        return [m.get("text") for m in self.outbox[mark:] if "5 phút" in (m.get("text") or "")]

    async def expire_quiet(self, uid):
        """The FIX5b quiet hold runs out (5 minutes, a real loop timer the fake clock cannot fire)."""
        held = feat_intake._quiet_photos.get(uid)
        if held is not None:
            self.clock.advance(feat_intake.QUIET_PHOTO_WINDOW + 1)
            await feat_intake._quiet_photos_expired(uid, self.ctx(uid), held)
        await self.drain()

    async def card_then_kept_b(self, uid):
        """Card A waits (text + photo pa); 6 s later post B (text only) is kept behind it: B is the latest post."""
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        await self.hand_text(uid, TEXT_B)
        self.assertEqual(len(self.kept(uid)), 1, self.shape(uid))
        return lid, self.kept(uid)[0]

    def b_photos(self, uid):
        return self.record_with(uid, "3PN")[1]

    def assert_attached_at_once(self, uid, mark, lid, photos):
        self.assertEqual(self.asked(mark), [], f"asked which post: {self.data_since(mark)}")
        self.assertEqual(self.quiet_notice(mark), [], "held quietly for 5 minutes")
        self.assertNotIn(uid, feat_intake._quiet_photos, "photo still in the quiet hold")
        self.assertEqual(sorted(self.b_photos(uid)), sorted(photos), self.shape(uid))
        self.assert_a_untouched(lid)
        self.assertEqual(self.confirming_id(uid), lid, "card A must stay on screen, B waits behind it")


class TestLatestPost(LatestCase):
    # -- luật chính: thẻ A chờ, bài B mới nhất -------------------------------------------------------------
    async def test_l1_photo_after_b_goes_to_b_at_once_while_card_a_waits(self):
        uid = self.broker()
        lid, _b = await self.card_then_kept_b(uid)
        self.clock.advance(6)
        mark = len(self.outbox)
        await self.photo(uid, "late")
        await self.fire_flush(uid)
        self.assert_attached_at_once(uid, mark, lid, ["late"])
        # LATEPHOTO 5/11 + PHOTOFIX6: an automatic attach to a kept post carries "Không phải bài này".
        self.assertTrue(any(d.startswith("paste:notthis:") for d in self.data_since(mark)), self.data_since(mark))

    async def test_l2_album_without_caption_goes_to_b_whole(self):
        uid = self.broker()
        lid, _b = await self.card_then_kept_b(uid)
        self.clock.advance(6)
        mark = len(self.outbox)
        await self.album(uid, ["l1", "l2", "l3"], mg_id="late")
        await self.fire_media(uid)
        self.assert_attached_at_once(uid, mark, lid, ["l1", "l2", "l3"])

    async def test_l3_card_is_the_latest_post_photo_goes_to_the_card(self):
        """Kept B BEFORE card A (A is the latest post): the photo goes to A at once, not a question A or B."""
        uid = self.broker()
        await self.hand_text(uid, TEXT_B)
        self.assertEqual(len(self.kept(uid)), 1, self.shape(uid))
        self.clock.advance(10)
        lid = await self.summary_waiting(uid)
        self.clock.advance(6)
        mark = len(self.outbox)
        await self.photo(uid, "late")
        await self.fire_flush(uid)
        self.assertEqual(self.asked(mark), [], self.data_since(mark))
        self.assertEqual(self.quiet_notice(mark), [])
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pa", "late"])
        self.assertEqual(self.b_photos(uid), [])

    # -- biên 10 phút ---------------------------------------------------------------------------------------
    async def test_l4_exactly_600_seconds_after_b_still_goes_to_b(self):
        uid = self.broker()
        lid, b = await self.card_then_kept_b(uid)
        self.clock.now = b["created_at"] + WINDOW
        mark = len(self.outbox)
        await self.photo(uid, "late")
        await self.fire_flush(uid)
        self.assert_attached_at_once(uid, mark, lid, ["late"])

    async def test_l5_601_seconds_after_b_follows_the_old_rule_and_asks(self):
        """Past 10 minutes: nothing attaches by itself; the FIX5b hold runs out and the A-or-B question comes."""
        uid = self.broker()
        lid, b = await self.card_then_kept_b(uid)
        self.clock.now = b["created_at"] + WINDOW + 1
        mark = len(self.outbox)
        await self.photo(uid, "late")
        await self.fire_flush(uid)
        self.assertEqual(self.b_photos(uid), [], "attached although the latest post is older than 10 minutes")
        self.assert_a_untouched(lid)
        await self.expire_quiet(uid)
        self.assertTrue(self.asked(mark), f"no question past 10 minutes: {self.data_since(mark)}")
        self.assertEqual(self.b_photos(uid), [])
        self.assert_a_untouched(lid)

    # -- bài mới nhất đã đăng / đang là thẻ chờ ---------------------------------------------------------------
    async def test_l6_latest_post_is_the_waiting_card_photo_goes_to_the_card(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        self.clock.advance(WINDOW - 30)
        mark = len(self.outbox)
        await self.photo(uid, "more")
        await self.fire_flush(uid)
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pa", "more"])
        self.assertEqual(self.asked(mark), [])
        self.assertEqual(self.quiet_notice(mark), [])

    async def test_l7_latest_post_already_published_asks_yes_no_and_does_not_attach(self):
        """Khanh quyết 01/12 (popup): bài mới nhất ĐÃ ĐĂNG (thẻ đã Lưu) + ảnh không chữ <= 10 phút thì KHÔNG ghép
        ngay; hỏi «ảnh này của căn [tên] phải không?» Có/Không (stray:), như code hiện tại.  Bài còn nháp thì ghép
        ngay (test_l1, test_l6, test_guard_one_kept_post_takes_the_photo)."""
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        await self.cb(uid, f"cfm:save:{lid}")
        await self.drain()
        self.ud(uid).pop("confirming", None)
        self.clock.advance(120)
        mark = len(self.outbox)
        await self.photo(uid, "after")
        await self.fire_flush(uid)
        await self.expire_quiet(uid)
        self.assertEqual(db.get_listing(lid)["photo_file_ids"], ["pa"], "attached to a published post without asking")
        self.assertTrue([d for d in self.data_since(mark) if d.startswith("stray:")],
                        f"no yes/no question for the published post: {self.data_since(mark)}")
        self.assertFalse([d for d in self.data_since(mark) if d.startswith("paste:notthis:")], self.data_since(mark))

    # -- môi giới đang nợ (DEBTGATE 01/12) ----------------------------------------------------------------------
    async def test_l8_broker_in_debt_photo_joins_the_kept_draft_without_a_bill_button(self):
        uid = self.broker()
        with patch.object(db, "overdue_fees", lambda *a, **k: dict(DEBT)), \
                patch.object(db, "unpaid_deals", lambda *a, **k: [{"id": 1, "fee_vnd": 100000}]):
            await self.hand_text(uid, TEXT_B)
            self.assertEqual(len(self.all_records(uid)), 1, self.shape(uid))
            self.clock.advance(60)
            mark = len(self.outbox)
            await self.photo(uid, "late")
            await self.fire_flush(uid)
        self.assertEqual(self.b_photos(uid), ["late"], self.shape(uid))
        self.assertFalse([d for d in self.data_since(mark) if d.startswith("pay")], self.data_since(mark))
        self.assertEqual(self.asked(mark), [])
        self.assertEqual(self.quiet_notice(mark), [])

    async def test_l9_broker_in_debt_card_waiting_photo_goes_to_b_without_a_bill_button(self):
        uid = self.broker()
        lid, _b = await self.card_then_kept_b(uid)
        self.clock.advance(6)
        mark = len(self.outbox)
        with patch.object(db, "overdue_fees", lambda *a, **k: dict(DEBT)), \
                patch.object(db, "unpaid_deals", lambda *a, **k: [{"id": 1, "fee_vnd": 100000}]):
            await self.photo(uid, "late")
            await self.fire_flush(uid)
        self.assertFalse([d for d in self.data_since(mark) if d.startswith("pay")], self.data_since(mark))
        self.assert_attached_at_once(uid, mark, lid, ["late"])

    # -- thẻ đầy ảnh: không im lặng mất ảnh ----------------------------------------------------------------------
    async def test_l10_latest_card_has_no_room_the_broker_is_told(self):
        uid = self.broker()
        lid = await self.summary_waiting(uid)
        db.update_listing(lid, photo_file_ids=[f"c{i}" for i in range(MAX_PHOTOS)])
        self.clock.advance(30)
        mark = len(self.outbox)
        await self.photo(uid, "late")
        await self.fire_flush(uid)
        self.assertEqual(len(db.get_listing(lid)["photo_file_ids"]), MAX_PHOTOS)
        said = " ".join((m.get("text") or "") for m in self.outbox[mark:])
        self.assertIn(str(MAX_PHOTOS), said, f"not told about the limit: {said!r}")


class TestFix5bPartsThatStay(LatestCase):
    """Phần FIX5b không mâu thuẫn luật mới (đặc tả mục 2): đã có test riêng ở tests/test_fix5b_real_state_29_11.py
    (chữ có giá + đường khác thẻ = bài mới: test_d_*; câu hỏi cũ quá 5 phút không nuốt ảnh: test_c_*).  Ở đây chỉ
    giữ ca mốc trong harness INTAKE2: một bài chờ ảnh duy nhất vẫn nhận ảnh (LATEPHOTO)."""

    async def test_guard_one_kept_post_takes_the_photo(self):
        uid = self.broker()
        await self.hand_text(uid, TEXT_B)
        self.clock.advance(30)
        mark = len(self.outbox)
        await self.photo(uid, "late")
        await self.fire_flush(uid)
        self.assertEqual(self.b_photos(uid), ["late"], self.shape(uid))
        self.assertEqual(self.asked(mark), [])


MOVE_WINDOW = 120   # Khanh 01/12: chữ của căn MỚI tới trong 2 phút sau ảnh thì ảnh chuyển sang căn mới
TEXT_B_EDIT = TEXT_B.replace("18tr", "17tr", 1)   # cùng căn B, sửa giá: không phải căn mới


class TestPhotoMovesToNewText(LatestCase):
    """Ảnh trước chữ sau (Khanh quyết 01/12, popup): ảnh không chữ vẫn ghép ngay vào bài mới nhất (B, còn nháp);
    nếu trong 2 phút sau ảnh có chữ của một căn MỚI (C) tới thì ảnh tự chuyển sang C và môi giới được báo một câu
    (không im lặng).  Chữ tới sau 2 phút, hoặc chữ là sửa bài B, thì ảnh ở lại B.  Câu báo đề xuất: đặc tả mục 4."""

    async def photo_on_b(self, uid):
        await self.hand_text(uid, TEXT_B)
        self.assertEqual(len(self.kept(uid)), 1, self.shape(uid))
        self.clock.advance(30)
        await self.photo(uid, "late")
        await self.fire_flush(uid)
        self.assertEqual(self.b_photos(uid), ["late"], f"photo did not join B at once: {self.shape(uid)}")

    def said_since(self, mark):
        return [m.get("text") or "" for m in self.outbox[mark:]]

    def move_notice(self, mark):
        return [t for t in self.said_since(mark) if "chuyển" in t.lower() and "ảnh" in t.lower()]

    def holders(self, uid, fid):
        return [raw for raw, photos in self.all_records(uid) if fid in photos]

    async def test_m1_text_of_a_new_home_within_2_minutes_takes_the_photo(self):
        uid = self.broker()
        await self.photo_on_b(uid)
        self.clock.advance(MOVE_WINDOW - 30)
        mark = len(self.outbox)
        await self.hand_text(uid, TEXT_C)
        self.assertEqual(self.record_with(uid, "studio")[1], ["late"], f"photo did not move to C: {self.shape(uid)}")
        self.assertEqual(self.b_photos(uid), [], f"photo still on B: {self.shape(uid)}")
        self.assertEqual(len(self.move_notice(mark)), 1, f"broker not told once: {self.said_since(mark)}")

    async def test_m2_exactly_2_minutes_still_moves(self):
        uid = self.broker()
        await self.photo_on_b(uid)
        self.clock.advance(MOVE_WINDOW)
        mark = len(self.outbox)
        await self.hand_text(uid, TEXT_C)
        self.assertEqual(self.holders(uid, "late"), [self.record_with(uid, "studio")[0]], self.shape(uid))
        self.assertTrue(self.move_notice(mark), self.said_since(mark))

    async def test_m3_text_after_2_minutes_does_not_move(self):
        uid = self.broker()
        await self.photo_on_b(uid)
        self.clock.advance(MOVE_WINDOW + 1)
        mark = len(self.outbox)
        await self.hand_text(uid, TEXT_C)
        self.assertEqual(self.b_photos(uid), ["late"], f"photo left B after 2 minutes: {self.shape(uid)}")
        self.assertEqual(len(self.holders(uid, "late")), 1, self.shape(uid))
        self.assertEqual(self.move_notice(mark), [])

    async def test_m4_text_that_edits_b_does_not_move(self):
        uid = self.broker()
        await self.photo_on_b(uid)
        self.clock.advance(30)
        mark = len(self.outbox)
        await self.hand_text(uid, TEXT_B_EDIT)
        holders = self.holders(uid, "late")
        self.assertEqual(len(holders), 1, f"photo copied or lost: {self.shape(uid)}")
        self.assertIn("3PN", holders[0], f"photo moved off B on an edit: {self.shape(uid)}")
        self.assertEqual(self.move_notice(mark), [])
