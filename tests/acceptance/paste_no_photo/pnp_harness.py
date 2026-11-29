"""Shared harness for the PASTE-NOPHOTO acceptance tests (gate round 0, rule G1).

Spec: _spec_paste_no_photo.md at the worktree root, plus owner decisions of
21/10 (spec section 9) and 23/10 (relayed by the coordinator).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Everything enters through the real bot handlers (bot.on_text,
feat_intake.on_photo, bot.on_callback, bot.cmd_start, bot.cmd_menu,
feat_listings.cmd_cancel_addphoto) with fake Telegram objects, on a fresh
temporary SQLite file per test (never broker_bot.db).

Clock: tests move time by patching time.time (and db.vntime.now) at the
time source. Expiry must therefore be computed from the shared clock
(time.time / db.vntime), not from SQLite's own now().

"A restart" = every in-memory structure of the bot process is dropped:
utils._buffers, utils._media_groups, utils._addphoto_pending, every
ctx.user_data, and every pending asyncio task. Only the DB file survives.

"Kept" (durable) is checked without assuming a table name: the pasted text
(or photo file id) must be found in some table of the DB file other than the
listing tables (tg_listings*) and the listing event log. The owner chose a
separate store (decision 21/10), so a kept post must never be a listing row.
"""
import asyncio
import datetime as _dt
import os
import sqlite3
import time
import unicodedata

import bot
from core import config
import db
from intake import feat_intake
from listings import feat_listings
from media import photo_rules
from core import utils
from db import vntime
from core.utils import _buffers, _media_groups

_REAL_TIME = time.time
_REAL_SLEEP = asyncio.sleep
_REAL_FLUSH = feat_intake._flush_after

DAY = 86400
HOUR = 3600

# Old refusal the bot sends today when a pasted post has no photo
# (photo_rules.py:10-13, sent at feat_intake.py:350).
OLD_NO_PHOTO_TEXT = photo_rules.REASON_MESSAGES["no_photo"]
# Promise to be removed (bot.py:877-878, spec section 4 item 4).
OLD_PROMISE = "không có ảnh cũng được"
# Stray-photo question (feat_intake.py:1656), must not win over a kept post
# (spec section 4 item 5, test T2).
STRAY_QUESTION = "phải không anh"

# Tables that hold a listing or its history. A kept post must live elsewhere.
# intake_events / intake_batches: C1a event log, keeps content 7 days by owner
# decision 5/11 (c1-spec 2.4); like tg_events it is a log, not a kept copy.
LISTING_TABLE_PREFIXES = ("tg_listings", "tg_events", "intake_events", "intake_batches")


def fake_post(marker):
    """Invented post text (never real post text). marker is ASCII so it can
    be found in any column of the DB file."""
    # V5d (17/11): posts with the same price/phone/place are ONE post, so each marker gets its own phone.
    import zlib
    phone = "09051%05d" % (zlib.crc32(marker.encode()) % 100000)
    return (f"Cho thuê căn 2PN ở Sơn Trà, 12tr/tháng, tòa {marker}, "
            f"nội thất đầy đủ, liên hệ {phone}")


# ---------------------------------------------------------------- fakes
class FakePhoto:
    def __init__(self, file_id):
        self.file_id = file_id


class FakeUser:
    def __init__(self, uid):
        self.id = uid
        self.username = f"user{uid}"
        self.full_name = f"User {uid}"
        self.first_name = "Test"


class FakeChat:
    def __init__(self, chat_id, title=None):
        self.id = chat_id
        self.title = title
        self.username = None
        self.type = "private" if title is None else "channel"

    async def send_action(self, *_a, **_k):
        return None


class FakeMessage:
    _mid = [5000]

    def __init__(self, h, chat, user, text=None, caption=None, photo_ids=None,
                 media_group_id=None, forward_from_chat=None):
        FakeMessage._mid[0] += 1
        self.message_id = FakeMessage._mid[0]
        self._h = h
        self.chat = chat
        self.from_user = user
        self.text = text
        self.caption = caption
        self.photo = [FakePhoto(f) for f in (photo_ids or [])]
        self.media_group_id = media_group_id
        self.forward_from_chat = forward_from_chat
        self.forward_from = None
        self.forward_sender_name = None
        self.forward_origin = None

    @property
    def chat_id(self):
        return self.chat.id

    async def reply_text(self, text, reply_markup=None, **kwargs):
        # In a private chat reply_text only threads when asked to.
        reply_to = kwargs.get("reply_to_message_id")
        if reply_to is None and kwargs.get("do_quote"):
            reply_to = self.message_id
        params = kwargs.get("reply_parameters")
        if reply_to is None and params is not None:
            reply_to = getattr(params, "message_id", None)
        self._h.outbox.append({
            "kind": "reply", "chat_id": self.chat.id, "text": text,
            "markup": reply_markup, "reply_to": reply_to})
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

    async def answer(self, *_a, **_k):
        return None

    async def edit_message_text(self, text, reply_markup=None, **_kwargs):
        self._h.outbox.append({"kind": "edit", "chat_id": self.message.chat.id,
                               "text": text, "markup": reply_markup,
                               "reply_to": None})
        return None

    async def edit_message_reply_markup(self, reply_markup=None, **_kwargs):
        return None


class FakeUpdate:
    def __init__(self, message=None, callback_query=None):
        self.message = message
        self.callback_query = callback_query

    @property
    def effective_user(self):
        return (self.message or self.callback_query).from_user

    @property
    def effective_chat(self):
        if self.message:
            return self.message.chat
        return self.callback_query.message.chat

    @property
    def effective_message(self):
        return self.message or self.callback_query.message


class FakeBot:
    def __init__(self, h):
        self._h = h

    async def send_message(self, chat_id, text, reply_markup=None, **kwargs):
        reply_to = kwargs.get("reply_to_message_id")
        params = kwargs.get("reply_parameters")
        if reply_to is None and params is not None:
            reply_to = getattr(params, "message_id", None)
        self._h.outbox.append({"kind": "send", "chat_id": chat_id,
                               "text": text, "markup": reply_markup,
                               "reply_to": reply_to})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0), text=text)

    async def send_chat_action(self, *_a, **_k):
        return None

    async def send_photo(self, chat_id, *_a, **kwargs):
        self._h.outbox.append({"kind": "send", "chat_id": chat_id,
                               "text": kwargs.get("caption") or "",
                               "markup": kwargs.get("reply_markup"),
                               "reply_to": kwargs.get("reply_to_message_id")})
        return FakeMessage(self._h, FakeChat(chat_id), FakeUser(0))


class FakeCtx:
    def __init__(self, h):
        self.user_data = {}
        self.bot = FakeBot(h)
        self.args = []


# ---------------------------------------------------------------- harness
async def _noop(*_a, **_k):
    return None


async def _instant(*_a, **_k):
    return None


# FIX5: question asked once the quiet photo window ends (feat_intake._quiet_photos_expired).
QUIET_ASK = "ghép ảnh này vào"


def _clear_quiet_photos():
    for entry in list(feat_intake._quiet_photos.values()):
        if entry.get("timer"):
            entry["timer"].cancel()
    feat_intake._quiet_photos.clear()


class Harness:
    def __init__(self, monkeypatch, tmp_path):
        self.mp = monkeypatch
        self.offset = 0.0
        self.outbox = []
        self.ctxs = {}
        path = os.path.join(str(tmp_path), "pnp_acceptance.db")
        monkeypatch.setattr(config, "DB_PATH", path)
        self.db_path = path
        db.init_db()
        _buffers.clear()
        _media_groups.clear()
        utils._addphoto_pending.clear()
        _clear_quiet_photos()
        monkeypatch.setattr(time, "time", lambda: _REAL_TIME() + self.offset)
        monkeypatch.setattr(
            vntime, "now",
            lambda: _dt.datetime.fromtimestamp(time.time(), vntime.VN_TZ))
        monkeypatch.setattr(asyncio, "sleep", _instant)
        for mod in (utils, feat_intake, bot):
            for name in ("maybe_send_hint_to_chat", "maybe_send_hint"):
                if hasattr(mod, name):
                    monkeypatch.setattr(mod, name, _noop)
        # The 5 s collection timer never runs by itself; settle() runs the
        # real one at the moment the window would end.
        monkeypatch.setattr(feat_intake, "_flush_after", _noop)

    def close(self):
        _buffers.clear()
        _media_groups.clear()
        utils._addphoto_pending.clear()
        _clear_quiet_photos()

    # -- people -------------------------------------------------------
    def broker(self, uid, phone="0905123456"):
        db.get_or_create_broker(uid, f"user{uid}", f"User {uid}")
        db.update_broker(uid, pronoun="anh")
        if phone:
            db.set_broker_phone(uid, phone)
        from core import hints as _hints
        for key in _hints.HINTS:
            db.mark_hint_seen(uid, key)
        return uid

    def saved_listing(self, uid, marker="PNPSAVEDOLD"):
        """A listing the broker saved a minute ago (makes the stray-photo
        question reachable, feat_intake.py:1636-1664)."""
        return db.create_listing(
            uid, raw_text=fake_post(marker), photo_file_ids=["saved-photo"],
            parsed={"price_vnd": 9000000.0, "bedrooms": 1.0,
                    "district": "Hải Châu", "primary_phone": "0905123456"},
            missing_fields=[], status="submitted")

    def ctx(self, uid):
        if uid not in self.ctxs:
            self.ctxs[uid] = FakeCtx(self)
        return self.ctxs[uid]

    def _msg(self, uid, **kw):
        return FakeMessage(self, FakeChat(uid), FakeUser(uid), **kw)

    # -- actions ------------------------------------------------------
    async def drain(self, n=12):
        for _ in range(n):
            await _REAL_SLEEP(0)

    async def text(self, uid, text, forward_title=None):
        fwd = FakeChat(-100777, title=forward_title) if forward_title else None
        msg = self._msg(uid, text=text, forward_from_chat=fwd)
        await bot.on_text(FakeUpdate(message=msg), self.ctx(uid))
        await self.drain()
        return msg

    async def photo(self, uid, file_id):
        msg = self._msg(uid, photo_ids=[file_id])
        await feat_intake.on_photo(FakeUpdate(message=msg), self.ctx(uid))
        await self.drain()
        return msg

    async def album(self, uid, file_ids, mg_id="pnp-album"):
        for fid in file_ids:
            msg = self._msg(uid, photo_ids=[fid], media_group_id=mg_id)
            await feat_intake.on_photo(FakeUpdate(message=msg), self.ctx(uid))
        await self.drain()

    async def tap(self, uid, data):
        q = FakeQuery(self, data, FakeUser(uid), self._msg(uid))
        await bot.on_callback(FakeUpdate(callback_query=q), self.ctx(uid))
        await self.drain()

    async def command(self, uid, name):
        msg = self._msg(uid, text="/" + name)
        upd = FakeUpdate(message=msg)
        handler = {"start": bot.cmd_start, "menu": bot.cmd_menu,
                   "huy": feat_listings.cmd_cancel_addphoto}[name]
        await handler(upd, self.ctx(uid))
        await self.drain()

    async def settle(self, uid, tap_done=True):
        """End the collection window the way real time would, and answer
        "Đủ rồi" if the bot asks (feat_intake.py:162-170). Works whether or
        not the implementation still asks."""
        for _ in range(5):
            await self.drain()
            if uid not in _buffers:
                return
            _buffers[uid]["deadline"] = time.time() - 1
            cursor = len(self.outbox)
            await _REAL_FLUSH(uid, self.ctx(uid))
            await self.drain()
            if not (tap_done and self.button_since(cursor, uid, "buf:done")):
                return
            await self.tap(uid, "buf:done")

    def restart(self):
        """The bot process died and started again: only the DB file stays."""
        _buffers.clear()
        _media_groups.clear()
        utils._addphoto_pending.clear()
        _clear_quiet_photos()   # FIX5: the quiet photo hold is memory only
        self.ctxs.clear()
        current = asyncio.current_task()
        for task in asyncio.all_tasks():
            if task is not current:
                task.cancel()

    async def expire_quiet_photos(self, uid):
        """FIX5 (owner 29/11): a captionless photo that would ask "which post?" is first held
        quietly for 5 minutes (feat_intake._quiet_photos). End that window the way real time
        would: the photos must be held, no question asked yet; then the timer's own callback
        (feat_intake._quiet_photos_expired) runs and the old routing (question) follows."""
        await self.drain()
        entry = feat_intake._quiet_photos.get(uid)
        assert entry and entry.get("photos"), f"photos not held quietly for {uid}: {self.texts_to(uid)}"
        assert not any(QUIET_ASK in t for t in self.texts_to(uid)), (
            "asked before the 5-minute window ended", self.texts_to(uid))
        if entry.get("timer"):
            entry["timer"].cancel()
        await feat_intake._quiet_photos_expired(uid, self.ctx(uid), entry)
        await self.drain()
        assert uid not in feat_intake._quiet_photos, "hold still there after the window ended"

    def move_clock(self, seconds):
        self.offset += seconds

    def set_clock(self, ts):
        """Make time.time() read ts (epoch seconds) from now on."""
        self.offset = ts - _REAL_TIME()

    # -- what the broker saw -----------------------------------------
    def to(self, uid, since=0):
        return [m for m in self.outbox[since:] if m["chat_id"] == uid]

    def texts_to(self, uid, since=0):
        return [m["text"] or "" for m in self.to(uid, since)]

    @staticmethod
    def buttons(entry):
        markup = entry.get("markup")
        rows = getattr(markup, "inline_keyboard", None) or []
        return [(b.text, b.callback_data) for row in rows for b in row]

    def button_since(self, since, uid, data):
        return any(d == data for m in self.to(uid, since)
                   for _t, d in self.buttons(m))

    @staticmethod
    def is_cancel_label(label):
        low = unicodedata.normalize("NFC", label or "").lower()
        return "hủy" in low or "hủy" in low

    def cancel_buttons_since(self, since, uid):
        return [d for m in self.to(uid, since) for t, d in self.buttons(m)
                if d and self.is_cancel_label(t)]

    # -- what is stored ----------------------------------------------
    def _conn(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def tables_holding(self, needle):
        """Non-listing tables whose rows contain needle in any column."""
        conn = self._conn()
        try:
            names = [r[0] for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'")]
            hits = []
            for name in names:
                if name.startswith(LISTING_TABLE_PREFIXES) or name.startswith("sqlite_"):
                    continue
                try:
                    cols = [c[1] for c in conn.execute(f'PRAGMA table_info("{name}")')]
                except sqlite3.DatabaseError:
                    continue
                for col in cols:
                    try:
                        row = conn.execute(
                            f'SELECT 1 FROM "{name}" WHERE CAST("{col}" AS TEXT) '
                            'LIKE ? LIMIT 1', (f"%{needle}%",)).fetchone()
                    except sqlite3.DatabaseError:
                        row = None
                    if row:
                        hits.append(name)
                        break
            return hits
        finally:
            conn.close()

    def is_kept(self, needle):
        return bool(self.tables_holding(needle))

    def listings_with(self, uid, needle):
        conn = self._conn()
        try:
            ids = [r[0] for r in conn.execute(
                "SELECT id FROM tg_listings WHERE broker_id = ? AND raw_text LIKE ?"
                " AND status != 'deleted'", (uid, f"%{needle}%"))]
        finally:
            conn.close()
        return [db.get_listing(i) for i in ids]

    def listing_rows(self, uid):
        conn = self._conn()
        try:
            return conn.execute(
                "SELECT COUNT(*) FROM tg_listings WHERE broker_id = ?",
                (uid,)).fetchone()[0]
        finally:
            conn.close()

    def listings_count(self, uid):
        return (db.get_broker(uid) or {}).get("listings_count") or 0

    # -- composite expectations --------------------------------------
    def completed_listing(self, uid, marker, photo_ids):
        """The kept post became exactly one listing carrying the photos and
        is shown for confirmation (spec section 4 item 5)."""
        rows = self.listings_with(uid, marker)
        assert len(rows) == 1, f"expected one listing from the kept post, got {len(rows)}"
        row = rows[0]
        missing = [p for p in photo_ids if p not in (row.get("photo_file_ids") or [])]
        assert not missing, f"photos not attached to the kept post: {missing}"
        confirming = self.ctx(uid).user_data.get("confirming") or {}
        assert confirming.get("listing_id") == row["id"], \
            "the confirmation summary of the completed post was not opened"
        return row
