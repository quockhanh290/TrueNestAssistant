"""FEERENT 3 (Khanh 11/12): the fee uses the listed price AT DEAL TIME (renters do bargain down), but a price cut made
after the TrueNest renter opened the home is flagged for admin + ops bot with both prices. Every cut, no threshold
yet. Spec: docs/design/feerent-spec-2026-12-11.md section 8. Acceptance tests (Opus)."""
import pathlib
import sqlite3
import sys
import time
from contextlib import closing

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import db  # noqa: E402
from core import config  # noqa: E402
from deal30_harness import ADMIN, OWNER, h, record, truenest_renter  # noqa: E402,F401

M = 1_000_000
HOUR = 3600


def _flags():
    from db import deal_price_flags
    return deal_price_flags.flags()


def _set_price(lid, price):
    assert db.update_listing_field(lid, "price_vnd", price, changed_by="broker")


def test_cut_after_renter_opened_is_flagged_with_both_prices(h):
    lid = h.listing(building_name="Toà Hạ Giá", price_vnd=10 * M)
    h.clock.advance(4 * 86400)                              # the renter opens the home after it was listed
    tn = truenest_renter(h, [lid], released_at=time.time())
    h.clock.advance(2 * HOUR)
    _set_price(lid, 9 * M)
    h.clock.advance(HOUR)
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    rows = _flags()
    assert len(rows) == 1
    f = rows[0]
    assert (f["deal_id"], f["listing_id"], f["broker_id"], f["request_id"]) == \
        (deal["id"], lid, OWNER, tn["request_id"])
    assert (f["price_open_vnd"], f["price_deal_vnd"]) == (10 * M, 9 * M)


def test_cut_before_renter_opened_is_not_flagged(h):
    lid = h.listing(building_name="Toà Hạ Trước", price_vnd=10 * M)
    h.clock.advance(HOUR)
    _set_price(lid, 9 * M)
    h.clock.advance(2 * 86400)
    tn = truenest_renter(h, [lid], released_at=time.time())
    _r, _deal = record(h, client_id=tn["client_id"], listing_id=lid)
    assert _flags() == []


def test_price_rise_is_not_flagged(h):
    lid = h.listing(building_name="Toà Tăng", price_vnd=10 * M)
    h.clock.advance(4 * 86400)
    tn = truenest_renter(h, [lid], released_at=time.time())
    h.clock.advance(HOUR)
    _set_price(lid, 11 * M)
    _r, _deal = record(h, client_id=tn["client_id"], listing_id=lid)
    assert _flags() == []


def test_own_client_and_deal_without_home_are_never_flagged(h):
    lid = h.listing(building_name="Toà Riêng", price_vnd=10 * M)
    cid = db.create_client(OWNER, name="Khách Riêng", phone="0911222333", status="new")
    h.clock.advance(HOUR)
    _set_price(lid, 8 * M)
    record(h, client_id=cid, listing_id=lid)
    assert _flags() == []


def test_page_click_counts_as_opening(h):
    from db import deal_price_flags
    lid = h.listing(building_name="Toà Bấm", price_vnd=10 * M)
    h.clock.advance(4 * 86400)
    tn = truenest_renter(h, [lid], released_at=time.time())
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("DELETE FROM renter_shortlist WHERE request_id=?", (tn["request_id"],))
        conn.execute("INSERT INTO renter_suggestion_pages (token, request_id, expires_at) VALUES (?,?,?)",
                     ("tok-pd", tn["request_id"], time.time() + 86400))
        conn.execute("INSERT INTO renter_page_events (page_token, listing_id, kind, created_at) VALUES (?,?,?,?)",
                     ("tok-pd", lid, "click_listing", time.time() - 600))
        conn.commit()
    assert abs(deal_price_flags.opened_at(tn["request_id"], lid) - (time.time() - 600)) < 1
    assert deal_price_flags.price_at(lid, time.time()) == 10 * M


def test_flag_never_blocks_the_deal(h, monkeypatch):
    from db import deal_price_flags
    monkeypatch.setattr(deal_price_flags, "check_deal", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("x")))
    lid = h.listing(building_name="Toà Lỗi", price_vnd=10 * M)
    tn = truenest_renter(h, [lid])
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    assert deal and deal["id"]


def test_ops_signal_reads_the_flag(h):
    from account import ops_signals_deal
    assert ops_signals_deal.price_drop(time.time()) == []          # first read switches the signal on (its mark)
    lid = h.listing(building_name="Toà Ops", price_vnd=10 * M)
    h.clock.advance(4 * 86400)
    tn = truenest_renter(h, [lid], released_at=time.time())
    h.clock.advance(HOUR)
    _set_price(lid, 7_500_000)
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    items = ops_signals_deal.price_drop(time.time() + HOUR)
    mine = [d for d in items if d.get("deal_id") == deal["id"]]
    assert len(mine) == 1 and (mine[0]["price_open_vnd"], mine[0]["price_deal_vnd"]) == (10 * M, 7_500_000)
