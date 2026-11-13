"""ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail anything here.

REPLYJOIN acceptance (3/11, owner decision). When a broker SWIPE-REPLIES (reply_to_message) the bot's own
summary card of a listing in the intake flow (card says e.g. "Giá: còn thiếu") with a plain text message,
that text is a SUPPLEMENT for exactly that listing: it is read again (parser, LISTING_AI off) and the missing
fields are filled into the card's listing. It is NOT a new post: no "bài mới" line, no separate text
draft. Replying to any other bot message, or sending text without replying, keeps today's behaviour.
How the card -> listing link is stored is NOT pinned (RAM or DB); only behaviour is checked.
REAL CLOCK (windows are the product's own). Checks are on outcomes, not wording.
Run from the tree root:
    PYTHONUTF8=1 python -m pytest tests/acceptance/replyjoin -q -p no:cacheprovider
"""
import asyncio
import os
import sys
import tempfile
from unittest import mock

ROOT = os.path.abspath(os.environ.get("RJ_ROOT") or os.getcwd())
os.environ["BOT_DB_PATH"] = os.path.join(tempfile.mkdtemp(prefix="replyjoin_"), "scratch.db")
os.environ["LISTING_AI"] = "0"
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_flows as tf  # noqa: E402
import db  # noqa: E402
from intake import feat_intake  # noqa: E402
import bot  # noqa: E402
from core.utils import _buffers  # noqa: E402

LISTING_STATUSES = ["draft", "submitted", "pending_info"]
CARD_MARK = "Em tóm tắt lại tin này"
NEW_POST = "bài mới"              # the wrong line: "Em nhận bài mới rồi ..."
TAIL = 11.0                        # MEDIA_GROUP 2 s + COLLECT 5 s + processing, measured card at 5-10 s
PRICE_TEXT = "Giá 5,9tr"
FILL_TEXT = "2 phòng ngủ đường Hồ Nghinh"


class Base(tf.LinhFlowTest):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self._p_flush.stop()            # real clock: real flush, real sleep
        self._patches[0].stop()
        self._patches = self._patches[1:]
        # record the message_id of every message the fake bot sends (the stock mock drops it)
        self.sent = []                  # (message_id, text, chat_id)
        orig = tf.MockBot.send_message
        sent = self.sent

        async def rec(bot_self, chat_id, text, *a, **k):
            m = await orig(bot_self, chat_id, text, *a, **k)
            sent.append((m.message_id, text, chat_id))
            return m
        self._rec = mock.patch.object(tf.MockBot, "send_message", rec)
        self._rec.start()

    async def asyncTearDown(self):
        self._rec.stop()
        self._p_flush.start()
        await super().asyncTearDown()

    # ---- driving
    def msg_update(self, uid, reply_to=None, **kw):
        msg = self._msg(uid, **kw)
        if reply_to is not None:
            msg.reply_to_message = reply_to
        return tf.MockUpdate(message=msg)

    def _with_id(self, message_id, uid):
        """A Message-like object (sent by the bot) with the given message_id, for reply_to_message."""
        m = tf.MockMessage(self.outbox, tf.MockChat(uid), tf.MockUser(0), text="x")
        m.message_id = message_id
        return m

    async def make_card(self, uid, ctx, tag="a", caption="1PN."):
        """Own album of 2 photos with a short caption -> the bot's summary card."""
        for i, pid in enumerate((tag + "0", tag + "1")):
            await feat_intake.on_photo(self.msg_update(
                uid, photo_ids=[pid], caption=caption if i == 0 else None, media_group_id="mg-" + tag), ctx)
            await asyncio.sleep(0.3)
        await asyncio.sleep(TAIL)
        cards = [(mid, t) for mid, t, cid in self.sent if cid == uid and CARD_MARK in (t or "")]
        return cards[-1] if cards else None

    async def reply_text(self, uid, ctx, ref_mid, text):
        ref = self._with_id(ref_mid, uid)
        await bot.on_text(self.msg_update(uid, reply_to=ref, text=text), ctx)
        await asyncio.sleep(TAIL)

    async def plain_text(self, uid, ctx, text):
        await bot.on_text(self.msg_update(uid, text=text), ctx)
        await asyncio.sleep(TAIL)

    # ---- reading
    def listings(self, uid):
        out = []
        for row in db.list_broker_listings(uid, limit=50, statuses=LISTING_STATUSES):
            full = db.get_listing(row["id"]) or row
            if (full.get("raw_text") or "") == "test":
                continue
            out.append(full)
        return out

    def drafts(self, uid):
        return list(db.list_paste_drafts(uid))

    def describe(self, uid):
        return "listings=%r drafts=%r bot said=%r" % (
            [(l.get("id"), len(l.get("photo_file_ids") or []), (l.get("parsed") or {}).get("price_vnd"),
              (l.get("parsed") or {}).get("bedrooms")) for l in self.listings(uid)],
            [(len(d.get("photo_file_ids") or []), (d.get("raw_text") or "")[:25]) for d in self.drafts(uid)],
            [(t or "")[:60] for t in self.texts() if t])

    def said_new_post(self, since=0):
        return [t for t in self.texts()[since:] if t and NEW_POST in t.lower()]

    def the_one_listing(self, uid):
        ls = self.listings(uid)
        self.assertTrue(ls, "no listing at all: " + self.describe(uid))
        with_photos = [l for l in ls if len(l.get("photo_file_ids") or []) == 2]
        self.assertTrue(with_photos, "no listing with the 2 album photos: " + self.describe(uid))
        return with_photos[0]

    async def setup_card(self, tag="a", live=False):
        """live=False: the card is no longer the broker's active 'confirming' step (RAM lost / moved on), the
        incident case. Measured on main: while the card IS still the active step (live=True), any text, replied
        or not, is already applied to that listing ("Em cập nhật rồi nhé") - so live=True cannot tell the
        feature apart and is used only as a no-regression guard."""
        uid = self.broker(phone="0905123456")
        ctx = self.ctx(uid)
        card = await self.make_card(uid, ctx, tag)
        self.assertTrue(card, "bot never sent a summary card: " + self.describe(uid))
        listing = self.the_one_listing(uid)
        if not live:
            ctx.user_data.pop("confirming", None)
            ctx.user_data.pop("confirming_queue", None)
        return uid, ctx, card, listing


class TestReplyToCard(Base):
    async def test_1_price_reply_fills_that_listing(self):
        uid, ctx, card, listing = await self.setup_card("a")
        n_out = len(self.texts())
        await self.reply_text(uid, ctx, card[0], PRICE_TEXT)
        ls = self.listings(uid)
        self.assertTrue(ls, "listing vanished: " + self.describe(uid))
        got = db.get_listing(listing["id"])
        self.assertEqual((got.get("parsed") or {}).get("price_vnd"), 5_900_000,
                         "price not filled into the card's listing: " + self.describe(uid))
        self.assertEqual(len(got.get("photo_file_ids") or []), 2, "photos changed: " + self.describe(uid))
        self.assertFalse(self.drafts(uid), "a separate text draft was made: " + self.describe(uid))
        self.assertEqual(len([l for l in ls if len(l.get("photo_file_ids") or []) == 0]), 0,
                         "a photo-less listing appeared: " + self.describe(uid))
        self.assertFalse(self.said_new_post(n_out), "bot said it got a new post: " + self.describe(uid))

    async def test_2_bedroom_street_reply_fills_without_erasing(self):
        uid, ctx, card, listing = await self.setup_card("b")
        before = (db.get_listing(listing["id"]).get("parsed") or {})
        self.assertTrue(before.get("bedrooms"), "setup: caption 1PN not parsed: " + self.describe(uid))
        await self.reply_text(uid, ctx, card[0], FILL_TEXT)
        got = db.get_listing(listing["id"])
        p = got.get("parsed") or {}
        self.assertTrue(p.get("street") and "nghinh" in str(p["street"]).lower(),
                        "street not filled: " + self.describe(uid))
        self.assertTrue(p.get("bedrooms"), "bedrooms erased: " + self.describe(uid))
        self.assertEqual(len(got.get("photo_file_ids") or []), 2)
        self.assertFalse(self.drafts(uid), "a separate text draft was made: " + self.describe(uid))

    async def test_2b_fields_already_filled_are_not_blanked(self):
        uid, ctx, card, listing = await self.setup_card("c")
        await self.reply_text(uid, ctx, card[0], PRICE_TEXT)
        await self.reply_text(uid, ctx, card[0], FILL_TEXT)      # second supplement, no price in it
        p = (db.get_listing(listing["id"]).get("parsed") or {})
        self.assertEqual(p.get("price_vnd"), 5_900_000, "earlier price lost: " + self.describe(uid))
        self.assertTrue(p.get("street"), "street missing: " + self.describe(uid))

    async def test_5_card_of_another_broker_is_not_touched(self):
        other = self.broker(phone="0905000111")
        octx = self.ctx(other)
        ocard = await self.make_card(other, octx, "o")
        self.assertTrue(ocard, "setup: other broker has no card")
        olist = self.the_one_listing(other)
        before = dict(db.get_listing(olist["id"]).get("parsed") or {})
        uid = self.broker(phone="0905123456")
        ctx = self.ctx(uid)
        # this broker replies carrying the OTHER broker's card message id (as if the id collided)
        await self.reply_text(uid, ctx, ocard[0], PRICE_TEXT)
        after = db.get_listing(olist["id"])
        self.assertEqual(after.get("parsed") or {}, before, "another broker's listing was changed")
        self.assertEqual(len(after.get("photo_file_ids") or []), 2)


class TestLiveCardGuard(Base):
    async def test_1c_card_still_active_reply_fills_it_no_new_post(self):
        uid, ctx, card, listing = await self.setup_card("i", live=True)
        n_out = len(self.texts())
        await self.reply_text(uid, ctx, card[0], PRICE_TEXT)
        got = db.get_listing(listing["id"])
        self.assertEqual((got.get("parsed") or {}).get("price_vnd"), 5_900_000, self.describe(uid))
        self.assertEqual(len(got.get("photo_file_ids") or []), 2)
        self.assertFalse(self.drafts(uid), "a separate text draft was made: " + self.describe(uid))
        self.assertFalse(self.said_new_post(n_out), "bot said it got a new post: " + self.describe(uid))


class TestKeepsCurrentBehaviour(Base):
    async def test_3_reply_to_other_bot_message_is_not_a_supplement(self):
        """Current code (bot.on_text -> feat_intake) never reads reply_to_message for intake text: a reply to
        a non-card bot message is routed like plain text. Pinned: it does not edit the card's listing."""
        uid, ctx, card, listing = await self.setup_card("d")
        other_mid = max(m for m, _, _ in self.sent) + 500       # a bot message that is not a card
        before = dict(db.get_listing(listing["id"]).get("parsed") or {})
        await self.reply_text(uid, ctx, other_mid, PRICE_TEXT)
        after = db.get_listing(listing["id"])
        self.assertEqual(after.get("parsed") or {}, before,
                         "reply to a non-card message edited the card's listing: " + self.describe(uid))
        self.assertEqual(len(after.get("photo_file_ids") or []), 2)

    async def test_3b_reply_to_other_message_behaves_like_plain_text(self):
        uid1, ctx1, card1, l1 = await self.setup_card("e")
        await self.reply_text(uid1, ctx1, max(m for m, _, _ in self.sent) + 500, PRICE_TEXT)
        shape1 = (len(self.listings(uid1)), len(self.drafts(uid1)))
        uid2, ctx2, card2, l2 = await self.setup_card("f")
        await self.plain_text(uid2, ctx2, PRICE_TEXT)
        shape2 = (len(self.listings(uid2)), len(self.drafts(uid2)))
        self.assertEqual(shape1, shape2, "reply-to-other differs from plain text: %r vs %r" % (shape1, shape2))

    async def test_4_plain_text_after_card_keeps_current_behaviour(self):
        uid, ctx, card, listing = await self.setup_card("g")
        before = dict(db.get_listing(listing["id"]).get("parsed") or {})
        await self.plain_text(uid, ctx, PRICE_TEXT)
        after = db.get_listing(listing["id"])
        self.assertEqual(after.get("parsed") or {}, before,
                         "unreplied text changed the card's listing: " + self.describe(uid))
        self.assertEqual(len(after.get("photo_file_ids") or []), 2)
        # measured on main: this short text is refused as 'quá ngắn' and kept nowhere; not pinned here


class TestSurvivesRestart(Base):
    async def test_6_reply_to_old_card_after_restart(self):
        uid, ctx, card, listing = await self.setup_card("h")
        ctx.user_data.clear()           # restart: RAM state of the process is gone
        _buffers.pop(uid, None)
        mg = getattr(feat_intake, "_media_groups", None)
        if isinstance(mg, dict):
            mg.clear()
        await self.reply_text(uid, ctx, card[0], PRICE_TEXT)
        got = db.get_listing(listing["id"])
        self.assertEqual((got.get("parsed") or {}).get("price_vnd"), 5_900_000,
                         "after restart the old card was not found: " + self.describe(uid))
        self.assertFalse(self.drafts(uid), "a separate text draft was made: " + self.describe(uid))
