"""S9 debrief after a viewing: shared helpers.

Spec: .coord/clientbot/s9-spec.md. Written 04/11/2026 by the coordinator before any code exists; every test here is
expected to fail until S9 is built. The world, clock and phone come from the CB3/CONTACTLOG harnesses.
"""
import asyncio
import json
import pathlib
import sys
import types

_HERE = pathlib.Path(__file__).resolve().parent
for sub in ("cb3", "contactlog", "clientbot", "compare", "reqedit"):
    p = str(_HERE.parent / sub)
    if p not in sys.path:
        sys.path.insert(0, p)

from cb3_harness import (  # noqa: E402,F401
    CONTACT, DAY, HOUR, L, M, NAMES, PHONES, RENTER_TG, ROOT, SLOTS, T, T0, VN, app, booked, buttons, confirm, need,
    phone, pick_homes, post_times, prod, rw, stage, view, vn_ts)
from cb_harness import FakeBot, FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser  # noqa: E402

DEBRIEF = "/api/renter/debrief/"
VERDICTS = ("liked", "disliked", "may_close", "not_viewed")
PLUS = ("as_photos", "bright", "quiet", "broker_helpful")
MINUS = ("noisy", "damp", "overpriced")
REASONS = ("broker_moved", "already_rented", "renter_busy", "other")
SECRET_NOTE = "ghi chu rieng 7319"


def ask_time(s, uid=L):
    """1 hour after the booked hour of this broker."""
    return s.rw.intent(s.rid, uid)["slot_at"] + 3600


def at_ask(s, uid=L, extra=0):
    s.rw.clock.t = ask_time(s, uid) + extra
    return s.rw.clock.t


def booked_at(app, rw, uids=(L,), uid=L, slot=None, **kw):
    s = booked(app, rw, uids=uids, uid=uid, slot=slot, **kw)
    s.rw = rw
    return s


def get_page(app, rid, uid=RENTER_TG):
    return app.call("GET", DEBRIEF + rid, uid=uid)


def page_ok(app, rid, uid=RENTER_TG):
    status, body = get_page(app, rid, uid)
    assert status == 200, (status, body)
    return body


def homes(body):
    found = [h for v in body["viewings"] for h in v["homes"]]
    assert found, f"the page lists no home: {str(body)[:300]}"
    return found


def post(app, rid, home, verdict, tags=(), reason=None, note=None, uid=RENTER_TG):
    body = {"home": home, "verdict": verdict, "tags": list(tags)}
    if reason is not None:
        body["reason"] = reason
    if note is not None:
        body["note"] = note
    return app.call("POST", DEBRIEF + rid, uid=uid, body=body)


def answer_all(app, s, verdict="liked", **kw):
    for h in homes(page_ok(app, s.rid)):
        status, body = post(app, s.rid, h["key"], verdict, **kw)
        assert status == 200, (status, body)


def rows(rw, rid):
    rw.table("renter_debrief")
    return rw.q("SELECT * FROM renter_debrief WHERE request_id=? ORDER BY listing_id", rid)


def summaries(rw, broker=None):
    out = rw.q("SELECT * FROM send_queue WHERE kind='renter_debrief_summary' ORDER BY id")
    return [r for r in out if broker is None or r["broker_id"] == broker]


def sent_texts(bot, chat):
    return [c["text"] for c in bot.calls if c["method"] == "send_message" and c["chat_id"] == chat]


def callbacks(call):
    return [b.callback_data for b in buttons(call) if getattr(b, "callback_data", None)]


def web_urls(call):
    return [b.web_app.url for b in buttons(call) if getattr(b, "web_app", None)]


class Tapper:
    """Press renter bot buttons the way Telegram does, against the CB3 world."""

    def __init__(self, rw):
        self.rw, self.out, self.answers = rw, [], []

    def tap(self, data, uid=RENTER_TG, code="vi"):
        self.rw.bind()
        user, chat = FakeUser(uid, code), FakeChat(uid)
        msg = FakeMessage(self, chat, user, text="old")
        ctx = types.SimpleNamespace(bot=FakeBot(self), user_data={}, chat_data={}, application=None, args=[])
        start = len(self.out)
        asyncio.run(prod("renter.feat_renter").on_callback(FakeUpdate(user, chat, query=FakeQuery(self, data, user, msg)), ctx))
        return self.out[start:]

    def my(self, uid=RENTER_TG, code="vi"):
        self.rw.bind()
        user, chat = FakeUser(uid, code), FakeChat(uid)
        ctx = types.SimpleNamespace(bot=FakeBot(self), user_data={}, chat_data={}, application=None, args=[])
        start = len(self.out)
        asyncio.run(prod("renter.feat_renter").on_my(FakeUpdate(user, chat, message=FakeMessage(self, chat, user, text="/my")), ctx))
        return self.out[start:]


def markup_buttons(entry):
    markup = entry.get("markup")
    return [b for row in (getattr(markup, "inline_keyboard", None) or []) for b in row]


def payload_text(rw):
    return json.dumps([dict(r) for r in rw.q("SELECT * FROM send_queue")], ensure_ascii=False, default=str)
