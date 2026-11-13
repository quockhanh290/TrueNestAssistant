"""Real-clock replay of the 3/11 07:59 split (10 forwarded photos, then forwarded text 4.5 s later).

Run:  python C:\\tmp\\fwdsplit\\repro_fwdsplit.py   (uses a temp DB from tests/test_flows.py)
"""
import asyncio
import datetime as dt
import os
import sys
import unittest

REPO = r"D:\TrueNest\TrueNestAssistant"
os.environ["LISTING_AI"] = "0"
sys.path.insert(0, os.path.join(REPO, "tests"))
sys.path.insert(0, REPO)
os.chdir(REPO)

import telegram  # noqa: E402
import test_flows as tf  # noqa: E402
from test_flows import feat_intake, bot, db, _buffers, _media_groups  # noqa: E402

BOT = telegram.Bot("123456:TESTTOKEN")
NAME = "Uyển Nhi - CVKH - ST"
POST = ("Cho thuê căn hộ 2 phòng ngủ đường Hồ Nghinh, Sơn Trà, Đà Nẵng. "
        "Giá 12 triệu/tháng, full nội thất, ban công, gần biển. Liên hệ 0905123456. " * 3)[:359]


def origin(name, uid, when):
    return telegram.MessageOrigin.de_json({
        "type": "user", "date": int(when.timestamp()),
        "sender_user": {"id": uid, "is_bot": False, "first_name": name}}, BOT)


class Replay(tf.LinhFlowTest):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        # real clock: undo the instant sleep and the no-op flush
        self._p_flush.stop()
        for p in self._patches[:1]:
            p.stop()
        self._patches = self._patches[1:]

    async def asyncTearDown(self):
        self._p_flush.start()
        await super().asyncTearDown()

    def m(self, uid, org, **kw):
        msg = self._msg(uid, **kw)
        msg.forward_origin = org
        return tf.MockUpdate(message=msg)

    async def run_case(self, label, *, recent_listing, text_name, text_origin_shift):
        uid = self.broker()
        ctx = self.ctx(uid)
        if recent_listing:
            # like 07:59:25: a channel album with caption just became a listing
            self.listing(uid, status="draft")
            ctx.user_data["forward_join"] = {
                "kind": "closed", "source": "Kênh A", "origin_ts": None,
                "at": db._now() - 30, "listing_id": "x"}
        t0 = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)
        photo_org = origin(NAME, 777, t0)
        for i in range(10):
            await feat_intake.on_photo(
                self.m(uid, photo_org, photo_ids=["p%d" % i], media_group_id="mg-real"), ctx)
            await asyncio.sleep(0.3)
        await asyncio.sleep(4.5 - 0.3)
        text_org = origin(text_name, 778 if text_name != NAME else 777,
                          t0 + dt.timedelta(seconds=text_origin_shift))
        await bot.on_text(self.m(uid, text_org, text=POST), ctx)
        await asyncio.sleep(8)  # let every window close for real
        lst = db.list_broker_listings(uid, limit=20, statuses=["draft", "submitted", "pending_info"])
        lst = [db.get_listing(r["id"]) for r in lst]
        new = [l for l in lst if (l.get("raw_text") or "") != "test"]
        drafts = db.list_paste_drafts(uid)
        stray = ctx.user_data.get("stray_photos") or {}
        print("\n==", label)
        print("  listings(new):", [(len(l.get("photo_file_ids") or []), len(l.get("raw_text") or "")) for l in new])
        print("  paste_drafts:", [(len(d.get("raw_text") or ""), len(d.get("photo_file_ids") or []), d.get("forward_source")) for d in drafts])
        print("  stray_photos(RAM):", {k: len(v.get("file_ids") or []) for k, v in stray.items()})
        print("  buffer:", bool(_buffers.get(uid)), " forward_join:", (ctx.user_data.get("forward_join") or {}).get("kind"))
        print("  bot said:", [t[:80] for t in self.texts() if t])
        self.outbox.clear()

    async def test_a0_same_sender_no_recent_listing(self):
        await self.run_case("A0 cùng người gửi, KHÔNG có căn <2h", recent_listing=False, text_name=NAME, text_origin_shift=0)

    async def test_a1_same_sender_recent_listing(self):
        await self.run_case("A1 cùng người gửi, CÓ căn vừa tạo <2h (như ca thật)", recent_listing=True, text_name=NAME, text_origin_shift=0)

    async def test_b1_other_sender(self):
        await self.run_case("B1 khác người gửi, không có căn <2h", recent_listing=False, text_name="Người Khác", text_origin_shift=0)

    async def test_b2_origin_gap(self):
        await self.run_case("B2 cùng người, origin.date lệch 300 s, không có căn <2h", recent_listing=False, text_name=NAME, text_origin_shift=300)


if __name__ == "__main__":
    unittest.main(verbosity=1)
