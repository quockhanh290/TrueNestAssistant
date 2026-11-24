"""KHO-A1 harness: "Xin xem" on /kho sends to the brokers at once (Khanh 23/11/2026). Spec: .coord/kho-a1/spec.md

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

World: the KHO-RULE renter world (CB3 clock Tue 3/11/2026 08:00 VN, temporary SQLite, fake bot, real HTTP server).
`pair(rw)` makes ONE home listed by two brokers: L the dear copy (12M), T the cheap one (11M, the card's main price).
The client bot is driven through its real handlers (on_start / on_callback / on_text).
"""
import asyncio
import datetime as dt
import json
import pathlib
import sys
import types

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("kho_rule", "kho", "khoreview", "cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from khorule_renter_harness import (  # noqa: E402,F401
    L, M, T, app, ask, no_ops_send, pair, prod, put, responses, rw, stock_ok,
)
from cb3_harness import BASE_DAY, CONTACT, RENTER_TG, post_times, vn_ts  # noqa: E402,F401
from cb_harness import FakeBot, FakeChat, FakeMessage, FakeQuery, FakeUpdate, FakeUser  # noqa: E402

UID = 886700
USERNAME = "ann_rent"
AFTERNOON = (13, 14, 15, 16)
LANGS5 = ("en", "vi", "ko", "zh", "ru")


class Chat:
    """One renter in the client bot. username=None means a Telegram account without @username."""

    def __init__(self, rw, uid=UID, code="en", username=USERNAME):
        self.rw, self.out, self.answers, self.ud = rw, [], [], {}
        self.uid, self.code, self.username = uid, code, username

    def _user(self):
        user = FakeUser(self.uid, self.code)
        user.username = self.username
        return user

    def _run(self, fn, update, args=()):
        self.rw.bind()
        ctx = types.SimpleNamespace(bot=FakeBot(self), user_data=self.ud, chat_data={}, application=None,
                                    args=list(args), job_queue=None)
        start = len(self.out)
        asyncio.run(getattr(prod("renter.feat_renter"), fn)(update, ctx))
        return self.out[start:]

    def start(self, *args):
        user, ch = self._user(), FakeChat(self.uid)
        return self._run("on_start", FakeUpdate(user, ch, message=FakeMessage(self, ch, user, text="/start")), args)

    def tap(self, data):
        user, ch = self._user(), FakeChat(self.uid)
        msg = FakeMessage(self, ch, user, text="x")
        return self._run("on_callback", FakeUpdate(user, ch, query=FakeQuery(self, data, user, msg)))

    def say(self, words):
        user, ch = self._user(), FakeChat(self.uid)
        return self._run("on_text", FakeUpdate(user, ch, message=FakeMessage(self, ch, user, text=words)))

    # ---- reading --------------------------------------------------------------------------------------------
    def draft(self):
        self.rw.bind()
        return prod("db.renter").get_draft(self.uid)

    def token(self):
        draft = self.draft()
        assert draft, "no draft"
        return draft["token"]

    def active(self):
        self.rw.bind()
        return prod("db.renter").get_active_request(self.uid)

    def requests(self):
        return self.rw.q("SELECT * FROM renter_requests WHERE renter_telegram_id=?", self.uid)

    def texts(self):
        return "\n".join(str(e.get("text") or "") for e in self.out) + "\n" + "\n".join(
            str(a.get("text") or "") for a in self.answers)


def rows_of(entry):
    return list(getattr(entry.get("markup"), "inline_keyboard", None) or [])


def datas(entries):
    out = []
    for e in entries:
        for row in rows_of(e):
            out += [b.callback_data for b in row if getattr(b, "callback_data", None)]
    return out


def last_markup_entry(entries, prefix):
    """The newest message whose keyboard has a button starting with prefix."""
    for e in reversed(entries):
        if any(str(getattr(b, "callback_data", "") or "").startswith(prefix) for row in rows_of(e) for b in row):
            return e
    return None


def code_of(lid):
    from db import public_stock
    code = public_stock.start_code(lid)
    assert code, lid
    return code


def day(days):
    return (BASE_DAY + dt.timedelta(days=days)).strftime("%Y%m%d")


def band_data(chat, days, band):
    return f"rb:kw:{chat.token()}:{day(days)}:{band}"


def pick_times(chat, *picks):
    """picks = (days, band letter); then Done. Returns the output of Done."""
    for days, band in picks:
        chat.tap(band_data(chat, days, band))
    return chat.tap(f"rb:kw:{chat.token()}:done")


def afternoon_slots(days=1):
    return [vn_ts(days, h) for h in AFTERNOON]


def go_to_confirm_by_telegram(chat, picks=((1, "a"),)):
    pick_times(chat, *picks)
    return chat.tap(f"rb:kx:{chat.token()}:tg")


def post(chat):
    """Tap the Post / Send button of the confirm card (rb:ok:<token>)."""
    return chat.tap(f"rb:ok:{chat.token()}")


def viewing_asks(rw, rid):
    return [r for r in rw.asks() if r["request_id"] == rid]


def ask_prices(rw, rid):
    return rw.q("SELECT * FROM renter_ask_prices WHERE request_id=? ORDER BY broker_id, listing_id", rid)


def facts(rw, rid):
    """What a broker-facing viewing ask leaves in the database, without ids, renter or times of writing."""
    req = rw.q("SELECT status, phone, contact_channel FROM renter_requests WHERE id=?", rid)[0]
    mr = rw.rr(rid)["match_request_ids"]
    return {
        "shortlist": sorted((r["broker_id"], r["listing_id"]) for r in rw.shortlist(rid)),
        "ask_prices": sorted((r["broker_id"], r["listing_id"], r["quoted_price_vnd"], r["own_price_vnd"], r["card"],
                              r["price_vnd"]) for r in ask_prices(rw, rid)),
        "responses": {k: sorted(v) for k, v in responses(rw, mr[0]).items()} if mr else None,
        "intents": sorted((r["broker_id"], r["status"], r["listing_count"]) for r in rw.intents(rid)),
        "asks": sorted((r["broker_id"], r["status"], json.loads(r["payload"] or "{}").get("listing_count"))
                       for r in viewing_asks(rw, rid)),
        "slots": rw.availability(rid),
        "request": (req["status"], req["phone"], req["contact_channel"]),
    }
