"""BWFIX 28/11: lỗi nhận tin/hội thoại bot từ buổi đi 30 kịch bản môi giới trên staging.

Tin thật lấy từ RID (tests/data/bwfix_rid_28_11.json, chỉ đọc, SĐT đã che).
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(__file__))

from test_flows import LinhFlowTest  # noqa: E402

import db  # noqa: E402
from intake import parser as listing_parser  # noqa: E402

ROOT = Path(__file__).resolve().parent
RID = json.loads((ROOT / "data" / "bwfix_rid_28_11.json").read_text(encoding="utf-8"))["posts"]


def _rid(name):
    return RID[name]["text"]


class TestDupTextPhotosStayWithDup(LinhFlowTest):
    """A (kịch bản 9): bài Panoma chỉ chữ đang chờ ảnh; môi giới gõ lại bài Mia đã đăng rồi gửi
    2 ảnh. Bot hỏi «đã đăng thành căn…» và ảnh phải theo bài Mia, không rơi vào bài Panoma."""

    async def _setup(self):
        uid = self.broker(phone="0905123456")
        mia = _rid("mia")
        parsed = listing_parser.parse_listing(mia).get("fields") or {}
        lid = db.create_listing(uid, raw_text=mia, photo_file_ids=["old1", "old2"],
                                parsed=parsed, missing_fields=[], status="submitted")
        # Panoma: chữ, không ảnh -> bài giữ chờ ảnh.
        await self.text(uid, _rid("panoma"))
        await self.fire_flush(uid)
        kept = [r for r in db.list_paste_drafts(uid) if (r.get("raw_text") or "").strip()]
        self.assertEqual(len(kept), 1, kept)
        return uid, lid, kept[0]

    async def test_single_photos_after_dup_text(self):
        uid, lid, panoma = await self._setup()
        await self.text(uid, _rid("mia"))
        await self.fire_flush(uid)
        self.assertTrue(any("đã đăng thành căn" in t for t in self.texts()), self.texts())
        await self.photo(uid, "mia_a")
        await self.photo(uid, "mia_b")
        await self.fire_flush(uid)
        panoma_now = db.get_paste_draft(panoma["id"], broker_id=uid)
        self.assertIsNotNone(panoma_now, "bài Panoma bị lưu thành căn bằng ảnh của bài Mia")
        self.assertFalse((panoma_now or {}).get("photo_file_ids"),
                         "ảnh của bài trùng bị ghép vào bài Panoma đang chờ ảnh")
        self.assertFalse(any("Em tóm tắt lại" in t for t in self.texts()),
                         "bot dựng thẻ tóm tắt Panoma bằng ảnh của bài Mia")
        dc = self.ctx(uid).user_data.get("dup_check") or {}
        held = db.get_paste_draft(dc.get("draft_id"), broker_id=uid)
        self.assertEqual((held or {}).get("photo_file_ids"), ["mia_a", "mia_b"])

    async def test_album_after_dup_text(self):
        uid, lid, panoma = await self._setup()
        await self.text(uid, _rid("mia"))
        await self.fire_flush(uid)
        await self.album(uid, ["mia_a", "mia_b"], mg_id="mgmia")
        await self.fire_flush(uid)
        self.assertFalse(any("Em tóm tắt lại" in t for t in self.texts()),
                         "bot dựng thẻ tóm tắt Panoma bằng album của bài Mia")
        self.assertIsNotNone(db.get_paste_draft(panoma["id"], broker_id=uid),
                             "bài Panoma bị lưu thành căn bằng ảnh của bài Mia")
        dc = self.ctx(uid).user_data.get("dup_check") or {}
        held = db.get_paste_draft(dc.get("draft_id"), broker_id=uid)
        self.assertEqual((held or {}).get("photo_file_ids"), ["mia_a", "mia_b"])
