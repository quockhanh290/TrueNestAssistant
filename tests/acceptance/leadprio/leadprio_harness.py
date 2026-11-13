"""LEADPRIO acceptance harness (02/11/2026). Spec: .coord/clientbot/spec-leadprio.md.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename, skip or xfail anything in
this folder; make the tests pass by changing product code only.

Builds on the CB2b world (temporary SQLite file, ONE fake clock that replaces db.*._now and
db.vntime.now, a fake bot that records every send, no network). Real production paths only:
feat_renter_dispatch.dispatch_tick / send_tick, webapp.api.get_propose / submit_propose,
webapp.api_renter, feat_renter.on_callback, renter_rules. New product functions are reached through
need(), so a missing one is an AssertionError in that test, never a collection error.
"""
import datetime as dt
import json
import pathlib
import sqlite3
import sys
from contextlib import closing
from zoneinfo import ZoneInfo

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "cb2a"))
sys.path.insert(0, str(_HERE.parent / "cb2b"))
from cb2a_harness import callback_update, make_ctx, need, prod, run  # noqa: E402,F401
from cb2b_harness import RENTER_TG, World as _CB2bWorld, buttons  # noqa: E402,F401

VN = ZoneInfo("Asia/Ho_Chi_Minh")
MIN = 60
WINDOW = 30 * MIN
FIELDS = {"budget_max": 15_000_000, "bedrooms": 2, "areas": ["Hải Châu"]}

# Listing profiles and the listing_quality score each one must give (checked when created).
_BASE = {"price_vnd": 12_000_000, "bedrooms": 2, "district": "Hải Châu"}
_Q48 = dict(_BASE, area_m2=60, bathrooms=2,
            description="Căn hộ hai phòng ngủ sáng sủa, gần chợ và trường học, đi bộ ra sông Hàn.")
PROFILES = {
    36: dict(_BASE),          # a submitted listing earns the free-from points too
    48: dict(_Q48),
    49: dict(_Q48, electricity_price=3500),
    50: dict(_Q48, min_lease_months=6),
}
LOW_ONLY_MISSING = "Hợp đồng tối thiểu"   # missing on 36/48/49, present on 50


def vn_ts(day, hour, minute=0):
    return dt.datetime.combine(day, dt.time(hour, minute), VN).timestamp()


def next_vn_day():
    """Tomorrow in Vietnam: close to real time, so code that still reads time.time() stays sane."""
    return (dt.datetime.now(VN) + dt.timedelta(days=1)).date()


class World(_CB2bWorld):
    def __init__(self, mp, path):
        super().__init__(mp, path)
        self.day = next_vn_day()
        self.clock.t = vn_ts(self.day, 10)
        self.owned = {}            # broker -> {score: listing_id}

    # -- brokers with listings of a known score
    def broker_with(self, uid, *scores):
        self.broker(uid, listing=False)
        self.owned.setdefault(uid, {})
        for score in scores:
            lid = self.db.create_listing(uid, status="submitted", parsed=dict(PROFILES[score]),
                                         raw_text="x" * 80, photo_file_ids=["1", "2", "3"])
            got = self.quality(lid)
            assert got == score, f"harness: profile {score} scores {got} through listing_quality"
            self.owned[uid][score] = lid
        return uid

    def quality(self, lid):
        from db import listing_rules
        return listing_rules.listing_quality(self.db.get_listing(lid))

    def improve_to_50(self, uid, from_score):
        """The broker fills the missing field: the stored listing now scores 50."""
        lid = self.owned[uid].pop(from_score)
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("UPDATE tg_listings SET parsed=? WHERE id=?",
                         (json.dumps(PROFILES[50], ensure_ascii=False), lid))
            conn.commit()
        assert self.quality(lid) == 50, "harness: improved listing does not score 50"
        self.owned[uid][50] = lid
        return lid

    # -- the renter request and the lead round
    def start(self, fields=None, send=True):
        f = dict(FIELDS)
        f.update(fields or {})
        rid = self.queue_renter(f)
        bot = self.bot()
        self.dispatch(bot)
        mr = self.mr_of(rid)
        if send:
            self.send_ticks(bot, n=4)
        return rid, mr, bot

    def first_sent_at(self, mr):
        rows = self.q("SELECT MIN(sent_at) t FROM send_queue WHERE request_id=? AND kind='renter_lead'"
                      " AND status='sent'", mr)
        assert rows and rows[0]["t"], "no renter lead was sent"
        return rows[0]["t"]

    def lead_messages(self, bot, uid):
        out = []
        for call in bot.to(uid):
            markup = call["kw"].get("reply_markup")
            flat = [b for row in markup.inline_keyboard for b in row] if markup else []
            if any("/xbroker/" in str(getattr(getattr(b, "web_app", None), "url", "") or "") for b in flat):
                out.append(call)
        return out

    def other_messages(self, bot, uid):
        leads = {id(c) for c in self.lead_messages(bot, uid)}
        return [c for c in bot.to(uid) if id(c) not in leads]

    # -- broker actions through the web routes
    def submit(self, uid, *scores, mr):
        from webapp import api
        ids = [self.owned[uid][s] for s in scores]
        return api.submit_propose(uid, mr, ids)

    def get_propose(self, uid, mr):
        from webapp import api
        return api.get_propose(uid, mr)

    def at(self, ts):
        self.clock.t = float(ts)

    def cap(self, mr):
        from db import renter_owner
        return renter_owner.request_cap(self.match.get_match_request(mr))

    def tap_renter(self, data, uid=RENTER_TG):
        feat = prod("renter.feat_renter")
        update = callback_update(data, uid)
        run(feat.on_callback(update, make_ctx()))
        return update


@pytest.fixture
def w(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "leadprio.db"))
