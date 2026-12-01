"""DEALGAP acceptance harness. Spec: docs/design/dealgap-spec-2026-12-01.md (owner decision 01/12/2026).

ACCEPTANCE FILE: written by the gate. The coder must not edit, rename, skip or xfail anything in this folder.

A new ops signal `deal_gap`: a renter told the renter bot "deposited" (DEAL30 renter_deal_check.record_answer) or
"may_close" (S9 debrief, table renter_debrief), 3 days have passed and the responsible broker still has no deal for
that home. The signal only reports; it never creates a deal and never changes a fee or a status (owner 07/11).

Built on the OPSACT turn 2 world (`w`: temp DB, NOW = 22/11/2026 00:30 VN = 21/11 17:30 UTC = 21/11 10:30 Calgary,
fake Telegram, no network). Seeding goes through the project's own functions (db.renter.create_request,
renter_deal_check.record_answer, db.create_deal); SQL only where no setter exists without the whole viewing chain:
a listing row, the renter's shortlist row and the booked contact intent (same shape as the v3 sweep seed), and an
S9 debrief row (renter_debrief.record needs a viewing + home key built by the web flow).

Every expected sentence is typed here in full on purpose; never import one from product code.
"""
import json
import uuid
from types import SimpleNamespace

import pytest

from opsact_r2_harness import (ADMIN, BROKER, BROKER2, DAY, HOUR, NOW, FakeBot, broker_ctx, coded, flat,  # noqa: F401
                               run)

WEBAPP = "https://tn-staging.example.vn/app"
SIGNAL = "deal_gap"
MARK = "deal_signals_since"   # ops_counters row (day "mark"): when the two signals were switched on
THREE = 3 * DAY
KIND_VI = {"deposited": "đã cọc", "may_close": "có thể chốt"}

# ------------------------------------------------------------------ approved wording (spec section 4)
OPS_TEXT = ("🤝 Khách {renter} báo {kind} căn {label} của {broker} từ {date}, đã {days} ngày mà chưa có deal.\n\n"
            "Nếu bỏ mặc: deal không được ghi, TrueNest mất phí của deal này.\n\n"
            "Nên làm: nhắc môi giới ghi deal.")
REMIND_TEXT = ("{P} ơi, khách {renter} báo {kind} căn {label} từ ngày {date} ạ.\n"
               "{P} ghi giao dịch cho căn này trong app giúp em nhé.")
# PAIRLOG 01/12: điều phối cho phép nút Xem dòng thời gian (web_app) cạnh hai nút callback; coded() kiểm riêng nút đó.
OPS_BUTTONS = [("Nhắc ghi deal", "remind"), ("Bỏ qua", "dismiss")]
APP_BUTTON = "📝 Ghi giao dịch"


TRACE = "deal_trace"
TRACE_WINDOW = 30 * DAY
TRACE_GRACE = DAY
STATUS_VI = {"rented": "Đã thuê", "deleted": "Đã xoá", "expired": "Hết hạn"}
TRACE_TEXT = ("🔎 Căn {label} của {broker} chuyển «{status}» ngày {changed}, {days} ngày sau buổi xem với khách "
              "{renter} (khách TrueNest, xem ngày {viewed}), mà chưa có deal.\n\n"
              "Nếu bỏ mặc: khách có thể đã thuê căn này mà deal không được ghi, TrueNest mất phí.\n\n"
              "Nên làm: nhắc môi giới ghi deal.")
TRACE_REMIND = ("{P} ơi, căn {label} đã chuyển «{status}» sau buổi xem ngày {viewed} với khách {renter} ạ.\n"
                "Nếu khách đã thuê căn này, {p} ghi giao dịch trong app giúp em nhé.")


def trace_text(label, broker, status, changed, days, renter, viewed):
    return TRACE_TEXT.format(label=label, broker=broker, status=STATUS_VI[status], changed=changed, days=days,
                             renter=renter, viewed=viewed)


def trace_remind(pronoun, label, status, viewed, renter):
    return TRACE_REMIND.format(P=pronoun.capitalize(), p=pronoun, label=label, status=STATUS_VI[status],
                               viewed=viewed, renter=renter)


def ops_text(renter, kind, label, broker, date, days=3):
    return OPS_TEXT.format(renter=renter, kind=KIND_VI[kind], label=label, broker=broker, date=date, days=days)


def remind_text(pronoun, renter, kind, label, date):
    return REMIND_TEXT.format(P=pronoun.capitalize(), renter=renter, kind=KIND_VI[kind], label=label, date=date)


class Gap:
    """Seeding + reading for one test, on top of the turn 2 world."""

    def __init__(self, w, monkeypatch, mark=True):
        self.w = w
        if mark:
            # Khanh 01/12: the signals count only from the moment they were switched on. Every older test seeds
            # words and status changes in the past, so it switches them on 90 days before NOW first.
            from db import ops_act
            assert ops_act.signal_mark(MARK, w.t - 90 * DAY, path=w.path) == int(w.t - 90 * DAY)
        self._tg = 990100
        self._booked = 0
        from core import config
        monkeypatch.setattr(config, "WEBAPP_URL", WEBAPP, raising=False)
        monkeypatch.setattr(config, "WEBAPP_UI", "v3", raising=False)

    def __getattr__(self, name):
        return getattr(self.w, name)

    # ------------------------------------------------------------- seeding
    def listing(self, uid=BROKER, building="Monarchy", status="submitted"):
        lid = "lst" + uuid.uuid4().hex[:8]
        parsed = {"property_type": "apartment", "bedrooms": 2, "building_name": building, "district": "Sơn Trà"}
        self.w.sql("INSERT INTO tg_listings (id, broker_id, parsed, status, created_at, updated_at) "
                   "VALUES (?, ?, ?, ?, ?, ?)",
                   (lid, uid, json.dumps(parsed, ensure_ascii=False), status, self.w.t - 30 * DAY,
                    self.w.t - 30 * DAY))
        return lid

    def label(self, lid):
        from db import listing_rules
        parsed = json.loads(self.w.sql("SELECT parsed FROM tg_listings WHERE id=?", (lid,))[0]["parsed"])
        return listing_rules.listing_display_name(parsed)

    def status(self, lid):
        return self.w.sql("SELECT status FROM tg_listings WHERE id=?", (lid,))[0]["status"]

    def renter(self, name="Hoa", broker=BROKER, lid=None, age=10 * DAY):
        """A renter-bot request `age` old whose shortlist holds `lid` of `broker`, with a booked contact intent.
        Returns SimpleNamespace(tg, rid, lid, broker, name)."""
        from db import renter
        self._tg += 1
        tg = self._tg
        rid = renter.create_request(tg, name, {}, "", now=self.w.t - age, path=self.w.path)
        if lid is not None:
            self.shortlist(rid, broker, lid, at=self.w.t - age + HOUR)
        return SimpleNamespace(tg=tg, rid=rid, lid=lid, broker=broker, name=name)

    def shortlist(self, rid, broker, lid, at):
        self.w.sql("INSERT OR IGNORE INTO renter_contact_intents (request_id, broker_id, status, created_at) "
                   "VALUES (?, ?, 'booked', ?)", (rid, broker, at))
        self.w.sql("INSERT OR IGNORE INTO renter_shortlist (request_id, broker_id, listing_id, created_at) "
                   "VALUES (?, ?, ?, ?)", (rid, broker, lid, at))

    def answer(self, r, answer, age, lid=None):
        """The renter answers the DEAL30 question `age` seconds before now, through the product function."""
        from renter import renter_deal_check
        with self.w.past(age):
            return renter_deal_check.record_answer(r.tg, r.rid, lid or r.lid, answer, path=self.w.path)

    def debrief(self, r, verdict, age, lid=None, broker=None):
        """One S9 verdict row `age` seconds before now (renter_debrief.record needs the web viewing chain)."""
        at = self.w.t - age
        self.w.sql("INSERT INTO renter_debrief (request_id, viewing_id, broker_id, listing_id, verdict, tags, "
                   "created_at, updated_at) VALUES (?, ?, ?, ?, ?, '[]', ?, ?) "
                   "ON CONFLICT(viewing_id, listing_id) DO UPDATE SET verdict=excluded.verdict, "
                   "updated_at=excluded.updated_at",
                   (r.rid, "vw:" + r.rid, broker or r.broker, lid or r.lid, verdict, at, at))

    def deal(self, broker, lid, client_name="Khách riêng", age=0):
        """A deal the broker records himself (own client, not the renter-bot card), `age` seconds ago."""
        import db
        with self.w.past(age):
            return db.create_deal(broker, client_name=client_name, listing_id=lid, commission_vnd=8_000_000,
                                  path=self.w.path)

    # ------------------------------------------------------------- deal_trace seeding (spec section 7)
    def booked(self, name="Hoa", broker=BROKER, lid=None, view_age=10 * DAY, confirm=True):
        """A renter-bot renter whose viewing of `lid` with `broker` was at now - view_age, booked through the real
        flow: create_request -> choose_broker -> add_contact_intents -> (shortlist + one free slot, SQL) ->
        renter_schedule.confirm (the broker confirms; this writes the broker's client card and the viewing).
        confirm=False stops before the broker confirms (intent stays 'pending').
        Returns SimpleNamespace(tg, rid, lid, broker, name, slot, viewing_id, client_id)."""
        from db import renter
        from renter import renter_schedule
        self._tg += 1
        tg = self._tg
        slot = self.w.t - view_age + self._booked * 2 * HOUR     # one broker cannot hold two renters at one slot
        self._booked += 1
        with self.w.past(view_age + 2 * DAY):
            t0 = self.w.t
            rid = renter.create_request(tg, name, {}, "", now=t0, path=self.w.path)
            renter.choose_broker(rid, broker, phone=f"0905{tg % 1000000:06d}", path=self.w.path)
            renter.add_contact_intents(rid, [broker], t0, path=self.w.path)
            self.w.sql("INSERT OR IGNORE INTO renter_shortlist (request_id, broker_id, listing_id, created_at) "
                       "VALUES (?, ?, ?, ?)", (rid, broker, lid, t0))
            self.w.sql("INSERT OR IGNORE INTO renter_availability (request_id, slot_at) VALUES (?, ?)", (rid, slot))
            if confirm:
                body, status = renter_schedule.confirm(broker, rid, slot, now=t0, path=self.w.path)
                assert status == 200, f"seeding: confirm refused {status} {body}"
        intent = self.w.sql("SELECT * FROM renter_contact_intents WHERE request_id=? AND broker_id=?",
                            (rid, broker))[0]
        if confirm:
            assert intent["status"] == "booked" and intent["viewing_id"], f"seeding: {intent}"
        return SimpleNamespace(tg=tg, rid=rid, lid=lid, broker=broker, name=name, slot=slot,
                               viewing_id=intent["viewing_id"], client_id=intent["client_id"])

    def own_viewing(self, broker, lid, view_age, name="Khách quen"):
        """The broker's own client (not from TrueNest) viewed `lid` at now - view_age."""
        import db
        from listings import write_core
        with self.w.past(view_age + 2 * DAY):
            cid = db.create_client(broker, name=name, phone="0905999888", path=self.w.path)
            made = write_core.schedule_viewing(broker, client_id=cid, listing_ids=[lid],
                                               scheduled_at=self.w.t + 2 * DAY - 3 * HOUR)
        assert made.get("ok"), f"seeding: own viewing refused {made}"
        return made["viewing_id"]

    def cancel_viewing(self, b, age):
        """The renter's viewing is cancelled `age` seconds before now (the same write the renter's cancel makes)."""
        from listings import write_core
        with self.w.past(age):
            res = write_core.close_viewing(b.broker, b.viewing_id, "cancelled", origin="renter")
        assert res.get("ok"), f"seeding: cancel refused {res}"

    def set_status(self, lid, status, age):
        """The home's status changes `age` seconds before now (db.set_listing_status writes tg_events)."""
        import db
        with self.w.past(age):
            assert db.set_listing_status(lid, status, changed_by="broker", path=self.w.path)

    # ------------------------------------------------------------- reading
    def gaps(self, scan=True):
        if scan:
            self.w.scan()
        return [r for r in self.w.alerts(SIGNAL)]

    def traces(self, scan=True):
        if scan:
            self.w.scan()
        return [r for r in self.w.alerts(TRACE)]

    def both(self, scan=True):
        """Every deal_gap and deal_trace alert, as [(signal, request_id, listing_id)]."""
        if scan:
            self.w.scan()
        return sorted((r["signal"], self.data(r).get("request_id"), self.data(r).get("listing_id"))
                      for r in self.w.alerts() if r["signal"] in (SIGNAL, TRACE))

    def open_gaps(self, scan=True):
        return [r for r in self.gaps(scan) if r["status"] == "open"]

    def raised(self):
        return self.w.raised(SIGNAL)

    def data(self, row):
        return json.loads(row["data"] or "{}")

    def deals(self):
        return self.w.sql("SELECT * FROM deals ORDER BY id")

    def app_buttons(self, payload):
        """Render one admin_action_notice payload the way the broker bot does; [(label, web_app url or callback)]."""
        from broker_clients import feat_match
        bot = FakeBot()
        run(feat_match._send_admin_action_notice(broker_ctx(bot), payload))
        assert len(bot.sent) == 1, bot.sent
        chat_id, text, kw = bot.sent[0]
        out = []
        for row in kw["reply_markup"].inline_keyboard:
            for b in row:
                out.append((b.text, b.web_app.url if getattr(b, "web_app", None) else b.callback_data))
        return chat_id, text, out


@pytest.fixture
def g(w, monkeypatch):
    return Gap(w, monkeypatch)
