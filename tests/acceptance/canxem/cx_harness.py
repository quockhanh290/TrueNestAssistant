"""Shared harness for the CANXEM acceptance tests (Opus, round 0, 08/11/2026).

Spec: .coord/canxem/spec.md. ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or
xfail anything in this folder; make the tests pass in product code. If a test looks wrong, stop
and report file:line and the reason.

Real paths only (rule R7):
  bot = bot.on_callback with fake Telegram objects (same fakes as matchfix_b2/mf2_harness.py),
  web = tests/parity_helpers.web_call (a real HTTP server on port 0, demo broker),
  core = review_queue (new module named in spec section 4; imported lazily so every test is red
         on its own with the spec section in the message, never a collection error).
Every test gets a fresh temporary SQLite file (never broker_bot.db). Never import this file
outside pytest (tests/conftest.py isolates the DB before bot/config are imported).
"""
import asyncio
import importlib
import os
import sqlite3
import time
import unicodedata
from contextlib import closing

os.environ["LISTING_AI"] = "0"

import bot  # noqa: E402
from core import config  # noqa: E402
import db  # noqa: E402
from media import listing_photos  # noqa: E402
from parity_helpers import web_call  # noqa: E402

OWNER = 7301
OTHER = 7302
DAY = 86400.0

# One complete post (every required field readable by the rule parser, LISTING_AI=0).
POST = ("Cho thuê căn hộ 2PN Sơn Trà, giá 12tr/tháng, full nội thất, 1 WC, apartment, "
        "trống ngay, thuê tối thiểu 6 tháng, cọc 1 tháng, cho nuôi thú cưng. LH 0905123456")
FULL_PARSED = {
    "price_vnd": 12_000_000, "primary_phone": "0905123456",
    "district": "Sơn Trà", "bedrooms": 2, "bathrooms": 1,
    "property_type": "apartment", "furnishing": "full",
    "available_from": "2026-11-01", "min_lease_months": 6,
    "deposit_months": 1, "pet_policy": "allowed", "pet_friendly": True,
}


def fold(text):
    text = unicodedata.normalize("NFD", str(text or "").lower())
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    return text.replace("đ", "d")


def core():
    """review_queue, the one shared module of spec section 4 (bot and web both call it)."""
    try:
        return importlib.import_module("intake.review_queue")
    except ImportError as exc:  # red for the right reason, per test
        raise AssertionError(
            "review_queue.py does not exist yet (CANXEM spec section 4): " + str(exc)) from None


# ---------------------------------------------------------------- Telegram fakes
class FakeUser:
    def __init__(self, uid):
        self.id = uid
        self.username = f"user{uid}"
        self.full_name = f"User {uid}"
        self.first_name = "Test"
        self.is_bot = False


class FakeChat:
    def __init__(self, chat_id):
        self.id = chat_id
        self.title = None
        self.username = None
        self.type = "private"

    async def send_action(self, *_a, **_k):
        return None


class FakeMessage:
    _mid = [50000]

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
        self.forward_date = None
        self.date = None

    @property
    def chat_id(self):
        return self.chat.id

    async def reply_text(self, text, reply_markup=None, **_kwargs):
        self._h.outbox.append({"kind": "reply", "chat_id": self.chat.id,
                               "text": text, "markup": reply_markup})
        return FakeMessage(self._h, self.chat, FakeUser(0), text=text)

    async def set_reaction(self, *_a, **_k):
        return None

    async def delete(self):
        return None


class FakeQuery:
    def __init__(self, h, data, user, message):
        self.id = "q"
        self._h = h
        self.data = data
        self.from_user = user
        self.message = message

    async def answer(self, *a, **k):
        self._h.outbox.append({"kind": "answer", "chat_id": self.message.chat.id,
                               "text": (a[0] if a else k.get("text")) or "", "markup": None})

    async def edit_message_text(self, text, reply_markup=None, **_kwargs):
        self._h.outbox.append({"kind": "edit", "chat_id": self.message.chat.id,
                               "text": text, "markup": reply_markup})

    async def edit_message_reply_markup(self, reply_markup=None, **_kwargs):
        return None


class FakeUpdate:
    _uid = [880000]

    def __init__(self, message=None, callback_query=None):
        FakeUpdate._uid[0] += 1
        self.update_id = FakeUpdate._uid[0]
        self.message = message
        self.callback_query = callback_query

    @property
    def effective_user(self):
        return (self.message or self.callback_query).from_user

    @property
    def effective_chat(self):
        return self.message.chat if self.message else self.callback_query.message.chat

    @property
    def effective_message(self):
        return self.message or self.callback_query.message


class FakeBot:
    def __init__(self, h):
        self._h = h

    async def send_message(self, chat_id=None, text=None, reply_markup=None, **_kw):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id,
                               "text": text, "markup": reply_markup})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0), text=text)

    async def send_chat_action(self, *_a, **_k):
        return None

    async def send_photo(self, chat_id, *_a, **kwargs):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id,
                               "text": kwargs.get("caption") or "",
                               "markup": kwargs.get("reply_markup")})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0))

    async def send_media_group(self, chat_id, *_a, **_k):
        return []

    async def delete_message(self, *_a, **_k):
        return True

    async def get_file(self, *_a, **_k):
        raise RuntimeError("no network in acceptance tests")


class FakeCtx:
    def __init__(self, h):
        self.user_data = {}
        self.chat_data = {}
        self.bot = FakeBot(h)
        self.args = []
        self.application = None
        self.job_queue = None


async def _noop(*_a, **_k):
    return None


# ---------------------------------------------------------------- harness
class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.outbox = []
        self.ctxs = {}
        path = os.path.join(str(tmp_path), "canxem_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        monkeypatch.setenv("BOT_DB_PATH", path)
        self.db_path = path
        db.init_db()
        from broker_clients import feat_clients
        from intake import feat_intake
        from core import utils
        for mod in (utils, bot, feat_clients, feat_intake):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        # Photo download to the store needs Telegram; the tests only count photo entries.
        if hasattr(feat_intake, "_start_photo_store"):
            monkeypatch.setattr(feat_intake, "_start_photo_store", lambda *a, **k: None)
        for uid in (OWNER, OTHER):
            self.broker(uid)

    # -- people and data ----------------------------------------------
    def broker(self, uid, tier="pro"):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun="anh")
        db.set_tier(uid, tier)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        return uid

    def listing(self, uid=OWNER, status="submitted", drop=(), photos=3, raw=None, **over):
        parsed = dict(FULL_PARSED)
        parsed.update(over)
        for key in drop:
            parsed.pop(key, None)
        parsed = {k: v for k, v in parsed.items() if v is not None}
        return db.create_listing(uid, status=status, parsed=parsed,
                                 raw_text=raw or ("Cho thuê căn hộ " + "x" * 60),
                                 photo_file_ids=[f"lp{i}" for i in range(photos)])

    def kept_text(self, uid=OWNER, text=POST, photos=(), source="text"):
        row, _ = db.create_paste_draft(uid, uid, raw_text=text,
                                       photo_file_ids=list(photos), source=source)
        return row["id"]

    def kept_photos(self, uid=OWNER, photos=("kp1", "kp2", "kp3")):
        row, _ = db.create_paste_draft(uid, uid, raw_text="",
                                       photo_file_ids=list(photos), source="photo")
        return row["id"]

    def choice_hold(self, uid=OWNER, photos=("ch1", "ch2")):
        return db.hold_photos_for_choice(uid, list(photos))

    def dup_hold_on_kept(self, old_id, uid=OWNER, text=POST, photos=("dp1", "dp2")):
        draft_id = self.kept_text(uid, text=text, photos=photos, source="duplicate_hold")
        hold = db.create_duplicate_hold(uid, draft_id, "paste_draft", [old_id], chat_id=uid)
        return hold["token"], draft_id

    def dup_hold_on_listing(self, old_id, uid=OWNER):
        new_id = self.listing(uid, status="draft", price_vnd=12_500_000)
        hold = db.create_duplicate_hold(uid, new_id, "listing", [old_id], chat_id=uid)
        return hold["token"], new_id

    def stray_question(self, listing_id, uid=OWNER, photos=("sp1",)):
        """The bot's own 'Ảnh này cho tin X phải không?' question (feat_intake.py:1321)."""
        from intake import feat_intake
        listing = db.get_listing(listing_id)
        msg = FakeMessage(self, FakeChat(uid), FakeUser(uid))
        cursor = len(self.outbox)

        async def go():
            await feat_intake._ask_forward_recent_listing(
                FakeUpdate(message=msg), self.ctx(uid), uid, listing, list(photos))
        asyncio.run(go())
        return self.outbox[cursor:]

    def sql(self, statement, values=()):
        with closing(sqlite3.connect(self.db_path)) as conn:
            cur = conn.execute(statement, values)
            conn.commit()
            return cur.rowcount

    def rows(self, statement, values=()):
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row
            return [dict(r) for r in conn.execute(statement, values).fetchall()]

    def photo_count(self, listing_id):
        return len(listing_photos.list_entries(db.get_listing(listing_id)))

    def live_listings(self, uid=OWNER):
        return [r for r in self.rows("SELECT id, status FROM tg_listings WHERE broker_id=?", (uid,))
                if r["status"] != "deleted"]

    # -- bot ----------------------------------------------------------
    def ctx(self, uid, fresh=False):
        if fresh or uid not in self.ctxs:
            self.ctxs[uid] = FakeCtx(self)
        return self.ctxs[uid]

    async def _drain(self):
        for _ in range(12):
            await asyncio.sleep(0)

    def tap(self, uid, data):
        cursor = len(self.outbox)
        msg = FakeMessage(self, FakeChat(uid), FakeUser(uid))
        q = FakeQuery(self, data, FakeUser(uid), msg)

        async def go():
            await bot.on_callback(FakeUpdate(callback_query=q), self.ctx(uid))
            await self._drain()
        asyncio.run(go())
        return self.outbox[cursor:]

    def menu_text(self, uid=OWNER):
        return self.texts(self.tap(uid, "menu:back"))

    @staticmethod
    def texts(entries):
        return "\n".join(e.get("text") or "" for e in entries)

    # -- web ----------------------------------------------------------
    @staticmethod
    def web(method, path, body=None, uid=OWNER):
        return web_call(method, path, body, uid)

    def items(self, uid=OWNER):
        status, body = self.web("GET", "/api/canxem", uid=uid)
        assert status == 200, (status, body)
        assert isinstance(body.get("items"), list), body
        return body["items"]

    def item(self, kind, raw_id, uid=OWNER):
        found = [i for i in self.items(uid) if i.get("kind") == kind and str(i.get("id")) == str(raw_id)]
        return found[0] if found else None

    def act(self, kind, raw_id, action, body=None, uid=OWNER):
        return self.web("POST", f"/api/canxem/{kind}/{raw_id}/{action}", body or {}, uid=uid)


def now():
    return time.time()
