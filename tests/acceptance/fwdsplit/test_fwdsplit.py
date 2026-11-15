"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

FWDSPLIT acceptance (3/11). Incident: a broker had a listing made < 2 h ago and forward_join "closed"
from another source, then forwarded an album of 10 photos (no caption), and 4.5 s after the last photo
forwarded the text of the same post. feat_intake._route_forward_loose asked "Anh nay cho tin ... phai
khong", parked the 10 photos only in ctx.user_data["stray_photos"] (RAM), and the text became its own
0-photo draft. Expected: a forwarded album is a new post; the text within 5 s joins it.
REAL CLOCK (asyncio.sleep is real, windows are the product's own: MEDIA_GROUP_WINDOW 2 s, COLLECT_WINDOW 5 s).
Checks are on outcomes (posts, photos, text, where photos live), not on bot wording, except the single
"Ảnh này cho tin" question the incident is about. LISTING_AI is off.
Run from the tree root:
    PYTHONUTF8=1 python -m pytest tests/acceptance/fwdsplit -q -p no:cacheprovider
"""
import asyncio
import datetime as dt
import os
import sys
import tempfile

ROOT = os.path.abspath(os.environ.get("FS_ROOT") or os.getcwd())
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="fwdsplit_"), "scratch.db")
os.environ["LISTING_AI"] = "0"
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import telegram  # noqa: E402
import test_flows as tf  # noqa: E402
import db  # noqa: E402
from intake import feat_intake  # noqa: E402
import bot  # noqa: E402
from core.utils import _buffers  # noqa: E402

BOT = telegram.Bot("123456:TESTTOKEN")
NAME = "Uyển Nhi - CVKH - ST"
POST = ("Cho thuê căn hộ 2 phòng ngủ đường Hồ Nghinh, Sơn Trà, Đà Nẵng. "
        "Giá 12 triệu/tháng, full nội thất, ban công, gần biển. Liên hệ 0905123456. " * 3)[:359]
KEY_WORDS = ("Hồ Nghinh", "12 triệu")
ASK = "Ảnh này cho tin"            # the incident's wrong question
LISTING_STATUSES = ["draft", "submitted", "pending_info"]
N = 10
TAIL = 6.5                         # after the text: COLLECT_WINDOW (5 s) + margin


def origin(name, uid, when):
    return telegram.MessageOrigin.de_json({
        "type": "user", "date": int(when.timestamp()),
        "sender_user": {"id": uid, "is_bot": False, "first_name": name}}, BOT)


class Base(tf.LinhFlowTest):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._p_flush.stop()            # real clock: real flush, real sleep
        self._patches[0].stop()
        self._patches = self._patches[1:]

    async def asyncTearDown(self):
        self._p_flush.start()
        await super().asyncTearDown()

    def upd(self, uid, org=None, **kw):
        msg = self._msg(uid, **kw)
        if org is not None:
            msg.forward_origin = org
        return tf.MockUpdate(message=msg)

    def ids(self, tag):
        return ["%s%d" % (tag, i) for i in range(N)]

    async def fwd_case(self, *, delay, recent=True, tag="p", text_name=NAME, text_shift=0):
        """10 forwarded album photos 0.3 s apart, then forwarded text `delay` s after the last photo."""
        uid = self.broker()
        ctx = self.ctx(uid)
        old = None
        if recent:
            old = self.listing(uid, status="draft")
            ctx.user_data["forward_join"] = {
                "kind": "closed", "source": "Kênh A", "origin_ts": None,
                "at": db._now() - 30, "listing_id": "x"}
        t0 = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)
        porg = origin(NAME, 777, t0)
        ids = self.ids(tag)
        for i, pid in enumerate(ids):
            await feat_intake.on_photo(
                self.upd(uid, porg, photo_ids=[pid], media_group_id="mg-" + tag), ctx)
            if i < N - 1:
                await asyncio.sleep(0.3)
        await asyncio.sleep(delay)
        torg = origin(text_name, 777 if text_name == NAME else 778,
                      t0 + dt.timedelta(seconds=text_shift))
        await bot.on_text(self.upd(uid, torg, text=POST), ctx)
        await asyncio.sleep(TAIL)
        return uid, ctx, ids, old

    # ---- outcome reading
    def posts(self, uid):
        out = []
        for row in db.list_broker_listings(uid, limit=50, statuses=LISTING_STATUSES):
            full = db.get_listing(row["id"]) or row
            if (full.get("raw_text") or "") == "test":
                continue
            out.append({"kind": "listing", "photos": list(full.get("photo_file_ids") or []),
                        "text": full.get("raw_text") or ""})
        for row in db.list_paste_drafts(uid):
            out.append({"kind": "draft", "photos": list(row.get("photo_file_ids") or []),
                        "text": row.get("raw_text") or ""})
        buf = _buffers.get(uid)
        if buf and (buf.get("texts") or buf.get("photos")):
            out.append({"kind": "buffer", "photos": list(buf.get("photos") or []),
                        "text": "\n".join(buf.get("texts") or [])})
        return out

    def describe(self, uid):
        return "posts=%r | bot said=%r" % (
            [(p["kind"], len(p["photos"]), len(p["text"])) for p in self.posts(uid)],
            [t[:70] for t in self.texts() if t])

    def asked(self):
        return [t for t in self.texts() if t and ASK in t]

    def assert_one_post(self, uid, ids, old):
        posts = self.posts(uid)
        self.assertTrue(posts, "no post at all: " + self.describe(uid))
        full = [p for p in posts if set(ids) <= set(p["photos"])]
        self.assertEqual(len(posts), 1, "want exactly 1 post, " + self.describe(uid))
        self.assertEqual(len(full), 1, "the 10 photos are not all in one post, " + self.describe(uid))
        for w in KEY_WORDS:
            self.assertIn(w, full[0]["text"], "post lost the text, " + self.describe(uid))
        self.assertFalse(self.asked(), "bot asked 'Ảnh này cho tin': " + self.describe(uid))
        if old:
            self.assertEqual(db.get_listing(old["id"]).get("photo_file_ids"), ["ph1"],
                             "old listing got photos: " + self.describe(uid))

    def assert_photos_in_db(self, uid, ctx, ids):
        """(d) wipe RAM state like a restart; every forwarded photo must still be in the DB."""
        ctx.user_data.clear()
        _buffers.pop(uid, None)
        stored = set()
        for row in db.list_broker_listings(uid, limit=50, statuses=LISTING_STATUSES + ["rented", "expired"]):
            stored |= set((db.get_listing(row["id"]) or row).get("photo_file_ids") or [])
        for row in db.list_paste_drafts(uid):
            stored |= set(row.get("photo_file_ids") or [])
        missing = [i for i in ids if i not in stored]
        self.assertFalse(missing, "photos only in RAM after restart: %r" % missing)


class TestSameSenderRecentListing(Base):
    async def test_a1_text_4_5s_after_last_photo(self):
        uid, ctx, ids, old = await self.fwd_case(delay=4.2, tag="a")
        self.assert_one_post(uid, ids, old)
        self.assert_photos_in_db(uid, ctx, ids)

    async def test_b_text_1s_after_last_photo(self):
        uid, ctx, ids, old = await self.fwd_case(delay=1.0, tag="b")
        self.assert_one_post(uid, ids, old)
        self.assert_photos_in_db(uid, ctx, ids)

    async def test_b_text_6_9s_after_last_photo(self):
        uid, ctx, ids, old = await self.fwd_case(delay=6.9, tag="c")
        self.assert_one_post(uid, ids, old)
        self.assert_photos_in_db(uid, ctx, ids)


class TestMaySplitButNeverLosePhotos(Base):
    def check(self, uid, ctx, ids):
        self.assertTrue(self.posts(uid), "no post at all")
        recs = []
        for row in db.list_broker_listings(uid, limit=50, statuses=LISTING_STATUSES):
            recs.append(set((db.get_listing(row["id"]) or row).get("photo_file_ids") or []))
        for row in db.list_paste_drafts(uid):
            recs.append(set(row.get("photo_file_ids") or []))
        self.assertTrue(any(set(ids) <= r for r in recs),
                        "10 photos not in one DB record: %r" % [len(r) for r in recs])
        self.assert_photos_in_db(uid, ctx, ids)

    async def test_c_other_sender(self):
        uid, ctx, ids, _ = await self.fwd_case(delay=4.2, tag="d", text_name="Người Khác")
        self.check(uid, ctx, ids)

    async def test_c_origin_date_gap_300s(self):
        uid, ctx, ids, _ = await self.fwd_case(delay=4.2, tag="e", text_shift=300)
        self.check(uid, ctx, ids)


class TestNoRegression(Base):
    async def test_e_a0_no_recent_listing_one_post(self):
        uid, ctx, ids, _ = await self.fwd_case(delay=4.2, recent=False, tag="f")
        self.assert_one_post(uid, ids, None)
        self.assert_photos_in_db(uid, ctx, ids)

    async def test_e_own_single_photo_with_recent_listing_is_asked(self):
        uid = self.broker()
        ctx = self.ctx(uid)
        self.listing(uid, status="submitted")
        await feat_intake.on_photo(self.upd(uid, photo_ids=["own1"]), ctx)
        await asyncio.sleep(3)
        self.assertTrue(self.asked(), "own photo + recent listing no longer asked: " + self.describe(uid))

    async def test_e_forwarded_single_photo_keeps_current_behaviour(self):
        """Read from _route_forward_loose: a lone forwarded photo (no album) with a listing < 2 h and no
        kept text drafts is still asked about that listing and parked as a stray, not made a new post."""
        uid = self.broker()
        ctx = self.ctx(uid)
        self.listing(uid, status="submitted")
        org = origin(NAME, 777, dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3))
        await feat_intake.on_photo(self.upd(uid, org, photo_ids=["fw1"]), ctx)
        await asyncio.sleep(3)
        self.assertTrue(self.asked(), "lone forwarded photo no longer asked: " + self.describe(uid))


class TestTextHeldForDuplicateThenAlbum(Base):
    """Button run 6/11 TEXTFIRST: forward again a home already saved, text
    first, album 1 s later. The text is held for the duplicate question; the
    album must join that held post, not become a photo-only post that asks
    for the text the broker just sent."""

    async def test_album_joins_the_text_held_for_the_duplicate_question(self):
        uid = self.broker()
        ctx = self.ctx(uid)
        self.listing(uid, status="submitted")       # 2PN · 12tr · Sơn Trà
        t0 = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)
        org = origin(NAME, 777, t0)
        await bot.on_text(self.upd(uid, org, text=POST), ctx)
        await asyncio.sleep(1.0)
        ids = self.ids("h")[:4]
        for pid in ids:
            await feat_intake.on_photo(
                self.upd(uid, org, photo_ids=[pid], media_group_id="mg-h"), ctx)
            await asyncio.sleep(0.2)
        await asyncio.sleep(TAIL)
        said = [t for t in self.texts() if t]
        self.assertTrue(any("có vẻ giống" in t for t in said), self.describe(uid))
        self.assertFalse(any("gửi giúp em text" in t for t in said), self.describe(uid))
        held = [r for r in db.list_paste_drafts(uid)
                if "Hồ Nghinh" in (r.get("raw_text") or "")]
        self.assertEqual(len(held), 1, self.describe(uid))
        self.assertEqual(list(held[0].get("photo_file_ids") or []), ids, self.describe(uid))
        photo_only = [p for p in self.posts(uid) if p["photos"] and not p["text"].strip()]
        self.assertFalse(photo_only, self.describe(uid))


class TestAlbumCaptionOnVideo(Base):
    """Real channel run 6/11 (rentapartmentDaNang post 2): the album caption sat
    on its video. The caption was lost, the bot said "Em hiểu chữ và ảnh ạ" and
    then asked "Ảnh này cho tin ...". Owner popup 06/11: take the video's
    caption for the album, keep the photos, drop the video, say so once."""

    async def _video(self, uid, org, caption, mg):
        msg = self._msg(uid, caption=caption, media_group_id=mg)
        msg.forward_origin = org
        msg.video = object()
        upd = tf.MockUpdate(message=msg)
        await bot.on_unsupported_message(upd, self.ctx(uid))

    async def _case(self, video_first):
        uid = self.broker()
        ctx = self.ctx(uid)
        org = origin(NAME, 777, dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3))
        ids = self.ids("v")[:4]
        if video_first:
            await self._video(uid, org, POST, "mg-v")
        for i, pid in enumerate(ids):
            await feat_intake.on_photo(
                self.upd(uid, org, photo_ids=[pid], media_group_id="mg-v"), ctx)
            await asyncio.sleep(0.2)
            if not video_first and i == 1:
                await self._video(uid, org, POST, "mg-v")
        await asyncio.sleep(TAIL)
        said = [t for t in self.texts() if t]
        self.assertFalse(any("Em hiểu chữ và ảnh" in t for t in said), self.describe(uid))
        self.assertFalse(self.asked(), self.describe(uid))
        self.assertEqual(sum("video em chưa lưu" in t for t in said), 1, self.describe(uid))
        full = [p for p in self.posts(uid) if set(ids) <= set(p["photos"])]
        self.assertEqual(len(full), 1, self.describe(uid))
        self.assertTrue(all(w in full[0]["text"] for w in KEY_WORDS), self.describe(uid))

    async def test_video_first_gives_its_caption_to_the_album(self):
        await self._case(video_first=True)

    async def test_video_in_the_middle_gives_its_caption_to_the_album(self):
        await self._case(video_first=False)


OTHER_HOME = ("Cho thuê nhà 3 phòng ngủ đường Lê Duẩn, Hải Châu, giá 20 triệu/tháng, "
              "full nội thất. LH 0905123456")


class TestQueuedPostStillAskedAsDuplicate(Base):
    """Button run 6/11 DUPUPDATE: a forwarded post that waits behind another
    card skipped the duplicate check, so a home already saved came back as a
    plain card and then the missing-fields form. When it comes up, the bot
    must ask the duplicate question like for a direct forward."""

    async def test_queued_repost_of_a_saved_home_is_asked_when_it_comes_up(self):
        uid = self.broker()
        ctx = self.ctx(uid)
        self.listing(uid, status="submitted")       # 2PN · 12tr · Sơn Trà
        org = origin(NAME, 777, dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3))
        await feat_intake.on_photo(self.upd(uid, org, photo_ids=["o1"], caption=OTHER_HOME,
                                            media_group_id="mg-o"), ctx)
        await asyncio.sleep(TAIL)
        first = (ctx.user_data.get("confirming") or {}).get("listing_id")
        self.assertTrue(first, self.describe(uid))
        for pid in ("a1", "a2", "a3"):
            await feat_intake.on_photo(
                self.upd(uid, org, photo_ids=[pid], media_group_id="mg-q"), ctx)
            await asyncio.sleep(0.2)
        await asyncio.sleep(1.5)
        await bot.on_text(self.upd(uid, org, text=POST), ctx)
        await asyncio.sleep(TAIL)
        n = len(self.texts())
        await self.cb(uid, f"cfm:save:{first}")
        await asyncio.sleep(3)
        after = [t for t in self.texts()[n:] if t]
        self.assertTrue(any("có vẻ giống" in t for t in after), after)
        self.assertFalse(any("Em tóm tắt lại tin này" in t and "Hồ Nghinh" in t for t in after),
                         after)


class TestCardOfDeletedDraftDoesNotSwallowText(Base):
    """Button run 6/11 (bot.log 20:28:23): the draft behind a pending summary
    card was deleted (mini app delete, trial cleanup). The next typed post
    got no reply at all and was lost. It must be handled as a new post."""

    async def test_text_after_the_card_draft_is_deleted_gets_a_reply(self):
        import sqlite3
        uid = self.broker()
        ctx = self.ctx(uid)
        org = origin(NAME, 778, dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3))
        await feat_intake.on_photo(self.upd(uid, org, photo_ids=["c1"], caption=POST,
                                            media_group_id="mg-c"), ctx)
        await asyncio.sleep(TAIL)
        self.assertTrue(ctx.user_data.get("confirming"), self.describe(uid))
        con = sqlite3.connect(os.environ["BOT_DB_PATH"])
        con.execute("DELETE FROM tg_listings WHERE broker_id=?", (uid,))
        con.execute("DELETE FROM paste_drafts WHERE broker_id=?", (uid,))
        con.commit()
        con.close()
        n = len(self.texts())
        await bot.on_text(self.upd(uid, None, text=(
            "Cho thuê căn hộ 2 phòng ngủ đường Võ Nguyên Giáp, Ngũ Hành Sơn, "
            "giá 12tr/tháng, trống từ 15/11. LH 0900000000")), ctx)
        await asyncio.sleep(TAIL)
        after = [t for t in self.texts()[n:] if t]
        self.assertTrue(after, "no reply to the text")
        self.assertNotIn("confirming", {k for k, v in ctx.user_data.items() if v and k == "confirming"
                                        and v.get("listing_id") and not db.get_listing(v["listing_id"])})


class TestAlbumFirstRepostAskedAsDuplicate(Base):
    """Button run 6/11 btn6 DUPUPDATE: album forwarded first, its text a
    second later, for a home already saved but with new photos and other
    wording. The text joined the open album so route_intake skipped the
    duplicate check; Save then went to the missing-fields form and the
    question never came. The bot must ask it before the card."""

    async def test_album_then_text_of_a_saved_home_asks_duplicate(self):
        uid = self.broker()
        ctx = self.ctx(uid)
        self.listing(uid, status="draft")           # 2PN · 12tr · Sơn Trà, a draft like btn6
        org = origin(NAME, 779, dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3))
        for pid in ("d1", "d2", "d3"):
            await feat_intake.on_photo(
                self.upd(uid, org, photo_ids=[pid], media_group_id="mg-d"), ctx)
            await asyncio.sleep(0.2)
        await asyncio.sleep(2.5)          # btn6: album already gathered when the text comes
        n = len(self.texts())
        await bot.on_text(self.upd(uid, org, text=POST), ctx)
        await asyncio.sleep(TAIL)
        after = [t for t in self.texts()[n:] if t]
        self.assertTrue(any("có vẻ giống" in t for t in after), after)
        self.assertFalse(any("Em tóm tắt lại tin này" in t for t in after), after)
