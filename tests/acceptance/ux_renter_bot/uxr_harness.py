"""UX bot khách đợt 1 (24/11/2026) harness. Spec: docs/specs/ux-renter-bot-2026-11-24.md sections 0-3.

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

World: the CB3 renter world (`rw`: temporary SQLite file, fixed clock Tue 3/11/2026 08:00 Vietnam time). The `world`
fixture also points db.vntime.now at that clock (like the BTNLOCK harness), so "✓ Sent HH:MM" and the 10-minute rule
read one clock.

The renter bot runs through its real handlers (feat_renter.on_start / on_text / on_callback). The one addition over
the older renter harnesses: every bot message is a Bubble with its own message_id, text and keyboard. A tap is made ON
a bubble (same message_id every time, like the BTNLOCK tap_on), and an edit by the bot changes that bubble the way
Telegram does, so a second tap sees what Telegram would show.

CALLBACK NAMES FIXED BY THE GATE (the tests read callback_data and button position, not labels):
| button                                   | callback_data                    | where                               |
|------------------------------------------|----------------------------------|-------------------------------------|
| ↩ Back (writing step / Rewrite screen)   | rb:back:<draft token>            | last row, first button              |
| Cancel (writing step / Rewrite screen)   | rb:no:<draft token>              | last row, second button             |
| Change channel (bad kho contact)         | rb:kx:<draft token>:ch           | on the reply to a bad contact       |
| Skip (note question after a viewing)     | rb:dz:<request tail>:<home key>  | on the note question                |
| New request (after rb:no)                | rb:new:go  (exists)              | on the cancelled-draft message      |
The ✓ / ↩ buttons of the renter lock are found by position (row 1 = ✓, row 2 = ↩), their callback_data is free.

I18N KEY FIXED BY THE GATE: renter_text key "draft_dropped" (5 languages) = the sentence /start adds when it drops an
unfinished draft because a request is open (section 1.4).
"""
import asyncio
import datetime as dt
import json
import pathlib
import sqlite3
import sys
import time
import types
from contextlib import closing

import pytest

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b", "kho_public"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cb3_harness import VN, prod, rw  # noqa: E402,F401
from cb_harness import FakeChat, FakeUpdate, FakeUser  # noqa: E402
from kho_public_harness import A, HASH, NAMES, PHONES, add  # noqa: E402

UID = 886900
KHO_LID = "tg:0123456789ab"
KHO_CODE = "k_0123456789ab"
FULL_VI = "Cần thuê căn 2 phòng ngủ ở Sơn Trà, giá dưới 15 triệu"
FULL_EN = "Looking for a 2 bedroom apartment in Son Tra under 15 million VND per month"


@pytest.fixture
def world(rw, monkeypatch):
    from db import vntime
    monkeypatch.setattr(vntime, "now", lambda: dt.datetime.fromtimestamp(rw.clock.t, vntime.VN_TZ))
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    feat = prod("renter.feat_renter")
    monkeypatch.setattr(feat, "_JUNK_SEEN", {})
    monkeypatch.setattr(feat, "_DRAFT_BUBBLE", {})
    rw.bind()
    return rw


# ---- fake Telegram with fixed messages ------------------------------------------------------------------------------
class Bubble:
    """One Telegram message (bot or user) with a stable message_id."""
    _next = [70000]

    def __init__(self, env, chat_id, text="", markup=None, user=None):
        Bubble._next[0] += 1
        self.message_id = Bubble._next[0]
        self.env, self.chat, self.from_user = env, FakeChat(chat_id), user
        self.text, self.reply_markup = text, markup
        self.caption, self.photo, self.sticker, self.media_group_id = None, [], None, None
        self.reply_to_message = None
        env.bubbles[self.message_id] = self

    @property
    def chat_id(self):
        return self.chat.id

    def get_bot(self):
        return self.env.bot

    async def reply_text(self, text, reply_markup=None, **_k):
        return self.env.new_bubble("reply", self.chat.id, text, reply_markup)

    async def edit_text(self, text, reply_markup=None, **_k):
        self.env.log("edit", self, text, reply_markup)
        self.text, self.reply_markup = text, reply_markup

    async def delete(self):
        return None


class Query:
    def __init__(self, env, data, user, message):
        self.env, self.data, self.from_user, self.message, self.id = env, data, user, message, "q"

    async def answer(self, text=None, show_alert=False, **_k):
        self.env.answers.append({"text": text, "alert": show_alert})

    async def edit_message_text(self, text, reply_markup=None, **_k):
        self.env.log("edit", self.message, text, reply_markup)
        self.message.text, self.message.reply_markup = text, reply_markup

    async def edit_message_reply_markup(self, reply_markup=None, **_k):
        self.env.log("markup", self.message, None, reply_markup)
        self.message.reply_markup = reply_markup


class Bot:
    def __init__(self, env):
        self.env = env

    async def send_message(self, chat_id, text, reply_markup=None, **_k):
        return self.env.new_bubble("send", chat_id, text, reply_markup)

    async def edit_message_reply_markup(self, chat_id=None, message_id=None, reply_markup=None, **_k):
        bubble = self.env.bubbles.get(message_id)
        if bubble is not None:
            self.env.log("markup", bubble, None, reply_markup)
            bubble.reply_markup = reply_markup

    async def edit_message_text(self, text=None, chat_id=None, message_id=None, reply_markup=None, **_k):
        bubble = self.env.bubbles.get(message_id)
        if bubble is not None:
            self.env.log("edit", bubble, text, reply_markup)
            bubble.text, bubble.reply_markup = text, reply_markup

    def __getattr__(self, name):
        async def _noop(*_a, **_k):
            return None
        return _noop


class Renter:
    """One renter in the client bot; user_data lives across updates like python-telegram-bot."""

    def __init__(self, rw, uid=UID, code="en", username="ann_rent"):
        self.rw, self.uid, self.code, self.username = rw, uid, code, username
        self.out, self.answers, self.bubbles, self.ud = [], [], {}, {}
        self.bot = Bot(self)
        self.last_answers = []

    # -- plumbing --
    def log(self, kind, bubble, text, markup):
        self.out.append({"kind": kind, "chat_id": bubble.chat.id, "message_id": bubble.message_id,
                         "text": text, "markup": markup, "bubble": bubble})

    def new_bubble(self, kind, chat_id, text, markup):
        bubble = Bubble(self, chat_id, text, markup)
        self.log(kind, bubble, text, markup)
        return bubble

    def _user(self):
        user = FakeUser(self.uid, self.code)
        user.username = self.username
        return user

    def _run(self, fn, update, args=()):
        self.rw.bind()
        ctx = types.SimpleNamespace(bot=self.bot, user_data=self.ud, chat_data={}, application=None,
                                    args=list(args), job_queue=None)
        start, before = len(self.out), len(self.answers)
        asyncio.run(getattr(prod("renter.feat_renter"), fn)(update, ctx))
        self.last_answers = self.answers[before:]
        return self.out[start:]

    # -- what the renter does --
    def start(self, *args):
        user = self._user()
        msg = Bubble(self, self.uid, "/start", user=user)
        return self._run("on_start", FakeUpdate(user, FakeChat(self.uid), message=msg), args)

    def say(self, words):
        user = self._user()
        msg = Bubble(self, self.uid, words, user=user)
        return self._run("on_text", FakeUpdate(user, FakeChat(self.uid), message=msg))

    def tap(self, bubble, data):
        """Tap callback `data` on THIS bubble (same message_id every time)."""
        user = self._user()
        return self._run("on_callback", FakeUpdate(user, FakeChat(self.uid), query=Query(self, data, user, bubble)))

    def show(self, body, markup):
        """A bot message as the outbox would have sent it (body + keyboard from the product's own builder)."""
        return Bubble(self, self.uid, body, markup)

    # -- reading --
    def newest_with(self, prefix):
        """The newest bot bubble whose CURRENT keyboard has a button whose data starts with prefix."""
        for entry in reversed(self.out):
            bubble = entry["bubble"]
            if any(d.startswith(prefix) for d in datas(bubble)):
                return bubble
        return None

    def toasts(self):
        return [a.get("text") or "" for a in self.last_answers]


# ---- keyboard readers -----------------------------------------------------------------------------------------------
def rows(bubble):
    """[[(label, callback_data or None)], ...] of the bubble's current keyboard."""
    markup = getattr(bubble, "reply_markup", None)
    return [[(b.text, getattr(b, "callback_data", None)) for b in row]
            for row in (getattr(markup, "inline_keyboard", None) or [])]


def labels(bubble):
    return [label for row in rows(bubble) for label, _d in row]


def datas(bubble):
    return [d for row in rows(bubble) for _l, d in row if d]


def data_with(bubble, prefix):
    hits = [d for d in datas(bubble) if d.startswith(prefix)]
    assert hits, f"no button starting with {prefix!r}; keyboard is {rows(bubble)}"
    return hits[0]


def sends_or_replies(entries):
    return [e for e in entries if e["kind"] in ("send", "reply")]


def edits(entries):
    return [e for e in entries if e["kind"] in ("edit", "markup")]


def sent_label(rw, lang="en"):
    stamp = dt.datetime.fromtimestamp(rw.clock.t, VN).strftime("%H:%M")
    return {"en": f"✓ Sent {stamp}", "vi": f"✓ Đã gửi {stamp}"}[lang]


# ---- database readers -----------------------------------------------------------------------------------------------
def draft_of(uid=UID):
    return prod("db.renter").get_draft(uid)


def status_of(rw, rid):
    return rw.q("SELECT status FROM renter_requests WHERE id=?", rid)[0]["status"]


def open_requests(rw, uid=UID):
    return [r["id"] for r in rw.q("SELECT id, status FROM renter_requests WHERE renter_telegram_id=?", uid)
            if r["status"] not in ("closed", "expired")]


def pins(rw):
    return rw.q("SELECT target FROM renter_offer_codes WHERE kind='home' AND target LIKE 'kho:%'")


def kho_links(rw):
    try:
        return rw.q("SELECT * FROM kho_request_links")
    except sqlite3.OperationalError:
        return []


def spy(monkeypatch, module, name, result=None):
    """Record every call of module.name; result=None keeps the real function, else the stub returns result."""
    calls, real = [], getattr(module, name)

    def wrapper(*a, **k):
        calls.append(a)
        return real(*a, **k) if result is None else result
    monkeypatch.setattr(module, name, wrapper)
    return calls


# ---- scenes ---------------------------------------------------------------------------------------------------------
def seed_kho(rw, lid=KHO_LID):
    now = time.time()
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("INSERT OR IGNORE INTO brokers(user_id, name, display_name, phone, created_at, updated_at)"
                     " VALUES (?,?,?,?,?,?)", (A, NAMES[A], NAMES[A], PHONES[A], now, now))
        conn.commit()
    return add(rw.path, lid, A, hashes=[HASH[0]], price_vnd=11_500_000, district="Hải Châu", bedrooms=2)


def kho_to_confirm(renter, bubble):
    """From a kho draft on `bubble` (step kho_when): tomorrow afternoon, Done, Telegram one tap. Returns the bubble
    that shows the confirm card (rb:ok)."""
    token = draft_of(renter.uid)["token"]
    renter.tap(bubble, f"rb:kw:{token}:20261104:a")
    renter.tap(bubble, f"rb:kw:{token}:done")
    renter.tap(bubble, f"rb:kx:{token}:tg")
    assert draft_of(renter.uid)["step"] == "confirm", "harness: the kho draft reaches the confirm card"
    return bubble


def confirm_card(renter, text=FULL_EN):
    """A typed request that reaches the confirm card; returns the bubble carrying rb:ok."""
    renter.say(text)
    bubble = renter.newest_with("rb:ok:")
    asked = renter.newest_with("rb:pt:")
    if bubble is None and asked is not None:    # EMBERSTEPS 15/12: the home-type question; "any type"
        renter.tap(asked, "rb:pt:%s:any" % draft_of(renter.uid)["token"])
        bubble = renter.newest_with("rb:ok:")
    asked = renter.newest_with("rb:mi:")
    if bubble is None and asked is not None:    # RENTERCOPY 07/12: the typed road asks the move-in date; "not sure"
        renter.tap(asked, "rb:mi:%s:unsure" % draft_of(renter.uid)["token"])
        bubble = renter.newest_with("rb:ok:")
    asked = renter.newest_with("rb:fr:")
    if bubble is None and asked is not None:    # RBOTFREE 14/12: the last question "anything else?"; skip it
        renter.tap(asked, "rb:fr:%s:skip" % draft_of(renter.uid)["token"])
        bubble = renter.newest_with("rb:ok:")
    asked = renter.newest_with("rb:sq:")
    if bubble is None and asked is not None:    # EMBERSTEPS 15/12: the sponsored question (only with the switch on); "no"
        renter.tap(asked, "rb:sq:%s:no" % draft_of(renter.uid)["token"])
        bubble = renter.newest_with("rb:ok:")
    assert bubble is not None, "harness: a fully readable request reaches the confirm card"
    return bubble


def deal_check_bubble(renter, rid, listing_id="L-dc-1"):
    """The DEAL30 'how is it going' question exactly as the outbox builds it."""
    outbox = prod("renter.feat_renter_outbox")
    request = prod("db.renter").get_request(rid)
    body, markup = outbox._content({"kind": "notice:deal_check", "payload": json.dumps({"listing_id": listing_id})},
                                   request)
    return renter.show(body, markup)


def dc_answer(rw, rid, listing_id="L-dc-1"):
    found = rw.q("SELECT answer FROM renter_deal_checks WHERE request_id=? AND listing_id=?", rid, listing_id)
    return found[0]["answer"] if found else None
