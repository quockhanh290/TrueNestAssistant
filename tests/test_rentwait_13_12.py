"""RENTWAIT 13/12 (Khanh, popup 13/12): turned-away renters are kept and told once when the renter bot opens.

- RENTERGATE refusal line replaced word for word (vi / en), same language choice as before (Telegram language_code).
- One renter_waitlist row per person: chat_id, user_id, lang, first / last refusal, delivery state. Never a broker or
  the admin / test accounts.
- Only «mode 3 + admin confirmed» (PUT notify_waitlist=true) queues the «we are open» message; mode 2 or no
  confirmation sends nothing; once per person, also after switching off and on again; 23:00-06:00 VN held to 06:00;
  Forbidden (blocked the bot) marked and skipped; the renter's reply reaches the normal intake like any new renter.
Real db / api_admin / renter_gate / renter outbox code on a temp database; only the clock and the bot are fake.
Run: python -m pytest tests/test_rentwait_13_12.py -q --timeout=120 -p no:cacheprovider
"""
import asyncio
import datetime as dt
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import closing
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "webapp"))

import test_flows  # noqa: E402,F401  (sets BOT_DB_PATH, imports bot)

from telegram.error import Forbidden, RetryAfter  # noqa: E402
from telegram.ext import ApplicationHandlerStop  # noqa: E402

from core import config, renter_gate  # noqa: E402
import db  # noqa: E402
from db import rentwait, vntime  # noqa: E402
from db.core import connect  # noqa: E402
from renter import renter_text  # noqa: E402

VI_BLOCK = ("TrueNest chưa nhận khách thuê tự đăng ký. Khi bắt đầu nhận khách, mình sẽ nhắn báo bạn ngay tại đây. "
            "Nếu môi giới đã gửi bạn link căn cho thuê từ TrueNest, bạn xem trực tiếp trên link đó và làm việc trực "
            "tiếp với môi giới nhé.")
EN_BLOCK = ("TrueNest isn't taking renter sign-ups yet. We'll message you here as soon as we open. If an agent sent you "
            "a TrueNest rental link, view the homes on that link and work with the agent directly.")
VI_OPEN = "TrueNest đã bắt đầu nhận khách thuê. Bạn muốn tìm chỗ như thế nào, nói mình biết mình tìm cho bạn nhé."
EN_OPEN = "TrueNest is now open to renters. Tell us what kind of place you're looking for and we'll find it for you."

R1, R2, R3 = 873001, 873002, 873003
ADMIN, TESTER, BROKER = 873099, 873098, 873500
GROUP = -1009990002222
D = dt.date(2026, 12, 14)


def vn(day, hh, mm=0):
    return dt.datetime.combine(day, dt.time(hh, mm), tzinfo=vntime.VN_TZ).timestamp()


def fake_update(uid, text="/start", lang="vi", callback=False):
    user = SimpleNamespace(id=uid, language_code=lang, is_bot=False)
    chat = SimpleNamespace(id=uid, type="private")
    if callback:
        query = SimpleNamespace(data="rb:x", answer=AsyncMock(), message=None)
        return SimpleNamespace(effective_user=user, effective_chat=chat, message=None, edited_message=None,
                               callback_query=query)
    msg = SimpleNamespace(text=text, chat=chat, reply_text=AsyncMock())
    return SimpleNamespace(effective_user=user, effective_chat=chat, message=msg, edited_message=None,
                           callback_query=None, effective_message=msg)


def fake_context():
    bot = SimpleNamespace(get_chat_member=AsyncMock(return_value=SimpleNamespace(status="left")),
                          send_message=AsyncMock())
    return SimpleNamespace(bot=bot, args=[], user_data={})


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_rentwait_")
        self.path = os.path.join(self.tmp, "t.db")
        self._patches = [
            patch.object(config, "DB_PATH", self.path),
            patch.dict(os.environ, {"RENTERGATE_MODE": "1", "RENTERGATE_CHAT_ID": str(GROUP)}),
            patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN),
            patch.object(config, "UNLIMITED_TELEGRAM_IDS", frozenset({ADMIN, TESTER})),
        ]
        for p in self._patches:
            p.start()
        db.init_db()
        from db import renter as renter_db
        renter_db.migrate(self.path)
        db.get_or_create_broker(BROKER, "broker", "Broker Wait")
        renter_gate.reset_state()
        self.now = [vn(D, 10)]
        self._clock = patch.object(renter_gate, "_clock", lambda: self.now[0])
        self._clock.start()
        self._rw_clock = patch.object(rentwait, "_now", lambda: self.now[0])
        self._rw_clock.start()
        self.bot = SimpleNamespace(send_message=AsyncMock())

    def tearDown(self):
        self._rw_clock.stop()
        self._clock.stop()
        for p in reversed(self._patches):
            p.stop()
        renter_gate.reset_state()
        shutil.rmtree(self.tmp, ignore_errors=True)

    # helpers
    def block(self, uid, text="/start", lang="vi", callback=False):
        update = fake_update(uid, text, lang, callback)
        with self.assertRaises(ApplicationHandlerStop):
            asyncio.run(renter_gate.bot_gate(update, fake_context()))
        return update

    def rows(self):
        with closing(connect(self.path)) as conn:
            try:
                return {r["user_id"]: dict(r) for r in conn.execute("SELECT * FROM renter_waitlist")}
            except Exception:
                return {}

    def put_mode(self, value, confirm=False):
        from webapp import api_admin
        body = {"key": "RENTERGATE_MODE", "value": value}
        if confirm:
            body["notify_waitlist"] = True
        out, status = api_admin.put_setting_api(ADMIN, body)
        self.assertEqual(status, 200, out)
        return out

    def tick(self, now=None):
        if now is not None:
            self.now[0] = now
        return asyncio.run(rentwait.send_due(self.bot, now=self.now[0]))

    def sent(self):
        return [(c.kwargs["chat_id"], c.kwargs["text"]) for c in self.bot.send_message.await_args_list]


class Blocking(Base):
    def test_block_texts_exact_vi_en(self):
        self.assertEqual(renter_text.rentergate_text("vi"), VI_BLOCK)
        self.assertEqual(renter_text.rentergate_text("en"), EN_BLOCK)
        self.assertEqual(renter_text.rentergate_text("ko"), EN_BLOCK)
        self.assertEqual(renter_text.rentwait_open_text("vi"), VI_OPEN)
        self.assertEqual(renter_text.rentwait_open_text("en"), EN_OPEN)
        up = self.block(R1, lang="vi")
        self.assertEqual(up.message.reply_text.await_args.args[0], VI_BLOCK)
        up = self.block(R2, lang="en-US")
        self.assertEqual(up.message.reply_text.await_args.args[0], EN_BLOCK)
        self.assertEqual(renter_gate.app_refusal()["error_vi"], VI_BLOCK)    # renter mini app 403 reads the same line

    def test_noted_once_last_updated(self):
        self.block(R1, lang="vi")
        first = self.now[0]
        self.now[0] += 3600
        self.block(R1, "hello", lang="en")
        self.now[0] += 5                   # inside the 60 s gap: no reply, still noted
        self.block(R1, callback=True, lang="en")
        rows = self.rows()
        self.assertEqual(list(rows), [R1])
        row = rows[R1]
        self.assertEqual((row["chat_id"], row["lang"]), (R1, "en"))
        self.assertEqual(row["first_blocked_at"], first)
        self.assertEqual(row["last_blocked_at"], first + 3605)
        self.assertIsNone(row["notified_at"])
        self.assertEqual(set(row), {"user_id", "chat_id", "lang", "first_blocked_at", "last_blocked_at",
                                    "queued_at", "notified_at", "bot_blocked_at"})   # nothing else about the person

    def test_broker_blocked_but_not_noted_admin_passes(self):
        up = self.block(BROKER, lang="vi")
        self.assertEqual(up.message.reply_text.await_args.args[0], VI_BLOCK)      # blocked like any renter
        self.assertIsNone(asyncio.run(renter_gate.bot_gate(fake_update(ADMIN), fake_context())))
        self.assertIsNone(asyncio.run(renter_gate.bot_gate(fake_update(TESTER), fake_context())))
        self.assertEqual(self.rows(), {})
        self.assertFalse(rentwait.note_blocked(ADMIN, ADMIN, "vi"))
        self.assertFalse(rentwait.note_blocked(BROKER, BROKER, "vi"))
        self.assertEqual(self.rows(), {})


class Opening(Base):
    def setUp(self):
        super().setUp()
        self.block(R1, lang="vi")
        self.block(R2, lang="en")
        self.block(R3, lang="vi")

    def test_mode3_confirmed_one_message_each(self):
        from webapp import api_admin
        body, status = api_admin.get_settings_api(ADMIN)
        item = next(i for g in body["groups"] for i in g["items"] if i["key"] == "RENTERGATE_MODE")
        self.assertEqual(item["rentwait_pending"], 3)              # the number in the confirmation
        out = self.put_mode(3, confirm=True)
        self.assertEqual(out["rentwait_queued"], 3)
        self.tick()
        self.tick(self.now[0] + 30)
        self.assertEqual(sorted(self.sent()), [(R1, VI_OPEN), (R2, EN_OPEN), (R3, VI_OPEN)])
        rows = self.rows()
        self.assertTrue(all(rows[u]["notified_at"] for u in (R1, R2, R3)))
        self.assertEqual(rentwait.pending_count(), 0)

    def test_rate_limited_per_tick(self):
        self.put_mode(3, confirm=True)
        with patch.object(rentwait, "PER_TICK", 2), patch.object(rentwait.due_batch, "__defaults__", (None, 2, None)):
            self.assertEqual(self.tick(), 2)
            self.assertEqual(self.tick(self.now[0] + 30), 1)
        self.assertEqual(len(self.sent()), 3)

    def test_renter_tick_sends_them(self):
        from renter import feat_renter_outbox
        self.put_mode(3, confirm=True)
        with patch.object(feat_renter_outbox, "_now", lambda: self.now[0]):
            asyncio.run(feat_renter_outbox._renter_tick(SimpleNamespace(bot=self.bot)))
        self.assertEqual(sorted(self.sent()), [(R1, VI_OPEN), (R2, EN_OPEN), (R3, VI_OPEN)])

    def test_without_confirmation_nothing(self):
        out = self.put_mode(3)
        self.assertNotIn("rentwait_queued", out)
        self.tick()
        self.tick(self.now[0] + 3600)
        self.assertEqual(self.sent(), [])

    def test_mode2_nothing_even_with_flag(self):
        out = self.put_mode(2, confirm=True)
        self.assertNotIn("rentwait_queued", out)
        self.tick()
        self.assertEqual(self.sent(), [])

    def test_second_opening_sends_nothing(self):
        self.put_mode(3, confirm=True)
        self.tick()
        self.assertEqual(len(self.sent()), 3)
        self.put_mode(1)
        self.put_mode(3, confirm=True)
        self.tick(self.now[0] + 60)
        self.tick(self.now[0] + 60)
        self.assertEqual(len(self.sent()), 3)

    def test_switched_off_before_delivery_sends_nothing(self):
        self.now[0] = vn(D, 23, 30)
        self.put_mode(3, confirm=True)
        self.tick()
        self.put_mode(1)                                     # off again before 06:00
        self.tick(vn(D + dt.timedelta(days=1), 6, 0))
        self.put_mode(3)                                     # on again WITHOUT confirmation
        self.tick(self.now[0] + 60)
        self.assertEqual(self.sent(), [])
        self.put_mode(3, confirm=True)                       # confirmed again: now they are told, once
        self.tick(self.now[0] + 60)
        self.assertEqual(len(self.sent()), 3)

    def test_confirmed_twice_before_delivery_still_once(self):
        self.now[0] = vn(D, 23, 30)
        self.assertEqual(self.put_mode(3, confirm=True)["rentwait_queued"], 3)
        self.assertEqual(self.put_mode(3, confirm=True)["rentwait_queued"], 0)
        self.tick(vn(D + dt.timedelta(days=1), 6, 0))
        self.tick(self.now[0] + 60)
        self.assertEqual(sorted(self.sent()), [(R1, VI_OPEN), (R2, EN_OPEN), (R3, VI_OPEN)])

    def test_duplicate_outbox_row_sent_once(self):
        self.put_mode(3, confirm=True)
        with closing(connect(self.path)) as conn:      # a stray second row for R1 (e.g. an old queue copy)
            conn.execute("INSERT INTO renter_message_queue (id,renter_telegram_id,request_id,kind,payload,created_at,"
                         "next_try_at) VALUES ('rmq:dup',?,NULL,?,?,?,?)",
                         (R1, rentwait.KIND, '{"user_id": %d, "lang": "vi"}' % R1, self.now[0], self.now[0]))
            conn.commit()
        self.tick()
        self.tick(self.now[0] + 60)
        self.assertEqual(sorted(self.sent()), [(R1, VI_OPEN), (R2, EN_OPEN), (R3, VI_OPEN)])

    def test_2330_held_until_0600(self):
        self.now[0] = vn(D, 23, 30)
        self.put_mode(3, confirm=True)
        self.tick()
        self.tick(vn(D + dt.timedelta(days=1), 2, 0))
        self.tick(vn(D + dt.timedelta(days=1), 5, 59))
        self.assertEqual(self.sent(), [])
        self.tick(vn(D + dt.timedelta(days=1), 6, 0))
        self.assertEqual(len(self.sent()), 3)

    def test_forbidden_marked_and_skipped(self):
        async def send(chat_id, text):
            if chat_id == R2:
                raise Forbidden("Forbidden: bot was blocked by the user")
        self.bot.send_message = AsyncMock(side_effect=send)
        self.put_mode(3, confirm=True)
        self.tick()
        self.tick(self.now[0] + 600)
        self.tick(self.now[0] + 6000)
        calls = [c.kwargs["chat_id"] for c in self.bot.send_message.await_args_list]
        self.assertEqual(calls.count(R2), 1)                 # tried once, never again
        rows = self.rows()
        self.assertIsNotNone(rows[R2]["bot_blocked_at"])
        self.assertIsNone(rows[R2]["notified_at"])
        self.assertIsNotNone(rows[R1]["notified_at"])
        self.put_mode(1)
        self.put_mode(3, confirm=True)
        self.tick(self.now[0] + 60)
        self.assertEqual([c.kwargs["chat_id"] for c in self.bot.send_message.await_args_list].count(R2), 1)

    def test_retry_after_is_retried(self):
        calls = []

        async def send(chat_id, text):
            calls.append(chat_id)
            if len(calls) == 1:
                raise RetryAfter(5)
        self.bot.send_message = AsyncMock(side_effect=send)
        self.put_mode(3, confirm=True)
        self.tick()
        self.tick(self.now[0] + 600)
        rows = self.rows()
        self.assertTrue(all(rows[u]["notified_at"] for u in (R1, R2, R3)))

    def test_broker_row_later_never_sent(self):
        db.get_or_create_broker(R3, "r3", "Became broker")   # turned away as a renter, now a broker
        self.assertEqual(rentwait.pending_count(), 2)
        self.put_mode(3, confirm=True)
        self.tick()
        self.assertNotIn(R3, [c for c, _ in self.sent()])

    def test_reply_goes_to_intake_like_a_new_renter(self):
        self.put_mode(3, confirm=True)
        self.tick()
        before = self.rows()[R1]
        update = fake_update(R1, "Mình cần căn 2PN Sơn Trà dưới 12 triệu")
        self.assertIsNone(asyncio.run(renter_gate.bot_gate(update, fake_context())))   # the gate lets it through
        update.message.reply_text.assert_not_awaited()
        self.assertEqual(self.rows()[R1], before)              # not noted again
        from renter import feat_renter
        with patch.object(feat_renter, "_consume_text", new=AsyncMock()) as consume:
            asyncio.run(feat_renter.on_text(update, fake_context()))
        consume.assert_awaited_once()
        self.assertEqual(consume.await_args.args[1], "Mình cần căn 2PN Sơn Trà dưới 12 triệu")
        self.assertIsNone(consume.await_args.args[2])          # no draft: the new-renter intake path


if __name__ == "__main__":
    unittest.main()
