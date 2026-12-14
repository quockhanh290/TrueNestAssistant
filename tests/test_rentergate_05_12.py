"""RENTERGATE (Khanh 05/12): who may use the renter bot + renter mini app while TrueNest is in its broker trial.

Mode 1 (default): only renters who came through a broker's link (or already have a broker-linked record).
Mode 2: mode 1 + members of one Telegram renter test group (getChatMember, always faked here).
Mode 3: everyone. Admin and the owner test accounts always pass. /s/ and /m/ pages are never gated.
conftest switches the gate open (mode 3) for the rest of the suite; each test here sets its own mode.
Run: python -m pytest tests/test_rentergate_05_12.py -q --timeout=120
"""
import asyncio
import hashlib
import hmac
import http.client
import json
import os
import pathlib
import shutil
import sys
import tempfile
import threading
import time
import unittest
import urllib.parse
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webapp"))

import test_flows  # noqa: E402,F401  (sets BOT_DB_PATH, imports bot)

from telegram.ext import ApplicationHandlerStop  # noqa: E402

from core import config, renter_gate  # noqa: E402
from renter import renter_text  # noqa: E402
import db  # noqa: E402

R = 842001           # an ordinary renter
ADMIN = 842099
TESTER = 842098
BROKER = 842500
GROUP = -1009990001111


def member(status="member"):
    return lambda chat, uid: status


def down(chat, uid):
    raise RuntimeError("telegram unreachable")


class Base(unittest.TestCase):
    MODE = "1"

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_rg_")
        self.path = os.path.join(self.tmp, "t.db")
        self._patches = [
            patch.object(config, "DB_PATH", self.path),
            patch.dict(os.environ, {"RENTERGATE_MODE": self.MODE, "RENTERGATE_CHAT_ID": str(GROUP)}),
            patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN),
            patch.object(config, "UNLIMITED_TELEGRAM_IDS", frozenset({ADMIN, TESTER})),
        ]
        for p in self._patches:
            p.start()
        db.init_db()
        from db import renter as renter_db
        renter_db.migrate(self.path)
        renter_gate.reset_state()
        self.now = [1_800_000_000.0]
        self._clock = patch.object(renter_gate, "_clock", lambda: self.now[0])
        self._clock.start()

    def tearDown(self):
        self._clock.stop()
        for p in reversed(self._patches):
            p.stop()
        renter_gate.reset_state()
        shutil.rmtree(self.tmp, ignore_errors=True)

    # --- data helpers --------------------------------------------------------------------------------------------
    def sql(self, statement, args=()):
        conn = db.connect()
        try:
            conn.execute(statement, args)
            conn.commit()
        finally:
            conn.close()

    def handoff(self, code="0123456789ab", age=0):
        db.get_or_create_broker(BROKER, "b", "B")
        self.sql("INSERT INTO broker_page_handoff (code, broker_id, listing_ids, created_at) VALUES (?,?,?,?)",
                 (code, BROKER, "[]", time.time() - age))
        return "m_" + code

    def page(self, slug="anhba"):
        db.get_or_create_broker(BROKER, "b", "B")
        self.sql("INSERT OR REPLACE INTO broker_pages (broker_id, slug, created_at, updated_at) VALUES (?, ?, 0, 0)", (BROKER, slug))
        return "mb_" + slug

    def request(self, uid=R, status="open", expires_in=86400, rid="rq1"):
        self.sql("INSERT INTO renter_requests (id, renter_telegram_id, status, created_at, expires_at)"
                 " VALUES (?,?,?,?,?)", (rid, uid, status, time.time(), time.time() + expires_in))


# --- the rule -----------------------------------------------------------------------------------------------------

class ModeBrokerLink(Base):
    MODE = "1"

    def test_stranger_is_blocked(self):
        self.assertFalse(renter_gate.allowed(R))
        self.assertFalse(renter_gate.allowed(R, start_arg=None))

    def test_admin_and_test_account_always_pass(self):
        self.assertTrue(renter_gate.allowed(ADMIN))
        self.assertTrue(renter_gate.allowed(TESTER))

    def test_broker_page_shortlist_link_passes_and_is_remembered(self):
        arg = self.handoff()
        self.assertTrue(renter_gate.allowed(R, start_arg=arg))
        self.assertTrue(renter_gate.allowed(R))              # later /start without a link, a text, a tap

    def test_expired_shortlist_code_still_counts_as_broker_link(self):
        arg = self.handoff(age=30 * 86400)
        self.assertTrue(renter_gate.allowed(R, start_arg=arg))

    def test_unknown_shortlist_code_is_blocked(self):
        self.assertFalse(renter_gate.allowed(R, start_arg="m_ffffffffffff"))
        self.assertFalse(renter_gate.allowed(R, start_arg="m_bad"))

    def test_broker_page_link_passes(self):
        arg = self.page()
        self.assertTrue(renter_gate.allowed(R, start_arg=arg))
        self.assertTrue(renter_gate.allowed(R))

    def test_unknown_broker_page_is_blocked(self):
        self.assertFalse(renter_gate.allowed(R, start_arg="mb_nobody"))

    def test_landing_links_are_not_broker_links(self):
        self.assertFalse(renter_gate.allowed(R, start_arg="ref_1"))
        self.assertFalse(renter_gate.allowed(R, start_arg="xyz"))

    def test_kho_viewing_link_passes_and_is_remembered(self):
        """Khanh 05/12: «Xin xem» on /kho (k_<code> naming a live kho entry) counts as a broker link."""
        from db import public_stock
        with patch.object(public_stock, "entry_from_start_code",
                          lambda code, path=None, lang="vi": {"id": "tg:0123456789ab"}
                          if code == "k_0123456789ab" else None):
            self.assertTrue(renter_gate.allowed(R, start_arg="k_0123456789ab"))
            self.assertFalse(renter_gate.allowed(R + 1, start_arg="k_ffffffffffff"))   # unknown / gone code
        self.assertTrue(renter_gate.allowed(R))                                           # valid for good
        self.assertFalse(renter_gate.allowed(R + 1))

    def test_exact_approved_texts(self):
        # RENTWAIT 13/12: Khanh replaced the 05/12 line (popup 13/12, word for word); tests/test_rentwait_13_12.py too
        self.assertEqual(renter_text.rentergate_text("vi"), "TrueNest chưa nhận khách thuê tự đăng ký. Khi bắt đầu nhận "
                         "khách, mình sẽ nhắn báo bạn ngay tại đây. Nếu môi giới đã gửi bạn link căn cho thuê từ TrueNest, "
                         "bạn xem trực tiếp trên link đó và làm việc trực tiếp với môi giới nhé.")
        self.assertEqual(renter_text.rentergate_text("en"), "TrueNest isn't taking renter sign-ups yet. We'll message you "
                         "here as soon as we open. If an agent sent you a TrueNest rental link, view the homes on that "
                         "link and work with the agent directly.")

    def test_open_request_is_valid_for_good(self):
        self.request()
        self.assertTrue(renter_gate.allowed(R))

    def test_closed_or_expired_request_alone_is_not_enough(self):
        self.request(status="closed", rid="a")
        self.request(status="open", expires_in=-10, rid="b")
        self.assertFalse(renter_gate.allowed(R))

    def test_share_booking_with_telegram_id_is_valid(self):
        db.get_or_create_broker(BROKER, "b", "B")
        self.sql("INSERT INTO share_pages (token, broker_id, listing_ids, created_at, expires_at)"
                 " VALUES ('tok', ?, '[]', 0, 9e12)", (BROKER,))
        self.sql("INSERT INTO share_bookings (id, token, broker_id, created_at, renter_telegram_id)"
                 " VALUES ('bk', 'tok', ?, 0, ?)", (BROKER, R))
        self.assertTrue(renter_gate.allowed(R))

    def test_broker_contact_record_is_valid(self):
        self.request(status="closed")
        self.sql("INSERT INTO renter_contact_intents (request_id, broker_id, created_at) VALUES ('rq1', ?, 0)",
                 (BROKER,))
        self.assertTrue(renter_gate.allowed(R))

    def test_group_is_not_asked_in_mode_1(self):
        self.assertFalse(renter_gate.allowed(R, fetch=member("member")))

    def test_bad_mode_value_falls_back_to_mode_1(self):
        with patch.dict(os.environ, {"RENTERGATE_MODE": "7"}):
            self.assertEqual(renter_gate.mode(), 1)
            self.assertFalse(renter_gate.allowed(R))


class ModeGroup(Base):
    MODE = "2"

    def test_group_member_passes(self):
        self.assertTrue(renter_gate.allowed(R, fetch=member("member")))
        renter_gate.reset_state()
        self.assertTrue(renter_gate.allowed(R, fetch=member("administrator")))

    def test_non_member_blocked(self):
        self.assertFalse(renter_gate.allowed(R, fetch=member("left")))

    def test_broker_link_still_passes_without_asking_telegram(self):
        arg = self.handoff()
        self.assertTrue(renter_gate.allowed(R, start_arg=arg, fetch=down))

    def test_admin_passes(self):
        self.assertTrue(renter_gate.allowed(ADMIN, fetch=member("left")))

    def test_no_group_id_blocks_strangers(self):
        with patch.dict(os.environ, {"RENTERGATE_CHAT_ID": ""}):
            self.assertFalse(renter_gate.allowed(R, fetch=member("member")))

    def test_telegram_down_uses_24h_grace(self):
        self.assertTrue(renter_gate.allowed(R, fetch=member("member")))
        self.now[0] += 3600
        self.assertTrue(renter_gate.allowed(R, fetch=down))
        self.now[0] += 25 * 3600
        self.assertFalse(renter_gate.allowed(R, fetch=down))
        self.assertFalse(renter_gate.allowed(R + 1, fetch=down))


class ModeOpen(Base):
    MODE = "3"

    def test_everyone_passes(self):
        self.assertTrue(renter_gate.allowed(R))
        self.assertTrue(renter_gate.allowed(R, start_arg="k_0123456789ab"))


# --- texts --------------------------------------------------------------------------------------------------------

class Texts(unittest.TestCase):
    def test_vi_and_en_one_source(self):
        vi, en = renter_text.rentergate_text("vi"), renter_text.rentergate_text("en")
        self.assertIn("TrueNest", vi)
        self.assertIn("TrueNest", en)
        self.assertNotEqual(vi, en)
        self.assertEqual(renter_text.rentergate_text("ko"), en)      # other languages read the English line
        for line in (vi, en):
            self.assertNotRegex(line, r"\d{1,2}/\d{1,2}|\bngày\s+\d")   # no opening date
            self.assertNotRegex(line.lower(), r"số điện thoại|phone")


# --- bot door -----------------------------------------------------------------------------------------------------

def fake_update(uid, text="/start", lang="vi", chat_type="private", callback=False):
    user = SimpleNamespace(id=uid, language_code=lang, is_bot=False)
    chat = SimpleNamespace(id=uid, type=chat_type)
    if callback:
        query = SimpleNamespace(data="rb:x", answer=AsyncMock(), message=None)
        return SimpleNamespace(effective_user=user, effective_chat=chat, message=None, edited_message=None,
                               callback_query=query)
    msg = SimpleNamespace(text=text, chat=chat, reply_text=AsyncMock())
    return SimpleNamespace(effective_user=user, effective_chat=chat, message=msg, edited_message=None,
                           callback_query=None)


def fake_context(status="left"):
    bot = SimpleNamespace(get_chat_member=AsyncMock(return_value=SimpleNamespace(status=status)),
                          send_message=AsyncMock())
    return SimpleNamespace(bot=bot, args=[])


class BotDoor(Base):
    MODE = "1"

    def run_gate(self, update, ctx=None):
        return asyncio.run(renter_gate.bot_gate(update, ctx or fake_context()))

    def test_start_without_link_blocked_with_vi_text(self):
        update = fake_update(R, "/start", lang="vi")
        with self.assertRaises(ApplicationHandlerStop):
            self.run_gate(update)
        update.message.reply_text.assert_awaited_once()
        self.assertEqual(update.message.reply_text.await_args.args[0], renter_text.rentergate_text("vi"))

    def test_start_without_link_blocked_with_en_text(self):
        update = fake_update(R, "/start", lang="en")
        with self.assertRaises(ApplicationHandlerStop):
            self.run_gate(update)
        self.assertEqual(update.message.reply_text.await_args.args[0], renter_text.rentergate_text("en"))

    def test_start_with_broker_link_passes_then_text_passes(self):
        arg = self.handoff()
        self.assertIsNone(self.run_gate(fake_update(R, "/start " + arg)))
        self.assertIsNone(self.run_gate(fake_update(R, "2PN Sơn Trà 10tr")))
        self.assertIsNone(self.run_gate(fake_update(R, callback=True)))

    def test_start_with_bot_suffix_and_page_link(self):
        arg = self.page()
        self.assertIsNone(self.run_gate(fake_update(R, "/start@truenest_sale_bot " + arg)))

    def test_text_blocked_answers_once_per_gap(self):
        first, second = fake_update(R, "hello"), fake_update(R, "hello again")
        with self.assertRaises(ApplicationHandlerStop):
            self.run_gate(first)
        with self.assertRaises(ApplicationHandlerStop):
            self.run_gate(second)
        first.message.reply_text.assert_awaited_once()
        second.message.reply_text.assert_not_awaited()
        third = fake_update(R, "/start")                      # lượt 2: /start too, once per 60 s
        with self.assertRaises(ApplicationHandlerStop):
            self.run_gate(third)
        third.message.reply_text.assert_not_awaited()
        self.now[0] += renter_gate.NOTICE_GAP + 1
        fourth = fake_update(R, "/start")
        with self.assertRaises(ApplicationHandlerStop):
            self.run_gate(fourth)
        fourth.message.reply_text.assert_awaited_once()

    def test_start_flood_answers_once_per_minute(self):
        replies = 0
        for _ in range(10):
            update = fake_update(R, "/start")
            with self.assertRaises(ApplicationHandlerStop):
                self.run_gate(update)
            replies += update.message.reply_text.await_count
        self.assertEqual(replies, 1)

    def test_photo_location_and_edited_message_blocked(self):
        user = SimpleNamespace(id=R, language_code="vi", is_bot=False)
        chat = SimpleNamespace(id=R, type="private")
        photo = SimpleNamespace(text=None, photo=[object()], chat=chat, reply_text=AsyncMock())
        loc = SimpleNamespace(text=None, location=object(), chat=chat, reply_text=AsyncMock())
        edited = SimpleNamespace(text="sửa", chat=chat, reply_text=AsyncMock())
        for kind, upd in (("photo", SimpleNamespace(effective_user=user, effective_chat=chat, message=photo,
                                                     edited_message=None, callback_query=None)),
                          ("location", SimpleNamespace(effective_user=user, effective_chat=chat, message=loc,
                                                        edited_message=None, callback_query=None)),
                          ("edited", SimpleNamespace(effective_user=user, effective_chat=chat, message=None,
                                                      edited_message=edited, callback_query=None))):
            with self.subTest(kind=kind), self.assertRaises(ApplicationHandlerStop):
                self.run_gate(upd)
        photo.reply_text.assert_awaited_once()          # the first one answers, the next two stay quiet (60 s)

    def test_old_button_by_allowed_renter_passes(self):
        self.request()
        update = fake_update(R, callback=True)
        self.assertIsNone(self.run_gate(update))
        update.callback_query.answer.assert_not_awaited()   # the renter handler answers it, not the gate

    def test_switch_mode_3_to_1(self):
        with patch.dict(os.environ, {"RENTERGATE_MODE": "3"}):
            self.assertIsNone(self.run_gate(fake_update(R, "/start")))
        with self.assertRaises(ApplicationHandlerStop):             # back to 1: open-mode visit is not remembered
            self.run_gate(fake_update(R, "/start"))

    def test_mode_2_no_group_warns_ops_once(self):
        with patch.dict(os.environ, {"RENTERGATE_MODE": "2", "RENTERGATE_CHAT_ID": ""}), \
                patch("tgkit.admin_notify.send_ops_sync") as ops, \
                patch.object(renter_gate.threading, "Thread",
                             lambda target, **kw: SimpleNamespace(start=target)):
            for uid in (R, R + 1, R + 2):
                self.assertFalse(renter_gate.allowed(uid, fetch=member("member")))
        ops.assert_called_once()
        self.assertEqual(ops.call_args.args[0], renter_text.RENTERGATE_OPS_NO_GROUP)

    def test_callback_blocked_shows_alert(self):
        update = fake_update(R, callback=True, lang="en")       # the English line fits a callback alert (<= 200)
        with self.assertRaises(ApplicationHandlerStop):
            self.run_gate(update)
        update.callback_query.answer.assert_awaited_once()
        self.assertTrue(update.callback_query.answer.await_args.kwargs.get("show_alert"))
        self.assertEqual(update.callback_query.answer.await_args.args[0], renter_text.rentergate_text("en"))

    def test_callback_long_line_sent_whole(self):
        # RENTWAIT 13/12: the Vietnamese line (226 chars) is over the 200-char alert; it is sent whole as a message
        update, ctx = fake_update(R + 7, callback=True, lang="vi"), fake_context()
        with self.assertRaises(ApplicationHandlerStop):
            self.run_gate(update, ctx)
        self.assertFalse(update.callback_query.answer.await_args.kwargs.get("show_alert"))
        ctx.bot.send_message.assert_awaited_once()
        self.assertEqual(ctx.bot.send_message.await_args.kwargs["text"], renter_text.rentergate_text("vi"))

    def test_admin_passes(self):
        self.assertIsNone(self.run_gate(fake_update(ADMIN, "/start")))

    def test_renter_with_open_request_passes(self):
        self.request()
        self.assertIsNone(self.run_gate(fake_update(R, "/my")))

    def test_group_chat_left_to_group_guard(self):
        self.assertIsNone(self.run_gate(fake_update(R, "hello", chat_type="group")))

    def test_mode_2_member_via_bot(self):
        with patch.dict(os.environ, {"RENTERGATE_MODE": "2"}):
            self.assertIsNone(self.run_gate(fake_update(R, "/start"), fake_context("member")))
            update = fake_update(R + 1, "/start")
            with self.assertRaises(ApplicationHandlerStop):
                self.run_gate(update, fake_context("left"))

    def test_mode_3_open(self):
        with patch.dict(os.environ, {"RENTERGATE_MODE": "3"}):
            self.assertIsNone(self.run_gate(fake_update(R, "/start")))

    def test_installed_before_every_renter_handler(self):
        from renter import feat_renter
        app = feat_renter.build_application("123456:TEST_TOKEN_for_rentergate")
        groups = sorted(app.handlers)
        gate_groups = [g for g in groups for h in app.handlers[g]
                       if getattr(h, "callback", None) is renter_gate.bot_gate]
        self.assertEqual(gate_groups, [renter_gate.GATE_GROUP])
        self.assertLess(renter_gate.GATE_GROUP, 0)
        later = [g for g in groups if g > renter_gate.GATE_GROUP]
        self.assertIn(0, later)                                       # /start, text, callbacks run after


# --- mini app door ------------------------------------------------------------------------------------------------

RENTER_TOKEN = "222222:RENTER_TEST_TOKEN"
BROKER_TOKEN = "111111:BROKER_TEST_TOKEN"


def signed(uid, token=RENTER_TOKEN):
    fields = {"auth_date": str(int(time.time())), "user": json.dumps({"id": uid, "first_name": "R"}),
              "query_id": "q"}
    check = "\n".join(f"{k}={v}" for k, v in sorted(fields.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    fields["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return urllib.parse.urlencode(fields)


class MiniAppDoor(Base):
    MODE = "1"

    def setUp(self):
        super().setUp()
        import server
        self._p = [patch.object(server, "RENTER_BOT_TOKEN", RENTER_TOKEN),
                   patch.object(server, "BOT_TOKEN", BROKER_TOKEN)]
        for p in self._p:
            p.start()
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        for p in reversed(self._p):
            p.stop()
        super().tearDown()

    def get(self, path, uid):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            conn.request("GET", path, headers={"X-Telegram-Init-Data": signed(uid)})
            r = conn.getresponse()
            raw = r.read().decode("utf-8") or "{}"
            try:
                return r.status, json.loads(raw)
            except ValueError:
                return r.status, {}
        finally:
            conn.close()

    def test_stranger_gets_renter_closed(self):
        status, body = self.get("/api/renter/profile", R)
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "renter_closed")
        self.assertEqual(body["error_vi"], renter_text.rentergate_text("vi"))
        self.assertEqual(body["error_en"], renter_text.rentergate_text("en"))

    def test_renter_with_open_request_passes(self):
        self.request()
        status, _body = self.get("/api/renter/profile", R)
        self.assertNotEqual(status, 403)

    def test_admin_passes(self):
        status, _body = self.get("/api/renter/profile", ADMIN)
        self.assertNotEqual(status, 403)

    def test_mode_3_open(self):
        with patch.dict(os.environ, {"RENTERGATE_MODE": "3"}):
            status, _body = self.get("/api/renter/profile", R)
        self.assertNotEqual(status, 403)

    def test_mode_2_member_and_outsider(self):
        from core import group_gate
        with patch.dict(os.environ, {"RENTERGATE_MODE": "2", "RENTER_BOT_TOKEN": RENTER_TOKEN}), \
                patch.object(group_gate, "_fetch_http", lambda chat, uid, token=None:
                             ("member", None) if uid == R else ("left", None)):
            status, _body = self.get("/api/renter/profile", R)
            self.assertNotEqual(status, 403)
            status, body = self.get("/api/renter/profile", R + 1)
            self.assertEqual((status, body.get("error")), (403, "renter_closed"))

    def test_public_renter_texts_not_gated(self):
        status, _body = self.get("/api/renter/texts/vi", R)
        self.assertEqual(status, 200)


class TestAccountsEveryMode(Base):
    """Khanh 05/12: the UNLIMITED_TELEGRAM_IDS test accounts and the admin open the renter bot with no link and are
    never blocked, in all three modes, at every renter door. An id outside the list is blocked (modes 1 and 2)."""
    MODE = "1"

    def test_listed_ids_pass_every_door_every_mode(self):
        for mode in ("1", "2", "3"):
            for uid in (TESTER, ADMIN):
                with self.subTest(mode=mode, uid=uid), patch.dict(os.environ, {"RENTERGATE_MODE": mode}):
                    renter_gate.reset_state()
                    self.assertTrue(renter_gate.allowed(uid, fetch=member("left")))
                    for update in (fake_update(uid, "/start"), fake_update(uid, "hello"),
                                   fake_update(uid, callback=True)):
                        self.assertIsNone(asyncio.run(renter_gate.bot_gate(update, fake_context("left"))))

    def test_list_is_read_live_not_hard_coded(self):
        other = 842777
        self.assertFalse(renter_gate.allowed(other))
        with patch.object(config, "UNLIMITED_TELEGRAM_IDS", frozenset({other})):
            self.assertTrue(renter_gate.allowed(other))
        self.assertFalse(renter_gate.allowed(TESTER + 1000))

    def test_outsider_blocked_in_modes_1_and_2(self):
        for mode in ("1", "2"):
            with self.subTest(mode=mode), patch.dict(os.environ, {"RENTERGATE_MODE": mode}):
                renter_gate.reset_state()
                update = fake_update(R, "/start")
                with self.assertRaises(ApplicationHandlerStop):
                    asyncio.run(renter_gate.bot_gate(update, fake_context("left")))


class TestAccountsMiniApp(MiniAppDoor):
    def test_test_account_passes_mini_app_every_mode(self):
        for mode in ("1", "2", "3"):
            with self.subTest(mode=mode), patch.dict(os.environ, {"RENTERGATE_MODE": mode}):
                status, _body = self.get("/api/renter/profile", TESTER)
                self.assertNotEqual(status, 403)
        status, body = self.get("/api/renter/profile", R)
        self.assertEqual((status, body.get("error")), (403, "renter_closed"))


# --- public pages and settings ------------------------------------------------------------------------------------

class PublicAndSettings(Base):
    MODE = "1"

    def test_broker_page_links_to_renter_bot_with_page_marker(self):
        from webapp import broker_page
        with patch.dict(os.environ, {"RENTER_BOT_USERNAME": "sale_bot"}):
            self.assertEqual(broker_page._renter_href("anhba"), "https://t.me/sale_bot?start=mb_anhba")
            self.assertEqual(broker_page._renter_href(), "https://t.me/sale_bot")

    def test_share_and_broker_pages_never_call_the_gate(self):
        for rel in ("webapp/share.py", "webapp/broker_page.py", "webapp/kho_public.py"):
            src = (ROOT / rel).read_text(encoding="utf-8")
            self.assertNotIn("renter_gate", src, rel)

    def test_admin_help_lists_kho_as_never_gated(self):
        from db import settings as s
        self.assertIn("/kho", s.REGISTRY["RENTERGATE_MODE"].help_vi)

    def test_admin_save_checks_group_id(self):
        from db import settings as s
        with patch.dict(os.environ, {"RENTERGATE_CHAT_ID": "", "RENTERGATE_MODE": "1"}):
            with self.assertRaises(s.SettingError) as err:
                s.set("RENTERGATE_MODE", 2, ADMIN)                       # mode 2 with no group id
            self.assertEqual(err.exception.code, "bad_group_id")
            self.assertIn("số âm", err.exception.text_vi)
            for bad in ("abc", "12345", "-"):
                with self.assertRaises(s.SettingError):
                    s.set("RENTERGATE_CHAT_ID", bad, ADMIN)
            s.set("RENTERGATE_CHAT_ID", str(GROUP), ADMIN)
            s.set("RENTERGATE_MODE", 2, ADMIN)
            self.assertEqual(s.get("RENTERGATE_MODE"), 2)
            with self.assertRaises(s.SettingError):
                s.set("RENTERGATE_CHAT_ID", "", ADMIN)                   # cannot empty it while mode 2
            s.set("RENTERGATE_MODE", 1, ADMIN)
            s.set("RENTERGATE_CHAT_ID", "", ADMIN)

    def test_admin_api_returns_the_group_error(self):
        from webapp import api_admin
        with patch.dict(os.environ, {"RENTERGATE_CHAT_ID": ""}), \
                patch.object(api_admin, "_is_admin", lambda uid: True):
            body, status = api_admin.put_setting_api(ADMIN, {"key": "RENTERGATE_MODE", "value": 2}, True)
        self.assertEqual((status, body["error"]), (400, "bad_group_id"))
        self.assertIn("số âm", body["error_vi"])


class MiniApp403Screen(unittest.TestCase):
    """The renter mini app shows the approved line on 403 renter_closed (no DOM in api2.js; the router opens the
    v3 screen /me/closed, which takes the text from the server body)."""
    def src(self, rel):
        return (ROOT / rel).read_text(encoding="utf-8")

    def test_api_hook(self):
        api = self.src("webapp/static/v2/api2.js")
        self.assertIn("code === 'renter_closed'", api)
        self.assertIn("onRenterClosed(e)", api)

    def test_router_sends_every_renter_screen_to_closed(self):
        router = self.src("webapp/static/v2/router.js")
        self.assertRegex(router, r"if \(renterPath && root\.TrueNestAPI\) \{[^}]*onRenterClosed")
        self.assertIn("App.replace('/me/closed')", router)

    def test_closed_screen_uses_server_text_only(self):
        me = self.src("webapp/static/v3/pages-r3-me.js")
        block = me[me.index("App.route('/me/closed'"):]
        self.assertIn("d.error_vi", block)
        self.assertIn("d.error_en", block)
        self.assertNotIn("TrueNest đang", block)        # no copy of the sentence in the page
        self.assertIn("e.code === 'renter_closed'", block)
        self.assertIn("App.replace('/me')", block)      # allowed again -> back to the hub (four states there)

    def test_every_renter_page_calls_through_api2(self):
        """All renter screens call /api/renter/* through TrueNestAPI, so the one hook covers them."""
        import re
        for rel in ("webapp/static/v3/pages-r3-me.js", "webapp/static/v3/pages-r3-offers.js",
                    "webapp/static/v3/pages-r3-request.js", "webapp/static/v3/pages-r3-booked.js",
                    "webapp/static/v3/pages-r3-debrief.js", "webapp/static/v3/pages-schedule3.js"):
            self.assertIsNone(re.search(r"\bfetch\(", self.src(rel)), rel)

    def test_settings_registered_under_renter(self):
        from db import settings as s
        self.assertEqual(s.REGISTRY["RENTERGATE_MODE"].default, 1)
        self.assertEqual((s.REGISTRY["RENTERGATE_MODE"].min, s.REGISTRY["RENTERGATE_MODE"].max), (1, 3))
        self.assertEqual(s.REGISTRY["RENTERGATE_CHAT_ID"].default, "")
        for key in ("RENTERGATE_MODE", "RENTERGATE_CHAT_ID"):
            self.assertEqual(s.REGISTRY[key].group, "renter")
            self.assertEqual(s.MENU_OF[key], "renter")


if __name__ == "__main__":
    unittest.main()
