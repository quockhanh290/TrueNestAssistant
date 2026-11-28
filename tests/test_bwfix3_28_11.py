"""BWFIX3 28/11 (đi lại kịch bản môi giới trên staging, mục 21/22, 10b, 12/13).

1. Báo đã thuê bằng chữ ("căn 3PN Lê Duẩn 18tr cho thuê rồi nhé") khi căn còn là NHÁP: có giá thì bị coi
   là bài mới, không giá thì "Em chưa thấy căn nào"; đang chờ form thì "Em chưa đọc ra mục nào".
2. Gõ chữ bổ sung đủ mục bắt buộc lúc nháp chờ form: bot nói "Đã đủ các mục bắt buộc" mà căn vẫn nháp.
3. Chi tiết căn nháp v3 (đủ mục bắt buộc) vẫn có nút đáy "Gửi khách".
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from test_bwfix_intake_28_11 import TestTypedSupplementWhileFormWaits, _rid  # noqa: E402
from test_flows import LinhFlowTest  # noqa: E402

import db  # noqa: E402
from intake import parser as listing_parser  # noqa: E402

LE_DUAN = ("Cho thuê nhà 3PN đường Lê Duẩn, Hải Châu, giá 18tr/tháng, full nội thất, "
           "1 phòng khách, bếp rộng. Liên hệ 0905123456")


def _draft(uid, status="draft"):
    parsed = listing_parser.parse_listing(LE_DUAN).get("fields") or {}
    parsed.update({"street": "Lê Duẩn", "district": "Hải Châu", "bedrooms": 3.0,
                   "price_vnd": 18_000_000.0, "property_type": "house"})
    return db.create_listing(uid, raw_text=LE_DUAN, photo_file_ids=["p1"], parsed=parsed,
                             missing_fields=["bathrooms"], status=status)


class TestRentedNoticeOnDraft(LinhFlowTest):
    def _buttons_for(self, lid):
        return [d for _, d in self.buttons(kind="reply") if str(lid) in (d or "")]

    async def test_priced_notice_on_draft_offers_mark(self):
        uid = self.broker(phone="0905123456")
        lid = _draft(uid)
        await self.text(uid, "căn 3PN Lê Duẩn 18tr cho thuê rồi nhé")
        joined = "\n".join(self.texts())
        self.assertNotIn("Em đã giữ bài", joined)
        self.assertIn("đánh dấu căn này đã cho thuê", joined)
        self.assertTrue(self._buttons_for(lid), self.buttons(kind="reply"))

    async def test_plain_notice_on_draft_offers_mark(self):
        uid = self.broker(phone="0905123456")
        lid = _draft(uid)
        await self.text(uid, "căn 3PN Lê Duẩn cho thuê rồi nhé")
        joined = "\n".join(self.texts())
        self.assertNotIn("Em chưa thấy căn nào", joined)
        self.assertTrue(self._buttons_for(lid), self.buttons(kind="reply"))

    async def test_priced_notice_other_price_is_still_not_a_notice(self):
        from db import rented_notice
        uid = self.broker(phone="0905123456")
        _draft(uid)
        self.assertIsNone(rented_notice.read_notice("căn 3PN Lê Duẩn 25tr cho thuê rồi nhé", broker_id=uid))


class TestRentedNoticeWhileFormWaits(TestTypedSupplementWhileFormWaits):
    async def test_notice_while_form_waits_offers_mark(self):
        uid = self.broker(phone="0905123456")
        lid = await self._saved_draft(uid)
        n = len(self.outbox)
        await self.text(uid, "căn Mia cho thuê rồi nhé")
        joined = "\n".join(m["text"] for m in self.outbox[n:])
        self.assertNotIn("Em chưa đọc ra mục nào", joined)
        self.assertIn("đánh dấu căn này đã cho thuê", joined)
        datas = [d for _, d in self.buttons(kind="reply")]
        self.assertTrue(any(f"rented:{lid}:" in (d or "") for d in datas), datas)


class TestTypedSupplementCompletesDraft(TestTypedSupplementWhileFormWaits):
    async def test_complete_text_publishes_and_says_so(self):
        uid = self.broker(phone="0905123456")
        lid = await self._saved_draft(uid)
        n = len(self.outbox)
        await self.text(uid, "Sơn Trà, 2 phòng tắm, trống ngay, hợp đồng tối thiểu 6 tháng, không nuôi thú cưng")
        joined = "\n".join(m["text"] for m in self.outbox[n:])
        status = db.get_listing(lid)["status"]
        self.assertEqual(status, "submitted", joined)
        self.assertNotIn("Đã đủ các mục bắt buộc rồi ạ", joined)
        aw = self.ctx(uid).user_data.get("awaiting") or {}
        self.assertNotEqual(aw.get("field"), "web_required_fields", aw)
        self.assertIn("Đã lưu", joined)

    def test_draft_list_label_counts_publish_rule(self):
        from core.utils import listing_line
        from db import listing_rules
        uid = self.broker(phone="0905123456")
        lid = _draft(uid)
        l = db.get_listing(lid)
        n = len(listing_rules.critical_missing_fields(l))
        self.assertGreater(n, 0)
        self.assertIn(f"nháp — thiếu {n} mục", listing_line(l))

    async def test_partial_text_keeps_draft_and_lists_rest(self):
        uid = self.broker(phone="0905123456")
        lid = await self._saved_draft(uid)
        n = len(self.outbox)
        await self.text(uid, "Sơn Trà, 2 phòng tắm, trống ngay")
        joined = "\n".join(m["text"] for m in self.outbox[n:])
        self.assertEqual(db.get_listing(lid)["status"], "draft")
        self.assertIn("Căn còn thiếu", joined)
