"""REQEDIT acceptance harness (30/10/2026). Spec: .coord/clientbot/spec-reqedit.md

ACCEPTANCE FILE: written by the gate. Codex must not edit, rename, skip or xfail anything in this folder;
make the tests pass by changing product code only.

Builds on the CB2b world (temporary SQLite file, ONE fake clock, fake bot, no network). New here:
- renter requests shaped the way the renter BOT stores them (max_price, accepted_bedrooms, areas as dicts),
  with a language, so the five-language checks and the legacy-alias check are real;
- a real threaded HTTP server (webapp.server.Handler) with two fake bot tokens and a signer that follows
  the Telegram initData algorithm, so the two-token rule is tested through the real _auth path;
- new product functions are reached only through need()/prod(): missing = AssertionError in that test.
"""
import http.client
import hashlib
import hmac
import json
import os
import pathlib
import sqlite3
import sys
import threading
import time
from contextlib import closing
from urllib.parse import urlencode

import pytest

_HERE = pathlib.Path(__file__).resolve().parent


def _root():
    forced = os.environ.get("REQEDIT_ROOT") or os.environ.get("CB2A_ROOT")
    if forced and (pathlib.Path(forced) / "bot.py").exists():
        return pathlib.Path(forced)
    for p in [_HERE, *_HERE.parents]:
        if (p / "bot.py").exists() and (p / "core/schema.py").exists():
            return p
    return pathlib.Path(r"D:\TrueNest\TrueNestCB1")


ROOT = _root()
sys.path.insert(0, str(ROOT / "tests" / "acceptance" / "cb2b"))
from cb2b_harness import (  # noqa: E402,F401
    ADMIN, B1, B2, B3, B4, B5, CHANNEL, DAY, HOUR, ORIGINAL, RENTER_NAME, RENTER_PHONE, RENTER_TG, REQ_OWNER,
    BoardBot, World as _BWorld, buttons, digits, make_ctx, need, prod, run, today_plus,
)

B6, B7, B8 = 5007, 5008, 5009
OTHER_TG = 9100002            # a second renter
THIRD_TG = 9100003
BROKER_TOKEN = "111111:BROKER_TEST_TOKEN"
SALE_TOKEN = "222222:SALE_TEST_TOKEN"
LANGS = ("vi", "en", "ru", "zh", "ko")
DISTRICT_NAMES = ["Hải Châu", "Thanh Khê", "Sơn Trà", "Ngũ Hành Sơn", "Liên Chiểu", "Cẩm Lệ"]


def bot_fields(**over):
    """A request exactly as the renter bot stores it after the questions (not the CB2b shortcut shape)."""
    f = {"max_price": 15_000_000, "accepted_bedrooms": [2], "bedrooms": 2,
         "areas": [{"name": "Hải Châu", "district": "Hải Châu", "ward": None}],
         "district": "Hải Châu", "ward": None, "max_brokers": 5}
    f.update(over)
    return f


def sign_init_data(token, user_id, auth_date=None, tamper=False):
    """initData as Telegram builds it: sorted k=v lines, secret = HMAC('WebAppData', token)."""
    data = {"auth_date": str(int(auth_date if auth_date is not None else time.time())),
            "query_id": "AAH_test", "user": json.dumps({"id": user_id, "first_name": "T"}, separators=(",", ":"))}
    check = "\n".join(f"{k}={v}" for k, v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    if tamper:
        data["user"] = json.dumps({"id": user_id + 1, "first_name": "T"}, separators=(",", ":"))
    return urlencode(data)


class Http:
    """A real webapp.server in a thread, on the temporary database."""

    def __init__(self, server_module):
        self.srv = server_module.Server(("127.0.0.1", 0), server_module.Handler)
        self.srv.daemon_threads = True
        self.port = self.srv.server_address[1]
        # C2FLAKY: remember every request thread still running, so close() can wait for them. A handler left over
        # from this test (a slow /api/renter/tgphoto download, getFile retried 3 times) must not wake up in the NEXT
        # test and read its half-built database ("no such table: brokers").
        self._busy = set()
        self._busy_lock = threading.Lock()
        run_one = self.srv.process_request_thread

        def tracked(request, client_address):
            me = threading.current_thread()
            with self._busy_lock:
                self._busy.add(me)
            try:
                run_one(request, client_address)
            finally:
                with self._busy_lock:
                    self._busy.discard(me)
        self.srv.process_request_thread = tracked
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()

    def call(self, method, path, uid=None, token=SALE_TOKEN, body=None, init=None, extra=None):
        headers = {"Content-Type": "application/json"}
        if init is not None:
            headers["X-Telegram-Init-Data"] = init
        elif uid is not None:
            headers["X-Telegram-Init-Data"] = sign_init_data(token, uid)
        headers.update(extra or {})
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=20)
        try:
            payload = json.dumps(body) if body is not None else None
            conn.request(method, path, body=payload, headers=headers)
            res = conn.getresponse()
            raw = res.read().decode("utf-8", "replace")
            try:
                data = json.loads(raw) if raw else {}
            except ValueError:
                data = {"_raw": raw}
            return res.status, data
        finally:
            conn.close()

    def close(self, wait=60.0):
        self.srv.shutdown()
        self.srv.server_close()
        end = time.time() + wait
        while time.time() < end:
            with self._busy_lock:
                if not self._busy:
                    break
            time.sleep(0.05)


class RWorld(_BWorld):
    def __init__(self, mp, path):
        super().__init__(mp, path)
        self.rules = prod("renter.renter_rules")

    # ---- requests -------------------------------------------------------------------------------------
    def request(self, fields=None, tg=RENTER_TG, lang="vi", bridge=True, raw_fields=None, bot=None):
        """A saved renter request: bot-shaped fields, a phone in the row, the CB1 queue row, then bridged."""
        f = raw_fields if raw_fields is not None else bot_fields(**(fields or {}))
        rid = self.renter.create_request(tg, RENTER_NAME, f, ORIGINAL, language=lang, now=self.clock.t,
                                         expires_at=self.clock.t + 7 * DAY)
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("UPDATE renter_requests SET phone=? WHERE id=?", (RENTER_PHONE, rid))
            conn.commit()
        self.renter.queue_message(tg, "renter_request_created", {"request_id": rid, "language": lang},
                                  request_id=rid)
        if bridge:
            self.dispatch(bot)
        return rid

    def edit(self, tg, rid, changes):
        fn = need("renter.renter_rules", "edit_request")
        return fn(tg, rid, changes, self.clock.t)

    def status(self, rid):
        fn = need("renter.renter_rules", "edit_status")
        return fn(self.rr(rid), self.clock.t)

    def window(self, mr, seconds=301):
        """Let the five-minute batching window of the request pass and run the sync (returns its notices)."""
        self.clock.advance(seconds)
        return self.match.sync_requirement_change(mr, now=self.clock.t)

    def vclient(self, rid):
        rows = self.q("SELECT * FROM clients WHERE id=?", self.renter.VIRTUAL_CLIENT_PREFIX + rid)
        assert rows, "virtual client row missing"
        return rows[0]

    def mrow(self, mr):
        return self.q("SELECT * FROM match_requests WHERE id=?", mr)[0]

    # ---- brokers and listings -------------------------------------------------------------------------
    def lister(self, uid, price=12_000_000, bedrooms=2, district="Hải Châu", **extra):
        """A broker with one confirmed listing; extra goes into the parsed JSON (ward, pet_policy...)."""
        self.db.get_or_create_broker(uid, f"u{uid}", f"B{uid}")
        parsed = {"price_vnd": price, "bedrooms": bedrooms, "district": district}
        # LEADPRIO L2/L4: inside the 30-minute window only a listing scoring >= 50 may be sent, so these
        # listings carry the four fields that lift the score from 36 to 50 (area, baths, description, lease).
        parsed.update(area_m2=60, bathrooms=2, min_lease_months=6,
                      description="Căn hộ hai phòng ngủ sáng sủa, gần chợ và trường học, đi bộ ra sông Hàn.")
        parsed.update(extra)
        self.listings[uid] = self.db.create_listing(
            uid, status="submitted", parsed=parsed, raw_text="x" * 80, photo_file_ids=["1", "2", "3"])
        return uid

    def proposal(self, broker, mr):
        """The renter flow has no hold step: the slot is taken when the broker presses Send (CB2b)."""
        from webapp import api
        body, code = api.submit_propose(broker, mr, [self.listings[broker]])
        assert code == 200, (broker, body)
        return body

    def lead_rows(self, mr):
        return [r for r in self.queue_rows(mr) if r["kind"] == "renter_lead"]

    def lead_row(self, mr, broker):
        rows = [r for r in self.lead_rows(mr) if r["broker_id"] == broker]
        assert len(rows) <= 1, "more than one queue row for one broker and request"
        return rows[0] if rows else None

    def lead_text(self, mr, broker):
        row = self.lead_row(mr, broker)
        assert row is not None, f"no lead row for broker {broker}"
        return json.loads(row["payload"]).get("text", "")

    def texts_to(self, bot, chat_id):
        return [c["text"] for c in bot.calls if c["method"] == "send_message" and c["chat_id"] == chat_id]

    def all_sent_text(self, bot):
        return "\n".join(c["text"] for c in bot.calls)

    def board_row(self, rid):
        return self.q("SELECT board_message_id, board_closed_at FROM renter_requests WHERE id=?", rid)[0]

    def sent_to_all(self, bot_ticks=4):
        """Deliver every due lead (a fresh bot) and return it."""
        bot = self.bot()
        self.send_ticks(bot, n=bot_ticks)
        return bot


@pytest.fixture
def rw(monkeypatch, tmp_path):
    return RWorld(monkeypatch, str(tmp_path / "reqedit.db"))


@pytest.fixture
def app(rw, monkeypatch):
    server = prod("webapp.server")
    monkeypatch.setattr(server, "BOT_TOKEN", BROKER_TOKEN)
    monkeypatch.setattr(server, "RENTER_BOT_TOKEN", SALE_TOKEN, raising=False)
    monkeypatch.setattr(server, "DEV_MODE", False)
    h = Http(server)
    h.world = rw
    yield h
    h.close()


def vn_date(world, days):
    import datetime as dt
    from zoneinfo import ZoneInfo
    d = dt.datetime.fromtimestamp(world.clock.t, ZoneInfo("Asia/Ho_Chi_Minh")).date()
    return (d + dt.timedelta(days=days)).isoformat()
