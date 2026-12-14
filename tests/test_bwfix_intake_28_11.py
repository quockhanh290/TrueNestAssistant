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


class TestRentedNoticeWithPrice(LinhFlowTest):
    """B (kịch bản 22): «căn 2PN Sơn Trà 16tr cho thuê rồi nhé» là báo đã thuê khi khớp căn đang đăng."""

    def _mia(self, uid):
        mia = _rid("mia")
        parsed = listing_parser.parse_listing(mia).get("fields") or {}
        parsed.update({"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 16_000_000.0})
        return db.create_listing(uid, raw_text=mia, photo_file_ids=["p1"], parsed=parsed,
                                 missing_fields=[], status="submitted")

    async def test_priced_notice_matching_live_home_asks_to_mark(self):
        uid = self.broker(phone="0905123456")
        lid = self._mia(uid)
        await self.text(uid, "căn 2PN Sơn Trà 16tr cho thuê rồi nhé")
        joined = "\n".join(self.texts())
        self.assertIn("đánh dấu căn này đã cho thuê", joined)
        self.assertNotIn("Em đã giữ bài", joined)
        datas = [d for _, d in self.buttons(kind="reply")]
        self.assertTrue(any(str(lid) in (d or "") for d in datas), datas)

    async def test_priced_notice_without_matching_price_is_still_a_post(self):
        from db import rented_notice
        uid = self.broker(phone="0905123456")
        self._mia(uid)
        self.assertIsNone(rented_notice.read_notice("căn 2PN Sơn Trà 20tr cho thuê rồi nhé", broker_id=uid))
        self.assertIsNone(rented_notice.read_notice("căn 2PN Hải Châu 16tr cho thuê rồi nhé", broker_id=uid))
        self.assertIsNone(rented_notice.read_notice("căn 2PN Sơn Trà 16tr cho thuê rồi nhé"))
        self.assertIsNotNone(rented_notice.read_notice("căn 2PN Sơn Trà 16tr cho thuê rồi nhé", broker_id=uid))


class TestLinkCommandsNameTheReceiver:
    """C (kịch bản 27): /linkzalo, /linkwhatsapp phải nói gửi mã tới số/tài khoản nào (lấy từ cấu hình)."""

    def _run(self, tmp_path, monkeypatch, mod_name, cmd):
        import asyncio
        import importlib
        from types import SimpleNamespace
        from core import config
        path = str(tmp_path / "link.sqlite")
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setenv("BOT_DB_PATH", path)
        monkeypatch.setenv("WA_PHONE_NUMBER_ID", "1234567890123")
        db.init_db()
        db.get_or_create_broker(7_281_101, "mg", "MG")
        # BRIDGETIER 04/12: cầu chỉ cho Premium (Khanh Q3)
        db.set_tier(7_281_101, "premium", days=0)
        out = []

        async def reply_text(text, **kw):
            out.append((text, kw.get("reply_markup")))

        async def reply_photo(photo=None, caption="", **kw):  # LINKQR: có link thì ảnh QR + nút
            out.append((caption, kw.get("reply_markup")))
        upd = SimpleNamespace(effective_user=SimpleNamespace(id=7_281_101),
                              message=SimpleNamespace(reply_text=reply_text, reply_photo=reply_photo))
        mod = importlib.import_module(mod_name)
        asyncio.run(getattr(mod, cmd)(upd, None))
        return out[-1]

    def test_zalo_names_configured_account(self, tmp_path, monkeypatch):
        monkeypatch.setenv("BRIDGE_ZALO_CONTACT", "0905 111 222 (Zalo TrueNest)")
        text, _ = self._run(tmp_path, monkeypatch, "intake.feat_zalo", "cmd_linkzalo")
        # LINKQR: có số hợp lệ thì hiện số dễ chép (chỉ chữ số) + nút Mở Zalo.
        assert "0905111222" in text and "ZN-" in text

    def test_whatsapp_names_number_and_opens_chat_with_code(self, tmp_path, monkeypatch):
        monkeypatch.setenv("BRIDGE_WA_CONTACT", "+84 905 333 444")
        text, kb = self._run(tmp_path, monkeypatch, "intake.feat_whatsapp", "cmd_linkwhatsapp")
        assert "+84905333444" in text
        url = kb.inline_keyboard[0][0].url
        assert url.startswith("https://wa.me/84905333444?text=WA-"), url

    def test_unset_keeps_old_sentence(self, tmp_path, monkeypatch):
        monkeypatch.delenv("BRIDGE_ZALO_CONTACT", raising=False)
        monkeypatch.delenv("BRIDGE_WA_CONTACT", raising=False)
        text, _ = self._run(tmp_path, monkeypatch, "intake.feat_zalo", "cmd_linkzalo")
        assert "cho tài khoản nhận tin của TrueNest, từ đó" in text
        text, kb = self._run(tmp_path, monkeypatch, "intake.feat_whatsapp", "cmd_linkwhatsapp")
        assert "cho số nhận tin của TrueNest, từ đó" in text and kb is None


class TestStartTwiceDuringSignup(LinhFlowTest):
    """D (kịch bản 1): /start lần 2 trước khi chọn Anh/Chị không mở luồng đăng ký cũ chạy chồng."""

    async def _start(self, uid):
        import bot
        from test_flows import MockUpdate
        upd = MockUpdate(message=self._msg(uid, text="/start"))
        ctx = self.ctx(uid)
        ctx.args = []
        await bot.cmd_start(upd, ctx)
        await self.drain()

    async def test_second_start_then_pick_then_phone_reaches_step_three(self):
        uid = 7_281_201
        await self._start(uid)
        await self._start(uid)
        ctx = self.ctx(uid)
        self.assertNotIn("onboarding", ctx.user_data, "luồng cũ bật song song")
        self.assertEqual(sum("Em gọi anh hay chị ạ?" in t for t in self.texts()), 2)
        await self.cb(uid, "onboard2:pronoun:anh")
        await self.text(uid, "0905123456")
        joined = "\n".join(self.texts())
        self.assertIn("điểm uy tín", joined)
        self.assertEqual(joined.count("Em gọi anh hay chị ạ?"), 2)   # không hỏi lại sau khi chọn
        self.assertNotIn("onboarding", ctx.user_data)
        self.assertNotIn("onboarding2", ctx.user_data)


class TestTypedSupplementWhileFormWaits(LinhFlowTest):
    """E (kịch bản 10): lưu nháp còn thiếu mục, môi giới gõ chữ bổ sung -> bot nhận chữ, kèm nút form."""

    async def _saved_draft(self, uid):
        from db import listing_defaults as _ld
        _ld.mark_onboarding(uid, "asked")   # DEFAULTS1: this test is not about the first-save defaults question
        await self.text(uid, _rid("mia"))
        await self.photo(uid, "mia_a")
        await self.photo(uid, "mia_b")
        await self.fire_flush(uid)
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        await self.cb(uid, f"cfm:save:{lid}")
        aw = self.ctx(uid).user_data.get("awaiting") or {}
        self.assertEqual(aw.get("field"), "web_required_fields", self.texts()[-3:])
        return lid

    def _form_buttons(self, m):
        kb = m.get("markup")
        return [b.text for row in (kb.inline_keyboard if kb else []) for b in row]

    async def test_typed_fields_are_read_and_form_button_attached(self):
        uid = self.broker(phone="0905123456")
        lid = await self._saved_draft(uid)
        n = len(self.outbox)
        await self.text(uid, "Sơn Trà, 2 phòng tắm, trống ngay")
        new = self.outbox[n:]
        joined = "\n".join(m["text"] for m in new)
        self.assertNotIn("mở lại form giúp em", joined)
        self.assertIn("Em đã ghi", joined)
        p = db.get_listing(lid)["parsed"]
        self.assertEqual(p.get("district"), "Sơn Trà")
        self.assertEqual(p.get("bathrooms"), 2)
        self.assertTrue(any("Mở form bổ sung" in self._form_buttons(m) for m in new))

    async def test_junk_with_phone_does_not_touch_the_home(self):
        uid = self.broker(phone="0905123456")
        lid = await self._saved_draft(uid)
        before = dict(db.get_listing(lid)["parsed"])
        await self.text(uid, "Thu mua laptop cũ giá cao, gọi ngay 0905123460 để được báo giá tốt nhất nhé")
        self.assertEqual(db.get_listing(lid)["parsed"].get("primary_phone"), before.get("primary_phone"))
        self.assertIn("Tin này đang chờ bổ sung trên form", self.texts()[-1])

    async def test_unreadable_text_still_offers_the_form(self):
        uid = self.broker(phone="0905123456")
        await self._saved_draft(uid)
        n = len(self.outbox)
        await self.text(uid, "ok em")
        new = self.outbox[n:]
        self.assertTrue(any("Mở form bổ sung" in self._form_buttons(m) for m in new),
                        [m["text"] for m in new])


class TestWebSavedMessage(LinhFlowTest):
    """H (kịch bản 10): «Đã lưu căn từ mini app» nói tên căn và có nút xem căn / khách hợp."""

    async def test_message_names_home_and_has_buttons(self):
        from intake import feat_intake
        uid = self.broker(phone="0905123456")
        lid = TestRentedNoticeWithPrice._mia(self, uid)
        ctx = self.ctx(uid)
        ctx.user_data["awaiting"] = {"listing_id": lid, "field": "web_required_fields"}
        await feat_intake.handle_web_draft_saved(ctx, {"broker_id": uid, "listing_id": lid})
        sent = [m for m in self.outbox if "từ mini app" in (m.get("text") or "")]
        self.assertEqual(len(sent), 1, self.texts())
        self.assertIn("2PN", sent[0]["text"])
        self.assertIn("16", sent[0]["text"])
        labels = [b.text for row in sent[0]["markup"].inline_keyboard for b in row]
        self.assertIn("👀 Xem căn", labels)
        self.assertIn("👥 Khách phù hợp với căn này", labels)


def test_whatsapp_buttons_say_tap_not_type_number():
    """I: tin giữ bài trên WhatsApp có nút «Hủy bài này» -> câu nói «bấm Hủy bài này», không «gõ số»."""
    import importlib
    from intake.bridge_relay import build_bridge_text
    sys.path.insert(0, str(ROOT.parent / "whatsapp_bridge"))
    try:
        bridge = importlib.import_module("bridge")
    finally:
        sys.path.remove(str(ROOT.parent / "whatsapp_bridge"))
    body = ("Em đã giữ bài của anh rồi 📝 Anh gửi giúp em ít nhất 1 ảnh của căn 2PN · Sơn Trà · 16tr, "
            "em sẽ ghép vào và lưu tin ngay. Bài được giữ trong 5 ngày. "
            "Nếu không đăng nữa anh bấm Hủy bài này nhé.")
    opts = [{"n": 1, "label": "Hủy bài này"}]
    text, _ = build_bridge_text(body, opts)
    assert "gõ số Hủy bài này" in text  # Zalo (không nút) vẫn như cũ
    payload = json.dumps(bridge.relay_payload("84905222555", text, opts), ensure_ascii=False)
    assert "bấm Hủy bài này" in payload and "gõ số Hủy bài này" not in payload
    # "gõ số" thật (gõ một con số) giữ nguyên
    kept = bridge._tap_words("Anh gõ số tháng giúp em", ["Hủy bài này"])
    assert kept == "Anh gõ số tháng giúp em"


class TestDistrictOnSummaryCard(LinhFlowTest):
    """F: bài chỉ ghi phường «Hòa Xuân» -> quận Cẩm Lệ; bài không đọc ra quận thì thẻ hỏi quận."""

    def test_hoa_xuan_post_gets_cam_le(self):
        f = listing_parser.parse_listing(_rid("hoaxuan"))["fields"]
        self.assertEqual((f.get("ward"), f.get("district")), ("Hòa Xuân", "Cẩm Lệ"))

    def test_ward_split_across_districts_is_not_guessed(self):
        # Hòa Khánh mới gồm phần của nhiều phường cũ, không có phường cũ cùng tên nằm trọn một quận.
        f = listing_parser.parse_listing("Cho thuê căn hộ 1PN Hòa Khánh 5tr/tháng")["fields"]
        self.assertFalse(f.get("district"), f)

    async def test_card_asks_for_missing_district_and_reads_reply(self):
        uid = self.broker(phone="0905123456")
        await self.text(uid, _rid("mia"))
        await self.photo(uid, "mia_a")
        await self.fire_flush(uid)
        card = [t for t in self.texts() if "Em tóm tắt lại" in t][-1]
        self.assertIn("Quận: còn thiếu", card)
        self.assertIn("Căn này ở quận nào", card)
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        await self.text(uid, "Sơn Trà")
        self.assertEqual(db.get_listing(lid)["parsed"].get("district"), "Sơn Trà")
        card2 = [t for t in self.texts() if "Em tóm tắt lại" in t][-1]
        self.assertNotIn("Quận: còn thiếu", card2)


def test_new_client_label_is_not_the_name():
    """G: «Khách mới: chị Lan…» -> tên «Chị Lan», không phải «Mới»."""
    from db.client_rules import extract_client_name
    text = "Khách mới: chị Lan cần thuê căn hộ 2PN ở Sơn Trà, ngân sách 15-17tr"
    assert extract_client_name(text) == "Chị Lan"
    assert extract_client_name("Khách Minh cần 2PN") == "Minh"


class TestPriceConflictCard(LinhFlowTest):
    """G: gõ giá khác trên thẻ -> câu hỏi nói 18tr → 17tr; bấm Đổi -> thẻ mới vẫn giữ «(SĐT của anh)»."""

    async def test_question_names_old_and_new_and_card_keeps_phone_label(self):
        uid = self.broker(phone="0905123456")
        await self.text(uid, "Cho thuê nhà nguyên căn 3PN Hòa Xuân, Cẩm Lệ, giá 18tr/tháng, full nội thất")
        await self.photo(uid, "hx_a")
        await self.fire_flush(uid)
        card = [t for t in self.texts() if "Em tóm tắt lại" in t][-1]
        self.assertIn("(SĐT của", card)
        lid = self.ctx(uid).user_data["confirming"]["listing_id"]
        n = len(self.outbox)
        await self.text(uid, "giá 17tr")
        # FIXEDIT 13/12 (Khanh «Đổi luôn»): thẻ đang chờ lưu nên giá đổi ngay, không còn câu hỏi 18tr → 17tr
        # Đổi/Giữ (câu đó chỉ còn cho căn đã lưu, tests/test_fixedit_13_12.py); thẻ mới vẫn giữ nhãn SĐT.
        q = self.outbox[n:][-1]
        self.assertNotIn("Đổi hay Giữ", q["text"])
        self.assertTrue(q["text"].startswith("Em cập nhật rồi nhé ✓"), q["text"])
        self.assertEqual(db.get_listing(lid)["parsed"]["price_vnd"], 17_000_000)
        card2 = self.texts()[-1]
        self.assertIn("17tr", card2)
        self.assertIn("(SĐT của", card2)
