"""LATEPHOTO (owner decisions 5/11, real-Telegram trial scenario 7).

Several kept text posts are waiting when a captionless photo arrives, so the bot asks
"... muốn ghép ảnh này vào căn/bài nào ạ?". Seen live: the buttons had identical labels with the
post just pasted at the bottom, and a typed reply to the question was read as a new post
("chưa đủ dấu hiệu bất động sản").

- The choice lists the newest post first; posts with the same label get their paste time.
- Text typed as a reply to that question gets a nudge to use the buttons; the photos stay held,
  nothing new is kept or created.

Run: LISTING_AI=0 python -m pytest tests/acceptance/latephoto
"""
import os
import sys
from pathlib import Path

_HERE = Path(__file__).resolve().parent
_FWD = _HERE.parent / "fwdfix"
if str(_FWD) not in sys.path:
    sys.path.insert(0, str(_FWD))

os.environ["LISTING_AI"] = "0"

from test_fwdfix import FwdCase, tf  # noqa: E402

db = tf.db
POST = "Cho thuê 2PN 12tr/tháng An Thượng liên hệ 0905123456"
ASK = "muốn ghép ảnh này vào"


class LatePhotoCase(FwdCase):
    def keep_posts(self, uid, n, gap=60):
        ids = []
        for _ in range(n):
            row, _ = db.create_paste_draft(uid, uid, raw_text=POST, photo_file_ids=[],
                                           source="text")
            ids.append(row["id"])
            self.clock.advance(gap)
        return ids

    def ask_message(self, mark=0):
        asks = [m for m in self.outbox[mark:] if ASK in (m.get("text") or "")]
        self.assertEqual(len(asks), 1, [m.get("text") for m in self.outbox[mark:]])
        return asks[0]

    def choices(self, ask):
        out = []
        for row in ask["markup"].inline_keyboard:
            for b in row:
                if (b.callback_data or "").startswith("paste:pick:"):
                    out.append((b.callback_data[len("paste:pick:"):].split(":ph:")[0], b.text))
        return out

    def assert_newest_first_distinct(self, ask, ids):
        picks = self.choices(ask)
        self.assertEqual([d for d, _ in picks], list(reversed(ids)), picks)
        labels = [label for _, label in picks]
        self.assertEqual(len(set(labels)), len(labels), f"labels repeat: {labels}")
        body = ask["text"].splitlines()[1:]
        self.assertEqual(body, [f"• {label}" for label in labels])


class TestChoiceOrder(LatePhotoCase):
    async def test_single_photo_choice_is_newest_first_with_distinct_labels(self):
        uid = self.broker()
        ids = self.keep_posts(uid, 3)
        mark = len(self.outbox)
        await self.photo(uid, "late1")
        self.assert_newest_first_distinct(self.ask_message(mark), ids)

    async def test_album_choice_is_newest_first_with_distinct_labels(self):
        uid = self.broker()
        ids = self.keep_posts(uid, 3)
        mark = len(self.outbox)
        await self.album(uid, ["al1", "al2"], mg_id="late-mg")
        self.assert_newest_first_distinct(self.ask_message(mark), ids)

    async def test_distinct_labels_stay_as_they_are(self):
        uid = self.broker()
        a, _ = db.create_paste_draft(uid, uid, raw_text=POST, source="text")
        self.clock.advance(60)
        b, _ = db.create_paste_draft(
            uid, uid, raw_text="Cho thuê studio 6tr/tháng Sơn Trà liên hệ 0905123457",
            source="text")
        mark = len(self.outbox)
        await self.photo(uid, "late2")
        picks = self.choices(self.ask_message(mark))
        self.assertEqual([d for d, _ in picks], [b["id"], a["id"]])
        self.assertTrue(all("dán" not in label for _, label in picks), picks)


class TestTypedReplyToChoice(LatePhotoCase):
    async def reply_to_ask(self, uid, text, ask):
        msg = self._msg(uid, text=text)
        msg.reply_to_message = tf.MockMessage(self.outbox, tf.MockChat(uid), tf.MockUser(0),
                                              text=ask["text"])
        await tf.bot.on_text(tf.MockUpdate(message=msg), self.ctx(uid))
        await self.drain()

    async def check_nudge(self, typed):
        uid = self.broker()
        self.keep_posts(uid, 3)
        mark = len(self.outbox)
        await self.photo(uid, "late3")
        ask = self.ask_message(mark)
        hold_id = "ph:" + ask["markup"].inline_keyboard[0][0].callback_data.split(":ph:")[1]
        kept_before = sorted(r["id"] for r in self.kept(uid))
        listings_before = len(self.rows(uid))
        mark = len(self.outbox)
        await self.reply_to_ask(uid, typed, ask)
        texts = [m.get("text") or "" for m in self.outbox[mark:]]
        self.assertEqual(len(texts), 1, texts)
        self.assertIn("nút", texts[0])
        self.assertNotIn("dấu hiệu", texts[0])
        self.assertEqual(sorted(r["id"] for r in self.kept(uid)), kept_before)
        self.assertEqual(len(self.rows(uid)), listings_before)
        self.assertEqual(db.peek_held_photos(uid, hold_id), ["late3"])

    async def test_short_reply_gets_button_nudge(self):
        await self.check_nudge("bài mới nhất")

    async def test_post_shaped_reply_is_not_a_new_post(self):
        await self.check_nudge("Cho thuê studio 6tr/tháng Sơn Trà liên hệ 0905123457")
