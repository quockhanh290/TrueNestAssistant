"""RENTDRAFT 29/11: báo "đã thuê" bằng chữ khi môi giới chỉ có căn nháp («Chưa đăng» / «Bổ sung»).

Dữ liệu giống staging 29/11 (môi giới 4 nháp + 1 đã thuê). Trên bản f34a1684 (trước BWFIX3 05609f27, bot staging
vẫn chạy bản này vì tunnel-sync khởi động bot trước khi deploy đổi symlink) cả ba câu đều ra "Em chưa thấy căn nào".
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

from test_flows import LinhFlowTest  # noqa: E402

import db  # noqa: E402

HOMES = [  # cũ -> mới, như staging
    ("rented", "Cho thuê căn hộ 2PN Sơn Trà giá 16tr",
     {"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 16_000_000.0, "property_type": "apartment"}),
    ("draft", "Nhà 3PN giá 17tr", {"bedrooms": 3.0, "price_vnd": 17_000_000.0, "property_type": "house"}),
    ("draft", "Căn hộ Sun Cosmo Residence 1PN Trần Thị Lý 16tr",
     {"building_name": "Sun Cosmo Residence", "street": "Trần Thị Lý", "district": "Ngũ Hành Sơn",
      "bedrooms": 1.0, "price_vnd": 16_000_000.0, "property_type": "apartment"}),
    ("pending_info", "Cho thuê nhà 3PN đường Lê Duẩn, Hải Châu, giá 18tr/tháng",
     {"street": "Lê Duẩn", "district": "Hải Châu", "bedrooms": 3.0, "price_vnd": 18_000_000.0,
      "property_type": "house"}),
    ("draft", "Căn hộ 1PN Mỹ Đa Đông 12 giá 11.5tr",
     {"street": "Đường Mỹ Đa Đông 12", "district": "Ngũ Hành Sơn", "bedrooms": 1.0,
      "price_vnd": 11_500_000.0, "property_type": "apartment"}),
]


class TestRentedNoticeOnDrafts(LinhFlowTest):
    def _seed(self, uid, homes=HOMES):
        return [db.create_listing(uid, raw_text=raw, photo_file_ids=["p1"], parsed=dict(parsed),
                                  missing_fields=[], status=status) for status, raw, parsed in homes]

    async def _say(self, uid, text):
        n = len(self.outbox)
        await self.text(uid, text)
        return "\n".join(m["text"] for m in self.outbox[n:]), None

    def _marks(self):
        return [d for _, d in self.buttons(kind="reply") if (d or "").startswith("rented:")]

    async def test_plain_notice_lists_all_drafts(self):
        uid = self.broker(phone="0905123456")
        ids = self._seed(uid)
        joined, _ = await self._say(uid, "đã thuê")
        self.assertNotIn("Em chưa thấy căn nào", joined)
        marks = self._marks()
        for lid in ids[1:]:
            self.assertTrue(any(f"rented:{lid}:" in d for d in marks), (lid, marks))
        self.assertFalse(any(f"rented:{ids[0]}:" in d for d in marks), marks)

    async def test_street_names_the_draft(self):
        uid = self.broker(phone="0905123456")
        ids = self._seed(uid)
        joined, _ = await self._say(uid, "Lê Duẩn đã thuê")
        self.assertNotIn("Em chưa thấy căn nào", joined)
        self.assertIn("đánh dấu căn này đã cho thuê", joined)
        self.assertEqual([d.split(":")[1] + ":" + d.split(":")[2] for d in self._marks()], [ids[3]])

    async def test_building_names_the_draft(self):
        uid = self.broker(phone="0905123456")
        ids = self._seed(uid)
        joined, _ = await self._say(uid, "căn Sun Cosmo đã cho thuê rồi")
        self.assertNotIn("Em chưa thấy căn nào", joined)
        self.assertIn("đánh dấu căn này đã cho thuê", joined)
        self.assertEqual([d.split(":")[1] + ":" + d.split(":")[2] for d in self._marks()], [ids[2]])

    async def test_plain_notice_one_draft_asks_to_confirm_it(self):
        uid = self.broker(phone="0905123456")
        ids = self._seed(uid, HOMES[:1] + HOMES[2:3])
        joined, _ = await self._say(uid, "đã thuê")
        self.assertIn("đánh dấu căn này đã cho thuê đúng không", joined)
        self.assertTrue(any(f"rented:{ids[1]}:" in d for d in self._marks()), self._marks())

    async def test_unmatched_name_still_offers_drafts(self):
        """Mã căn / tên không khớp căn nào: vẫn đưa căn mới nhất (gồm nháp) làm nút, không chỉ "Xem danh sách căn"."""
        uid = self.broker(phone="0905123456")
        ids = self._seed(uid)
        joined, _ = await self._say(uid, "căn A1203 đã thuê")
        self.assertNotIn("mở danh sách căn để chọn", joined)
        self.assertIn("chưa thấy căn nào khớp đúng tên", joined)
        marks = self._marks()
        self.assertTrue(any(f"rented:{ids[4]}:" in d for d in marks), marks)
        self.assertFalse(any(f"rented:{ids[0]}:" in d for d in marks), marks)

    async def test_no_unrented_home_keeps_list_button(self):
        uid = self.broker(phone="0905123456")
        self._seed(uid, HOMES[:1])
        joined, _ = await self._say(uid, "căn A1203 đã thuê")
        self.assertIn("Em chưa thấy căn nào", joined)
        self.assertEqual(self._marks(), [])
