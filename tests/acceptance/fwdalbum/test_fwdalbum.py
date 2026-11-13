"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

FWDALBUM acceptance (3/11). Real incident: a broker forwarded a whole post (an album with text);
the bot answered "Nhận N ảnh (forward từ …)! … gửi thêm text mô tả", the AI never read the text,
no listing came out. Traced causes: _handle_album_photo fixes is_forward from the FIRST photo to
arrive; handle_forward_text ignores the photo buffer when forwarded text lands inside the 5 s window.
Checks are on outcomes (how many posts exist, which photos and text they hold), not on bot wording,
except the one "gửi thêm text mô tả" prompt that the incident is about.
LISTING_AI is off: the rule reader decides, nothing touches the network.
Run from the tree root:
    PYTHONUTF8=1 python -m pytest tests/acceptance/fwdalbum -q -p no:cacheprovider
"""
import datetime
import logging
import os
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

ROOT = os.path.abspath(os.environ.get("FA_ROOT") or os.getcwd())
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="fwdalbum_"), "scratch.db")
os.environ["LISTING_AI"] = "0"
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_flows as tf  # noqa: E402
import db  # noqa: E402
from intake import feat_intake  # noqa: E402
import bot  # noqa: E402
from core.utils import _buffers  # noqa: E402

CH = "Kenh BDS"
PHONE = "0905123456"
POST = ("Cho thuê căn hộ 2PN Mỹ Khê, 12tr/tháng, full nội thất, hồ bơi.\n"
        "Liên hệ: %s (Zalo)\n👉 @kenhbds_danang\n#chothue #danang\nt.me/kenhbds" % PHONE)
KEY_WORDS = ("Mỹ Khê", "12tr")          # text must survive into the post
ASK_TEXT = "gửi thêm text mô tả"        # the incident's wrong answer
LISTING_STATUSES = ["draft", "submitted", "pending_info"]


class Clock:
    now = 1_900_000_000.0

    def __call__(self):
        return self.now


class Base(tf.LinhFlowTest):
    async def asyncSetUp(self):
        self.clock = Clock()
        self._pc = patch("time.time", self.clock)
        self._pc.start()
        await super().asyncSetUp()
        self._oid = 0

    async def asyncTearDown(self):
        await super().asyncTearDown()
        self._pc.stop()

    # ---- builders
    def plain(self, uid, **kw):
        return tf.MockUpdate(message=self._msg(uid, **kw))

    def fwd(self, uid, **kw):
        m = self._msg(uid, **kw)
        self._oid += 1
        m.forward_origin = SimpleNamespace(
            type="channel", chat=SimpleNamespace(title=CH),
            date=datetime.datetime.fromtimestamp(self.clock.now - 3600, tz=datetime.timezone.utc),
            message_id=self._oid)
        return tf.MockUpdate(message=m)

    async def send_photo(self, uid, upd):
        await feat_intake.on_photo(upd, self.ctx(uid))

    async def send_text(self, uid, upd):
        await bot.on_text(upd, self.ctx(uid))

    async def close_window(self, uid):
        """Let the 5 s intake window elapse and run the real flush."""
        await self.drain(30)
        self.clock.now += 6
        await self.fire_flush(uid)
        await self.drain(30)

    # ---- outcome reading
    def posts(self, uid):
        """Every kind of 'a post exists' the broker could end up with, as dicts with
        photos / text. Saved listings, text drafts, and a pending buffer count alike."""
        out = []
        for row in db.list_broker_listings(uid, limit=50, statuses=LISTING_STATUSES):
            full = db.get_listing(row["id"]) or row
            out.append({"kind": "listing", "photos": list(full.get("photo_file_ids") or []),
                        "text": full.get("raw_text") or ""})
        for row in db.list_paste_drafts(uid):
            out.append({"kind": "draft", "photos": list(row.get("photo_file_ids") or []),
                        "text": row.get("raw_text") or ""})
        buf = _buffers.get(uid)
        if buf and (buf.get("texts") or buf.get("photos")):
            out.append({"kind": "buffer", "photos": list(buf.get("photos") or []),
                        "text": "\n".join(buf.get("texts") or [])})
        for key in ("pending_confirm", "pending_summary", "confirm"):
            pend = self.ctx(uid).user_data.get(key)
            if isinstance(pend, dict):
                out.append({"kind": key, "photos": list(pend.get("photos") or pend.get("photo_file_ids") or []),
                            "text": str(pend.get("raw_text") or pend.get("text") or pend.get("texts") or "")})
        return out

    def describe(self, uid):
        return "posts=%r | bot said=%r" % (
            [(p["kind"], len(p["photos"]), len(p["text"])) for p in self.posts(uid)],
            [t[:90] for t in self.texts() if t])

    def assert_one_complete_post(self, uid, n_photos, ids):
        posts = self.posts(uid)
        # a pending-confirm summary may mirror the same post that was saved; collapse by identical photo set
        distinct = {tuple(sorted(p["photos"])) + (p["text"][:40],) for p in posts}
        self.assertEqual(len(distinct), 1, "want exactly 1 post, " + self.describe(uid))
        p = posts[0]
        for pid in ids:
            self.assertIn(pid, p["photos"], "photo %s missing, %s" % (pid, self.describe(uid)))
        self.assertEqual(len(set(p["photos"])), n_photos, self.describe(uid))
        for w in KEY_WORDS:
            self.assertIn(w, p["text"], "post lost the text, " + self.describe(uid))
        self.assertFalse([t for t in self.texts() if t and ASK_TEXT in t],
                         "bot still asked for a description: " + self.describe(uid))

    def text_only_plus_photo_only(self, uid):
        """paste_drafts that are text-only or photo-only (the half posts the incident makes)."""
        n = 0
        for row in db.list_paste_drafts(uid):
            has_t = bool((row.get("raw_text") or "").strip())
            has_p = bool(row.get("photo_file_ids"))
            if has_t != has_p:
                n += 1
        return n


class FwdAlbumTests(Base):
    # 1. first photo has no forward mark, the other two do, caption on photo 2
    async def test_1_mixed_album_caption_on_second_photo(self):
        uid = self.broker()
        await self.send_photo(uid, self.plain(uid, photo_ids=["a0"], media_group_id="m1"))
        await self.send_photo(uid, self.fwd(uid, photo_ids=["a1"], caption=POST, media_group_id="m1"))
        await self.send_photo(uid, self.fwd(uid, photo_ids=["a2"], media_group_id="m1"))
        await self.close_window(uid)
        self.assert_one_complete_post(uid, 3, ["a0", "a1", "a2"])

    # 2. same, caption on the first (unmarked) photo
    async def test_2_mixed_album_caption_on_first_photo(self):
        uid = self.broker()
        await self.send_photo(uid, self.plain(uid, photo_ids=["b0"], caption=POST, media_group_id="m2"))
        await self.send_photo(uid, self.fwd(uid, photo_ids=["b1"], media_group_id="m2"))
        await self.send_photo(uid, self.fwd(uid, photo_ids=["b2"], media_group_id="m2"))
        await self.close_window(uid)
        self.assert_one_complete_post(uid, 3, ["b0", "b1", "b2"])

    # 3. forwarded album without caption, forwarded text inside the window
    async def test_3_forward_album_then_forward_text_in_window(self):
        uid = self.broker()
        for i in range(3):
            await self.send_photo(uid, self.fwd(uid, photo_ids=["c%d" % i], media_group_id="m3"))
        await self.drain(30)
        await self.send_text(uid, self.fwd(uid, text=POST))
        await self.close_window(uid)
        self.assert_one_complete_post(uid, 3, ["c0", "c1", "c2"])
        self.assertEqual(self.text_only_plus_photo_only(uid), 0,
                         "half posts left: " + self.describe(uid))

    # 4. ordinary album without text, forwarded text inside the window
    async def test_4_plain_album_then_forward_text_in_window(self):
        uid = self.broker()
        for i in range(3):
            await self.send_photo(uid, self.plain(uid, photo_ids=["d%d" % i], media_group_id="m4"))
        await self.drain(30)
        await self.send_text(uid, self.fwd(uid, text=POST))
        await self.close_window(uid)
        self.assert_one_complete_post(uid, 3, ["d0", "d1", "d2"])

    # 7. the incident as traced: first photo unmarked, the rest forwarded, NO caption on any photo,
    #    the post text arrives as a separate forwarded message inside the window
    async def test_7_mixed_album_no_caption_then_forward_text_in_window(self):
        uid = self.broker()
        await self.send_photo(uid, self.plain(uid, photo_ids=["g0"], media_group_id="m7"))
        await self.send_photo(uid, self.fwd(uid, photo_ids=["g1"], media_group_id="m7"))
        await self.send_photo(uid, self.fwd(uid, photo_ids=["g2"], media_group_id="m7"))
        await self.drain(30)
        await self.send_text(uid, self.fwd(uid, text=POST))
        await self.close_window(uid)
        self.assert_one_complete_post(uid, 3, ["g0", "g1", "g2"])
        self.assertEqual(self.text_only_plus_photo_only(uid), 0,
                         "half posts left: " + self.describe(uid))

    # 5a. control: fully forwarded album with caption keeps today's behaviour (one post)
    async def test_5a_full_forward_album_with_caption_is_one_post(self):
        uid = self.broker()
        await self.send_photo(uid, self.fwd(uid, photo_ids=["e0"], caption=POST, media_group_id="m5"))
        await self.send_photo(uid, self.fwd(uid, photo_ids=["e1"], media_group_id="m5"))
        await self.send_photo(uid, self.fwd(uid, photo_ids=["e2"], media_group_id="m5"))
        await self.close_window(uid)
        self.assert_one_complete_post(uid, 3, ["e0", "e1", "e2"])

    # 5b. control: forwarded text with no photo buffer -> a draft that keeps the text and asks for photos
    async def test_5b_forward_text_without_photo_buffer_keeps_text_and_asks_photos(self):
        uid = self.broker()
        await self.send_text(uid, self.fwd(uid, text=POST))
        await self.close_window(uid)
        drafts = db.list_paste_drafts(uid)
        self.assertEqual(len(drafts), 1, self.describe(uid))
        self.assertIn("Mỹ Khê", drafts[0].get("raw_text") or "")
        self.assertFalse(drafts[0].get("photo_file_ids"))
        asked = [t for t in self.texts() if t and "ảnh" in t.lower()]
        self.assertTrue(asked, "bot did not ask for photos: " + self.describe(uid))


class FwdAlbumLogTests(Base):
    # 6. one INFO log line per intake event, with ids and lengths, never the content
    async def test_6_intake_log_lines_have_fields_and_no_content(self):
        uid = self.broker()
        secret_caption = "Cho thuê căn hộ 2PN Mỹ Khê, liên hệ %s" % PHONE
        with self.assertLogs(level=logging.INFO) as cm:
            await self.send_photo(uid, self.plain(uid, photo_ids=["f0"], media_group_id="mlog"))
            await self.send_photo(uid, self.fwd(uid, photo_ids=["f1"], caption=secret_caption,
                                                media_group_id="mlog"))
            await self.send_text(uid, self.fwd(uid, text=POST))
            await self.drain(30)
        lines = [r for r in cm.records if r.levelno == logging.INFO]
        text_all = "\n".join(r.getMessage() for r in lines)
        self.assertNotIn("Mỹ Khê", text_all, "log leaks message content")
        self.assertNotIn(PHONE, text_all, "log leaks a phone number")
        self.assertNotIn("kenhbds", text_all, "log leaks message content")
        intake = [r.getMessage() for r in lines
                  if str(uid) in r.getMessage() and "mlog" in r.getMessage()]
        self.assertGreaterEqual(len(intake), 2, "want an INFO line per album photo with uid and "
                                "media_group_id; got: " + repr([r.getMessage()[:100] for r in lines]))
        low = [m.lower() for m in intake]
        self.assertTrue(any("forward" in m for m in low),
                        "no line says whether forward_origin was present: %r" % intake)
        # one line must show the caption length (len of the stripped or raw caption is accepted)
        lens = {str(len(secret_caption)), str(len(feat_intake.strip_forward_noise(secret_caption)))}
        self.assertTrue(any(any(str(n) in m for n in lens) for m in intake),
                        "no line carries the caption length %s: %r" % (sorted(lens), intake))
        # the forwarded text message also leaves a line (uid + its length, no media_group_id needed)
        text_lens = {str(len(POST)), str(len(feat_intake.strip_forward_noise(POST)))}
        textlines = [r.getMessage() for r in lines
                     if str(uid) in r.getMessage() and any(n in r.getMessage() for n in text_lens)]
        self.assertTrue(textlines, "no INFO line for the forwarded text (uid + length %s)"
                        % sorted(text_lens))
