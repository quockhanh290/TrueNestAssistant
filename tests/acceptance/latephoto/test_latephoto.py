"""LATEPHOTO (owner decisions 5/11, real-Telegram trial scenario 7).

Several kept text posts are waiting when a captionless photo arrives, so the bot asks
"... muốn ghép ảnh này vào căn/bài nào ạ?". Seen live: the buttons had identical labels with the
post just pasted at the bottom, and a typed reply to the question was read as a new post
("chưa đủ dấu hiệu bất động sản").

- The choice lists the newest post first; posts with the same label get their paste time.
- Text typed as a reply to that question gets a nudge to use the buttons; the photos stay held,
  nothing new is kept or created.
- FIX5 (owner 29/11, "cho 5' thôi"): the question waits 5 minutes. The photo is held quietly first;
  the text of a post within those 5 minutes takes it (one post, no question). With no such text the
  window ends and the question above is asked (expire_quiet_photos ends the window).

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
feat_intake = tf.feat_intake
POST = "Cho thuê 2PN 12tr/tháng An Thượng liên hệ 0905123456"
ASK = "muốn ghép ảnh này vào"
OUTSIDE = 11 * 60   # the newest kept post is past the 10-minute auto-attach window
NOT_THIS = "paste:notthis:"


class LatePhotoCase(FwdCase):
    def keep_posts(self, uid, n, gap=60):
        ids = []
        for _ in range(n):
            row, _ = db.create_paste_draft(uid, uid, raw_text=POST, photo_file_ids=[],
                                           source="text")
            ids.append(row["id"])
            self.clock.advance(gap)
        return ids

    async def expire_quiet_photos(self, uid, mark=0):
        """FIX5: end the 5-minute quiet window the way real time would. The fake clock does not
        run loop.call_later, so the timer's callback (_quiet_photos_expired) is called here."""
        await self.drain(20)
        entry = feat_intake._quiet_photos.get(uid)
        self.assertTrue(entry and entry.get("photos"), [m.get("text") for m in self.outbox[mark:]])
        self.assertFalse([m for m in self.outbox[mark:] if ASK in (m.get("text") or "")],
                         "asked before the 5-minute window ended")
        if entry.get("timer"):
            entry["timer"].cancel()
        self.clock.advance(feat_intake.QUIET_PHOTO_WINDOW + 1)
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), entry)
        await self.drain(20)
        self.assertNotIn(uid, feat_intake._quiet_photos)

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
        # BTNFIT4: the message lists "n. label" for every post (same as the
        # other photo choices); the button carries the number + short name.
        body = [line for line in body if line[:1].isdigit()]
        self.assertEqual(len(body), len(labels), body)
        for number, (line, label) in enumerate(zip(body, labels), start=1):
            self.assertTrue(line.startswith(f"{number}. "), line)
            self.assertTrue(label.startswith(f"{number}. "), label)


class TestChoiceOrder(LatePhotoCase):
    async def test_single_photo_choice_is_newest_first_with_distinct_labels(self):
        uid = self.broker()
        ids = self.keep_posts(uid, 3)
        self.clock.advance(OUTSIDE)
        mark = len(self.outbox)
        await self.photo(uid, "late1")
        await self.expire_quiet_photos(uid, mark)
        self.assert_newest_first_distinct(self.ask_message(mark), ids)

    async def test_album_choice_is_newest_first_with_distinct_labels(self):
        uid = self.broker()
        ids = self.keep_posts(uid, 3)
        self.clock.advance(OUTSIDE)
        mark = len(self.outbox)
        await self.album(uid, ["al1", "al2"], mg_id="late-mg")
        await self.expire_quiet_photos(uid, mark)
        self.assert_newest_first_distinct(self.ask_message(mark), ids)

    async def test_distinct_labels_stay_as_they_are(self):
        uid = self.broker()
        a, _ = db.create_paste_draft(uid, uid, raw_text=POST, source="text")
        self.clock.advance(60)
        b, _ = db.create_paste_draft(
            uid, uid, raw_text="Cho thuê studio 6tr/tháng Sơn Trà liên hệ 0905123457",
            source="text")
        self.clock.advance(OUTSIDE)
        mark = len(self.outbox)
        await self.photo(uid, "late2")
        await self.expire_quiet_photos(uid, mark)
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
        self.clock.advance(OUTSIDE)
        mark = len(self.outbox)
        await self.photo(uid, "late3")
        await self.expire_quiet_photos(uid, mark)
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


class TestAutoAttachRecent(LatePhotoCase):
    """Owner 5/11: the newest kept post made within 10 minutes, with no photos, gets the photo
    at once, with a "Không phải bài này" button that puts the post back and asks."""

    def kept_posts(self, uid):
        # Khanh 20/11 + FIX5 (29/11): attach_recent needs exactly ONE kept post still without a photo (the
        # newest); with two or more waiting the photo asks / is held quietly.  So the older posts have photos.
        a, _ = db.create_paste_draft(uid, uid, raw_text=POST, photo_file_ids=["old-a"], source="text")
        self.clock.advance(60)
        b, _ = db.create_paste_draft(
            uid, uid, raw_text="Cho thuê studio 6tr/tháng Sơn Trà liên hệ 0905123457",
            photo_file_ids=["old-b"], source="text")
        self.clock.advance(60)
        c, _ = db.create_paste_draft(
            uid, uid, raw_text="Cho thuê 3PN 20tr/tháng Hải Châu liên hệ 0905123458",
            source="text")
        self.clock.advance(4 * 60)
        return a, b, c

    def assert_attached_to(self, uid, raw, photos, mark):
        hits = [r for r in self.rows(uid) if (r.get("raw_text") or "").strip() == raw]
        self.assertEqual(len(hits), 1, self.shape(uid))
        self.assertEqual(hits[0]["photo_file_ids"], photos)
        self.assertFalse(any(ASK in (m.get("text") or "") for m in self.outbox[mark:]),
                         [m.get("text") for m in self.outbox[mark:]])
        return hits[0]

    async def test_single_photo_goes_to_the_post_just_pasted(self):
        uid = self.broker()
        a, b, c = self.kept_posts(uid)
        mark = len(self.outbox)
        await self.photo(uid, "auto1")
        await self.fire_flush(uid)   # the 5 s collection window ends (SEC-R20 hold)
        self.assert_attached_to(uid, c["raw_text"], ["auto1"], mark)
        self.assertEqual(sorted(r["id"] for r in self.kept(uid)), sorted([a["id"], b["id"]]))
        self.button(NOT_THIS, mark=mark)

    async def test_album_goes_to_the_post_just_pasted(self):
        uid = self.broker()
        _a, _b, c = self.kept_posts(uid)
        mark = len(self.outbox)
        await self.album(uid, ["auto2", "auto3"], mg_id="auto-mg")
        await self.fire_flush(uid)   # the 5 s collection window ends (SEC-R20 hold)
        self.assert_attached_to(uid, c["raw_text"], ["auto2", "auto3"], mark)
        self.button(NOT_THIS, mark=mark)

    async def test_not_this_post_puts_it_back_and_asks_for_the_others(self):
        uid = self.broker()
        a, b, c = self.kept_posts(uid)
        mark = len(self.outbox)
        await self.photo(uid, "auto4")
        await self.fire_flush(uid)   # the 5 s collection window ends (SEC-R20 hold)
        # "Không phải bài này" only offers the other kept posts that still wait for a photo (_undo_recent_attach);
        # at attach time they had photos (one waiting post is the attach_recent rule), so make them wait again.
        from contextlib import closing
        from db import paste_drafts
        with closing(paste_drafts.connect()) as conn:
            conn.execute("UPDATE paste_drafts SET photo_file_ids = '[]' WHERE id IN (?, ?)", (a["id"], b["id"]))
            conn.commit()
        await self.cb(uid, self.button(NOT_THIS, mark=mark))
        # the unsaved summary listing is gone, the post is kept again without photos
        self.assertFalse([r for r in self.rows(uid)
                          if (r.get("raw_text") or "").strip() == c["raw_text"]], self.shape(uid))
        kept = {r["raw_text"]: r for r in self.kept(uid)}
        self.assertEqual(sorted(kept), sorted([a["raw_text"], b["raw_text"], c["raw_text"]]))
        self.assertEqual(kept[c["raw_text"]]["photo_file_ids"], [])
        # the photo waits for a choice among the other posts, newest first, or a new unit
        asks = [m for m in self.outbox[mark:] if ASK in (m.get("text") or "")]
        self.assertEqual(len(asks), 1, [m.get("text") for m in self.outbox[mark:]])
        picks = self.choices(asks[0])
        self.assertEqual([d for d, _ in picks], [b["id"], a["id"]], picks)
        data = [bt.callback_data or "" for row in asks[0]["markup"].inline_keyboard for bt in row]
        self.assertTrue(any(d.startswith("paste:new:") for d in data), data)
        # choosing another post completes it with the photo
        pick = [d for d in data if d.startswith("paste:pick:" + a["id"] + ":")][0]
        await self.cb(uid, pick)
        hits = [r for r in self.rows(uid) if (r.get("raw_text") or "").strip() == POST]
        self.assertEqual([h["photo_file_ids"] for h in hits], [["auto4"]], self.shape(uid))

    async def test_not_this_post_after_saving_changes_nothing(self):
        uid = self.broker()
        _a, _b, c = self.kept_posts(uid)
        mark = len(self.outbox)
        await self.photo(uid, "auto5")
        await self.fire_flush(uid)   # the 5 s collection window ends (SEC-R20 hold)
        listing = self.assert_attached_to(uid, c["raw_text"], ["auto5"], mark)
        db.update_listing(listing["id"], status="submitted")
        await self.cb(uid, self.button(NOT_THIS, mark=mark))
        self.assertEqual(db.get_listing(listing["id"])["photo_file_ids"], ["auto5"])
        self.assertNotIn(c["raw_text"], [r["raw_text"] for r in self.kept(uid)])

    async def test_newest_post_older_than_ten_minutes_is_asked(self):
        uid = self.broker()
        self.kept_posts(uid)
        self.clock.advance(7 * 60)   # newest post now 11 minutes old
        mark = len(self.outbox)
        await self.photo(uid, "auto6")
        await self.expire_quiet_photos(uid, mark)
        self.ask_message(mark)
        self.assertNotIn(NOT_THIS, " ".join(self.data_since(mark)))


class TestPhotoThenPostText(LatePhotoCase):
    """FIX5 (owner 29/11): two text posts kept, a photo without text, then the text of a new post
    within 5 minutes: ONE post (photo + text, one summary card), no "which post?" question."""

    async def test_post_text_within_five_minutes_takes_the_held_photo(self):
        uid = self.broker()
        kept_ids = self.keep_posts(uid, 2)
        self.clock.advance(OUTSIDE)
        mark = len(self.outbox)
        await self.photo(uid, "fix5p1")
        await self.drain(20)
        self.assertIn(uid, feat_intake._quiet_photos)
        self.assertFalse([m for m in self.outbox[mark:] if ASK in (m.get("text") or "")])
        self.clock.advance(60)                 # well inside the 5-minute window
        new_post = "Cho thuê studio 6tr/tháng Sơn Trà liên hệ 0905123457"
        await self.text(uid, new_post)
        await self.drain(20)
        if tf._buffers.get(uid):
            await self.fire_flush(uid)
        texts = [m.get("text") or "" for m in self.outbox[mark:]]
        self.assertEqual(len([t for t in texts if "Em tóm tắt lại" in t]), 1, texts)
        self.assertEqual(len([t for t in texts if "muốn ghép" in t]), 0, texts)
        hits = [r for r in self.rows(uid) if (r.get("raw_text") or "").strip() == new_post]
        self.assertEqual([h["photo_file_ids"] for h in hits], [["fix5p1"]], self.shape(uid))
        self.assertEqual(sorted(r["id"] for r in self.kept(uid)), sorted(kept_ids))
        self.assertNotIn(uid, feat_intake._quiet_photos)
