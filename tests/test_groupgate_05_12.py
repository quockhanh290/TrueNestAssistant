"""GROUPGATE (Khanh 05/12): only members of one Telegram test group use the broker bot + mini app.

getChatMember is always faked (no network). Each test switches the gate on through the environment
(conftest switches it off for the rest of the suite).
Run: python -m pytest tests/test_groupgate_05_12.py -q --timeout=120
"""
import asyncio
import http.client
import json
import os
import pathlib
import shutil
import sqlite3
import sys
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webapp"))

import test_flows  # noqa: E402,F401  (sets BOT_DB_PATH, imports bot)

from telegram.ext import ApplicationHandlerStop  # noqa: E402

from core import config, group_gate  # noqa: E402
import db  # noqa: E402

A = 731001          # an ordinary broker
ADMIN = 731099
TESTER = 731098
GROUP = -1005734673709
LINK = "https://t.me/+examplelink"


def member(status="member", is_member=None):
    return lambda chat, uid: (status, is_member)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_gg_")
        self.path = os.path.join(self.tmp, "t.db")
        self._patches = [
            patch.object(config, "DB_PATH", self.path),
            patch.dict(os.environ, {"GROUPGATE_ENABLED": "1", "GROUPGATE_CHAT_ID": str(GROUP),
                                    "GROUPGATE_INVITE_LINK": LINK}),
            patch.object(config, "ADMIN_TELEGRAM_ID", ADMIN),
            patch.object(config, "UNLIMITED_TELEGRAM_IDS", frozenset({ADMIN, TESTER})),
        ]
        for p in self._patches:
            p.start()
        db.init_db()
        group_gate.reset_state()
        self.now = [1_800_000_000.0]
        self._clock = patch.object(group_gate, "_clock", lambda: self.now[0])
        self._clock.start()

    def tearDown(self):
        self._clock.stop()
        for p in reversed(self._patches):
            p.stop()
        group_gate.reset_state()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def listings(self, uid):
        c = db.connect()
        try:
            return c.execute("SELECT COUNT(*) FROM tg_listings WHERE broker_id = ?", (uid,)).fetchone()[0]
        finally:
            c.close()


def fake_update(uid, text="2PN Sơn Trà 10tr", chat_type="private", lang="vi"):
    user = SimpleNamespace(id=uid, language_code=lang, is_bot=False)
    msg = SimpleNamespace(text=text, caption=None, chat=SimpleNamespace(id=uid, type=chat_type),
                          reply_text=AsyncMock())
    return SimpleNamespace(message=msg, edited_message=None, callback_query=None, inline_query=None,
                           chosen_inline_result=None, effective_user=user, effective_message=msg,
                           api_kwargs={})


def fake_context(status="member", exc=None):
    bot = MagicMock()
    if exc is not None:
        bot.get_chat_member = AsyncMock(side_effect=exc)
    else:
        bot.get_chat_member = AsyncMock(return_value=SimpleNamespace(status=status, is_member=None))
    bot.send_message = AsyncMock()
    return SimpleNamespace(bot=bot)


class Rule(Base):
    def test_member_statuses(self):
        self.assertTrue(group_gate.member_ok("creator"))
        self.assertTrue(group_gate.member_ok("administrator"))
        self.assertTrue(group_gate.member_ok("member"))
        self.assertTrue(group_gate.member_ok("restricted", True))
        for s in ("restricted", "left", "kicked", None):
            self.assertFalse(group_gate.member_ok(s, False))

    def test_in_group_passes(self):
        self.assertTrue(group_gate.allowed(A, fetch=member("member")))

    def test_not_found_blocks(self):
        def gone(chat, uid):
            raise group_gate.NotMember("Bad Request: user not found")
        self.assertFalse(group_gate.allowed(A, fetch=gone))

    def test_leave_blocks_after_cache_data_kept_then_rejoin(self):
        db.get_or_create_broker(A, "a", "A")
        db.create_listing(A, raw_text="2PN", status="submitted",
                          parsed={"price_vnd": 10_000_000, "bedrooms": 2},
                          photo_file_ids=["p"])
        self.assertTrue(group_gate.allowed(A, fetch=member("member")))
        self.now[0] += 300   # left the group 5 minutes later: still inside the 10-minute cache
        self.assertTrue(group_gate.allowed(A, fetch=member("left")))
        self.now[0] += 301   # cache expired
        self.assertFalse(group_gate.allowed(A, fetch=member("left")))
        self.assertFalse(group_gate.allowed(A, fetch=member("kicked")))
        self.assertEqual(self.listings(A), 1)            # data untouched
        self.now[0] += group_gate.NEGATIVE_TTL + 1        # joined again
        self.assertTrue(group_gate.allowed(A, fetch=member("member")))
        self.assertEqual(self.listings(A), 1)

    def test_clear_cache(self):
        self.assertTrue(group_gate.allowed(A, fetch=member("member")))
        group_gate.clear_cache(A)
        self.assertFalse(group_gate.allowed(A, fetch=member("left")))

    def test_on_without_group_id_blocks_and_tells_ops_once(self):
        with patch.dict(os.environ, {"GROUPGATE_CHAT_ID": ""}), \
                patch("tgkit.admin_notify.send_ops_sync") as ops, \
                patch.object(group_gate.threading, "Thread",
                             lambda target, **kw: SimpleNamespace(start=target)):
            fetch = MagicMock()
            self.assertFalse(group_gate.allowed(A, fetch=fetch))
            self.assertFalse(group_gate.allowed(A + 1, fetch=fetch))
            fetch.assert_not_called()
            self.assertEqual(ops.call_count, 1)
            self.assertTrue(group_gate.allowed(ADMIN, fetch=fetch))

    def test_switch_off_is_like_before(self):
        with patch.dict(os.environ, {"GROUPGATE_ENABLED": "0", "GROUPGATE_CHAT_ID": ""}):
            fetch = MagicMock()
            self.assertTrue(group_gate.allowed(A, fetch=fetch))
            fetch.assert_not_called()

    def test_admin_and_test_accounts_always_pass(self):
        fetch = MagicMock(return_value=("left", None))
        self.assertTrue(group_gate.allowed(ADMIN, fetch=fetch))
        self.assertTrue(group_gate.allowed(TESTER, fetch=fetch))
        fetch.assert_not_called()

    def test_telegram_error_grace_24h(self):
        def boom(chat, uid):
            raise RuntimeError("timeout")
        self.assertFalse(group_gate.allowed(A, fetch=boom))          # never confirmed -> blocked
        self.assertTrue(group_gate.allowed(A + 1, fetch=member("member")))
        self.now[0] += 3600
        self.assertTrue(group_gate.allowed(A + 1, fetch=boom))       # confirmed 1 h ago -> passes
        self.now[0] += 24 * 3600
        self.assertFalse(group_gate.allowed(A + 1, fetch=boom))      # confirmed > 24 h ago -> blocked

    def test_async_error_grace(self):
        ctx = fake_context("member")
        self.assertTrue(asyncio.run(group_gate.allowed_async(A, ctx.bot)))
        self.now[0] += 700
        ctx = fake_context(exc=RuntimeError("network"))
        self.assertTrue(asyncio.run(group_gate.allowed_async(A, ctx.bot)))
        ctx = fake_context(exc=RuntimeError("network"))
        self.assertFalse(asyncio.run(group_gate.allowed_async(A + 5, ctx.bot)))


class BotDoor(Base):
    def test_not_member_gets_refusal_and_nothing_runs(self):
        update, ctx = fake_update(A), fake_context("left")
        with self.assertRaises(ApplicationHandlerStop):
            asyncio.run(group_gate.bot_gate(update, ctx))
        call = ctx.bot.send_message.call_args          # REMINDGATE2-FIX: through the bot, not Message.reply_text
        update.message.reply_text.assert_not_called()
        self.assertEqual(call.kwargs["chat_id"], A)
        text = call.kwargs["text"]
        self.assertNotIn(LINK, text)                         # lượt 2: link only on the button
        self.assertEqual(text.count("\n"), 0)                # one short line
        button = call.kwargs["reply_markup"].inline_keyboard[0][0]
        self.assertEqual(button.text, "Tham gia nhóm thử nghiệm")
        self.assertEqual(button.url, LINK)
        self.assertEqual(self.listings(A), 0)

    def test_no_link_short_text_no_button(self):
        with patch.dict(os.environ, {"GROUPGATE_INVITE_LINK": ""}):
            update, ctx = fake_update(A), fake_context("left")
            with self.assertRaises(ApplicationHandlerStop):
                asyncio.run(group_gate.bot_gate(update, ctx))
        call = ctx.bot.send_message.call_args
        self.assertIn("Liên hệ TrueNest", call.kwargs["text"])
        self.assertIsNone(call.kwargs["reply_markup"])

    def test_bridge_refusal_carries_button(self):
        ctx = fake_context("left")
        self.assertTrue(asyncio.run(group_gate.send_refusal(ctx.bot, A)))
        kw = ctx.bot.send_message.call_args.kwargs
        self.assertNotIn(LINK, kw["text"])
        self.assertEqual(kw["reply_markup"].inline_keyboard[0][0].url, LINK)

    def test_member_passes_through(self):
        update, ctx = fake_update(A), fake_context("member")
        self.assertIsNone(asyncio.run(group_gate.bot_gate(update, ctx)))
        update.message.reply_text.assert_not_called()
        ctx.bot.send_message.assert_not_called()

    def test_refusal_once_per_ten_minutes(self):
        ctx = fake_context("left")
        first, second = fake_update(A), fake_update(A)
        for u in (first, second):
            with self.assertRaises(ApplicationHandlerStop):
                asyncio.run(group_gate.bot_gate(u, ctx))
        self.assertEqual(ctx.bot.send_message.call_count, 1)          # first only
        self.now[0] += group_gate.NOTICE_GAP + 1
        third = fake_update(A)
        with self.assertRaises(ApplicationHandlerStop):
            asyncio.run(group_gate.bot_gate(third, ctx))
        self.assertEqual(ctx.bot.send_message.call_count, 2)

    def test_group_post_refusal_goes_private(self):
        update, ctx = fake_update(A, chat_type="supergroup"), fake_context("left")
        with self.assertRaises(ApplicationHandlerStop):
            asyncio.run(group_gate.bot_gate(update, ctx))
        update.message.reply_text.assert_not_called()
        self.assertEqual(ctx.bot.send_message.call_args.kwargs["chat_id"], A)

    def test_callback_and_inline_are_refused(self):
        ctx = fake_context("left")
        user = SimpleNamespace(id=A, language_code="vi")
        q = SimpleNamespace(answer=AsyncMock())
        upd = SimpleNamespace(message=None, edited_message=None, callback_query=q, inline_query=None,
                              chosen_inline_result=None, effective_user=user, api_kwargs={})
        with self.assertRaises(ApplicationHandlerStop):
            asyncio.run(group_gate.bot_gate(upd, ctx))
        q.answer.assert_awaited()
        iq = SimpleNamespace(answer=AsyncMock())
        upd = SimpleNamespace(message=None, edited_message=None, callback_query=None, inline_query=iq,
                              chosen_inline_result=None, effective_user=user, api_kwargs={})
        with self.assertRaises(ApplicationHandlerStop):
            asyncio.run(group_gate.bot_gate(upd, ctx))
        self.assertEqual(iq.answer.call_args.args[0], [])

    def test_admin_passes_bot_door(self):
        update, ctx = fake_update(ADMIN), fake_context("left")
        self.assertIsNone(asyncio.run(group_gate.bot_gate(update, ctx)))
        ctx.bot.get_chat_member.assert_not_called()

    def test_gate_runs_before_every_other_handler(self):
        import bot
        from telegram.ext import ApplicationBuilder
        app = ApplicationBuilder().token("123:abc").build()
        bot.install_group_gate(app)
        bot.install_flood_gate(app)
        bot.install_early_handlers(app)
        bot.install_consent_gate(app)
        first = min(app.handlers)
        self.assertEqual(first, group_gate.GATE_GROUP)
        self.assertIs(app.handlers[first][0].callback, group_gate.bot_gate)
        self.assertEqual(len(app.handlers[first]), 1)   # never shadows guest mode (-6)


class BridgeDoor(Base):
    def test_zalo_post_from_outsider_is_not_taken(self):
        from intake import feat_bridge
        db.get_or_create_broker(A, "a", "A")
        ctx = fake_context("left")
        asyncio.run(feat_bridge.handle_bridge_forward(ctx, {"broker_id": A, "source": "zalo",
                                                            "text": "Cho thuê 2PN Sơn Trà 10tr"}))
        self.assertEqual(self.listings(A), 0)
        self.assertEqual(ctx.bot.send_message.call_count, 1)
        self.assertEqual(ctx.bot.send_message.call_args.kwargs["chat_id"], A)

    def test_bridge_answer_from_outsider_dropped(self):
        from intake import feat_bridge
        ctx = fake_context("left")
        ctx.application = MagicMock()
        asyncio.run(feat_bridge.handle_bridge_answer(ctx, {"broker_id": A, "channel": "whatsapp",
                                                           "kind": "text", "text": "1"}))
        ctx.application.update_queue.put.assert_not_called()


class GateGroupNotIntake(Base):
    def test_relay_ignores_gate_group(self):
        from core import group_intake
        msg = SimpleNamespace(chat=SimpleNamespace(id=GROUP, type="supergroup"), text="Cho thuê 2PN 10tr")
        update = SimpleNamespace(message=msg, effective_user=SimpleNamespace(id=A))
        on_text = AsyncMock()
        self.assertFalse(asyncio.run(group_intake.relay(update, MagicMock(), on_text=on_text,
                                                        on_photo=AsyncMock())))
        on_text.assert_not_called()

    def test_added_to_gate_group_no_dm_no_leave(self):
        from core import group_intake
        change = SimpleNamespace(chat=SimpleNamespace(id=GROUP, type="supergroup", title="TrueNest"),
                                 old_chat_member=SimpleNamespace(status="left"),
                                 new_chat_member=SimpleNamespace(status="administrator"),
                                 from_user=SimpleNamespace(id=A, is_bot=False))
        ctx = fake_context()
        ctx.bot.leave_chat = AsyncMock()
        asyncio.run(group_intake.on_my_chat_member(SimpleNamespace(my_chat_member=change), ctx))
        ctx.bot.send_message.assert_not_called()
        ctx.bot.leave_chat.assert_not_called()


class MiniAppDoor(Base):
    def setUp(self):
        super().setUp()
        import server
        self.server = server
        self._dev = patch.object(server, "DEV_MODE", True)
        self._dev.start()
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.port = self.srv.server_address[1]
        threading.Thread(target=self.srv.serve_forever, daemon=True).start()
        db.get_or_create_broker(A, "a", "A")

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self._dev.stop()
        super().tearDown()

    def get(self, path, broker):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            conn.request("GET", f"{path}?demo=1&broker_id={broker}")
            r = conn.getresponse()
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
        finally:
            conn.close()

    def test_outsider_gets_group_required(self):
        with patch.object(group_gate, "_fetch_http", member("left")):
            status, body = self.get("/api/listings", A)
        self.assertEqual(status, 403)
        self.assertEqual(body["error"], "group_required")
        self.assertEqual(body["invite_link"], LINK)
        self.assertNotIn("bạn", body["error_vi"])

    def test_member_gets_data(self):
        with patch.object(group_gate, "_fetch_http", member("member")):
            status, _body = self.get("/api/listings", A)
        self.assertEqual(status, 200)

    def test_switch_off_like_before(self):
        with patch.dict(os.environ, {"GROUPGATE_ENABLED": "0"}), \
                patch.object(group_gate, "_fetch_http", MagicMock(side_effect=AssertionError("no call"))):
            status, _body = self.get("/api/listings", A)
        self.assertEqual(status, 200)


class LandingConfig(MiniAppDoor):
    """/api/public/config: the switch and the invite link only (never the group id), CORS like landingprice."""

    def public(self, origin="https://truenest.vn"):
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            conn.request("GET", "/api/public/config", headers={"Origin": origin})
            r = conn.getresponse()
            raw = r.read().decode("utf-8")
            return r.status, json.loads(raw), raw, dict(r.getheaders())
        finally:
            conn.close()

    def test_on_returns_switch_and_link_not_group_id(self):
        status, body, raw, headers = self.public()
        self.assertEqual(status, 200)
        self.assertEqual(body, {"groupgate": True, "invite_link": LINK})
        self.assertNotIn(str(GROUP), raw)
        self.assertNotIn(str(GROUP)[4:], raw)          # not even the id without -100
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "https://truenest.vn")
        self.assertIn("max-age=300", headers.get("Cache-Control", ""))

    def test_off_returns_off(self):
        with patch.dict(os.environ, {"GROUPGATE_ENABLED": "0"}):
            status, body, _raw, _h = self.public()
        self.assertEqual(body, {"groupgate": False, "invite_link": ""})

    def test_other_origin_gets_no_cors(self):
        _s, _b, _raw, headers = self.public(origin="https://evil.example")
        self.assertNotIn("Access-Control-Allow-Origin", headers)


class LandingStatic(unittest.TestCase):
    WEB = ROOT / "ui" / "mock-landing-2026-11-29" / "v8" / "web"
    PAGES = ("index.html", "TrueNest-hoi-dap.html", "TrueNest-dieu-khoan.html")
    BOT = "https://t.me/truenest_assistant_stagingbot"

    def test_static_default_points_every_bot_link_to_the_bottom_block(self):
        import re
        from account import groupgate_text as gt
        counts = {}
        for name in self.PAGES:
            html = (self.WEB / name).read_text(encoding="utf-8")
            self.assertNotIn('href="%s"' % self.BOT, html, name)     # gate on by default: no link opens the bot
            links = re.findall(r'<a [^>]*data-bot="([^"]+)"[^>]*>', html)
            hrefs = re.findall(r'<a [^>]*href="([^"]+)"[^>]*data-bot=', html)
            counts[name] = len(links)
            self.assertTrue(all(u == self.BOT for u in links), name)
            self.assertTrue(all(h == "#mg-tham-gia" for h in hrefs) and len(hrefs) == len(links), name)
            self.assertEqual(html.count('id="mg-tham-gia"'), 1, name)
            self.assertEqual(html.count("data-gg-join"), 1, name)              # ONE join button
            for key in ("LANDING_TEXT", "LANDING_NO_LINK", "JOIN_BUTTON"):
                for lang in ("vi", "en"):
                    self.assertIn(gt.TEXTS[key][lang], html, (name, key, lang))
            self.assertIn('<script src="gate.js" defer></script>', html, name)
            self.assertNotIn(str(GROUP), html)
        self.assertEqual(counts, {"index.html": 4, "TrueNest-hoi-dap.html": 3, "TrueNest-dieu-khoan.html": 2})

    def test_gate_js_reads_config_and_restores_bot_when_off(self):
        js = (self.WEB / "gate.js").read_text(encoding="utf-8")
        self.assertIn("/api/public/config", js)
        self.assertIn("API_BASE = 'https://staging.truenest.vn'", js)
        self.assertIn("d.groupgate === false", js)
        self.assertIn("data-bot", js)
        self.assertIn("credentials: 'omit'", js)

    def test_gate_js_behaviour_in_node(self):
        """Run gate.js against a tiny fake DOM: on -> join button gets the link; off -> links open the bot."""
        import shutil as _sh
        import subprocess
        node = _sh.which("node")
        if not node:
            self.skipTest("node not installed")
        harness = r"""
const fs = require('fs'); const src = fs.readFileSync(process.argv[2], 'utf8');
function el(attrs){ return { attrs: Object.assign({}, attrs), hidden: !!attrs.hidden,
  getAttribute(k){ return this.attrs[k]; }, setAttribute(k, v){ this.attrs[k] = v; } }; }
async function run(answer){
  const links = [el({href:'#mg-tham-gia','data-bot':'https://t.me/truenest_assistant_stagingbot'}), el({href:'#mg-tham-gia','data-bot':'https://t.me/truenest_assistant_stagingbot'})];
  const join = el({href:'#mg-tham-gia', hidden:true}); const nolink = el({});
  const block = Object.assign(el({}), { querySelector(s){ return s === '[data-gg-join]' ? join : nolink; } });
  global.window = { fetch: true, AbortController: undefined };
  global.document = { getElementById(){ return block; }, querySelectorAll(){ return links; } };
  global.fetch = () => Promise.resolve(answer === 'error' ? Promise.reject(new Error('x')) : { ok: true, json: () => answer });
  global.setTimeout = () => 0; global.clearTimeout = () => {};
  eval(src); await new Promise(r => setImmediate(r)); await new Promise(r => setImmediate(r));
  return { links: links.map(l => l.attrs.href), join: join.attrs.href, joinHidden: join.hidden, blockHidden: block.hidden, nolinkHidden: nolink.hidden };
}
(async () => {
  const out = {};
  out.on = await run({groupgate: true, invite_link: 'https://t.me/+abcDEF_12'});
  out.off = await run({groupgate: false, invite_link: ''});
  out.err = await run('error');
  out.bad = await run({groupgate: true, invite_link: 'javascript:alert(1)'});
  console.log(JSON.stringify(out));
})();
"""
        hfile = pathlib.Path(tempfile.mkdtemp(prefix="tn_ggjs_")) / "h.js"
        hfile.write_text(harness, encoding="utf-8")
        res = subprocess.run([node, str(hfile), str(self.WEB / "gate.js")], capture_output=True, text=True, timeout=60)
        self.assertEqual(res.returncode, 0, res.stderr)
        out = json.loads(res.stdout.strip().splitlines()[-1])
        self.assertEqual(out["on"]["join"], "https://t.me/+abcDEF_12")
        self.assertFalse(out["on"]["joinHidden"])
        self.assertTrue(out["on"]["nolinkHidden"])
        self.assertEqual(out["on"]["links"], ["#mg-tham-gia", "#mg-tham-gia"])
        self.assertEqual(out["off"]["links"], [self.BOT, self.BOT])
        self.assertTrue(out["off"]["blockHidden"])
        self.assertEqual(out["err"]["links"], ["#mg-tham-gia", "#mg-tham-gia"])   # API down: static HTML stays
        self.assertTrue(out["err"]["joinHidden"])
        self.assertTrue(out["bad"]["joinHidden"])                                  # a bad link is never used


class RenterUntouched(unittest.TestCase):
    def test_renter_side_never_reads_the_gate(self):
        files = [ROOT / "renter_bot.py", *sorted((ROOT / "renter").rglob("*.py"))]
        for f in files:
            self.assertNotIn("group_gate", f.read_text(encoding="utf-8"), f)
        server_src = (ROOT / "webapp" / "server.py").read_text(encoding="utf-8")
        # the only call site is consent_refusal, which runs for broker routes only
        self.assertEqual(server_src.count("group_gate.allowed("), 1)
        self.assertIn('if route.role == "broker":', server_src)

    def test_app_texts_have_no_ban(self):
        from account import groupgate_text as gt
        for key in ("APP_REFUSE", "APP_REFUSE_NO_LINK", "APP_TITLE", "JOIN_BUTTON", "BOT_REFUSE",
                    "BOT_REFUSE_NO_LINK", "CALLBACK_REFUSE", "INLINE_BUTTON"):
            self.assertNotIn("bạn", gt.TEXTS[key]["vi"].lower(), key)
        self.assertLessEqual(len(gt.TEXTS["INLINE_BUTTON"]["vi"]), 64)
        self.assertLessEqual(len(gt.TEXTS["CALLBACK_REFUSE"]["vi"]), 200)


if __name__ == "__main__":
    unittest.main()
