"""FWDRACE (btn10 07/11): a forwarded album without caption, then its forwarded
text arriving while the album is being saved (after the 2 s debounce, before the
"photos wait for text" hint is set).  The bot made two half posts: a photo-only
draft and a text-only draft with a 'Ghép với ảnh đã gửi' button.

Run: PYTHONUTF8=1 python -m pytest tests/test_fwd_album_text_race.py -q -p no:cacheprovider
"""
import asyncio
import datetime
import os
import sys
import tempfile
from types import SimpleNamespace

os.environ.setdefault("BOT_DB_PATH", os.path.join(
    tempfile.mkdtemp(prefix="fwdrace_"), "scratch.db"))
os.environ["LISTING_AI"] = "0"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_flows as tf  # noqa: E402
import db  # noqa: E402
from intake import feat_intake  # noqa: E402
import bot  # noqa: E402

POST = ("Cho thuê căn hộ 2PN Mỹ Khê, 12tr/tháng, full nội thất, hồ bơi.\n"
        "Liên hệ: 0905123456 (Zalo)")


class FwdAlbumTextRace(tf.LinhFlowTest):
    def fwd(self, uid, oid, **kw):
        m = self._msg(uid, **kw)
        m.forward_origin = SimpleNamespace(
            type="channel", chat=SimpleNamespace(title="Kenh BDS"),
            date=datetime.datetime.now(tz=datetime.timezone.utc)
            - datetime.timedelta(hours=1),
            message_id=oid)
        return tf.MockUpdate(message=m)

    async def _run(self, *, block_save):
        uid = self.broker()
        ctx = self.ctx(uid)
        release = asyncio.Event()
        real_send = ctx.bot.send_message

        async def slow_send(chat_id, text, *a, **kw):
            # The album's kept notice is the network call the text raced.
            if block_save and text.startswith("Em đã nhận ảnh rồi"):
                await release.wait()
            return await real_send(chat_id, text, *a, **kw)

        ctx.bot.send_message = slow_send
        for i in range(3):
            await feat_intake.on_photo(
                self.fwd(uid, i + 1, photo_ids=["p%d" % i], media_group_id="m1"),
                ctx)
        await self.drain(30)          # debounce ends; album save is now in flight
        text_task = asyncio.ensure_future(
            bot.on_text(self.fwd(uid, 9, text=POST), ctx))
        await self.drain(30)
        release.set()
        await text_task
        await self.drain(30)
        return uid

    def _half_posts(self, uid):
        rows = db.list_paste_drafts(uid)
        return [r for r in rows
                if bool((r.get("raw_text") or "").strip()) != bool(r.get("photo_file_ids"))]

    async def test_text_during_album_save_joins_the_photos(self):
        uid = await self._run(block_save=True)
        self.assertEqual(self._half_posts(uid), [],
                         "text split from its album: %r" % self.texts())
        self.assertFalse([t for t in self.texts() if t and "Em đã giữ bài" in t],
                         self.texts())

    async def test_control_text_after_album_save_joins(self):
        uid = await self._run(block_save=False)
        self.assertEqual(self._half_posts(uid), [], self.texts())


if __name__ == "__main__":
    import unittest
    unittest.main()
