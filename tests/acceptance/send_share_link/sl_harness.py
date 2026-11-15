"""Shared harness for the SENDLINK acceptance tests (gate round 0, rule G1).

Spec: _spec_sendlink.md at the worktree root; docs/design/send-share-link-2026-10-21.md
(section 3 and the owner decisions of 21/10 at the end of that file).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Real paths only (rule R7):
  * bot: bot.on_callback with fake Telegram objects and one persistent
    ctx.user_data per broker, exactly like a real chat;
  * web: the real webapp/server.py HTTP server on 127.0.0.1 with an ephemeral
    port (never 8080), demo auth (server.DEV_MODE patched, as
    tests/parity_helpers.py:42 does);
  * public page: webapp.share.render_share_page.
Every test runs on a fresh temporary SQLite file (never broker_bot.db).

"The client message" on the bot is the plain text the bot sends when the
broker taps "Copy tin nhắn" (feat_sendclient.py s2c_copy: it sends the stored
message as plain text, that is what the broker forwards to the client).
On the web it is the "message" field of POST /api/share (spec 3.3).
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
from unittest.mock import patch

import bot
from core import config
import db
from db import share as share_db

HTTPS_BASE = "https://share.example.test"
OWNER_PHONE = "0911222333"      # listing owner number: must never reach a client
BROKER_PHONE = "0905123456"
LANGS = ("vi", "en", "ko", "zh", "ru")   # feat_sendclient.py:43-49
COMPARE_FRAGMENT = "#so-sanh"            # webapp/share.py:830 opens v-so-sanh
TTL = 30 * 86400                          # db/share.py:17 SHARE_TTL_DAYS = 30

_REAL_TIME = time.time
_TOKEN_RE = r"[A-Za-z0-9_-]{6,}"


# ---------------------------------------------------------------- fakes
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
    _mid = [9000]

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


class FakeCtx:
    def __init__(self, h):
        self.user_data = {}
        self.bot = FakeBot(h)
        self.args = []


async def _noop(*_a, **_k):
    return None


# ---------------------------------------------------------------- harness
class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.outbox = []
        self.ctxs = {}
        self.offset = 0.0
        path = os.path.join(str(tmp_path), "sendlink_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        self.db_path = path
        db.init_db()
        monkeypatch.setattr(time, "time", lambda: _REAL_TIME() + self.offset)
        # Vietnam clock follows the same source (db/vntime.py:21-23 reads the
        # host clock directly, so it is moved at the time source too).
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
        self.set_base(HTTPS_BASE)

    # -- configuration --------------------------------------------------
    def set_base(self, value):
        """The public address of the mini app (config.py:65 WEBAPP_URL)."""
        self.base = value
        self.mp.setattr(config, "WEBAPP_URL", value)
        self.mp.setenv("WEBAPP_URL", value)

    def move_clock(self, seconds):
        self.offset += seconds

    def set_clock(self, ts):
        """Make time.time() read ts (epoch seconds) from now on."""
        self.offset = ts - _REAL_TIME()

    # -- people and listings ---------------------------------------------
    def broker(self, uid, pronoun="chị"):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, tier="pro", pronoun=pronoun)
        db.set_broker_phone(uid, BROKER_PHONE)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        return uid

    def listings(self, uid, n, tag="SL"):
        out = []
        for i in range(n):
            out.append(db.create_listing(
                uid, status="submitted", photo_file_ids=[f"ph-{tag}-{i}"],
                raw_text=f"Cho thue can ho toa {tag}TOA{i}, lien he {OWNER_PHONE}",
                parsed={"district": "Sơn Trà", "bedrooms": 2.0,
                        "price_vnd": 9_000_000.0 + i * 500_000,
                        "building_name": f"{tag}TOA{i}", "area_m2": 60.0,
                        "furnishing": "full", "primary_phone": OWNER_PHONE},
                missing_fields=[]))
        return out

    def client(self, uid, name="Lan"):
        return db.create_client(
            uid, name=name, phone="0901111111", status="new",
            requirements_raw="2PN Sơn Trà dưới 15tr",
            requirements={"bedrooms": 2.0, "district": "Sơn Trà",
                          "max_price": 15_000_000.0})

    # -- bot actions ------------------------------------------------------
    def ctx(self, uid):
        if uid not in self.ctxs:
            self.ctxs[uid] = FakeCtx(self)
        return self.ctxs[uid]

    def tap(self, uid, data):
        msg = FakeMessage(self, FakeChat(uid), FakeUser(uid))
        q = FakeQuery(self, data, FakeUser(uid), msg)
        cursor = len(self.outbox)
        asyncio.run(bot.on_callback(FakeUpdate(q), self.ctx(uid)))
        return cursor

    def to(self, uid, since=0):
        return [m for m in self.outbox[since:] if m["chat_id"] == uid]

    def texts(self, uid, since=0):
        return [m.get("text") or "" for m in self.to(uid, since)]

    @staticmethod
    def buttons(entry):
        rows = getattr(entry.get("markup"), "inline_keyboard", None) or []
        return [b.callback_data for row in rows for b in row]

    def last_buttons(self, uid, since=0):
        for m in reversed(self.to(uid, since)):
            if m.get("markup") is not None:
                return self.buttons(m)
        return []

    def compose(self, uid, cid, lids, lang="vi"):
        """Multi-listing bot flow up to the composed message:
        send2client:start -> toggle each -> done -> lang:<lang>."""
        self.tap(uid, f"send2client:start:{cid}")
        for lid in lids:
            self.tap(uid, f"send2client:toggle:{lid}")
        self.tap(uid, "send2client:done")
        return self.tap(uid, f"send2client:lang:{lang}")

    def copy(self, uid):
        """Tap Copy; return the plain-text client message the bot sent, or None."""
        since = self.tap(uid, "send2client:copy")
        sent = [m for m in self.to(uid, since) if m["kind"] == "send"]
        return sent[-1]["text"] if sent else None

    def drive_single(self, uid, cid, lid, lang="vi"):
        """Single listing from the client screen (client:send:<cid>:<lid>),
        then follow the common send flow (owner decision 21/10) until the
        composed message offers Copy. Returns True when it got there."""
        since = self.tap(uid, f"client:send:{cid}:{lid}")
        for _ in range(4):
            btns = self.last_buttons(uid, since)
            if "send2client:copy" in btns:
                return True
            if f"send2client:lang:{lang}" in btns:
                since = self.tap(uid, f"send2client:lang:{lang}")
            elif "send2client:done" in btns:
                since = self.tap(uid, "send2client:done")
            else:
                return False
        return "send2client:copy" in self.last_buttons(uid, since)

    # -- web --------------------------------------------------------------
    def web(self, method, path, body, broker, idem=None):
        root = os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.dirname(os.path.abspath(__file__)))))
        webapp = os.path.join(root, "webapp")
        if webapp not in sys.path:
            sys.path.insert(0, webapp)
        import server
        with patch.object(server, "DEV_MODE", True):
            srv = server.Server(("127.0.0.1", 0), server.Handler)
            thread = threading.Thread(target=srv.serve_forever, daemon=True)
            thread.start()
            try:
                path += ("&" if "?" in path else "?") + f"demo=1&broker_id={broker}"
                data = None if body is None else json.dumps(body).encode()
                conn = http.client.HTTPConnection("127.0.0.1", srv.server_address[1],
                                                  timeout=15)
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

    def web_send(self, uid, cid, lids, lang="vi", name="Lan", idem=None):
        """POST /api/share the way the mini app sends to a client
        (webapp/static/v2/pages-more.js:104-105: title 'Căn cho <name>')."""
        body = {"listing_ids": list(lids), "client_id": cid,
                "title": "Căn cho " + name, "lang": lang}
        return self.web("POST", "/api/share", body, uid, idem=idem)

    # -- links --------------------------------------------------------------
    def link_re(self, base=None):
        base = (self.base if base is None else base).rstrip("/")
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

    def unsent_notifications(self):
        conn = sqlite3.connect(self.db_path)
        try:
            return conn.execute(
                "SELECT COUNT(*) FROM outbox_notifications WHERE sent_at IS NULL"
            ).fetchone()[0]
        except sqlite3.OperationalError:
            return 0
        finally:
            conn.close()

    def outbox_total(self):
        """Every outbox row ever queued (sent or not)."""
        conn = sqlite3.connect(self.db_path)
        try:
            return conn.execute("SELECT COUNT(*) FROM outbox_notifications").fetchone()[0]
        except sqlite3.OperationalError:
            return 0
        finally:
            conn.close()

    def run_outbox(self):
        """The bot's real outbox dispatcher (feat_match.py:735)."""
        from broker_clients import feat_match
        ctx = FakeCtx(self)
        cursor = len(self.outbox)
        asyncio.run(feat_match.process_outbox_notifications(ctx, _release_expired=False))
        return cursor

    def page_lang(self, token):
        """share_pages.lang (coordinator default for Q2, 23/10)."""
        return (self.page_any(token) or {}).get("lang")

    def lines_since(self, uid, since, exclude_texts=()):
        """Non-empty, tag-stripped lines of everything sent to uid since cursor."""
        out = []
        for text in self.texts(uid, since):
            if text in exclude_texts:
                continue
            out.extend(clean_lines(text))
        return out


def strip_tags(text):
    return re.sub(r"<[^>]+>", "", text or "")


def clean_lines(text):
    import html as _html
    return [l.strip() for l in _html.unescape(strip_tags(text)).splitlines() if l.strip()]


# ---------------------------------------------------------------- link labels
# Labels decided 23/10 (coordinator default for Q1 = the gate's proposal):
VI_MAIN_LABEL = "🔗 Xem ảnh và chi tiết:"
VI_COMPARE_LABEL = "📊 So sánh {n} căn:"


def _script_ok(lang, label):
    import unicodedata
    letters = [c for c in label if c.isalpha()]
    if not letters:
        return False
    viet = any(unicodedata.name(c, "").startswith("LATIN")
               and unicodedata.normalize("NFD", c) != c for c in letters)
    if lang == "en":
        return all(c.isascii() for c in letters)
    if viet or "căn" in label.lower():
        return False
    if lang == "ko":
        return any("가" <= c <= "힣" for c in letters)
    if lang == "zh":
        return (any("一" <= c <= "鿿" for c in letters)
                and not any("가" <= c <= "힣" for c in letters))
    if lang == "ru":
        return any("Ѐ" <= c <= "ӿ" for c in letters)
    return False


def label_problems(lang, line, url, n, compare=False):
    """Return why the link line's label is not in the message language
    (empty list when fine). The link closes the line; the label precedes it."""
    target = url + (COMPARE_FRAGMENT if compare else "")
    if not line.endswith(target):
        return [f"link is not at the end of its line: {line!r}"]
    label = line[:-len(target)].strip()
    if lang == "vi":
        want = VI_COMPARE_LABEL.format(n=n) if compare else VI_MAIN_LABEL
        return [] if label == want else [f"vi label {label!r} != {want!r}"]
    problems = []
    if not _script_ok(lang, label):
        problems.append(f"{lang} label {label!r} is not in {lang}")
    if compare and str(n) not in label:
        problems.append(f"{lang} comparison label {label!r} lacks the count {n}")
    return problems


# ---------------------------------------------------------------- message shape
LIST_LINE = re.compile(r"^(\d+)\. ")


def layout(text, link_re):
    """Describe a client message: listing numbers, link line indexes and the
    closing line. A listing block is 'N. ...' plus indented detail lines
    (feat_sendclient.py:350-363 and :401-402: details start with 3 spaces)."""
    lines = (text or "").splitlines()
    numbers = [int(m.group(1)) for m in (LIST_LINE.match(l) for l in lines) if m]
    block_idx = [i for i, l in enumerate(lines) if LIST_LINE.match(l) or l.startswith("   ")]
    main_idx = [i for i, l in enumerate(lines)
                if link_re.search(l) and COMPARE_FRAGMENT not in l]
    cmp_idx = [i for i, l in enumerate(lines)
               if link_re.search(l) and COMPARE_FRAGMENT in l]
    nonempty = [i for i, l in enumerate(lines) if l.strip()]
    closing = nonempty[-1] if nonempty else None
    return {"lines": lines, "numbers": numbers,
            "last_block": max(block_idx) if block_idx else None,
            "main": main_idx, "compare": cmp_idx, "closing": closing}
