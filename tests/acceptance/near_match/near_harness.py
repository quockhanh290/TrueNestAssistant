"""NEARMATCH acceptance harness (26/11/2026). Spec: docs/specs/near-match-2026-11-26.md (sections 0, 4, 5, 8).

ACCEPTANCE FILE (rule R21): written by the gate. The coder must not edit, rename, skip or xfail anything in this
folder; make the tests pass by changing product code only.

Builds on the LEADPRIO world (temporary SQLite file, one fake clock, fake bot, no network). Real production paths:
feat_renter_dispatch.dispatch_tick / send_tick, feat_renter_outbox.renter_tick, webapp.api.submit_propose,
webapp.api_renter, renter_rules. New product functions are reached through need(), so a missing one is an
AssertionError in that test, never a collection error.

The request used everywhere: budget under 10tr (not "about"), 2 bedrooms, Son Tra. Son Tra is next to Ngu Hanh Son
and Hai Chau in geo/cities.district_adjacency; Lien Chieu, Cam Le, Thanh Khe are not.
"""
import pathlib
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "leadprio"))
from leadprio_harness import (  # noqa: E402,F401
    MIN, PROFILES, RENTER_TG, World as _LPWorld, callback_update, make_ctx, need, prod, run)

BUDGET = 10_000_000
REQ = {"budget_max": BUDGET, "bedrooms": 2, "areas": ["Sơn Trà"]}
NEXT_TO = "Ngũ Hành Sơn"          # next to Son Tra
FAR = "Liên Chiểu"                # not next to Son Tra
_BASE = dict(PROFILES[50], price_vnd=9_000_000, district="Sơn Trà")


class World(_LPWorld):
    def __init__(self, mp, path):
        super().__init__(mp, path)
        self.homes = {}            # broker -> [listing ids]

    def home(self, uid, price=9_000_000, district="Sơn Trà", **extra):
        """One sendable, quality >= 50 listing of broker uid (the broker is created on first use)."""
        if uid not in self.homes:
            self.broker(uid, listing=False)
            self.homes[uid] = []
        parsed = dict(_BASE, price_vnd=price, district=district, **extra)
        lid = self.db.create_listing(uid, status="submitted", parsed=parsed,
                                     raw_text="x" * 80, photo_file_ids=["1", "2", "3"])
        assert self.quality(lid) >= 50, f"harness: listing {parsed} scores {self.quality(lid)} (< 50)"
        self.homes[uid].append(lid)
        return lid

    def ask(self, fields=None, send=True):
        f = dict(REQ)
        f.update(fields or {})
        return self.start(f, send=send)

    def criteria(self, mr):
        return prod("db.match").request_criteria(self.match.get_match_request(mr))

    def deviation(self, lid, mr):
        fn = need("db.near_match", "deviation")
        return fn(self.db.get_listing(lid), self.criteria(mr))

    def can_invite(self, rid, tg=RENTER_TG):
        return need("db.near_match", "can_invite")(tg, rid, self.clock.t)

    def invite(self, rid, tg=RENTER_TG):
        return need("renter.renter_rules", "invite_near")(tg, rid, self.clock.t)

    def led(self, mr):
        """Brokers with a renter_lead row for this match request."""
        return {r["broker_id"] for r in self.queue_rows(mr) if r["kind"] == "renter_lead"}

    def flush(self, bot):
        self.dispatch(bot)
        self.send_ticks(bot, n=4)
        return bot

    def propose(self, uid, mr, lid):
        from webapp import api
        return api.submit_propose(uid, mr, [lid])

    def renter_tick(self, bot):
        run(need("renter.feat_renter_outbox", "renter_tick")(make_ctx(bot)))
        return bot


def ok(result):
    body, code = result
    return code == 200 and bool(body.get("ok"))


def walk(node):
    """Every dict inside a JSON-like body."""
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from walk(value)


def flat_buttons(call):
    markup = call["kw"].get("reply_markup")
    return [b for row in markup.inline_keyboard for b in row] if markup else []


@pytest.fixture
def w(monkeypatch, tmp_path):
    return World(monkeypatch, str(tmp_path / "nearmatch.db"))
