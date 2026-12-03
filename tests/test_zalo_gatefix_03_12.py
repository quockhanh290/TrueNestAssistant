"""ZALO-GATEFIX (Khanh 03/12): acceptance gates for the 4 Zalo-bridge faults of staging 03/12 19:29 VN.

Incident: uid just linked Zalo, still had the in-memory onboarding flag (/start without a phone).
A 568-char post + 6-photo album came through the Zalo bridge (feat_bridge._post_original -> 6 photo
updates, caption on the first, one media_group_id). feat_intake.on_photo answered each photo with
"... trả lời tin nhắn trên giúp em trước nhé? 😊" BEFORE album grouping and returned: 6 identical
lines on Zalo, post + photos dropped, no draft.

Gates (spec: .coord/zalo-gatefix-03-12/SPEC.md):
  G1  a pending onboarding / contact question does not block a new post (photo, album, text).
  G2  a legitimately blocked album (banned / muted) gets at most ONE answer, not one per photo.
  G3  after the card, the pending question is asked again in full (never "tin nhắn trên").
  G4  (node, zalo_bridge/test_gatefix_03_12.js) a short unclassified text ("ok") gets exactly one
      fixed answer, rate-limited like the off-topic sentence.
These tests are written red-first: they fail on main a4eead1b.
"""
import shutil
import subprocess
from pathlib import Path

import pytest

import bot
import db
from core import confirm_channel as cc
from intake import feat_intake
from test_flows import LinhFlowTest, MockChat, MockUpdate

ROOT = Path(__file__).resolve().parents[1]

# A realistic Zalo post of the incident's size (~568 chars), price + street + phone.
POST = (
    "🏡 CHO THUÊ CĂN HỘ 2 PHÒNG NGỦ VIEW BIỂN MỸ KHÊ - SƠN TRÀ\n"
    "📍 Địa chỉ: đường Hồ Nghinh, phường Phước Mỹ, quận Sơn Trà, Đà Nẵng\n"
    "💰 Giá thuê: 12 triệu/tháng, cọc 1 tháng, thanh toán theo tháng\n"
    "🛏 2 phòng ngủ, 2 phòng tắm, phòng khách rộng, bếp đầy đủ dụng cụ\n"
    "✨ Full nội thất: máy lạnh, tủ lạnh, máy giặt, tivi, giường tủ mới\n"
    "🌊 Cách biển Mỹ Khê 300m, gần chợ, siêu thị, nhà hàng, quán cà phê\n"
    "🚗 Có chỗ để xe máy và ô tô, bảo vệ 24/7, thang máy, hồ bơi chung\n"
    "📅 Có thể vào ở ngay, ưu tiên hợp đồng 6 tháng trở lên\n"
    "☎️ Liên hệ: 0905123456 (Zalo/điện thoại) để xem nhà bất cứ lúc nào"
)
PHOTOS = [f"zg-{i}" for i in range(1, 7)]
BLOCK_LINE = "trả lời tin nhắn trên"
HELD = "Em đã giữ bài"      # intake's answer to a text-only post (waits for a photo)


class _Gate(LinhFlowTest):
    """Updates go through the channel scope first, exactly as the group -4 TypeHandler does."""

    async def _run(self, handler, upd, uid, channel):
        upd.update_id = 700000 + upd.message.message_id
        if channel != "telegram":
            cc.note_update(upd.update_id, channel)      # feat_bridge.handle_bridge_forward does this
        await cc.scope_update(upd, self.ctx(uid))
        await handler(upd, self.ctx(uid))
        await self.drain()

    def _fwd(self, channel):
        if channel == "telegram":
            return {"forward_from_chat": MockChat(-100123, title="Kênh BĐS")}
        return {"forward_sender_name": cc.source_label(channel)}   # what the bridge's forward shows

    async def bridge_album(self, uid, channel="zalo", caption=POST, mg_id="zmg1", photos=PHOTOS):
        for i, fid in enumerate(photos):
            upd = MockUpdate(message=self._msg(
                uid, photo_ids=[fid], caption=caption if i == 0 else None,
                media_group_id=mg_id, **self._fwd(channel)))
            await self._run(feat_intake.on_photo, upd, uid, channel)

    async def bridge_text(self, uid, text, channel="zalo"):
        upd = MockUpdate(message=self._msg(uid, text=text, **self._fwd(channel)))
        await self._run(bot.on_text, upd, uid, channel)

    def card_listing(self, uid, channel):
        card = self.ctx(uid).user_data.get(cc.card_key(channel)) or {}
        lid = card.get("listing_id")
        return db.get_listing(lid) if lid else None

    def drafts(self, uid):
        from db.listings import list_broker_listings
        return [(r["id"], r["status"]) for r in list_broker_listings(uid, limit=50)]

    def block_lines(self):
        return [t for t in self.texts() if t and BLOCK_LINE in t]

    def new_broker_no_phone(self):
        uid = self.broker()                       # broker row exists, no phone (the incident's state)
        self.assertFalse((db.get_broker(uid) or {}).get("phone"))
        return uid

    def ban(self, uid, muted=False):
        import time
        now = int(time.time())
        from contextlib import closing
        with closing(db.connect()) as conn:
            conn.execute(
                "INSERT OR REPLACE INTO spam_strikes "
                "(broker_id,strikes,last_strike_at,muted_until,banned,created_at,updated_at) "
                "VALUES (?,0,NULL,?,?,?,?)",
                (uid, now + 3600 if muted else 0, 0 if muted else 1, now, now))
            conn.commit()
        blocked, _ = db.is_muted_or_banned(uid)
        self.assertTrue(blocked)


# ---------------------------------------------------------------- G1
class TestG1PendingQuestionDoesNotBlockPost(_Gate):
    async def test_incident_onboarding_phone_zalo_album_makes_one_draft(self):
        """The exact 03/12 incident: onboarding phone step + 568-char post + 6-photo album via Zalo."""
        uid = self.new_broker_no_phone()
        self.ctx(uid).user_data["onboarding"] = {"step": "phone"}
        await self.bridge_album(uid)
        self.assertEqual(self.block_lines(), [], "a 'reply to the message above' line was sent")
        drafts = self.drafts(uid)
        self.assertEqual(len(drafts), 1, f"expected exactly one draft, got {drafts}")
        listing = self.card_listing(uid, "zalo")
        self.assertIsNotNone(listing, "no Zalo summary card")
        self.assertEqual(len(listing["photo_file_ids"]), 6)
        self.assertEqual(listing["parsed"].get("price_vnd"), 12000000.0)

    async def test_editing_contact_zalo_album_makes_one_draft(self):
        uid = self.new_broker_no_phone()
        self.ctx(uid).user_data["editing_contact"] = "phone"     # /phone (bot.py cmd_phone)
        await self.bridge_album(uid)
        self.assertEqual(self.block_lines(), [])
        self.assertEqual(len(self.drafts(uid)), 1)
        self.assertIsNotNone(self.card_listing(uid, "zalo"))

    async def test_editing_contact_telegram_album_makes_one_draft(self):
        """(a) applies to Telegram direct too."""
        uid = self.broker(phone="0905123456")
        self.ctx(uid).user_data["editing_contact"] = "zalo"      # /contacts -> Zalo button
        await self.bridge_album(uid, channel="telegram", mg_id="tmg1")
        self.assertEqual(self.block_lines(), [])
        self.assertEqual(len(self.drafts(uid)), 1)
        self.assertIsNotNone(self.card_listing(uid, "telegram"))

    async def test_editing_contact_zalo_text_post_makes_one_draft(self):
        """Text path: editing_contact has no 'this is a post' escape (bot.py on_text step 0b)."""
        uid = self.new_broker_no_phone()
        self.ctx(uid).user_data["editing_contact"] = "phone"
        await self.bridge_text(uid, POST)
        # a text-only post is held waiting for a photo (no draft yet) - the normal path, measured 03/12
        self.assertTrue(any(HELD in (t or "") for t in self.texts()),
                        f"the post did not reach intake: {self.texts()}")
        self.assertIsNone(db.get_broker(uid).get("phone"), "the post was taken as the phone answer")


# ---------------------------------------------------------------- G2
class TestG2OneAnswerPerAlbum(_Gate):
    async def test_banned_album_gets_one_answer(self):
        uid = self.broker(phone="0905123456")
        self.ban(uid)
        await self.bridge_album(uid)
        answers = [t for t in self.texts() if t]
        self.assertEqual(len(answers), 1, f"one answer per album, got {len(answers)}: {answers}")
        self.assertEqual(self.drafts(uid), [])

    async def test_muted_album_gets_one_answer(self):
        uid = self.broker(phone="0905123456")
        self.ban(uid, muted=True)
        await self.bridge_album(uid, channel="telegram", mg_id="tmg2")
        answers = [t for t in self.texts() if t]
        self.assertEqual(len(answers), 1, f"one answer per album, got {len(answers)}: {answers}")

    async def test_two_albums_get_one_answer_each(self):
        uid = self.broker(phone="0905123456")
        self.ban(uid)
        await self.bridge_album(uid, mg_id="zmgA")
        await self.bridge_album(uid, mg_id="zmgB")
        self.assertEqual(len([t for t in self.texts() if t]), 2)


# ---------------------------------------------------------------- G3
class TestG3PendingQuestionAskedAgainInFull(_Gate):
    async def test_onboarding_phone_question_repeated_after_card(self):
        uid = self.new_broker_no_phone()
        self.ctx(uid).user_data["onboarding"] = {"step": "phone"}
        await self.bridge_album(uid)
        question, _kb = feat_intake.onboarding_phone_question(bot.get_pronoun(uid))
        texts = [t for t in self.texts() if t]
        self.assertEqual(self.block_lines(), [])
        asked = [i for i, t in enumerate(texts) if question in t]
        self.assertEqual(len(asked), 1, f"the phone question is asked again once, in full: {texts}")
        card = [i for i, t in enumerate(texts) if "Em tóm tắt lại" in t]
        self.assertTrue(card and asked[0] > card[0], "the question comes after the summary card")
        self.assertEqual(self.ctx(uid).user_data.get("onboarding"), {"step": "phone"},
                         "the pending step is kept so the answer still lands")

    async def test_onboarding_phone_question_repeated_after_text_post(self):
        """Text path today drops the onboarding step silently (bot.py on_text step 0) and never asks again."""
        uid = self.new_broker_no_phone()
        self.ctx(uid).user_data["onboarding"] = {"step": "phone"}
        await self.bridge_text(uid, POST)
        question, _kb = feat_intake.onboarding_phone_question(bot.get_pronoun(uid))
        self.assertTrue(any(HELD in (t or "") for t in self.texts()), "the post did not reach intake")
        self.assertTrue(any(question in (t or "") for t in self.texts()),
                        "the phone question is not asked again after the post")

    async def test_contact_edit_question_repeated_after_card(self):
        uid = self.new_broker_no_phone()
        self.ctx(uid).user_data["editing_contact"] = "phone"
        await self.bridge_album(uid)
        pn = bot.get_pronoun(uid)
        # bot.cmd_phone, broker without a phone: the question as it was first asked
        question = f"{pn.capitalize()} chưa có SĐT nào. {pn.capitalize()} cho em xin SĐT nhé? 📱"
        self.assertEqual(self.block_lines(), [])
        self.assertTrue(any(question in (t or "") for t in self.texts()),
                        f"the pending /phone question is not repeated in full: {self.texts()}")
        self.assertEqual(self.ctx(uid).user_data.get("editing_contact"), "phone")


# ---------------------------------------------------------------- G4 (node)
def test_g4_zalo_short_unclassified_text_gets_one_answer():
    node = shutil.which("node")
    if not node:
        pytest.skip("node not installed")
    out = subprocess.run([node, str(ROOT / "zalo_bridge" / "test_gatefix_03_12.js")],
                         capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert out.returncode == 0, out.stdout + out.stderr
