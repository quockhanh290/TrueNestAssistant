"""CB2b acceptance harness (30/10/2026). Spec: .coord/clientbot/spec-cb2.md (sections 6, 9, 10 + the last
section "before the CB2b tests", which wins).

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything in
this folder; make the tests pass by changing product code only.

Builds on the CB2a world (temporary SQLite file, one fake clock, fake bot, no network). What is new here:
a bot that records channel posts and edits and can answer 429, renter requests that carry a real name,
phone and original text so leaks show, and the bulk seed recipe of the scan bench (500 brokers, 20
listings each) copied here because the bench lives outside the repo.
New product modules are reached only through prod()/need(): missing is an AssertionError in that test.
"""
import asyncio
import datetime as dt
import json
import pathlib
import random
import re
import sqlite3
import sys
import time
import uuid
from contextlib import closing

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "cb2a"))
from cb2a_harness import (  # noqa: E402,F401
    ADMIN, B1, B2, B3, B4, B5, DAY, GROUP_ID, HOUR, REQ_OWNER, RENTER_TG, ROOT,
    FakeBot, World as _World, make_ctx, need, prod, run, snapshot,
)

CHANNEL = -1002000111222            # a legitimate negative chat id: the board channel
BOT_NAME = "TrueNestTestBot"
RENTER_NAME = "Nguyễn Thị Hoa"
RENTER_PHONE = "0905123456"
ORIGINAL = "em Hoa can thue gap, goi 0905123456 hoac mail hoa.thue@example.com nhe"
LEAK_NOTE = "goi chi Hoa 0905123456"
BASE_FIELDS = {"budget_max": 15_000_000, "bedrooms": 2, "areas": ["Hải Châu"]}
DISTRICTS = ["Hải Châu", "Sơn Trà", "Thanh Khê", "Ngũ Hành Sơn", "Cẩm Lệ", "Liên Chiểu"]
INSERT_LISTING = ("INSERT INTO tg_listings (id, broker_id, raw_text, photos, photo_file_ids, photo_urls, parsed,"
                  " missing_fields, status, content_hash, created_at, updated_at, confirmed_at)"
                  " VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)")


class BoardBot(FakeBot):
    """FakeBot + channel edits, chat ids compared as text (a channel id may arrive as str), 429 once."""

    def __init__(self):
        super().__init__()
        self.fail_edit = None      # exception raised by edit_message_text
        self.retry_once = set()    # chat ids that answer 429 on their first send
        self.delivered = []        # (chat_id, clock time) of sends that really arrived
        self.attempts = []         # (chat_id, clock time) of every send, a 429 included
        self.clock = None

    def _fail(self, chat_id):
        for key, exc in self.fail_for.items():
            if str(key) == str(chat_id):
                return exc
        return None

    async def send_message(self, chat_id=None, text=None, **kw):
        self.calls.append({"method": "send_message", "chat_id": chat_id, "text": text or "", "kw": kw})
        self.attempts.append((chat_id, self.clock.t if self.clock else 0))
        if chat_id in self.retry_once:
            self.retry_once.discard(chat_id)
            from telegram.error import RetryAfter
            raise RetryAfter(1)
        exc = self._fail(chat_id)
        if exc is not None:
            raise exc
        self.delivered.append((chat_id, self.clock.t if self.clock else 0))
        return _Msg(len(self.calls))

    async def edit_message_text(self, text=None, chat_id=None, message_id=None, **kw):
        self.calls.append({"method": "edit_message_text", "chat_id": chat_id, "text": text or "",
                           "kw": dict(kw, message_id=message_id)})
        if self.fail_edit is not None:
            raise self.fail_edit
        return _Msg(message_id)

    def posts(self):
        return [c for c in self.calls if str(c["chat_id"]) == str(CHANNEL) and c["method"] == "send_message"]

    def edits(self):
        return [c for c in self.calls if str(c["chat_id"]) == str(CHANNEL) and c["method"] == "edit_message_text"]

    def bad_chat_ids(self):
        """Negative chat ids that are not the board channel (G4)."""
        out = []
        for c in self.chat_ids():
            if str(c) != str(CHANNEL) and int(c) < 0:
                out.append(c)
        return out


class _Msg:
    def __init__(self, message_id):
        self.message_id = message_id


def buttons(call):
    """All inline buttons of a recorded send, flat."""
    markup = call["kw"].get("reply_markup")
    assert markup is not None, "message has no inline keyboard"
    return [b for row in markup.inline_keyboard for b in row]


class World(_World):
    def __init__(self, mp, path):
        super().__init__(mp, path)
        from core import config
        self.config = config
        mp.setattr(config, "BOARD_CHANNEL_ID", "", raising=False)
        mp.setattr(config, "BOT_USERNAME", BOT_NAME, raising=False)
        mp.setattr(config, "WEBAPP_URL", "https://app.test")

    def board(self, channel=CHANNEL):
        self.mp.setattr(self.config, "BOARD_CHANNEL_ID", str(channel), raising=False)

    def bot(self):
        b = BoardBot()
        b.clock = self.clock
        return b

    # -- a renter request as CB1 leaves it: the queue row is the trigger
    def queue_renter(self, fields=None, tg=RENTER_TG, queue=True, phone=True, lifetime=7 * DAY):
        f = dict(BASE_FIELDS)
        f.update(fields or {})
        rid = self.renter.create_request(tg, RENTER_NAME, f, ORIGINAL, now=self.clock.t,
                                         expires_at=self.clock.t + lifetime)
        if phone:
            # renter.set_phone refuses before a broker is chosen; the row is written directly so a leak
            # of the phone column would still show, whatever the order of events becomes later.
            with closing(sqlite3.connect(self.path)) as conn:
                conn.execute("UPDATE renter_requests SET phone=? WHERE id=?", (RENTER_PHONE, rid))
                conn.commit()
        if queue:
            self.renter.queue_message(tg, "renter_request_created", {"request_id": rid, "language": "vi"},
                                      request_id=rid)
        return rid

    def mr_of(self, rid):
        ids = self.rr(rid)["match_request_ids"]
        assert ids, "renter request was not bridged"
        return ids[0]

    def match_count(self, rid):
        return self.q("SELECT COUNT(*) c FROM match_requests WHERE client_id=?",
                      self.renter.VIRTUAL_CLIENT_PREFIX + rid)[0]["c"]

    def queue_rows(self, mr=None):
        if mr is None:
            return self.q("SELECT * FROM send_queue ORDER BY id")
        return self.q("SELECT * FROM send_queue WHERE request_id=? ORDER BY id", mr)

    def queued_brokers(self, mr=None):
        return sorted(r["broker_id"] for r in self.queue_rows(mr))

    def dispatch(self, bot=None):
        tick = need("renter.feat_renter_dispatch", "dispatch_tick")
        ctx = make_ctx(bot or self.bot())
        run(tick(ctx))
        return ctx.bot

    def send_ticks(self, bot, n=3, step=1.1):
        tick = need("renter.feat_renter_dispatch", "send_tick")
        ctx = make_ctx(bot)
        for _ in range(n):
            self.clock.advance(step)
            run(tick(ctx))
        return bot

    # -- slots
    def slots(self, mr):
        return self.q("SELECT * FROM match_responses WHERE request_id=?", mr)

    def slot_history(self, mr):
        return self.q("SELECT * FROM match_slot_history WHERE request_id=?", mr)

    def more_listings(self, uid, n, start_price=9_000_000, step=500_000):
        ids = [self.listing(uid, price=start_price + i * step) for i in range(n)]
        return ids

    def make_stale(self, listing_id, days=61):
        old = self.clock.t - days * DAY
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("UPDATE tg_listings SET confirmed_at=?, updated_at=?, created_at=? WHERE id=?",
                         (old, old, old, listing_id))
            conn.commit()

    def in_debt(self, uid):
        """A real unpaid deal: the same fact _broker_refusal reads.
        DEAL30 (owner 07/11): only a deal whose renter came from TrueNest owes a fee, so the deal is made for a
        client card that renter_schedule.confirm gave this broker (released contact), with the fee switch on."""
        self.mp.setenv("TRUENEST_FEE_ENABLED", "true")
        import db.renter as renter_db
        renter_db.migrate(self.path)
        now = time.time()
        rid = "rr:" + uuid.uuid4().hex[:12]
        cid = self.db.create_client(uid, name="x", phone="0977000111", status="new")
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("INSERT INTO renter_requests (id, renter_telegram_id, name, phone, language, status,"
                         " created_at, expires_at, contact_channel) VALUES (?,?,?,?,?,?,?,?,?)",
                         (rid, 88000000 + uuid.uuid4().int % 100000, "x", "0977000111", "en", "chosen",
                          now - 3600, now + 7 * DAY, "phone"))
            conn.execute("INSERT INTO renter_contact_intents (request_id, broker_id, status, created_at,"
                         " client_id, contact_released_at, updated_at) VALUES (?,?,?,?,?,?,?)",
                         (rid, uid, "booked", now - 1800, cid, now - 600, now - 600))
            conn.commit()
        deal_id = self.db.create_deal(uid, client_id=cid, client_name="x", commission_vnd=5_000_000)
        assert self.db.has_unpaid_debt(uid), "harness: the deal did not make a debt"
        # FEEBLOCK (01/12): a broker is stopped only when the fee is MORE than 7 days old (DEBTGATE overdue_fees).
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("UPDATE deals SET closed_at=? WHERE id=?", (time.time() - 8 * DAY, deal_id))
            conn.commit()
        assert self.db.overdue_fees(uid)["count"] > 0, "harness: the debt is not overdue"

    def ban(self, uid, days=5):
        """The 7-day propose ban, written to its real column."""
        self.db.get_refresh_cooldown(uid)      # runs the column migration
        until = self.clock.t + days * DAY
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("UPDATE brokers SET refresh_cooldown_until=? WHERE user_id=?", (until, uid))
            conn.commit()
        assert self.db.get_refresh_cooldown(uid), "harness: the ban did not take"
        return until

    def backdate_slot(self, mr, broker, seconds=3700):
        with closing(sqlite3.connect(self.path)) as conn:
            cur = conn.execute("UPDATE match_responses SET created_at=created_at-? WHERE request_id=?"
                               " AND responder_broker_id=?", (seconds, mr, broker))
            conn.commit()
            assert cur.rowcount == 1, "no slot row to backdate"


@pytest.fixture
def w(monkeypatch, tmp_path):
    # FEETOGGLE 04/12: nợ chỉ chặn/nhắc khi đang thu phí (Q1 «treo»)
    monkeypatch.setenv("TRUENEST_FEE_ENABLED", "true")
    return World(monkeypatch, str(tmp_path / "cb2b.db"))


# ---- bulk seed: the recipe of C:\tmp\scanbench\bench.py -----------------------------------------------
def insert_listings(world, rows):
    with closing(sqlite3.connect(world.path)) as conn:
        conn.executemany(INSERT_LISTING, rows)
        conn.commit()


def listing_row(uid, parsed, now, status="submitted"):
    photos = json.dumps(["p1", "p2", "p3"])
    return ("tg:" + uuid.uuid4().hex[:12], uid, "x" * 80, photos, photos, "[]",
            json.dumps(parsed, ensure_ascii=False), "[]", status, None, now, now, now)


def seed_bulk(world, n, per=20, first_uid=1002, seed=1):
    """n brokers with per listings each, exactly as the bench draws them."""
    rnd = random.Random(seed)
    now = world.clock.t
    uids = list(range(first_uid, first_uid + n))
    for uid in uids:
        world.db.get_or_create_broker(uid, f"b{uid}", f"B{uid}")
    rows = []
    for uid in uids:
        for _ in range(per):
            parsed = {"price_vnd": rnd.choice(range(5, 26)) * 1_000_000,
                      "bedrooms": rnd.choice([0, 1, 1, 2, 2, 3, 4]), "district": rnd.choice(DISTRICTS),
                      "pet_friendly": True, "property_type": "apartment"}
            rows.append(listing_row(uid, parsed, now))
    insert_listings(world, rows)
    return uids


def wards_of(district):
    """Real current wards whose former district is `district` (they match by ward, not by the name)."""
    from geo import locations
    out = []
    for key, entry in locations._load()["unit_map"].items():
        if district in (entry.get("old_districts") or ()):
            out.append(key)
    return out


def seed_variety(world, n=200, per=8, first_uid=2001, seed=7):
    """Listings written the many ways real ones are: aliases, no accents, ward only, text numbers."""
    rnd = random.Random(seed)
    now = world.clock.t
    wards = wards_of("Hải Châu")[:3]
    uids = list(range(first_uid, first_uid + n))
    for uid in uids:
        world.db.get_or_create_broker(uid, f"v{uid}", f"V{uid}")
    district_pool = DISTRICTS + ["Quận Hải Châu", "hai chau", "HẢI CHÂU", "Hai Chau", "Son Tra", None]
    rows = []
    for uid in uids:
        for _ in range(per):
            parsed = {"price_vnd": rnd.choice([5, 7, 8, 9, 10, 12, 14, 15, 16, 16.4, 18, 22]) * 1_000_000,
                      "bedrooms": rnd.choice([0, 1, 2, 3, 4, 5]),
                      "district": rnd.choice(district_pool),
                      "property_type": rnd.choice(["apartment", "apartment", "studio", "house"])}
            if parsed["district"] is None or rnd.random() < 0.1:
                if wards:
                    parsed["ward"] = rnd.choice(wards)
            kind = rnd.random()
            if kind < 0.06:
                parsed["price_vnd"] = str(int(parsed["price_vnd"]))
            elif kind < 0.12:
                parsed["bedrooms"] = str(parsed["bedrooms"])
            status = "draft" if rnd.random() < 0.05 else "submitted"
            rows.append(listing_row(uid, parsed, now, status=status))
    insert_listings(world, rows)
    return uids


def variety_cases(world):
    """Renter request shapes for the prefilter check; a ward case only if the catalog has one."""
    cases = {
        "plain": {"budget_max": 15_000_000, "bedrooms": 2, "areas": ["Hải Châu"]},
        "budget_approx": {"budget_max": 15_000_000, "budget_approx": True, "bedrooms": 2, "areas": ["Hải Châu"]},
        "studio": {"accepted_bedrooms": ["studio"], "budget_max": 9_000_000, "areas": ["Sơn Trà"]},
        "two_areas": {"accepted_bedrooms": [1, 2], "max_price": 12_000_000,
                      "areas": [{"name": "Hải Châu", "district": "Hải Châu", "ward": None},
                                {"name": "Sơn Trà", "district": "Sơn Trà", "ward": None}]},
        "four_plus": {"accepted_bedrooms": ["4+"], "budget_max": 25_000_000, "areas": ["Thanh Khê"]},
        "with_floor": {"budget_min": 10_000_000, "budget_max": 14_000_000, "bedrooms": 1, "areas": ["Hải Châu"]},
    }
    wards = wards_of("Hải Châu")
    if wards:
        cases["ward_only"] = {"budget_max": 15_000_000, "bedrooms": 2,
                              "areas": [{"name": wards[0], "district": None, "ward": wards[0]}]}
    return cases


def full_matcher(world, mr, uids):
    """Ground truth: the brokers the real matcher gives at least one listing for this request."""
    row = world.mr(mr)
    out = set()
    for uid in uids:
        if world.match.request_matching_listings(row, responder_broker_id=uid, limit=None)["items"]:
            out.add(uid)
    return out


# ---- event-loop stall probe (G1, G2) -----------------------------------------------------------------
STALL_FLOOR = 0.05      # Windows timers tick at about 16 ms, so a gap under this is not a blocked loop


async def _heartbeat(stop, gaps, answered):
    last = time.perf_counter()
    while not stop.is_set():
        await asyncio.sleep(0.01)
        t = time.perf_counter()
        gaps.append(t - last)
        answered.append(t)            # the fake command handler: answered every time it gets the loop
        last = t


async def _measure(work):
    stop, gaps, answered = asyncio.Event(), [], []
    beat = asyncio.create_task(_heartbeat(stop, gaps, answered))
    await asyncio.sleep(0)
    started = time.perf_counter()
    await work()
    wall = time.perf_counter() - started
    stop.set()
    await beat
    return {"wall": wall, "blocked": sum(g for g in gaps if g >= STALL_FLOOR),
            "stall": max(gaps) if gaps else wall, "answered": len(answered)}


def measure_loop(work):
    """work: an async callable. Returns wall, total blocked seconds, longest stall, handler answers."""
    return asyncio.run(_measure(work))


def measure_busy(work):
    """Exact time the event loop spends running callbacks: every Handle, however short (G1).

    Each callback is timed, so nothing under the stall floor is lost. It is wall time, so a callback that
    waits for the GIL behind a worker thread counts in full: the figure errs against the product."""
    import asyncio.events as events
    real, box = events.Handle._run, [0.0]

    def timed(self):
        started = time.perf_counter()
        try:
            return real(self)
        finally:
            box[0] += time.perf_counter() - started
    events.Handle._run = timed
    started = time.perf_counter()
    try:
        asyncio.run(work())
    finally:
        events.Handle._run = real
    return {"wall": time.perf_counter() - started, "busy": box[0]}


def today_plus(world, days):
    return dt.datetime.fromtimestamp(world.clock.t + days * DAY).date()


def digits(text):
    return re.sub(r"\D", "", text or "")
