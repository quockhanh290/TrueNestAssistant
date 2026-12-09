"""CB3 acceptance harness (1/11/2026). Spec: .coord/clientbot/spec-cb3.md

ACCEPTANCE FILE: written by the gate. Codex must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Builds on the COMPARE world (temporary SQLite file, fake bot, real threaded HTTP server, two bot tokens, sample D with
brokers Linh, Tuan, Mai, Hung). New here:
- ONE fixed clock: Tuesday 3/11/2026 08:00 Vietnam time. time.time, db.*._now, db.vntime.now and every product module
  that imported _now all read rw.clock, so the 22:00 / 07:00 / 4 hour edges do not depend on the day the suite runs.
  Product code must take time from now=, _now, vntime or time.time; datetime.now() is not faked.
- a renter row with no phone (the real state before CB3); the phone arrives with the free slots.
- helpers for the three new screens. New functions are reached only through need()/prod(): missing = AssertionError.

DATA CONTRACT the tests read (the spec names the routes, not every field; the gate fixed these so the UI and the
tests agree, same as the selector list of COMPARE):
- every slot in GET schedule and GET renter-viewing is a dict {"slot_at": ts, "state": ...}, at any depth.
  Broker states: free, too_soon, taken. Renter states: free, too_soon, past, booked.
- GET schedule: "summary": {"homes": N, "brokers": M}; "contact": masked text or null; "shared_phone": text or null;
  "locked": null or the reason text.
- GET renter-viewing: "homes": list of {"title": ...}.
- each home in GET offers: "viewing_state": null | "pending" | "booked" | "declined"; "viewing_at": ts or null;
  "selectable": bool.
- errors: {"error": code}, field errors as in /api/renter/request ("fields": [...]).
DOM CONTRACT: see test_cb3_ui.py, top of file.
"""
import datetime as dt
import json
import pathlib
import re
import sqlite3
import sys
import threading
import time
import uuid
from contextlib import closing
from types import SimpleNamespace
from zoneinfo import ZoneInfo

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "compare"))

import compare_harness as ch  # noqa: E402
from compare_harness import (  # noqa: E402,F401
    B1, BROKER_TOKEN, DAY, H, HOUR, L, LANGS, M, MAIN, NAMES, ORIGINAL, OTHER_TG, RENTER_NAME, RENTER_PHONE, RENTER_TG,
    ROOT, ROUTE, SALE_TOKEN, SON_TRA, T, THIRD_TG, CWorld, Http, broker_key, need, page_of, prod,
    run, vn_date, walk_keys,
)
from cb2b_harness import buttons, make_ctx  # noqa: E402,F401

VN = ZoneInfo("Asia/Ho_Chi_Minh")
BASE_DAY = dt.date(2026, 11, 3)                      # a Tuesday
N1 = 77000105                                        # a fifth broker, for "a new broker arrives later"
CONTACT = "0977888999"                               # what the renter types; RENTER_PHONE is only inside her own words
SCHED = "/api/renter/schedule/"
PICK = "/api/renter-viewing/"
SECONDARY = ".actionbar[data-chrome] .actionbar__btn--secondary"
PHONES = {L: "0911000111", T: "0911000222", M: "0911000333", H: "0911000444"}
RENTER_SECRETS = (RENTER_NAME, "Hoa", RENTER_PHONE, CONTACT, "hoa.thue@example.com", ORIGINAL[:18], "5123456", "888999")


def vn_ts(days, hour, minute=0, second=0):
    """Vietnam wall clock on BASE_DAY + days, as a timestamp."""
    d = BASE_DAY + dt.timedelta(days=days)
    return dt.datetime(d.year, d.month, d.day, hour, minute, second, tzinfo=VN).timestamp()


def _is_times_ack(call):
    """The RENTERTIMESACK receipt: one web button labelled Edit free times (any language) opening /v3/schedule/<rid>."""
    text = prod("renter.renter_text")
    labels = {text.get("btn_edit_times", lang) for lang in LANGS}
    web = [b for b in buttons(call) if getattr(b, "web_app", None)]
    return any(b.text in labels and "/v3/schedule/" in b.web_app.url for b in web)


T0 = vn_ts(0, 8)
SLOTS = (vn_ts(1, 9), vn_ts(1, 10), vn_ts(1, 14), vn_ts(2, 9))


class KeyedHttp(Http):
    """A phone always sends a fresh Idempotency-Key on POST; a test that wants none passes extra={"Idempotency-Key": ""}."""

    def call(self, method, path, uid=None, token=SALE_TOKEN, body=None, init=None, extra=None):
        extra = dict(extra or {})
        if method == "POST":
            extra.setdefault("Idempotency-Key", uuid.uuid4().hex)
        return super().call(method, path, uid=uid, token=token, body=body, init=init, extra=extra)


class Cb3World(CWorld):
    def __init__(self, mp, path, stock_open=True):
        super().__init__(mp, path)
        self.clock.t = T0
        if stock_open:
            # KHOINVITE (Khanh 09/12): the stock is hidden from a renter until the bot has suggested it. Scenes that test
            # something else count every request as already suggested; the suggestion itself has its own scenes in
            # tests/acceptance/kho/test_kho_invite.py (stock_open=False).
            from renter import renter_stock
            mp.setattr(renter_stock, "stock_invited", lambda request_id, path=None: True)
        mp.setattr(time, "time", self.clock.ts)
        # OFFERBAL e88a0812 (Khanh 07/12, section 9): two hours on with fewer than AUTO_MORE_MIN_HOMES homes the planner
        # invites more agents and tells the renter (OB5 «notice:auto_more» / «notice:auto_none», log «auto:idle»). CB3
        # scenes count the CB3 messages only; that rule has its own scenes in tests/acceptance/offerbal, so it is off here
        # (same effect as the admin setting AUTO_MORE_MAX_ROUNDS = 0).
        from db import lead_more
        mp.setattr(lead_more, "max_runs", lambda path=None: 0)
        self.bind()

    def bind(self):
        """Every project module that did 'from db.core import _now' reads this world's clock."""
        for mod in list(sys.modules.values()):
            f = getattr(mod, "__file__", None) or ""
            if f.startswith(str(ROOT)) and callable(getattr(mod, "_now", None)) and mod._now != self.clock.ts:
                self.mp.setattr(mod, "_now", self.clock.ts)

    def at(self, days, hour, minute=0, second=0):
        self.clock.t = vn_ts(days, hour, minute, second)
        return self.clock.t

    def request(self, fields=None, tg=RENTER_TG, lang="vi", bridge=True, raw_fields=None, bot=None):
        rid = super().request(fields, tg=tg, lang=lang, bridge=False, raw_fields=raw_fields)
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("UPDATE renter_requests SET phone=NULL WHERE id=?", (rid,))
            conn.commit()
        if bridge:
            self.dispatch(bot)
        return rid

    # ---- reading the database --------------------------------------------------------------------------------
    def table(self, name):
        assert self.q("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", name), f"table {name} is missing"

    def columns(self, name):
        with closing(sqlite3.connect(self.path)) as conn:
            return {r[1] for r in conn.execute(f"PRAGMA table_info({name})")}

    def notices(self, rid=None, kind=None):
        rows = self.q("SELECT * FROM renter_message_queue WHERE kind LIKE 'notice:%' ORDER BY created_at, id")
        return [r for r in rows if (rid is None or r["request_id"] == rid) and (kind is None or r["kind"] == kind)]

    def log(self, rid, kind=None):
        self.table("renter_notice_log")
        rows = self.q("SELECT * FROM renter_notice_log WHERE request_id=? ORDER BY created_at, ref", rid)
        return [r for r in rows if kind is None or r["kind"] == kind]

    def shortlist(self, rid):
        self.table("renter_shortlist")
        return self.q("SELECT * FROM renter_shortlist WHERE request_id=? ORDER BY broker_id, listing_id", rid)

    def availability(self, rid):
        self.table("renter_availability")
        return [r["slot_at"] for r in
                self.q("SELECT slot_at FROM renter_availability WHERE request_id=? ORDER BY slot_at", rid)]

    def intent(self, rid, uid):
        found = [r for r in self.intents(rid) if r["broker_id"] == uid]
        assert found, f"no intent for broker {uid}"
        return found[0]

    def asks(self, uid=None, kind="renter_viewing_ask"):
        rows = self.q("SELECT * FROM send_queue WHERE kind=? ORDER BY id", kind)
        return [r for r in rows if uid is None or r["broker_id"] == uid]

    def viewings(self, uid):
        return self.q("SELECT * FROM viewings WHERE broker_id=? ORDER BY created_at", uid)

    def clients(self, uid):
        return self.q("SELECT * FROM clients WHERE broker_id=? ORDER BY created_at", uid)

    def snapshot(self, rid):
        """Everything a refused write must leave alone."""
        return {"request": self.q("SELECT * FROM renter_requests WHERE id=?", rid),
                "slots": self.availability(rid), "intents": self.intents(rid), "shortlist": self.shortlist(rid),
                "send": self.q("SELECT * FROM send_queue WHERE kind LIKE 'renter_viewing%'"),
                "viewings": self.q("SELECT * FROM viewings"), "clients": self.q("SELECT * FROM clients"),
                "notices": self.notices(rid)}

    # ---- running the jobs -------------------------------------------------------------------------------------
    def plan(self, now=None):
        self.bind()
        fn = need("renter.renter_notify", "plan")
        return fn(self.clock.t if now is None else now)

    def tick(self, bot=None):
        self.bind()
        bot = bot or self.bot()
        run(need("renter.feat_renter_outbox", "renter_tick")(make_ctx(bot)))
        return bot

    def told(self, bot, tg=RENTER_TG, acks=False):
        """Texts sent to this chat."""
        return [c["text"] for c in self.told_calls(bot, tg, acks=acks)]

    def told_calls(self, bot, tg=RENTER_TG, acks=False):
        """RENTERTIMESACK (Khanh 02/12): every save of free times now also sends the renter one "your times were sent"
        receipt (notice:times_sent, tested in tests/acceptance/rentertimesack). The CB3 counts are about the OTHER
        notices, so that receipt is left out unless acks=True. It is recognised by its one button, the Edit-free-times
        door to the times screen, in any of the five languages."""
        calls = [c for c in bot.calls if c["method"] == "send_message" and c["chat_id"] == tg]
        return calls if acks else [c for c in calls if not _is_times_ack(c)]

    def deliver(self, bot=None, n=6):
        """Run the broker bot sender until the queue is empty."""
        self.bind()
        bot = bot or self.bot()
        self.send_ticks(bot, n=n)
        return bot


@pytest.fixture
def rw(monkeypatch, tmp_path):
    return Cb3World(monkeypatch, str(tmp_path / "cb3.db"))


@pytest.fixture
def app(rw, monkeypatch):
    server = prod("webapp.server")
    rw.bind()
    monkeypatch.setattr(server, "BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setattr(server, "RENTER_BOT_TOKEN", SALE_TOKEN, raising=False)
    monkeypatch.setattr(server, "DEV_MODE", False)
    h = KeyedHttp(server)
    h.world = rw
    yield h
    h.close()


# ---- the three screens over HTTP ------------------------------------------------------------------------------

def home_keys(page, uid):
    found = [b["home_keys"] for b in page["brokers"] if b["name"] == NAMES[uid]]
    assert len(found) == 1, uid
    return found[0]


def post_shortlist(app, rid, keys, uid=RENTER_TG):
    return app.call("POST", ROUTE + rid + "/shortlist", uid=uid, body={"keys": keys})


def pick_homes(app, rid, *uids):
    page = page_of(app, rid)
    keys = [k for uid in uids for k in home_keys(page, uid)]
    status, body = post_shortlist(app, rid, keys)
    assert status == 200, (status, body)
    return keys


def get_times(app, rid, uid=RENTER_TG):
    return app.call("GET", SCHED + rid, uid=uid)


def post_times(app, rid, slots=SLOTS, channel="phone", contact=CONTACT, uid=RENTER_TG):
    return app.call("POST", SCHED + rid, uid=uid, body={"slots": list(slots), "channel": channel, "contact": contact})


def view(app, rid, uid):
    return app.call("GET", PICK + rid, uid=uid, token=BROKER_TOKEN)


def confirm(app, rid, uid, slot):
    return app.call("POST", PICK + rid + "/confirm", uid=uid, token=BROKER_TOKEN, body={"slot_at": slot})


def decline(app, rid, uid):
    return app.call("POST", PICK + rid + "/decline", uid=uid, token=BROKER_TOKEN, body={})


def walk_dicts(value):
    if isinstance(value, dict):
        yield value
        for v in value.values():
            yield from walk_dicts(v)
    elif isinstance(value, list):
        for v in value:
            yield from walk_dicts(v)


def slot_states(body):
    found = {d["slot_at"]: d["state"] for d in walk_dicts(body) if "slot_at" in d and "state" in d}
    assert found, f"no slots in the answer: {str(body)[:200]}"
    return found


def leaks(value, secrets=RENTER_SECRETS):
    text = value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)
    return [s for s in secrets if s in text]


def data_only(body):
    """The answer without its bundle of interface words, for scans of field names."""
    return {k: v for k, v in body.items() if k != "texts"}


def stage(app, rw, uids=(L, T), slots=SLOTS, channel="phone", contact=CONTACT, lang="vi", tg=RENTER_TG):
    """Sample D, then the renter ticks every home of these brokers and sends her times."""
    for uid, number in PHONES.items():
        rw.named_broker(uid, phone=number)
    rid, mr, ids = rw.scene(lang=lang, tg=tg)
    pick_homes(app, rid, *uids)
    status, body = post_times(app, rid, slots, channel, contact)
    assert status == 200, (status, body)
    return SimpleNamespace(rid=rid, mr=mr, ids=ids, slots=list(slots), body=body)


def booked(app, rw, uids=(L, T), uid=L, slot=None, **kw):
    s = stage(app, rw, uids=uids, **kw)
    slot = s.slots[0] if slot is None else slot
    status, body = confirm(app, s.rid, uid, slot)
    assert status == 200, (status, body)
    s.slot, s.answer = slot, body
    s.viewing_id = rw.intent(s.rid, uid)["viewing_id"]
    assert s.viewing_id, "the intent does not point at the viewing"
    return s


def together(*calls):
    """Run the calls at the same instant, in real threads, and return their answers."""
    gate = threading.Barrier(len(calls))
    out = [None] * len(calls)

    def work(i, fn):
        gate.wait(timeout=5)
        out[i] = fn()
    threads = [threading.Thread(target=work, args=(i, fn)) for i, fn in enumerate(calls)]
    for t in threads:
        t.start()
    return threads, out


# ---- the phone -------------------------------------------------------------------------------------------------

CONTACT_STUB = """
(() => { const w = window.Telegram.WebApp; window.__asked = 0;
  w.requestContact = function (cb) { window.__asked += 1; if (cb) cb(true); }; })();
"""


class Phone(ch.Phone):
    def __init__(self, app, old_telegram=False, **kw):
        super().__init__(app, **kw)
        self.sent = []
        self.page.add_init_script(CONTACT_STUB)
        if old_telegram:
            self.page.add_init_script("window.Telegram.WebApp.isVersionAtLeast = () => false;")
        self.page.on("request", self._log_post)

    def _log_post(self, req):
        if req.method == "POST":
            self.sent.append((req.url, json.loads(req.post_data or "{}")))

    def go(self, path, selector):
        self.page.goto(self.base + path, wait_until="domcontentloaded", timeout=45000)   # cold static cache = ~36 files through the test server; 15 s was flaky under load
        self.wait(selector)

    def schedule(self, rid, selector="[data-schedule-page]"):
        self.go("/v2/schedule/" + rid, selector)

    def pick(self, rid, selector="[data-pick-page]"):
        self.go("/v2/pick/" + rid, selector)

    def tick_home(self, key):
        self.tap(f'[data-select-home="{key}"]')


@pytest.fixture
def phone(app):
    pytest.importorskip("playwright.sync_api")
    made = []

    def make(**kw):
        p = Phone(app, **kw)
        made.append(p)
        return p
    yield make
    for p in made:
        p.close()


def ints(text):
    return [int(x) for x in re.findall(r"\d+", text)]


def offer_homes(text):
    """RENTERMSG2 (Khanh 02/12): the offers notice also carries the agent count and the request line (2PN, 15 triệu),
    so its home count n is read from the bold homes part ("<b>5 căn mới</b>"; Korean puts the agents first).
    A text without that part (old notice_proposals wording): every number, as ints()."""
    rt = prod("renter.renter_text")
    shapes = [re.escape(form).replace(r"\{n\}", r"(\d+)") for forms in rt._OFFERS_HOMES.values() for form in forms]
    for part in re.findall(r"<b>([^<]*)</b>", text):
        for shape in shapes:
            hit = re.fullmatch(shape, part)
            if hit:
                return [int(hit.group(1))]
    return ints(text)
