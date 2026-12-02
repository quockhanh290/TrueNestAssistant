"""WAFIX5 (02/12, sân thử cầu WA đợt 2 sau WAFIX4): the same post through the WhatsApp bridge gives what
Telegram gives.

54c4: the broker sends again, over WA, the album + caption of a home that has expired. Telegram asks the
      duplicate question («Căn còn trống không bạn?» with Cập nhật / Vẫn tạo tin mới). Over WA the bridge
      gatherer put the caption among chat notes (has_listing_markers misses "Price: 16.000.000 VND"), so the
      batch reached the bot as 3 photos with no text and they went to «Cần xem».

Run: python -m pytest tests/test_wafix5_02_12.py -q --timeout=120
"""
import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_DUP = ROOT / "tests" / "acceptance" / "dupupdate"
for _p in (str(_DUP), str(ROOT / "whatsapp_bridge")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import test_dupupdate as du  # noqa: E402

tf = du.tf
db = du.db

# r54:54c4 post as the broker sent it (English, price "16.000.000 VND": no marker the gatherer knows)
POST_54C4 = ("1-BEDROOM PENHOUSE WITH LARGE BALCONY - NEAR THE BEACH\n------\n"
             "- Location: My Khe 1 Street; close to the beach, minimarts, gyms, coffee shops, etc.\n"
             "- High-end, modern interior.\n- Private washing machine and dryer included.\n"
             "- Spacious, airy balcony.\n- Flexible monthly payment terms.\n------\n"
             "Price: 16.000.000 VND.\nContact Tien: (WhatsApp/FB/Zalo).")


class WaGatherCaption(unittest.TestCase):
    """The WA gatherer: a caption rides with its photos, as on Telegram."""

    def test_caption_without_known_markers_is_the_batch_text(self):
        from batch import Batcher, Event
        t = [0.0]
        eng = Batcher(now=lambda: t[0])
        eng.on_event(Event(sender="s", kind="image", photo_id="p0", caption=POST_54C4, msg_id="m0"))
        eng.on_event(Event(sender="s", kind="image", photo_id="p1", msg_id="m1"))
        eng.on_event(Event(sender="s", kind="image", photo_id="p2", msg_id="m2"))
        b = eng.batches["s"]
        self.assertEqual(b.combined_text, POST_54C4)      # forwarded to the bot WITH the photos
        self.assertEqual(b.photos, ["p0", "p1", "p2"])

    def test_plain_chat_text_is_still_a_note(self):
        from batch import Batcher, Event
        t = [0.0]
        eng = Batcher(now=lambda: t[0])
        eng.on_event(Event(sender="s", kind="image", photo_id="p0", msg_id="m0"))
        eng.on_event(Event(sender="s", kind="text", body="ok anh", msg_id="m1"))
        self.assertEqual(eng.batches["s"].combined_text, "")


@unittest.skipUnless(shutil.which("node"), "node not installed")
class ZaloGatherCaption(unittest.TestCase):
    def test_caption_without_known_markers_is_the_batch_text(self):
        js = (
            "const {Batcher}=require(process.argv[1]);let t=0;const e=new Batcher({now:()=>t});"
            "e.onEvent({sender:'s',kind:'image',photo_id:'p0',caption:process.argv[2],msg_id:'m0'});"
            "e.onEvent({sender:'s',kind:'image',photo_id:'p1',msg_id:'m1'});"
            "const b=e.batches.get('s');console.log(JSON.stringify({texts:b.texts,photos:b.photos}));")
        out = subprocess.run(["node", "-e", js, str(ROOT / "zalo_bridge" / "batch.js"), POST_54C4],
                             capture_output=True, text=True, encoding="utf-8", timeout=60)
        self.assertEqual(out.returncode, 0, out.stderr)
        got = json.loads(out.stdout.strip().splitlines()[-1])
        self.assertEqual(got["texts"], [POST_54C4])
        self.assertEqual(got["photos"], ["p0", "p1"])


class _WAOrigin:
    type = "hidden_user"
    sender_user_name = "WhatsApp"
    date = None


class WaDupCase(du.DupCase):
    """Bot side: once the caption arrives with the album, WA asks the duplicate question like Telegram."""

    def _forward(self, uid, source, posted_ago, **kw):
        if source != "WhatsApp":
            return super()._forward(uid, source, posted_ago, **kw)
        msg = self._msg(uid, forward_sender_name="WhatsApp", **kw)
        msg.forward_origin = _WAOrigin()
        return tf.MockUpdate(message=msg)

    async def _expired_resend(self, door):
        uid = self.broker(phone="0905123456")
        await self.saved_original(uid, status="expired")
        if door == "wa":
            mark = len(self.outbox)
            await self.fwd_album(uid, ["n1", "n2"], caption=du.POST, mg_id="wa-again", source="WhatsApp")
            await self.fire_media(uid)
            await self.drain(12)
        else:
            mark = await self.resend(uid)
        return mark

    async def test_control_telegram_resend_of_expired_home_asks(self):
        mark = await self._expired_resend("tg")
        self.assertTrue(self.dup_buttons(mark))

    async def test_wa_album_with_caption_of_expired_home_asks_like_telegram(self):
        mark = await self._expired_resend("wa")
        out = " ".join((m.get("text") or "") for m in self.outbox[mark:])
        self.assertIn("Căn còn trống không", out)
        self.assertTrue(self.dup_buttons(mark), out)

# 54b2 -------------------------------------------------------------------------------------------------
def test_ghi_deal_button_reaches_the_bridge_as_a_numbered_option():
    """DEALBTN: "Cảm ơn…! Em đã lưu feedback buổi xem" carries "Ghi deal" (deal:vw:<vid>) on Telegram; the bridge
    relay listed only allowed callbacks, so WA got the message without it (r54:54b2)."""
    from intake import bridge_relay
    from broker_clients import feat_viewings
    markup = feat_viewings._with_deal_button({"id": "vw_1", "status": "done", "client_id": "cli:1"}, {"ok": True})
    _text, options = bridge_relay.relay_content({"text": "Cảm ơn anh! Em đã lưu feedback buổi xem với Khách ✓",
                                                 "reply_markup": markup.to_dict()})
    assert [(o["label"], o["data"]) for o in options] == [("Ghi deal", "deal:vw:vw_1")]


def test_deal_home_picker_of_a_two_home_viewing_reaches_the_bridge():
    """After "Ghi deal" on a viewing of 2 homes the bot asks which home (deal:ml:<id>); without these options a
    WA broker could not go on."""
    from telegram import InlineKeyboardButton, InlineKeyboardMarkup
    from intake import bridge_relay
    markup = InlineKeyboardMarkup([[InlineKeyboardButton("1. Căn A", callback_data="deal:ml:l1")],
                                   [InlineKeyboardButton("2. Căn B", callback_data="deal:ml:l2")],
                                   [InlineKeyboardButton("❌ Hủy", callback_data="cms:cur")]])
    _text, options = bridge_relay.relay_content({"text": "Giao dịch cho Khách — chọn tin:",
                                                 "reply_markup": markup.to_dict()})
    assert [o["data"] for o in options] == ["deal:ml:l1", "deal:ml:l2"]


# R14.3 ------------------------------------------------------------------------------------------------
import test_wafix4_02_12 as _w4  # noqa: E402


class WaCardPhotoUndo(_w4.WaFix4Test):
    async def test_photo_onto_waiting_card_over_wa_can_be_taken_back(self):
        """Telegram: a photo onto the waiting summary card -> "Bỏ ảnh vừa thêm" (paste:unphoto, PHOTOFIX7 B).
        WA (r14:R14.3): «Đã ghép 1 ảnh vào bài …» + the card with 2 photos, no way to take it back."""
        from intake import bridge_relay
        uid = self.broker()
        await self.wa_text(uid, _w4.POST_PVD)
        await self.wa_photo(uid, "wf5-c1")
        cards = [lst for lst in db.list_broker_listings(uid, limit=5, statuses=["draft", "pending_info"])
                 if "Phạm Văn Đồng" in (lst.get("raw_text") or "")]
        self.assertEqual(len(cards), 1, " | ".join(self.since(0)))
        lid = cards[0]["id"]
        self.ctx(uid).user_data.pop("forward_join", None)   # the sandbox photo came ~20 s later: join window over
        n0 = len(self.outbox)
        await self.wa_photo(uid, "wf5-c2")
        self.assertEqual(len(db.get_listing(lid).get("photos") or []), 2)
        undo = [m for m in self.outbox[n0:]
                if any((getattr(b, "callback_data", "") or "").startswith("paste:unphoto:")
                       for row in getattr(m.get("markup"), "inline_keyboard", None) or [] for b in row)]
        self.assertTrue(undo, " | ".join(self.since(n0)))
        _t, options = bridge_relay.relay_content({"text": undo[-1].get("text"),
                                                  "reply_markup": undo[-1]["markup"].to_dict()})
        self.assertEqual([o["label"] for o in options], ["Bỏ ảnh vừa thêm"])
