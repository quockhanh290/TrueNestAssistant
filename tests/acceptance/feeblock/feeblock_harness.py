"""FEEBLOCK harness (Khanh 01/12/2026). Spec: docs/design/feeblock-spec-2026-12-01.md

ACCEPTANCE FILE: the coder must not edit, rename, skip or xfail anything in this folder; change product code only.

World: the CB3 renter world (temporary SQLite, fixed clock Tue 3/11/2026 08:00 VN, fake bot, real HTTP server) with
sample D (brokers Linh L, Tuan T, Mai M, Hung H) and the KHO builders (good() = a listing up to the kho card bar).

New here:
- owe(rw, uid, days): ONE real unpaid platform fee in the real deals table, closed `days` days before the clock. The
  row is made by db.create_deal and then given the stored fee terms a TrueNest deal carries when the fee switch is on
  (source='truenest', fee_reason='charged', fee_vnd > 0). The harness checks db.unpaid_deals sees it, so a test
  can never pass on a fixture that is not a debt.
- terms(): the new product module db.broker_terms, reached through prod() so a missing module is an AssertionError
  (red test), never an ImportError at collection.
- gate(): db.broker_terms.can_receive_truenest_clients, the ONE function both rules go through (spec section 3).

Every renter-side test first accepts the current terms for every sample broker (accept_all), so the debt tests do not
depend on how the terms rule is wired, and the terms tests owe nothing.
"""
import json
import pathlib
import sqlite3
import sys
from contextlib import closing

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("kho", "cb3", "contactlog", "clientbot", "compare", "reqedit", "cb2b"):
    _p = str(_ACC / _sub)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from cb3_harness import (  # noqa: E402,F401
    CONTACT, H, L, M, NAMES, PHONES, RENTER_TG, SLOTS, T, app, booked, confirm, page_of, pick_homes, post_shortlist,
    post_times, prod, rw, stage,
)
from kho_harness import good, stock_ok  # noqa: E402,F401

# Load every renter module that does `from db.core import _now` NOW, at collection. cb3's Cb3World.bind() patches `_now`
# only on modules already in sys.modules and monkeypatch restores them; a module first imported inside a test (through
# prod(...) or send_tick) would keep the fake 3/11 clock for the rest of the session and turn dealgap red.
import renter.feat_renter_dispatch  # noqa: E402,F401
import renter.feat_renter_outbox  # noqa: E402,F401
import renter.feat_share_guest  # noqa: E402,F401
import renter.renter_deal_check  # noqa: E402,F401
import renter.renter_debrief  # noqa: E402,F401
import renter.renter_followup  # noqa: E402,F401
import renter.renter_schedule  # noqa: E402,F401

DAY = 86400
HOUR = 3600
FEE_VND = 1_500_000          # 30% of a 5,000,000 commission
SAMPLE = (L, T, M, H)


def owe(rw, uid, days, fee=FEE_VND):
    """One unpaid TrueNest fee of this broker, its deal closed `days` days (may be fractional) before now."""
    rw.named_broker(uid)
    deal_id = rw.db.create_deal(uid, client_name="Khách TrueNest", commission_vnd=5_000_000)
    closed = rw.clock.t - days * DAY
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE deals SET source='truenest', fee_reason='charged', fee_rate=0.3, fee_vnd=?,"
                     " closed_at=?, paid=0 WHERE id=?", (fee, closed, deal_id))
        conn.commit()
    assert any(d["id"] == deal_id for d in rw.db.unpaid_deals(uid)), "harness: the deal is not a debt"
    return deal_id


def pay(rw, deal_id):
    """The admin approved the bill: the one real door that ends a debt."""
    assert rw.db.mark_deal_paid(deal_id), "harness: mark_deal_paid changed no row"


def premium(rw, uid, days=30):
    rw.named_broker(uid)
    rw.db.set_tier(uid, "premium", days=days)
    assert rw.db.is_premium(uid), "harness: the broker is not Premium"


def terms():
    return prod("db.broker_terms")


def need_fn(name):
    fn = getattr(terms(), name, None)
    assert callable(fn), f"db.broker_terms.{name} is missing"
    return fn


def gate(uid, **kw):
    return need_fn("can_receive_truenest_clients")(uid, **kw)


def current_version():
    version = getattr(terms(), "CURRENT_VERSION", None)
    assert isinstance(version, str) and version, "db.broker_terms.CURRENT_VERSION must be a non-empty string"
    return version


def accept(uid, version=None):
    return need_fn("accept")(uid, version or current_version())


def accept_all(rw, uids=SAMPLE):
    """Every sample broker has agreed to the current terms (the terms rule stays out of the debt tests). Before
    FEEBLOCK exists this is a no-op, so the debt tests still run and show what is red for the debt rule alone."""
    for uid in uids:
        rw.named_broker(uid)
    try:
        mod = prod("db.broker_terms")
    except AssertionError:
        return
    for uid in uids:
        mod.accept(uid, mod.CURRENT_VERSION)


def offer_names(page):
    return {b["name"] for b in page["brokers"]}


def offer_prices(page):
    return {h["price_vnd"] for h in page["homes"]}


def viewing_asks(rw, rid):
    return {r["broker_id"]: r for r in rw.q(
        "SELECT * FROM send_queue WHERE kind='renter_viewing_ask' AND request_id=?", rid)}


def leads(rw, mr):
    """{broker_id: payload dict} of the renter_lead rows of one match request."""
    return {r["broker_id"]: json.loads(r["payload"] or "{}") for r in rw.q(
        "SELECT broker_id, payload FROM send_queue WHERE kind='renter_lead' AND request_id=?", mr)}


def stock_prices(app, rid):
    return {item["price_vnd"] for item in stock_ok(app, rid)["items"]}
