"""FWDFIX acceptance tests: forwarded text and photos as the broker sees them.

Written before the code (gate rule G1). Spec: .coord/fwdfix/_task_fwdfix.md.
Every test enters through bot.on_text / feat_intake.on_photo / bot.on_callback
with a forward_origin object shaped like the real one, because python-telegram-bot
21.6 has no forward_from_chat on Message (only forward_origin reaches production).
Time moves through one fake clock on time.time; nothing depends on a calendar date.

Owner decisions of 31/10 (.coord/fwdfix/_decisions.md) settled every open question:
window 5 s, originals at most 120 s apart, one tap outside them, a captionless photo
after a save asks first, a forwarded post gets the hand-paste rental check. If the owner
changes an answer later, that test changes with the spec, not the product.
"""
import datetime
import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

_ROOT = Path(__file__).resolve().parents[3]   # same depth in .coord/fwdfix/tests and tests/acceptance/fwdfix
for _p in (str(_ROOT), str(_ROOT / "tests")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

os.environ["LISTING_AI"] = "0"

import test_flows as tf  # noqa: E402  (sets a temp BOT_DB_PATH before config is read)
from core import config  # noqa: E402
import db  # noqa: E402
from media.photo_rules import MAX_PHOTOS  # noqa: E402

TEXT_A = "Cho thuê 2PN 12tr/tháng An Thượng liên hệ 0905123456"
TEXT_B = "Cho thuê 3PN 18tr/tháng Sơn Trà liên hệ 0905123457"
TEXT_C = "Cho thuê studio 7tr/tháng Hải Châu liên hệ 0905123458"
CHANNEL = "Kênh BĐS"
INSIDE = 1.0     # gap between two forwards of one post
OUTSIDE = 6.0    # past the 5 second join window (owner, 31/10)
LISTING_STATUSES = ["draft", "submitted", "pending_info"]


class FakeClock:
    def __init__(self):
        self.now = 1_900_000_000.0

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class FwdCase(tf.LinhFlowTest):
    async def asyncSetUp(self):
        self.clock = FakeClock()
        self._p_clock = patch("time.time", self.clock)
        self._p_clock.start()
        await super().asyncSetUp()
        self._origin_id = 0

    async def asyncTearDown(self):
        await super().asyncTearDown()
        self._p_clock.stop()

    # -- sending, shaped like production ------------------------------
    def _origin(self, source, posted_ago):
        self._origin_id += 1
        when = self.clock.now - posted_ago
        return SimpleNamespace(
            type="channel", chat=SimpleNamespace(title=source),
            date=datetime.datetime.fromtimestamp(when, tz=datetime.timezone.utc),
            message_id=self._origin_id)

    def _forward(self, uid, source, posted_ago, **kw):
        msg = self._msg(uid, **kw)
        msg.forward_origin = self._origin(source, posted_ago)
        return tf.MockUpdate(message=msg)

    async def fwd_text(self, uid, text, source=CHANNEL, gap=INSIDE, posted_ago=3600):
        self.clock.advance(gap)
        await tf.bot.on_text(self._forward(uid, source, posted_ago, text=text), self.ctx(uid))
        await self.drain()

    async def fwd_photo(self, uid, file_id, caption=None, source=CHANNEL, gap=INSIDE,
                        posted_ago=3600):
        self.clock.advance(gap)
        await tf.feat_intake.on_photo(
            self._forward(uid, source, posted_ago, photo_ids=[file_id], caption=caption),
            self.ctx(uid))
        await self.drain()

    async def fwd_album(self, uid, file_ids, caption=None, mg_id="mg1", source=CHANNEL,
                        gap=INSIDE, posted_ago=3600):
        self.clock.advance(gap)
        for i, fid in enumerate(file_ids):
            await tf.feat_intake.on_photo(
                self._forward(uid, source, posted_ago, photo_ids=[fid],
                              caption=caption if i == 0 else None, media_group_id=mg_id),
                self.ctx(uid))
        await self.drain()

    # -- what the broker ends up with ---------------------------------
    def rows(self, uid):
        return db.list_broker_listings(uid, limit=50, statuses=LISTING_STATUSES)

    def kept(self, uid):
        return db.list_paste_drafts(uid)

    def listing_with(self, uid, phrase):
        hits = [r for r in self.rows(uid) if phrase in (r.get("raw_text") or "")]
        self.assertEqual(len(hits), 1, f"want one listing with {phrase!r}: {self.shape(uid)}")
        return hits[0]

    def shape(self, uid):
        return {"listings": [((r.get("raw_text") or "")[:24], r.get("photo_file_ids"))
                             for r in self.rows(uid)],
                "kept": [((r.get("raw_text") or "")[:24], r.get("photo_file_ids"))
                         for r in self.kept(uid)]}

    def assert_no_listing_without_text(self, uid):
        empty = [r for r in self.rows(uid) if not (r.get("raw_text") or "").strip()]
        self.assertEqual(empty, [], f"listing with no text: {self.shape(uid)}")

    def assert_not_merged(self, uid, phrase, photo):
        for r in self.rows(uid):
            self.assertFalse(phrase in (r.get("raw_text") or "") and photo in r["photo_file_ids"],
                             f"{phrase!r} merged with {photo}: {self.shape(uid)}")

    def data_since(self, mark=0):
        out = []
        for m in self.outbox[mark:]:
            markup = m.get("markup")
            if markup is None:
                continue
            for row in getattr(markup, "inline_keyboard", []):
                out.extend(b.callback_data for b in row if b.callback_data)
        return out

    def question_count(self, mark=0, prefix="paste:pick:"):
        return sum(1 for m in self.outbox[mark:]
                   if any(d.startswith(prefix) for row in getattr(m.get("markup"), "inline_keyboard", [])
                          for d in [b.callback_data or "" for b in row]))

    def button(self, prefix, contains="", mark=0):
        hits = [d for d in self.data_since(mark) if d.startswith(prefix) and contains in d]
        self.assertTrue(hits, f"no button {prefix}{contains}: {self.data_since(mark)}")
        return hits[-1]


class TestStaysRightOnMain(FwdCase):
    """Cases that work today and must keep working."""

    async def test_one_post_one_photo_with_caption_is_ready_at_once(self):
        uid = self.broker()
        await self.fwd_photo(uid, "p1", caption=TEXT_A)
        cfm = self.ctx(uid).user_data.get("confirming")
        self.assertIsNotNone(cfm, self.shape(uid))
        self.assertEqual(cfm["forward_source"], CHANNEL)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1"])
        self.assertEqual(self.kept(uid), [])
        self.assertTrue(any(m.get("reply_to") for m in self.outbox if m["kind"] == "send"))

    async def test_album_with_group_id_is_one_listing(self):
        uid = self.broker()
        await self.fwd_album(uid, ["a1", "a2", "a3"], caption=TEXT_A)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["a1", "a2", "a3"])
        self.assertEqual(len(self.rows(uid)), 1)

    async def test_two_albums_one_after_another_stay_apart(self):
        uid = self.broker()
        await self.fwd_album(uid, ["x1", "x2"], caption=TEXT_A, mg_id="A")
        await self.fwd_album(uid, ["y1", "y2", "y3"], caption=TEXT_B, mg_id="B")
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["x1", "x2"])
        self.assertEqual(self.listing_with(uid, "3PN")["photo_file_ids"], ["y1", "y2", "y3"])

    async def test_two_albums_interleaved_do_not_mix(self):
        uid = self.broker()
        for fid, mg, cap in (("x1", "A", TEXT_A), ("y1", "B", TEXT_B), ("x2", "A", None), ("y2", "B", None)):
            await tf.feat_intake.on_photo(
                self._forward(uid, CHANNEL, 3600, photo_ids=[fid], caption=cap, media_group_id=mg),
                self.ctx(uid))
        await self.drain()
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["x1", "x2"])
        self.assertEqual(self.listing_with(uid, "3PN")["photo_file_ids"], ["y1", "y2"])

    async def test_two_captioned_photos_in_a_row_are_two_listings(self):
        uid = self.broker()
        await self.fwd_photo(uid, "p1", caption=TEXT_A)
        await self.fwd_photo(uid, "p2", caption=TEXT_B)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1"])
        self.assertEqual(self.listing_with(uid, "3PN")["photo_file_ids"], ["p2"])
        self.assertEqual(len(self.ctx(uid).user_data.get("confirming_queue") or []), 1)

    async def test_text_only_post_then_captioned_photo_of_next_post_stay_apart(self):
        """Owner's main risk: post A is text only, post B is a photo with its own caption."""
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        await self.fwd_photo(uid, "pB", caption=TEXT_B)
        self.assert_not_merged(uid, "2PN", "pB")
        self.assertEqual(self.listing_with(uid, "3PN")["photo_file_ids"], ["pB"])
        self.assertEqual([("2PN" in r["raw_text"], r["photo_file_ids"]) for r in self.kept(uid)],
                         [(True, [])], "text A must still wait for its own photo")

    async def test_text_only_post_then_captioned_album_of_next_post_stay_apart(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        await self.fwd_album(uid, ["b1", "b2"], caption=TEXT_B)
        self.assertEqual(self.listing_with(uid, "3PN")["photo_file_ids"], ["b1", "b2"])
        self.assertEqual(len(self.kept(uid)), 1)

    async def test_two_texts_in_a_row_are_two_kept_posts(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        await self.fwd_text(uid, TEXT_B)
        self.assertEqual(self.rows(uid), [])
        self.assertEqual(len(self.kept(uid)), 2)

    async def test_text_only_post_is_kept_and_channel_footer_removed(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A + "\n👉 @kenhbds")
        self.assertEqual(self.rows(uid), [])
        self.assertEqual(len(self.kept(uid)), 1)
        self.assertNotIn("@kenhbds", self.kept(uid)[0]["raw_text"])
        self.assertIn("ảnh", self.last_text("send"))

    async def test_photo_from_another_source_does_not_join_text(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A, source="Kênh A")
        await self.fwd_photo(uid, "p1", source="Kênh B")
        self.assert_not_merged(uid, "2PN", "p1")

    async def test_photo_after_the_window_does_not_join_by_itself(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        await self.fwd_photo(uid, "late", gap=OUTSIDE)
        self.assert_not_merged(uid, "2PN", "late")
        self.assertEqual(len([r for r in self.kept(uid) if "2PN" in (r["raw_text"] or "")]), 1)

    async def test_two_brokers_never_mix(self):
        a, b = self.broker(), self.broker()
        await self.fwd_text(a, TEXT_A)
        await self.fwd_photo(b, "pb")
        self.assert_not_merged(a, "2PN", "pb")
        self.assert_not_merged(b, "2PN", "pb")
        self.assertEqual(len(self.kept(a)), 1)

    async def test_typed_text_then_typed_photo_still_joins_alone(self):
        """Owner decision 21/10: one kept post, a typed photo joins with no question."""
        uid = self.broker()
        await self.text(uid, TEXT_A)
        await self.fire_flush(uid)
        await self.photo(uid, "typed")
        # SEC-R20 (20/11) + LATEPHOTO: ONE kept post waiting -> the photo is held one 5 s window, then joins it
        await self.fire_flush(uid)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["typed"])
        self.assertEqual(self.kept(uid), [])

    async def test_captioned_forward_after_a_saved_listing_is_still_a_new_listing(self):
        uid = self.broker()
        old = self.listing(uid)
        await self.fwd_photo(uid, "p1", caption=TEXT_A, gap=OUTSIDE)
        self.assertNotIn("stray_photo", self.ctx(uid).user_data)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1"])
        self.assertNotIn("p1", db.get_listing(old["id"])["photo_file_ids"])


class TestTextAndPhotosJoin(FwdCase):
    """Problem 1: one post sent as two messages, both orders."""

    async def test_text_then_photo_is_one_listing(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A + "\n👉 @kenhbds")
        await self.fwd_photo(uid, "p1")
        hit = self.listing_with(uid, "2PN")
        self.assertEqual(hit["photo_file_ids"], ["p1"])
        self.assertNotIn("@kenhbds", hit["raw_text"])
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
        self.assertEqual(self.kept(uid), [], self.shape(uid))
        self.assertEqual(self.ctx(uid).user_data["confirming"]["forward_source"], CHANNEL)

    async def test_photo_then_text_is_one_listing(self):
        uid = self.broker()
        await self.fwd_photo(uid, "p1")
        await self.fwd_text(uid, TEXT_A + "\n👉 @kenhbds")
        hit = self.listing_with(uid, "2PN")
        self.assertEqual(hit["photo_file_ids"], ["p1"])
        self.assertNotIn("@kenhbds", hit["raw_text"])
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
        self.assertEqual(self.kept(uid), [], self.shape(uid))
        self.assertEqual(self.ctx(uid).user_data["confirming"]["forward_source"], CHANNEL)

    async def test_lone_photo_makes_no_listing_without_text(self):
        uid = self.broker()
        await self.fwd_photo(uid, "p1")
        self.assert_no_listing_without_text(uid)
        self.assertEqual([r["photo_file_ids"] for r in self.kept(uid)], [["p1"]])
        self.assertIn("text", self.last_text("send").lower())

    async def test_text_then_album_without_caption_is_one_listing(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        await self.fwd_album(uid, ["a1", "a2", "a3"])
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["a1", "a2", "a3"])
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
        self.assertEqual(self.kept(uid), [])

    async def test_album_without_caption_then_text_is_one_listing(self):
        uid = self.broker()
        await self.fwd_album(uid, ["a1", "a2", "a3"])
        await self.fwd_text(uid, TEXT_A)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["a1", "a2", "a3"])
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
        self.assertEqual(self.kept(uid), [])

    async def test_caption_that_is_only_a_channel_footer_counts_as_no_caption(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        await self.fwd_photo(uid, "p1", caption="👉 @kenhbds")
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1"])
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))

    async def test_join_works_while_another_draft_waits_for_confirm(self):
        uid = self.broker()
        await self.fwd_photo(uid, "p0", caption=TEXT_C, gap=OUTSIDE)
        await self.fwd_text(uid, TEXT_A, gap=OUTSIDE)
        await self.fwd_photo(uid, "p1")
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1"])
        self.assertEqual(self.listing_with(uid, "studio")["photo_file_ids"], ["p0"])
        self.assertEqual(len(self.ctx(uid).user_data.get("confirming_queue") or []), 1)


class TestAlbumWithoutGroupId(FwdCase):
    """Problem 2: photos of one post arrive with no media_group_id."""

    async def test_caption_on_first_of_three_is_one_listing(self):
        uid = self.broker()
        await self.fwd_photo(uid, "c1", caption=TEXT_A)
        await self.fwd_photo(uid, "c2")
        await self.fwd_photo(uid, "c3")
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["c1", "c2", "c3"])
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
        self.assertEqual(self.kept(uid), [])

    async def test_text_then_three_photos_is_one_listing(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        for fid in ("p1", "p2", "p3"):
            await self.fwd_photo(uid, fid)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1", "p2", "p3"])
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))

    async def test_three_photos_then_text_is_one_listing(self):
        uid = self.broker()
        for fid in ("p1", "p2", "p3"):
            await self.fwd_photo(uid, fid)
        self.assertEqual(len(self.kept(uid)), 1, self.shape(uid))
        await self.fwd_text(uid, TEXT_A)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1", "p2", "p3"])
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
        self.assertEqual(self.kept(uid), [])

    async def test_three_photos_with_no_text_ever_stay_one_kept_post(self):
        uid = self.broker()
        for fid in ("p1", "p2", "p3"):
            await self.fwd_photo(uid, fid)
        self.assert_no_listing_without_text(uid)
        self.assertEqual([r["photo_file_ids"] for r in self.kept(uid)], [["p1", "p2", "p3"]])

    async def test_photos_past_the_cap_are_refused_not_a_new_listing(self):
        uid = self.broker()
        await self.fwd_photo(uid, "c0", caption=TEXT_A)
        for i in range(MAX_PHOTOS):
            await self.fwd_photo(uid, f"c{i + 1}")
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
        self.assertEqual(len(self.listing_with(uid, "2PN")["photo_file_ids"]), MAX_PHOTOS)

    async def test_extra_photo_of_a_post_earns_no_hourly_strike(self):
        """A second photo is not a new post, so the hourly cap has nothing to refuse."""
        uid = self.broker()
        limits = {k: 1 for k in config.RATE_LIMITS_PER_HOUR}
        with patch.dict(config.RATE_LIMITS_PER_HOUR, limits):
            await self.fwd_photo(uid, "c1", caption=TEXT_A)
            await self.fwd_photo(uid, "c2")
        self.assertEqual(db.get_spam_status(uid).get("strikes", 0), 0)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["c1", "c2"])


class TestNoWrongMerge(FwdCase):
    """The main risk: many posts forwarded fast must not run together."""

    async def test_text_photo_text_photo_is_two_listings(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        await self.fwd_photo(uid, "pA")
        await self.fwd_text(uid, TEXT_B)
        await self.fwd_photo(uid, "pB")
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["pA"])
        self.assertEqual(self.listing_with(uid, "3PN")["photo_file_ids"], ["pB"])

    async def test_photo_text_photo_text_is_two_listings(self):
        uid = self.broker()
        await self.fwd_photo(uid, "pA")
        await self.fwd_text(uid, TEXT_A)
        await self.fwd_photo(uid, "pB")
        await self.fwd_text(uid, TEXT_B)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["pA"])
        self.assertEqual(self.listing_with(uid, "3PN")["photo_file_ids"], ["pB"])

    async def test_two_captioned_posts_each_with_a_loose_extra_photo(self):
        uid = self.broker()
        await self.fwd_photo(uid, "a1", caption=TEXT_A)
        await self.fwd_photo(uid, "a2")
        await self.fwd_photo(uid, "b1", caption=TEXT_B)
        await self.fwd_photo(uid, "b2")
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["a1", "a2"])
        self.assertEqual(self.listing_with(uid, "3PN")["photo_file_ids"], ["b1", "b2"])

    async def test_uncaptioned_album_does_not_join_the_captioned_album_before_it(self):
        uid = self.broker()
        await self.fwd_album(uid, ["a1", "a2"], caption=TEXT_A, mg_id="A")
        await self.fwd_album(uid, ["b1", "b2"], mg_id="B")
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["a1", "a2"])
        self.assert_no_listing_without_text(uid)
        self.assertEqual([r["photo_file_ids"] for r in self.kept(uid)], [["b1", "b2"]])

    async def test_two_uncaptioned_albums_do_not_pool_their_photos(self):
        uid = self.broker()
        await self.fwd_album(uid, ["a1", "a2"], mg_id="A")
        await self.fwd_album(uid, ["b1", "b2"], mg_id="B")
        self.assert_no_listing_without_text(uid)
        self.assertEqual(sorted(tuple(r["photo_file_ids"]) for r in self.kept(uid)),
                         [("a1", "a2"), ("b1", "b2")])

    async def test_two_texts_then_photos_ask_once_and_nothing_joins_alone(self):
        """Owner decision 21/10: several kept posts means the broker chooses."""
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        await self.fwd_text(uid, TEXT_B)
        mark = len(self.outbox)
        for fid in ("p1", "p2", "p3"):
            await self.fwd_photo(uid, fid)
        self.assertEqual(self.rows(uid), [], self.shape(uid))
        self.assertEqual(self.question_count(mark), 1, self.data_since(mark))
        target = [r for r in self.kept(uid) if "3PN" in (r["raw_text"] or "")][0]
        await self.cb(uid, self.button("paste:pick:", target["id"], mark))
        self.assertEqual(self.listing_with(uid, "3PN")["photo_file_ids"], ["p1", "p2", "p3"])
        self.assertEqual([r["raw_text"][:6] for r in self.kept(uid)], [TEXT_A[:6]])

    async def test_photo_from_another_source_is_offered_not_lost(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A, source="Kênh A")
        mark = len(self.outbox)
        await self.fwd_photo(uid, "p1", source="Kênh B")
        self.assert_no_listing_without_text(uid)
        self.assertTrue(self.button("paste:new:", mark=mark))

    async def test_old_kept_post_does_not_stop_a_fresh_join(self):
        """A post kept hours ago is not part of this burst, so no question here."""
        uid = self.broker()
        await self.text(uid, TEXT_C)
        await self.fire_flush(uid)
        self.clock.advance(3600)
        mark = len(self.outbox)
        await self.fwd_text(uid, TEXT_A)
        await self.fwd_photo(uid, "p1")
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1"])
        self.assertEqual(self.question_count(mark), 0, self.data_since(mark))
        self.assertEqual(len(self.kept(uid)), 1, "the old post stays kept")

    async def test_originals_posted_an_hour_apart_are_not_auto_joined(self):
        """Owner 31/10: the two originals were posted an hour apart (limit 120 s), so not one post."""
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A, posted_ago=3600)
        mark = len(self.outbox)
        await self.fwd_photo(uid, "p1", posted_ago=0)
        self.assert_not_merged(uid, "2PN", "p1")
        self.assert_no_listing_without_text(uid)
        self.assertTrue(self.button("paste:new:", mark=mark))


class TestWindowEnded(FwdCase):
    """Owner 31/10: past the window nothing joins alone; one tap decides."""

    async def test_late_photo_gets_a_one_tap_join(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        row = self.kept(uid)[0]
        mark = len(self.outbox)
        await self.fwd_photo(uid, "late", gap=OUTSIDE)
        self.assertEqual(self.rows(uid), [], self.shape(uid))
        await self.cb(uid, self.button("paste:pick:", row["id"], mark))
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["late"])
        self.assertEqual(self.kept(uid), [])

    async def test_late_photo_can_start_its_own_post(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        mark = len(self.outbox)
        await self.fwd_photo(uid, "late", gap=OUTSIDE)
        await self.cb(uid, self.button("paste:new:", mark=mark))
        self.assertEqual(self.rows(uid), [], self.shape(uid))
        self.assertEqual(sorted(bool(r["raw_text"]) for r in self.kept(uid)), [False, True])
        self.assertIn(["late"], [r["photo_file_ids"] for r in self.kept(uid)])

    async def test_late_text_gets_a_one_tap_join_with_kept_photos(self):
        uid = self.broker()
        await self.fwd_photo(uid, "p1")
        await self.fwd_photo(uid, "p2")
        mark = len(self.outbox)
        await self.fwd_text(uid, TEXT_A, gap=OUTSIDE)
        self.assertEqual(self.rows(uid), [], self.shape(uid))
        self.assertEqual(len(self.kept(uid)), 2, self.shape(uid))
        await self.cb(uid, self.button("paste:merge:", mark=mark))
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1", "p2"])
        self.assertEqual(self.kept(uid), [])

    async def test_merge_button_tapped_twice_makes_one_listing(self):
        uid = self.broker()
        await self.fwd_photo(uid, "p1")
        mark = len(self.outbox)
        await self.fwd_text(uid, TEXT_A, gap=OUTSIDE)
        data = self.button("paste:merge:", mark=mark)
        await self.cb(uid, data)
        await self.cb(uid, data)
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))

    async def test_another_brokers_merge_tap_changes_nothing(self):
        uid, other = self.broker(), self.broker()
        await self.fwd_photo(uid, "p1")
        mark = len(self.outbox)
        await self.fwd_text(uid, TEXT_A, gap=OUTSIDE)
        await self.cb(other, self.button("paste:merge:", mark=mark))
        self.assertEqual(self.rows(uid) + self.rows(other), [])
        self.assertEqual(len(self.kept(uid)), 2)

    async def test_restart_inside_the_window_loses_nothing(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        row = self.kept(uid)[0]
        self.ctx(uid).user_data.clear()
        mark = len(self.outbox)
        await self.fwd_photo(uid, "p1")
        self.assert_no_listing_without_text(uid)
        await self.cb(uid, self.button("paste:pick:", row["id"], mark))
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1"])

    async def test_cancelled_post_takes_no_photo(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        await self.cb(uid, f"paste:cancelyes:{self.kept(uid)[0]['id']}")
        await self.fwd_photo(uid, "p1")
        self.assert_no_listing_without_text(uid)
        self.assertEqual([r["photo_file_ids"] for r in self.kept(uid)], [["p1"]])

    async def test_expired_post_takes_no_photo(self):
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        await self.fwd_photo(uid, "p1", gap=db.PASTE_DRAFT_TTL + 1)
        self.assert_no_listing_without_text(uid)
        self.assertEqual([r["photo_file_ids"] for r in self.kept(uid)], [["p1"]])

    async def test_every_paste_button_fits_telegram_limit(self):
        """Telegram refuses callback_data over 64 bytes (PTB 21.6 MAX_CALLBACK_DATA = 64).
        Typed path too: on main this button is 82 bytes."""
        uid = self.broker()
        await self.text(uid, TEXT_A)
        await self.fire_flush(uid)
        await self.text(uid, TEXT_B)
        await self.fire_flush(uid)
        mark = len(self.outbox)
        await self.photo(uid, "typed")
        await self.fwd_text(uid, TEXT_C, gap=OUTSIDE)
        await self.fwd_photo(uid, "fwd", gap=OUTSIDE)
        data = self.data_since(mark)
        self.assertTrue(any(d.startswith("paste:pick:") for d in data), data)
        self.assertEqual([d for d in data if len(d.encode("utf-8")) > 64], [])


class TestPhotoForSavedListing(FwdCase):
    """Problem 3, owner 31/10: a forwarded photo meant for a listing already saved."""

    async def test_lone_photo_after_a_save_asks_which_listing(self):
        uid = self.broker()
        old = self.listing(uid)
        await self.fwd_photo(uid, "add1", gap=OUTSIDE)
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
        await self.cb(uid, self.button("stray:yes"))
        self.assertIn("add1", db.get_listing(old["id"])["photo_file_ids"])
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))

    async def test_answering_new_keeps_the_photo_and_touches_no_listing(self):
        uid = self.broker()
        old = self.listing(uid)
        await self.fwd_photo(uid, "add1", gap=OUTSIDE)
        await self.cb(uid, self.button("stray:new"))
        await self.fire_flush(uid)
        self.assertNotIn("add1", db.get_listing(old["id"])["photo_file_ids"])
        self.assert_no_listing_without_text(uid)
        self.assertEqual([r["photo_file_ids"] for r in self.kept(uid)], [["add1"]])

    async def test_three_loose_photos_ask_once_and_all_three_land(self):
        uid = self.broker()
        old = self.listing(uid)
        mark = len(self.outbox)
        await self.fwd_photo(uid, "s1", gap=OUTSIDE)
        await self.fwd_photo(uid, "s2")
        await self.fwd_photo(uid, "s3")
        self.assertEqual(self.question_count(mark, prefix="stray:yes"), 1, self.data_since(mark))
        await self.cb(uid, self.button("stray:yes", mark=mark))
        photos = db.get_listing(old["id"])["photo_file_ids"]
        self.assertEqual([p for p in photos if p.startswith("s")], ["s1", "s2", "s3"])

    async def test_album_without_caption_asks_once_and_all_land(self):
        uid = self.broker()
        old = self.listing(uid)
        await self.fwd_album(uid, ["s1", "s2"], gap=OUTSIDE)
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))
        await self.cb(uid, self.button("stray:yes"))
        photos = db.get_listing(old["id"])["photo_file_ids"]
        self.assertEqual([p for p in photos if p.startswith("s")], ["s1", "s2"])

    async def test_add_photo_mode_receives_the_forwarded_photo(self):
        uid = self.broker()
        old = self.listing(uid)
        self.ctx(uid).user_data["adding_photos"] = {"listing_id": old["id"]}
        await self.fwd_photo(uid, "add1", gap=OUTSIDE)
        await self.drain()
        self.assertIn("add1", db.get_listing(old["id"])["photo_file_ids"])
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))

    async def test_bot_asking_for_photos_receives_the_forwarded_photo(self):
        uid = self.broker()
        old = self.listing(uid, status="pending_info")
        self.ctx(uid).user_data["awaiting"] = {"listing_id": old["id"], "field": "photos",
                                               "remaining": []}
        await self.fwd_photo(uid, "add1", gap=OUTSIDE)
        self.assertIn("add1", db.get_listing(old["id"])["photo_file_ids"])
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))

    async def test_mini_app_photo_handoff_receives_the_forwarded_photo(self):
        uid = self.broker()
        old = self.listing(uid, status="pending_info")
        await tf.feat_intake.start_photos_for_listing(
            tf.MockUpdate(message=self._msg(uid, text="/start")), self.ctx(uid), uid, old["id"])
        await self.fwd_photo(uid, "add1", gap=OUTSIDE)
        await self.fire_flush(uid)
        self.assertIn("add1", db.get_listing(old["id"])["photo_file_ids"])
        self.assertEqual(len(self.rows(uid)), 1, self.shape(uid))

    async def test_expired_mini_app_handoff_does_not_make_a_listing_without_text(self):
        uid = self.broker()
        old = self.listing(uid, status="pending_info")
        await tf.feat_intake.start_photos_for_listing(
            tf.MockUpdate(message=self._msg(uid, text="/start")), self.ctx(uid), uid, old["id"])
        self.ctx(uid).user_data["web_photo_target"]["expires_at"] = self.clock.now - 1
        await self.fwd_photo(uid, "add1", gap=OUTSIDE)
        self.assert_no_listing_without_text(uid)
        self.assertNotIn("add1", db.get_listing(old["id"])["photo_file_ids"])

    async def test_captioned_forward_during_mini_app_handoff_stays_a_new_listing(self):
        uid = self.broker()
        old = self.listing(uid, status="pending_info")
        await tf.feat_intake.start_photos_for_listing(
            tf.MockUpdate(message=self._msg(uid, text="/start")), self.ctx(uid), uid, old["id"])
        await self.fwd_photo(uid, "p1", caption=TEXT_A, gap=OUTSIDE)
        self.assertNotIn("p1", db.get_listing(old["id"])["photo_file_ids"])
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1"])


# ---------------------------------------------------------------------------
# Decision 4 (owner, 31/10): a forwarded post gets the same rental-relevance check
# as a hand paste. Gate: the 30 real posts of sim/corpus.json, 0 rental posts
# wrongly stopped, the motorbike post makes no listing.
# ---------------------------------------------------------------------------
import json  # noqa: E402

_CORPUS = json.loads((Path(__file__).resolve().parents[1] / "sim" / "corpus.json").read_text(encoding="utf-8")
                     if (Path(__file__).resolve().parents[1] / "sim" / "corpus.json").exists()
                     else (_ROOT / ".coord" / "fwdfix" / "sim" / "corpus.json").read_text(encoding="utf-8"))
CORPUS = {o["n"]: o["text"] for o in _CORPUS}

# Labels, assigned by reading each post (title, price line, body), not by running the checker:
#   9  = motorbike sale (NVX 2019, 24.5 million, "thu mua xe may cu"), the only post that is not a rental.
#   the other 29 are rentals: 1-8, 10-12 English/mixed apartment, studio, villa ads;
#   13-30 Vietnamese houses, apartments, villas, studios (each names a rent or a rentable unit and a price).
NOT_RENTAL = {9}
RENTAL = sorted(set(CORPUS) - NOT_RENTAL)


class TestForwardRentalCheck(FwdCase):
    """Decision 4. Calls the existing shared check, so no second rule can drift from the hand paste."""

    def produced(self, uid):
        ud = self.ctx(uid).user_data
        return bool(self.rows(uid) or self.kept(uid) or ud.get("confirming") or ud.get("confirming_queue"))

    async def test_corpus_labels_cover_all_thirty_posts(self):
        self.assertEqual(len(CORPUS), 30)
        self.assertEqual(len(RENTAL), 29)
        self.assertIn("xe máy", CORPUS[9].lower())      # the label itself: post 9 really is the motorbike

    async def test_motorbike_sale_forwarded_with_caption_makes_no_listing(self):
        uid = self.broker()
        await self.fwd_photo(uid, "bike1", caption=CORPUS[9], source="Kênh Chợ Xe")
        self.assertFalse(self.produced(uid), self.shape(uid))
        self.assertTrue(any(m["kind"] == "send" for m in self.outbox), "broker must be told, not left silent")
        self.assertNotIn("Đúng hết chưa", self.last_text("send") or "")

    async def test_motorbike_sale_forwarded_as_text_makes_no_listing(self):
        uid = self.broker()
        await self.fwd_text(uid, CORPUS[9], source="Kênh Chợ Xe")
        self.assertFalse(self.produced(uid), self.shape(uid))
        self.assertTrue(any(m["kind"] == "send" for m in self.outbox))

    async def test_motorbike_album_with_caption_makes_no_listing(self):
        uid = self.broker()
        await self.fwd_album(uid, ["m1", "m2"], caption=CORPUS[9], source="Kênh Chợ Xe")
        self.assertFalse(self.produced(uid), self.shape(uid))

    async def test_motorbike_text_does_not_take_the_kept_photos_of_a_real_post(self):
        """Photo waiting for its text, then a motorbike text: the photo stays kept, nothing is joined."""
        uid = self.broker()
        await self.fwd_photo(uid, "keep1")
        await self.fwd_text(uid, CORPUS[9])
        self.assertEqual(self.rows(uid), [], self.shape(uid))
        self.assertEqual([r["photo_file_ids"] for r in self.kept(uid)], [["keep1"]], "photo must not be lost")

    async def test_motorbike_caption_does_not_join_or_close_a_pending_pair(self):
        """Text A waits; a motorbike photo post goes by; A's own photo still joins A afterwards."""
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A)
        await self.fwd_photo(uid, "bike1", caption=CORPUS[9])
        self.assert_not_merged(uid, "2PN", "bike1")
        self.assertEqual(len(self.rows(uid)), 0, self.shape(uid))
        self.assertEqual(len(self.kept(uid)), 1, "text A must still wait")

    async def test_every_real_rental_post_forwarded_as_text_passes(self):
        stopped = []
        for n in RENTAL:
            uid = self.broker()
            await self.fwd_text(uid, CORPUS[n])
            if not self.produced(uid):
                stopped.append(n)
        self.assertEqual(stopped, [], f"rental posts wrongly stopped (do not loosen the check, report): {stopped}")

    async def test_every_real_rental_post_forwarded_with_a_photo_passes(self):
        stopped = []
        for n in RENTAL:
            uid = self.broker()
            await self.fwd_photo(uid, f"r{n}", caption=CORPUS[n])
            if not self.produced(uid):
                stopped.append(n)
        self.assertEqual(stopped, [], f"rental posts wrongly stopped (do not loosen the check, report): {stopped}")

    async def test_forward_and_hand_paste_give_the_same_verdict_on_all_thirty(self):
        """No second rule: for every post, forward stops it exactly when the hand paste stops it."""
        diff = []
        for n in sorted(CORPUS):
            f, h = self.broker(), self.broker()
            await self.fwd_text(f, CORPUS[n])
            await self.text(h, CORPUS[n])
            await self.fire_flush(h)
            if self.produced(f) != self.produced(h):
                diff.append(n)
        self.assertEqual(diff, [], f"forward and hand paste disagree on posts {diff}")


class TestCrossCheckAdditions(FwdCase):
    """G12 cross-check, 31/10: spec items that had no test."""

    async def test_accepted_mismatch_in_window_still_shows_the_summary_to_fix(self):
        """Owner decision 2: text A then a captionless photo of B, same source, inside the window,
        merges into A. That is accepted only because the broker still sees the summary with
        its save and edit buttons before anything is final, so the test pins the summary."""
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A, posted_ago=3600)
        mark = len(self.outbox)
        await self.fwd_photo(uid, "photoOfB", posted_ago=3590)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["photoOfB"])
        self.assertIsNotNone(self.ctx(uid).user_data.get("confirming"), self.shape(uid))
        buttons = [d for d in self.data_since(mark) if d.startswith("cfm:")]
        self.assertTrue(any(d.startswith("cfm:save:") for d in buttons), buttons)
        self.assertGreaterEqual(len(buttons), 2, f"broker needs a way to edit, not only save: {buttons}")

    async def test_originals_a_minute_apart_still_join(self):
        """Inside the 120 second original-date limit the pair joins on its own."""
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A, posted_ago=3600)
        await self.fwd_photo(uid, "p1", posted_ago=3540)
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1"])
        self.assertEqual(self.kept(uid), [])

    async def test_missing_original_date_skips_the_date_check(self):
        """Spec R-D: when either message has no original date, only window and source decide."""
        uid = self.broker()
        await self.fwd_text(uid, TEXT_A, posted_ago=3600)
        self.clock.advance(INSIDE)
        upd = self._forward(uid, CHANNEL, 0, photo_ids=["p1"])
        upd.message.forward_origin.date = None
        await tf.feat_intake.on_photo(upd, self.ctx(uid))
        await self.drain()
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["p1"])

    async def test_loose_photo_after_a_captioned_album_does_not_join_it(self):
        """A complete album sets the state closed: the next loose photo is its own kept row, no question."""
        uid = self.broker()
        await self.fwd_album(uid, ["a1", "a2"], caption=TEXT_A)
        mark = len(self.outbox)
        await self.fwd_photo(uid, "loose")
        self.assertEqual(self.listing_with(uid, "2PN")["photo_file_ids"], ["a1", "a2"])
        self.assert_no_listing_without_text(uid)
        self.assertEqual([r["photo_file_ids"] for r in self.kept(uid)], [["loose"]])
        self.assertEqual(self.question_count(mark, prefix="stray:"), 0, self.data_since(mark))
