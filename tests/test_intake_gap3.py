"""Three gaps of the broker intake bot that had no test (tests3gap, 08/11).

Rules pinned here, read from the code on a7eb968:

1. Another broker forwards an album that broker A already sent.
   Every "seen before" lookup is scoped to the sender:
     db/paste_drafts.py:501  recent_same_intake  ... WHERE broker_id = ?  (10-minute repeat)
     db/listings.py:1230     find_duplicate_listing ... WHERE broker_id = ? (photo/text/fields)
     db/listings.py:1115     find_potential_duplicates ... WHERE broker_id = ?
     feat_intake.py:1038     photo hashes are only computed when the SENDER has candidates
     feat_intake.py:4795     album buffer key is f"{uid}:{mg_id}" (per broker)
   So B is NOT asked about a duplicate: B's post becomes B's own new draft, A's
   listing is untouched and nothing of A reaches B's chat.

2. Text forwarded first, album after (TEXTFIRST, commit 56d1b51 + forward window):
     db/paste_drafts.py:12   FORWARD_JOIN_WINDOW = 5 (seconds, on arrival when there is no
                             Telegram send time; on send time otherwise, :43-50)
     db/paste_drafts.py:59   forward_photo_action:
       - album from a PERSON (forward_origin user/hidden_user) -> never auto-joins:
         "route" (ask) when that same person's text draft is live, "start" (new photo
         draft) otherwise. Time does not matter for this branch.
       - album from a channel: same source within 5 s and state 'text' -> "join_text"
         (auto join, no question); after 5 s -> "route" -> feat_intake.py:1448
         _ask_forward_text_choice "... muốn ghép ảnh này vào bài nào ạ?" (Bài 1 / Căn mới).

3. Waiting duplicate question (listing_duplicate_holds, persisted with
   bot_user_state 'dup_check'):
     db/listing_dupupdate.py:148  DUPLICATE_HOLD_TTL = 3 * 86400
     db/listing_dupupdate.py:205  expire_duplicate_holds_listed: open + created_at < now-3d
                                  -> status 'expired' (run hourly, bot.py:157)
     feat_intake.py:2986          a tap on an answered/expired question is refused,
                                  "Câu hỏi này đã hết hạn sau 3 ngày ạ" when expired.
   The tap itself does not look at the age: expiry is the hourly job's job.

Run: PYTHONUTF8=1 python -m pytest tests/test_intake_gap3.py -q -p no:cacheprovider
"""
import os
import sys
import tempfile
import time
import unittest
from types import SimpleNamespace

import pytest

os.environ.setdefault("BOT_DB_PATH", os.path.join(
    tempfile.mkdtemp(prefix="gap3_"), "scratch.db"))
os.environ["LISTING_AI"] = "0"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for p in (os.path.join(ROOT, "tests"), ROOT):
    if p not in sys.path:
        sys.path.insert(0, p)

import test_flows as tf  # noqa: E402
import db  # noqa: E402
import review_queue  # noqa: E402
from db import paste_drafts  # noqa: E402

CAPTION = tf.DUP_CAPTION
DAY = 86400
REPEAT = "đã gửi nội dung này rồi"      # feat_intake.send_repeat_received


def _sql(query, args=()):
    conn = db.connect()
    try:
        conn.execute(query, args)
        conn.commit()
    finally:
        conn.close()


class _Base(tf.LinhFlowTest):
    def channel(self):
        return tf.MockChat(-100123, title="Kênh BĐS")

    def outbox_from(self, n):
        return self.outbox[n:]

    def all_text(self, entries):
        out = []
        for m in entries:
            out.append(m.get("text") or "")
            if m.get("markup") is not None:
                out += [str(b.callback_data) for row in m["markup"].inline_keyboard
                        for b in row]
        return "\n".join(out)

    async def saved_listing(self, uid, file_ids, mg_id="mgA"):
        await self.album(uid, file_ids, caption=CAPTION, mg_id=mg_id,
                         forward_from_chat=self.channel())
        cfm = self.ctx(uid).user_data["confirming"]
        await self.cb(uid, f"cfm:save:{cfm['listing_id']}")
        listing = db.get_listing(cfm["listing_id"])
        self.assertEqual(listing["status"], "submitted")
        return listing


# ------------------------------------------------------------------ 1. other broker
class OtherBrokerSameAlbum(_Base):
    async def _b_forwards(self, a_listing, a_uid):
        b_uid = self.broker(phone="0905999888")
        n = len(self.outbox)
        await self.album(b_uid, ["s1", "s2", "s3"], caption=CAPTION, mg_id="mgA",
                         forward_from_chat=self.channel())
        b_out = self.outbox_from(n)
        blob = self.all_text(b_out)
        # B is treated as a fresh post of B's own, no duplicate / repeat path.
        self.assertNotIn("có vẻ giống", blob)
        self.assertNotIn(REPEAT, blob)
        self.assertNotIn("dup:", blob)
        self.assertIsNone(self.ctx(b_uid).user_data.get("dup_check"))
        self.assertIsNone(db.get_duplicate_hold(b_uid))
        self.assertIsNone(db.get_duplicate_hold(a_uid))
        # Nothing of A shown to B.
        self.assertNotIn(str(a_listing["id"]), blob)
        self.assertNotIn(f"User {a_uid}", blob)
        self.assertNotIn(f"user{a_uid}", blob)
        # B has its own draft with B's 3 photos.
        cfm = self.ctx(b_uid).user_data.get("confirming")
        self.assertIsNotNone(cfm, blob)
        b_listing = db.get_listing(cfm["listing_id"])
        self.assertEqual(b_listing["broker_id"], b_uid)
        self.assertNotEqual(b_listing["id"], a_listing["id"])
        self.assertEqual(len(b_listing["photo_file_ids"]), 3)
        self.assertIsNone(b_listing.get("duplicate_of") or None)
        # A untouched.
        a_after = db.get_listing(a_listing["id"])
        self.assertEqual(a_after["photo_file_ids"], a_listing["photo_file_ids"])
        self.assertEqual(a_after["raw_text"], a_listing["raw_text"])
        self.assertEqual(a_after["status"], "submitted")
        self.assertEqual(len(db.list_broker_listings(a_uid, limit=10)), 1)
        return b_uid

    async def test_inside_ten_minutes_b_is_not_told_it_repeats_a(self):
        a_uid = self.broker(phone="0905123456")
        a_listing = await self.saved_listing(a_uid, ["s1", "s2", "s3"])
        await self._b_forwards(a_listing, a_uid)

    async def test_after_ten_minutes_b_is_not_asked_about_a_duplicate(self):
        a_uid = self.broker(phone="0905123456")
        a_listing = await self.saved_listing(a_uid, ["s1", "s2", "s3"])
        _sql("UPDATE tg_listings SET created_at = created_at - 601 WHERE broker_id = ?",
             (a_uid,))
        # A's photos carry hashes, so a photo match would be possible if it were global.
        hashes = '{"s1": "0f0f0f0f0f0f0f0f", "s2": "00ff00ff00ff00ff", "s3": "ffff0000ffff0000"}'
        _sql("UPDATE tg_listings SET photo_hashes = ? WHERE id = ?", (hashes, a_listing["id"]))
        a_listing = db.get_listing(a_listing["id"])
        await self._b_forwards(a_listing, a_uid)

    async def test_control_same_broker_again_is_caught(self):
        """The same album from A again is caught, so the lookups above do work."""
        a_uid = self.broker(phone="0905123456")
        await self.saved_listing(a_uid, ["s1", "s2", "s3"])
        n = len(self.outbox)
        await self.album(a_uid, ["s1", "s2", "s3"], caption=CAPTION, mg_id="mgA2",
                         forward_from_chat=self.channel())
        self.assertIn(REPEAT, self.all_text(self.outbox_from(n)))
        self.assertEqual(len(db.list_broker_listings(a_uid, limit=10)), 1)

    async def test_interleaved_albums_with_one_group_id_stay_apart(self):
        a_uid = self.broker(phone="0905123456")
        b_uid = self.broker(phone="0905999888")
        from feat_intake import on_photo
        for i in range(3):
            for uid, prefix in ((a_uid, "a"), (b_uid, "b")):
                cap = CAPTION if i == 0 else None
                upd = tf.MockUpdate(message=self._msg(
                    uid, photo_ids=[f"{prefix}{i}"], caption=cap, media_group_id="same",
                    forward_from_chat=self.channel()))
                await on_photo(upd, self.ctx(uid))
        await self.drain(30)
        for uid, prefix in ((a_uid, "a"), (b_uid, "b")):
            cfm = self.ctx(uid).user_data.get("confirming")
            self.assertIsNotNone(cfm, self.texts())
            listing = db.get_listing(cfm["listing_id"])
            self.assertEqual(listing["broker_id"], uid)
            self.assertEqual(sorted(listing["photo_file_ids"]),
                             [f"{prefix}{i}" for i in range(3)])


# ------------------------------------------------------------------ 2. text then album
class TextThenAlbum(_Base):
    def person(self, sender_id=777):
        return SimpleNamespace(type="user", date=None,
                               sender_user=SimpleNamespace(
                                   id=sender_id, first_name="Lan", last_name=None,
                                   username=None, full_name="Lan"))

    def _msg_from(self, uid, origin, **kw):
        if origin == "channel":
            return self._msg(uid, forward_from_chat=self.channel(), **kw)
        m = self._msg(uid, **kw)
        m.forward_origin = origin
        return m

    async def _text_then_album(self, origin, gap, album_origin=None):
        uid = self.broker(phone="0905123456")
        import bot
        from feat_intake import on_photo
        await bot.on_text(tf.MockUpdate(message=self._msg_from(uid, origin, text=CAPTION)),
                          self.ctx(uid))
        await self.drain(30)
        state = self.ctx(uid).user_data.get("forward_join")
        self.assertEqual((state or {}).get("kind"), "text", self.texts())
        self.assertIsNone(state.get("sent_at"))      # arrival rule (no Telegram date)
        state["at"] -= gap                           # the album arrives `gap` s later
        n = len(self.outbox)
        for i in range(3):
            upd = tf.MockUpdate(message=self._msg_from(
                uid, album_origin or origin, photo_ids=[f"p{i}"], media_group_id="mg9"))
            await on_photo(upd, self.ctx(uid))
        await self.drain(30)
        return uid, self.all_text(self.outbox_from(n))

    def _joined(self, uid):
        rows = db.list_broker_listings(uid, limit=10)
        return [r for r in rows if len(r.get("photo_file_ids") or []) == 3
                and "2PN" in (r.get("raw_text") or "")]

    ASK = "muốn ghép ảnh này vào bài nào"

    async def test_channel_album_4s_after_text_joins_without_asking(self):
        uid, blob = await self._text_then_album("channel", 4)
        self.assertNotIn(self.ASK, blob)
        self.assertEqual(len(self._joined(uid)), 1, blob)

    async def test_channel_album_6s_after_text_asks_to_join(self):
        uid, blob = await self._text_then_album("channel", 6)
        self.assertIn(self.ASK, blob)
        self.assertIn("paste:pick:", blob)
        self.assertIn("paste:new:", blob)
        self.assertEqual(self._joined(uid), [])

    async def test_same_person_album_asks_below_and_above_the_window(self):
        for gap in (4, 6, 60):
            with self.subTest(gap=gap):
                uid, blob = await self._text_then_album(self.person(), gap)
                self.assertIn(self.ASK, blob)
                self.assertIn("paste:pick:", blob)
                self.assertEqual(self._joined(uid), [])

    async def test_other_person_album_is_a_new_photo_post_without_asking(self):
        uid, blob = await self._text_then_album(
            self.person(777), 2, album_origin=self.person(888))
        self.assertNotIn(self.ASK, blob)
        self.assertNotIn("paste:pick:", blob)
        self.assertEqual(self._joined(uid), [])

    def test_window_is_five_seconds_on_arrival_and_on_send_time(self):
        t0 = 1_800_000_000.0
        st = {"kind": "text", "source": "Kênh BĐS", "origin_ts": None,
              "at": t0, "sent_at": None, "draft_id": "pd:x"}

        def act(now, sent_at=None, state=st):
            return paste_drafts.forward_photo_action(
                state, is_album=True, source="Kênh BĐS", origin_ts=None,
                now=now, sent_at=sent_at)
        self.assertEqual(act(t0 + 4.9), "join_text")
        self.assertEqual(act(t0 + 5.0), "join_text")
        self.assertEqual(act(t0 + 5.1), "route")
        sent = dict(st, sent_at=t0)
        self.assertEqual(act(t0 + 30, t0 + 5.0, sent), "join_text")
        self.assertEqual(act(t0 + 30, t0 + 5.1, sent), "route")


# ------------------------------------------------------------------ 3. 3-day expiry
class WaitingQuestionExpiry(_Base):
    async def _open_question(self):
        uid = self.broker(phone="0905123456")
        await self.saved_listing(uid, ["d1"])
        await self.album(uid, ["d2"], caption=CAPTION, mg_id="mgB",
                         forward_from_chat=self.channel())
        hold = db.get_duplicate_hold(uid)
        self.assertIsNotNone(hold, self.texts())
        self.assertEqual(hold["status"], "open")
        self.assertIsNotNone(self.ctx(uid).user_data.get("dup_check"))
        return uid, hold

    def _age(self, token, seconds):
        _sql("UPDATE listing_duplicate_holds SET created_at = ? WHERE token = ?",
             (time.time() - seconds, token))

    async def _tap_save(self, uid, token):
        n = len(self.outbox)
        q = await self.cb(uid, f"dup:save:{token}")
        return q, self.all_text(self.outbox_from(n))

    async def test_under_three_days_the_tap_is_taken(self):
        uid, hold = await self._open_question()
        self._age(hold["token"], 3 * DAY - 3600)
        review_queue.expire_due()
        self.assertEqual(db.get_duplicate_hold(uid, hold["token"])["status"], "open")
        before = len(db.list_broker_listings(uid, limit=10))
        q, blob = await self._tap_save(uid, hold["token"])
        self.assertNotIn("hết hạn", " ".join(t or "" for t in q.answered) + blob)
        self.assertEqual(db.get_duplicate_hold(uid, hold["token"])["status"], "answered")
        self.assertEqual(len(db.list_broker_listings(uid, limit=10)), before + 1)

    async def test_over_three_days_the_tap_is_refused_after_a_restart(self):
        uid, hold = await self._open_question()
        self._age(hold["token"], 3 * DAY + 60)
        told = review_queue.expire_due()
        self.assertIn({"broker_id": uid, "kind": "dup", "id": hold["token"]}, told)
        self.ctx(uid).user_data.clear()          # restart without the persisted keys
        before = len(db.list_broker_listings(uid, limit=10))
        q, _blob = await self._tap_save(uid, hold["token"])
        self.assertTrue(any("hết hạn sau 3 ngày" in (t or "") for t in q.answered),
                        q.answered)
        self.assertEqual(db.get_duplicate_hold(uid, hold["token"])["status"], "expired")
        self.assertEqual(len(db.list_broker_listings(uid, limit=10)), before)

    async def test_over_three_days_the_tap_is_refused_with_state_kept(self):
        """bot_user_state keeps 'dup_check', so this is the real path after 3 days."""
        uid, hold = await self._open_question()
        self._age(hold["token"], 3 * DAY + 60)
        review_queue.expire_due()
        before = len(db.list_broker_listings(uid, limit=10))
        await self._tap_save(uid, hold["token"])
        self.assertEqual(db.get_duplicate_hold(uid, hold["token"])["status"], "expired")
        self.assertEqual(len(db.list_broker_listings(uid, limit=10)), before)

    @pytest.mark.xfail(strict=True, reason=(
        "Lệch: với dup_check còn trong bot_user_state, câu hỏi đã hết hạn bị từ chối "
        "nhưng báo 'Câu hỏi này đã được trả lời rồi ạ' (feat_intake.py:3091, "
        "review_queue.dup_new trả 'gone'), không phải 'đã hết hạn sau 3 ngày'."))
    async def test_over_three_days_with_state_kept_says_expired(self):
        uid, hold = await self._open_question()
        self._age(hold["token"], 3 * DAY + 60)
        review_queue.expire_due()
        q, blob = await self._tap_save(uid, hold["token"])
        self.assertIn("hết hạn", " ".join(t or "" for t in q.answered) + blob)

    @pytest.mark.xfail(strict=True, reason=(
        "Lệch: nút tự nó không xét tuổi câu hỏi (feat_intake.py:2986 chỉ xét status); "
        "câu hỏi quá 3 ngày vẫn nhận nếu job hết hạn mỗi giờ (bot.py:157) chưa chạy."))
    async def test_over_three_days_before_the_hourly_job_is_refused(self):
        uid, hold = await self._open_question()
        self._age(hold["token"], 3 * DAY + 60)
        before = len(db.list_broker_listings(uid, limit=10))
        await self._tap_save(uid, hold["token"])
        self.assertEqual(len(db.list_broker_listings(uid, limit=10)), before)

    def test_expiry_line_is_three_days(self):
        self.assertEqual(review_queue.DUP_TTL, 3 * DAY)


if __name__ == "__main__":
    unittest.main()
