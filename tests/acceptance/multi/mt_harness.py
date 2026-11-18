"""Shared harness for the MULTI acceptance tests (gate round 0, rules G1 and G9).

Spec: _spec_multi.md at the worktree root and docs/design/multi-send-2026-10-23.md.
MULTI is coded after SENDLINK: the client message, the /s/ link, the page made
at compose and the no-address rule come from SENDLINK (its acceptance tests
live in tests/acceptance/send_share_link/ of the SENDLINK worktree). MULTI adds
the mini app flow (select mode on the listing board, the shared picker, the
choose-client step, the review step) and reuses that composer unchanged.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7):
  * bot: bot.on_callback with fake Telegram objects and one persistent
    ctx.user_data per broker, exactly like a real chat (run in a worker
    thread so it never meets the Playwright event loop);
  * web API: the real webapp/server.py HTTP server on 127.0.0.1 with an
    ephemeral port (never 8080), demo auth (server.DEV_MODE patched as
    tests/test_bottom_bar.py:120 does);
  * mini app: the real single page app served by that server, driven in
    headless Chromium (Playwright, already used by tests/test_bottom_bar.py),
    at 390 x 844, with a stub Telegram.WebApp so the app takes its in-Telegram
    paths (native BackButton, haptics, openTelegramLink). Every request that
    is not 127.0.0.1 is aborted: no network.
Every test runs on a fresh temporary SQLite file (never broker_bot.db).

"The client message" on the bot is the plain text the bot sends when the
broker taps "Copy tin nhắn" (feat_sendclient.py:530-546 s2c_copy). On the mini
app it is the text handed to Telegram's share box (t.me/share/url text
parameter, platform.js:202-210) or to the clipboard (Sao chép nội dung).
"""
import asyncio
import http.client
import json
import os
import re
import sqlite3
import sys
import threading
import time
import uuid
from urllib.parse import parse_qs, urlparse

import bot
from core import config
import db
from db import share as share_db

HTTPS_BASE = "https://share.example.test"
OWNER_PHONE = "0911222333"      # listing owner number: must never reach a client
BROKER_PHONE = "0905123456"
LANGS = ("vi", "en", "ko", "zh", "ru")   # feat_sendclient.py:43-49 S2C_LANGS
CAP = 5                                  # PLANRULES owner decision: one send has at most five listings
TIER_TEXT_FREE = ""                      # Free sends with no send limit; no tier refusal
GONE_TEXT = "Khách hoặc tin không còn nữa."         # db/send_rules.py:30
EMPTY_PICKER_TITLE = "Chưa có căn nào còn trống để gửi"   # approved mock ui/mock-multi-2026-10-19.html screen D4
EXPIRED_TITLE = "Phiên đã hết hạn"                   # webapp/static/v2/ui2.js:408 (401 state)
LOADING_LABEL = "Đang tải"                           # webapp/static/v2/ui2.js:811 skWrap
TTL = 30 * 86400                                     # db/share.py SHARE_TTL_DAYS = 30

_REAL_TIME = time.time
_TOKEN_RE = r"[A-Za-z0-9_-]{6,}"
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))
WEBAPP = os.path.join(ROOT, "webapp")
if WEBAPP not in sys.path:
    sys.path.insert(0, WEBAPP)


# ---------------------------------------------------------------- bot fakes
class FakeUser:
    def __init__(self, uid):
        self.id = uid
        self.username = f"user{uid}"
        self.full_name = f"User {uid}"
        self.first_name = "Test"


class FakeChat:
    def __init__(self, chat_id):
        self.id = chat_id
        self.title = None
        self.username = None
        self.type = "private"

    async def send_action(self, *_a, **_k):
        return None


class FakeMessage:
    _mid = [19000]

    def __init__(self, h, chat, user, text=None):
        FakeMessage._mid[0] += 1
        self.message_id = FakeMessage._mid[0]
        self._h = h
        self.chat = chat
        self.from_user = user
        self.text = text
        self.caption = None
        self.photo = []
        self.media_group_id = None
        self.forward_from_chat = None
        self.forward_from = None
        self.forward_sender_name = None
        self.forward_origin = None

    @property
    def chat_id(self):
        return self.chat.id

    async def reply_text(self, text, reply_markup=None, **kwargs):
        self._h.outbox.append({"kind": "reply", "chat_id": self.chat.id,
                               "text": text, "markup": reply_markup,
                               "parse_mode": kwargs.get("parse_mode")})
        return FakeMessage(self._h, self.chat, FakeUser(0), text=text)

    async def delete(self):
        return None

    async def set_reaction(self, *_a, **_k):
        return None


class FakeQuery:
    def __init__(self, h, data, user, message):
        self.id = "q"
        self._h = h
        self.data = data
        self.from_user = user
        self.message = message

    async def answer(self, text=None, show_alert=False, **_k):
        if text:
            self._h.outbox.append({"kind": "alert", "chat_id": self.message.chat.id,
                                   "text": text, "markup": None, "parse_mode": None})
        return None

    async def edit_message_text(self, text, reply_markup=None, **kwargs):
        self._h.outbox.append({"kind": "edit", "chat_id": self.message.chat.id,
                               "text": text, "markup": reply_markup,
                               "parse_mode": kwargs.get("parse_mode")})
        return None

    async def edit_message_reply_markup(self, reply_markup=None, **_k):
        return None


class FakeUpdate:
    def __init__(self, callback_query):
        self.message = None
        self.callback_query = callback_query

    @property
    def effective_user(self):
        return self.callback_query.from_user

    @property
    def effective_chat(self):
        return self.callback_query.message.chat

    @property
    def effective_message(self):
        return self.callback_query.message


class FakeBot:
    def __init__(self, h):
        self._h = h

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id, "text": text,
                               "markup": reply_markup,
                               "parse_mode": kwargs.get("parse_mode")})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0), text=text)

    async def send_photo(self, chat_id, *_a, **kwargs):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id,
                               "text": kwargs.get("caption") or "",
                               "markup": kwargs.get("reply_markup"), "parse_mode": None})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0))

    async def send_chat_action(self, *_a, **_k):
        return None

    async def edit_message_text(self, text=None, chat_id=None, message_id=None,
                                reply_markup=None, **kwargs):
        self._h.outbox.append({"kind": "edit", "chat_id": chat_id,
                               "message_id": message_id, "text": text or "",
                               "markup": reply_markup,
                               "parse_mode": kwargs.get("parse_mode")})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0), text=text)


class FakeCtx:
    def __init__(self, h):
        self.user_data = {}
        self.bot = FakeBot(h)
        self.args = []


async def _noop(*_a, **_k):
    return None


def _in_thread(fn):
    """Run fn in a worker thread (asyncio.run must never share a thread with
    Playwright's sync event loop); re-raise its exception here."""
    box = {}

    def run():
        try:
            box["value"] = fn()
        except BaseException as exc:  # noqa: BLE001 - re-raised below
            box["error"] = exc

    t = threading.Thread(target=run, daemon=True)
    t.start()
    t.join(60)
    if "error" in box:
        raise box["error"]
    return box.get("value")


# ---------------------------------------------------------------- harness
class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.outbox = []
        self.ctxs = {}
        self.offset = 0.0
        path = os.path.join(str(tmp_path), "multi_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        self.db_path = path
        db.init_db()
        monkeypatch.setattr(time, "time", lambda: _REAL_TIME() + self.offset)
        import datetime as _dt
        from db import vntime
        monkeypatch.setattr(
            vntime, "now",
            lambda: _dt.datetime.fromtimestamp(time.time(), vntime.VN_TZ))
        from core import utils
        from broker_clients import feat_clients
        from broker_clients import feat_sendclient
        for mod in (utils, bot, feat_clients, feat_sendclient):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        monkeypatch.delenv("WEBAPP_DEV", raising=False)
        import server
        monkeypatch.setattr(server, "DEV_MODE", True)
        self.set_base(HTTPS_BASE)

    # -- configuration --------------------------------------------------
    def set_base(self, value):
        """The public address of the mini app (config.py WEBAPP_URL)."""
        self.base = value
        self.mp.setattr(config, "WEBAPP_URL", value)
        self.mp.setenv("WEBAPP_URL", value)

    def move_clock(self, seconds):
        self.offset += seconds

    # -- people and listings ---------------------------------------------
    def broker(self, uid, tier="premium", pronoun="chị"):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, tier=tier, pronoun=pronoun)
        db.set_broker_phone(uid, BROKER_PHONE)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        return uid

    def listing(self, uid, tag, *, district="Sơn Trà", bedrooms=2.0,
                price=9_000_000.0, status="submitted", photos=True, property_type=None):
        parsed = {"district": district, "bedrooms": bedrooms,
                  "price_vnd": price, "building_name": tag, "area_m2": 60.0,
                  "furnishing": "full", "primary_phone": OWNER_PHONE}
        if property_type:                                 # MARKETCELL: a market cell needs the type
            parsed["property_type"] = property_type
        return db.create_listing(
            uid, status=status,
            photo_file_ids=[f"ph-{tag}"] if photos else [],
            raw_text=f"Cho thue can ho toa {tag}, lien he {OWNER_PHONE}",
            parsed=parsed,
            missing_fields=[])

    def listings(self, uid, n, tag="MT"):
        return [self.listing(uid, f"{tag}TOA{i}", price=9_000_000.0 + i * 500_000)
                for i in range(n)]

    def client(self, uid, name="Lan", status="new"):
        cid = db.create_client(
            uid, name=name, phone="0901111111", status="new",
            requirements_raw="2PN Sơn Trà dưới 15tr",
            requirements={"bedrooms": 2.0, "district": "Sơn Trà",
                          "max_price": 15_000_000.0})
        if status != "new":
            db.update_client(cid, broker_id=uid, status=status)
        return cid

    def set_status(self, lid, status):
        db.set_listing_status(lid, status)

    # -- bot actions ------------------------------------------------------
    def ctx(self, uid):
        if uid not in self.ctxs:
            self.ctxs[uid] = FakeCtx(self)
        return self.ctxs[uid]

    def tap(self, uid, data):
        msg = FakeMessage(self, FakeChat(uid), FakeUser(uid))
        q = FakeQuery(self, data, FakeUser(uid), msg)
        cursor = len(self.outbox)
        _in_thread(lambda: asyncio.run(bot.on_callback(FakeUpdate(q), self.ctx(uid))))
        return cursor

    def to(self, uid, since=0):
        return [m for m in self.outbox[since:] if m["chat_id"] == uid]

    def texts(self, uid, since=0):
        return [m.get("text") or "" for m in self.to(uid, since)]

    def compose(self, uid, cid, lids, lang="vi"):
        """Bot flow up to the composed message:
        send2client:start -> toggle each (in this order) -> done -> lang:<lang>."""
        self.tap(uid, f"send2client:start:{cid}")
        for lid in lids:
            self.tap(uid, f"send2client:toggle:{lid}")
        self.tap(uid, "send2client:done")
        return self.tap(uid, f"send2client:lang:{lang}")

    def copy(self, uid):
        """Tap Copy; return (client message, every other text the broker got)."""
        since = self.tap(uid, "send2client:copy")
        sent = [m for m in self.to(uid, since) if m["kind"] == "send"]
        msgs = [m["text"] for m in sent if layout(m["text"])["numbers"]]
        others = [t for m in self.to(uid, since) for t in [m.get("text") or ""]
                  if t and t not in msgs]
        return (msgs[-1] if msgs else None), others

    def bot_candidates(self, uid, cid, max_pages=20):
        """Open the bot picker for cid and walk every page with its own
        'Xem thêm' button. Returns (listing ids in shown order, list of the
        button count of every picker message)."""
        since = self.tap(uid, f"send2client:start:{cid}")
        ids, counts = [], []
        for _ in range(max_pages):
            msgs = [m for m in self.to(uid, since) if m.get("markup") is not None]
            assert msgs, "bot picker: no message with buttons"
            kb = buttons(msgs[-1])
            counts.append(len(kb))
            for _text, data in kb:
                if data.startswith("send2client:toggle:"):
                    lid = data[len("send2client:toggle:"):]
                    if lid not in ids:
                        ids.append(lid)
            nxt = [d for t, d in kb if d.startswith("send2client:page:") and "Xem thêm" in t]
            if not nxt:
                break
            since = self.tap(uid, nxt[0])
        return ids, counts

    def bot_template_copy(self, uid, key):
        """On the composed message: open the template menu, pick template key,
        then Copy. Returns (client message, buttons of the menu)."""
        since = self.tap(uid, "send2client:tplmenu")
        menus = [m for m in self.to(uid, since) if m.get("markup") is not None]
        menu = buttons(menus[-1]) if menus else []
        self.tap(uid, f"send2client:tpl:{key}")
        msg, _ = self.copy(uid)
        return msg, menu

    def bot_start_text(self, uid, cid):
        """What the bot shows when the broker opens 'Gửi tin cho khách' for cid."""
        since = self.tap(uid, f"send2client:start:{cid}")
        texts = [t for t in self.texts(uid, since) if t]
        return clean_text(texts[-1]) if texts else ""

    # -- web API ------------------------------------------------------------
    def web(self, method, path, body, broker, idem=None):
        import server
        srv = server.Server(("127.0.0.1", 0), server.Handler)
        thread = threading.Thread(target=srv.serve_forever, daemon=True)
        thread.start()
        try:
            path += ("&" if "?" in path else "?") + f"demo=1&broker_id={broker}"
            data = None if body is None else json.dumps(body).encode()
            conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1], timeout=15)
            try:
                headers = {"Content-Type": "application/json"}
                if method == "POST":
                    headers["Idempotency-Key"] = idem or uuid.uuid4().hex
                conn.request(method, path, body=data, headers=headers)
                resp = conn.getresponse()
                raw = resp.read().decode("utf-8", "replace")
            finally:
                conn.close()
        finally:
            srv.shutdown()
            srv.server_close()
            thread.join(timeout=5)
        try:
            return resp.status, json.loads(raw)
        except ValueError:
            return resp.status, raw

    def web_send(self, uid, cid, lids, lang="vi", session_token=None, idem=None,
                 template=None, text=None):
        body = {"listing_ids": list(lids), "lang": lang}
        if template:
            body["template"] = template
        if text is not None:
            body["text"] = text
        if cid:
            body["client_id"] = cid
        if session_token:
            body["session_token"] = session_token
        return self.web("POST", "/api/share", body, uid, idem=idem)

    # -- links --------------------------------------------------------------
    def link_re(self, base=None):
        base = (self.base if base is None else base).rstrip("/") or HTTPS_BASE
        return re.compile(re.escape(base) + r"/s/(" + _TOKEN_RE + r")(#so-sanh)?")

    def tokens(self, text):
        return [m.group(1) for m in self.link_re().finditer(text or "")]

    def normalize(self, text):
        """Replace every share link with <LINK> so two sends compare by text."""
        return self.link_re().sub(lambda m: "<LINK>" + (m.group(2) or ""), text or "")

    # -- what is stored -----------------------------------------------------
    def pages(self, uid):
        return db.list_share_pages(uid)

    def page_any(self, token):
        return share_db.get_share_page_any(token)

    def live(self, token):
        return share_db.get_share_page(token, bump_view=False) is not None

    def client_row(self, cid):
        return db.get_client(cid) or {}

    def sent_ids(self, cid):
        return [x.get("id") for x in (self.client_row(cid).get("sent_listings") or [])]

    def share_page_count(self):
        conn = sqlite3.connect(self.db_path)
        try:
            return conn.execute("SELECT COUNT(*) FROM share_pages").fetchone()[0]
        finally:
            conn.close()


TEMPLATES = ("greet", "short", "viewing")   # owner 23/10 Q2: 3 templates; wording awaits approval
MAX_CHARS = 1000                            # owner 23/10 Q2: editable text capped at 1000 characters
BOT_BUTTON_LIMIT = 6                        # owner 18/10 bot UX: at most 6 buttons per message


def buttons(msg):
    """[(text, callback_data)] of an outbox entry's inline keyboard."""
    markup = msg.get("markup")
    rows = getattr(markup, "inline_keyboard", None) or []
    return [(b.text, b.callback_data or "") for row in rows for b in row]


def strip_tags(text):
    return re.sub(r"<[^>]+>", "", text or "")


def clean_text(text):
    import html as _html
    return "\n".join(l.strip() for l in _html.unescape(strip_tags(text)).splitlines() if l.strip())


LIST_LINE = re.compile(r"^(\d+)\. ")


def layout(text):
    lines = (text or "").splitlines()
    return {"lines": lines,
            "numbers": [int(m.group(1)) for m in (LIST_LINE.match(l) for l in lines) if m]}


def order_of(text, tags):
    """Listing tags (building names) in the order the message numbers them."""
    out = []
    for line in (text or "").splitlines():
        if LIST_LINE.match(line):
            hit = [t for t in tags if t in line]
            out.append(hit[0] if len(hit) == 1 else None)
    return out


# ---------------------------------------------------------------- mini app driver
TG_STUB = r"""
(() => {
  const rec = window.__tg = { links: [], haptics: [], copied: [], confirms: [] };
  const btn = () => ({ _h: [], visible: false, onClick(f) { this._h.push(f); }, offClick(f) { this._h = this._h.filter(x => x !== f); },
    show() { this.visible = true; }, hide() { this.visible = false; }, setText() {}, setParams() {}, enable() {}, disable() {},
    showProgress() {}, hideProgress() {} });
  window.Telegram = { WebApp: {
    initData: 'query_id=stub', initDataUnsafe: {}, version: '8.0', platform: 'ios', colorScheme: 'light',
    isVersionAtLeast: () => true, ready() {}, expand() {}, requestFullscreen() {}, exitFullscreen() {},
    onEvent() {}, offEvent() {}, setHeaderColor() {}, setBackgroundColor() {}, setBottomBarColor() {},
    enableClosingConfirmation() {}, disableClosingConfirmation() {}, enableVerticalSwipes() {}, disableVerticalSwipes() {},
    showConfirm(m, cb) { rec.confirms.push(m); cb(true); }, showAlert(m, cb) { if (cb) cb(); }, showPopup(p, cb) { if (cb) cb('ok'); },
    openTelegramLink(u) { rec.links.push(u); }, openLink(u) { rec.links.push(u); }, close() {}, shareMessage() {},
    HapticFeedback: { impactOccurred(s) { rec.haptics.push('impact:' + s); }, notificationOccurred(s) { rec.haptics.push('notify:' + s); },
      selectionChanged() { rec.haptics.push('select'); } },
    BackButton: btn(), MainButton: btn(), SecondaryButton: btn(), SettingsButton: btn(),
    safeAreaInset: { top: 0, right: 0, bottom: 0, left: 0 }, contentSafeAreaInset: { top: 0, right: 0, bottom: 0, left: 0 },
    viewportHeight: 844, viewportStableHeight: 844 } };
  Object.defineProperty(navigator, 'clipboard', { configurable: true,
    value: { writeText(t) { rec.copied.push(String(t)); return Promise.resolve(); } } });
})();
"""

VIEW = ".view:not([hidden])"


class Mini:
    """The real mini app in headless Chromium against the real server.

    Every helper that looks for something turns a timeout into an
    AssertionError, so an absent feature fails as an assertion (rule G1)."""

    def __init__(self, h, broker, *, route_hook=None):
        import server
        from playwright.sync_api import sync_playwright
        self.h = h
        self.broker = broker
        self.taps = 0
        self.shares = []          # JSON replies of POST /api/share, in order
        self.share_status = []
        self.share_bodies = []    # JSON bodies the app sent to POST /api/share
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()
        self.base = "http://127.0.0.1:%s" % self.srv.server_address[1]
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(headless=True)
        self.page = self.browser.new_page(viewport={"width": 390, "height": 844},
                                          has_touch=True, is_mobile=True)
        self.page.set_default_timeout(4000)
        self.page.add_init_script(TG_STUB)
        self.page.route("**/*", self._route)
        self.route_hook = route_hook
        self.page.on("response", self._on_response)
        self.page.on("request", self._on_request)

    # -- plumbing -----------------------------------------------------------
    def _route(self, route):
        url = route.request.url
        if not url.startswith(self.base):
            return route.abort()
        if self.route_hook and self.route_hook(route):
            return None
        return route.continue_()

    def _on_request(self, req):
        if req.method == "POST" and urlparse(req.url).path == "/api/share":
            try:
                self.share_bodies.append(json.loads(req.post_data or "{}"))
            except ValueError:
                self.share_bodies.append({})

    def _on_response(self, resp):
        if resp.request.method == "POST" and urlparse(resp.url).path == "/api/share":
            self.share_status.append(resp.status)
            try:
                self.shares.append(resp.json())
            except Exception:  # noqa: BLE001 - a non-JSON reply is recorded as {}
                self.shares.append({})

    def close(self):
        try:
            self.browser.close()
            self.pw.stop()
        finally:
            self.srv.shutdown()
            self.srv.server_close()
            self.thread.join(timeout=5)

    # -- navigation ---------------------------------------------------------
    def open(self, path="/"):
        url = self.base + "/v2" + (path if path != "/" else "/") + \
            ("&" if "?" in path else "?") + f"demo=1&broker_id={self.broker}"
        self.page.goto(url, wait_until="networkidle")
        self.settle()

    def settle(self, ms=150):
        try:
            self.page.wait_for_load_state("networkidle", timeout=4000)
        except Exception:  # noqa: BLE001 - a long poll is not a failure here
            pass
        self.page.wait_for_timeout(ms)

    def path(self):
        return urlparse(self.page.url).path

    # -- looking ------------------------------------------------------------
    def wait(self, selector, what, timeout=4000, visible=True):
        try:
            self.page.wait_for_selector(VIEW + " " + selector if not selector.startswith(("#", "body"))
                                        else selector,
                                        state="visible" if visible else "attached", timeout=timeout)
        except Exception as exc:  # noqa: BLE001 - absence is the assertion
            raise AssertionError(f"{what}: {selector!r} not found on {self.path()}") from exc

    def has(self, selector):
        return self.page.locator(VIEW + " " + selector).count() > 0

    def count(self, selector):
        return self.page.locator(VIEW + " " + selector).count()

    def text(self):
        return self.page.locator(VIEW).inner_text()

    def all_text(self):
        return self.page.locator("body").inner_text()

    def wait_text(self, text, what, timeout=4000):
        try:
            self.page.wait_for_function(
                "t => document.body.innerText.indexOf(t) >= 0", arg=text, timeout=timeout)
        except Exception as exc:  # noqa: BLE001
            raise AssertionError(f"{what}: text {text!r} not shown on {self.path()}") from exc

    def pressed(self):
        """Listing ids whose [data-pick] is pressed, in DOM order."""
        return self.page.eval_on_selector_all(
            VIEW + " [data-pick]",
            "els => els.filter(e => e.getAttribute('aria-pressed') === 'true').map(e => e.getAttribute('data-pick'))")

    def picks(self):
        return self.page.eval_on_selector_all(
            VIEW + " [data-pick]", "els => els.map(e => e.getAttribute('data-pick'))")

    def main_button(self):
        loc = self.page.locator(VIEW + " .actionbar__btn--main")
        if loc.count() == 0:
            return None
        return {"text": loc.first.inner_text().strip(), "disabled": loc.first.is_disabled()}

    def toast(self):
        loc = self.page.locator("#toast")
        if loc.count() == 0 or loc.first.get_attribute("hidden") is not None:
            return ""
        return loc.first.inner_text().strip()

    def tg(self):
        return self.page.evaluate("() => window.__tg")

    def share_texts(self):
        """Text parameters handed to Telegram's share box (t.me/share/url)."""
        out = []
        for link in self.tg()["links"]:
            u = urlparse(link)
            if u.netloc == "t.me" and u.path == "/share/url":
                q = parse_qs(u.query, keep_blank_values=True)
                out.append({"url": (q.get("url") or [""])[0], "text": (q.get("text") or [""])[0]})
        return out

    def handed(self):
        """Every client text the app gave away: share box texts and clipboard."""
        tg = self.tg()
        return [s["text"] for s in self.share_texts()] + list(tg["copied"])

    # -- acting (each call is one user tap) -----------------------------------
    def tap(self, selector, what):
        self.wait(selector, what)
        loc = self.page.locator(VIEW + " " + selector).first
        try:
            loc.scroll_into_view_if_needed(timeout=2000)
            loc.click(timeout=3000)
        except Exception as exc:  # noqa: BLE001
            raise AssertionError(f"{what}: could not tap {selector!r} on {self.path()}") from exc
        self.taps += 1
        self.settle()

    def tap_text(self, text, what, exact=False):
        loc = self.page.locator(VIEW).get_by_text(text, exact=exact)
        try:
            loc.first.wait_for(state="visible", timeout=4000)
            loc.first.scroll_into_view_if_needed(timeout=2000)
            loc.first.click(timeout=3000)
        except Exception as exc:  # noqa: BLE001
            raise AssertionError(f"{what}: no tappable {text!r} on {self.path()}") from exc
        self.taps += 1
        self.settle()

    def press_main(self, what, expect=None):
        mb = self.main_button()
        assert mb is not None, f"{what}: no main bottom button on {self.path()}"
        if expect is not None:
            assert re.search(expect, mb["text"]), f"{what}: main button reads {mb['text']!r}, want /{expect}/"
        assert not mb["disabled"], f"{what}: main button {mb['text']!r} is disabled"
        self.tap(".actionbar__btn--main", what)

    def back(self):
        """Press Telegram's native BackButton (last registered handler)."""
        n = self.page.evaluate(
            "() => { const b = Telegram.WebApp.BackButton; const f = b._h[b._h.length - 1];"
            " if (!f || !b.visible) return 0; f(); return 1; }")
        assert n == 1, f"no visible BackButton handler on {self.path()}"
        self.taps += 1
        self.settle()

    # -- flows ----------------------------------------------------------------
    def board_select(self, ids):
        """Board: tap 'Chọn để gửi', then tap each listing in this order."""
        self.tap_text("Chọn để gửi", "board: the select-mode button (mock A0)")
        for lid in ids:
            self.tap(f'[data-pick="{lid}"]', f"board: pick {lid}")

    def choose_client(self, cid):
        self.tap(f'[data-client="{cid}"]', "choose-client: client row")

    def lang(self, code):
        self.tap(f'[data-lang="{code}"]', f"review: language chip {code}")


def wait_until(fn, timeout=4.0, step=0.05):
    end = _REAL_TIME() + timeout
    while _REAL_TIME() < end:
        if fn():
            return True
        time.sleep(step)
    return fn()
