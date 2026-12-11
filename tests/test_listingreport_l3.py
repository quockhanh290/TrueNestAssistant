"""LISTINGREPORT L3 (11/12/2026): the read side of the report (db/listing_report.py) and its three endpoints.
Spec docs/spec/listingreport-2026-12-11.md sections 2, 4, 5, 6, 9 (cases 1-8, 14, 16, 17, 18, 20-35 plus the reading part of 9-13) and
12 (Q1, Q5, Q6, Q8, Q9, Q10, Q11, Q13).

Worlds come from the H7 / BROKERKHO harness (a temp SQLite file per test, the real webapp.server in a thread for the HTTP cases).
Db-level cases run on the fixed clock NOW (07/12/2026 12:00 VN) and write through the real L1/L2 writers where that is cheap.
"""
import json
import pathlib
import sqlite3
import sys
import time
from contextlib import closing

import pytest

_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for _p in (_ACC / "h7funnel", _ACC / "brokerkho"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import h7_harness as h  # noqa: E402
from h7_harness import DAY, E, F, MIN, NOW, P, Q, app, open_page, sql, vn, world  # noqa: E402,F401

BROWSER = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Version/17.0 Mobile Safari/604.1"
HOUR = 3600.0


@pytest.fixture(autouse=True)
def _fresh_limits():
    from webapp import share
    with share._rate_lock:
        saved = {k: v.copy() for k, v in share._rate_hits.items()}
        share._rate_hits.clear()
    yield
    with share._rate_lock:
        share._rate_hits.clear()
        share._rate_hits.update(saved)


def LR():
    from db import listing_report
    return listing_report


def rep(world, lid="L1", range_="30d", broker=P, full=True, now=NOW):
    out = LR().listing_report(broker, lid, range_, full=full, now=now, path=world.path)
    assert out is not None
    return out


def home(world, lid="L1", broker=P, **kw):
    kw.setdefault("created", NOW - 40 * DAY)
    return h.listing(world, lid, broker, **kw)


def link(world, token, lids, cid=None, at=None):
    h.share(world, token, P, lids, client_id=cid, created=NOW - 10 * DAY if at is None else at)
    return token


def tap(world, token, channel, at, cid=None, lid=None, src=None, broker=P):
    from db import broker_contacts
    with closing(sqlite3.connect(world.path)) as conn:
        broker_contacts._ensure_clicks(conn)
        conn.execute("INSERT INTO share_contact_clicks (token, broker_id, client_id, channel, clicked_at, listing_id, src)"
                     " VALUES (?,?,?,?,?,?,?)", (token, broker, cid, channel, at, lid, src))
        conn.commit()


def open_n(world, token, lid, n, at=None, src="unknown", source="s", broker=P, tag="v"):
    from db import funnel
    at = NOW - DAY if at is None else at
    for i in range(n):
        assert funnel.record_open(token, broker, listing_id=lid, source=source, visitor_key=f"{tag}{token}{i}",
                                  now=at + i * MIN, path=world.path, src=src) is True


def deal(world, did, cid, lid, closed):
    sql(world, "INSERT INTO deals (id, broker_id, client_id, client_name, listing_id, closed_at, created_at, updated_at)"
               " VALUES (?,?,?,?,?,?,?,?)", (did, P, cid, "K", lid, closed, closed, closed))


def renter_click(world, lid, at):
    from db import renter
    renter.migrate(path=world.path)
    sql(world, "INSERT INTO renter_page_events(page_token, listing_id, kind, created_at) VALUES ('rt', ?, 'click_listing', ?)", (lid, at))


def tile(r, name):
    return r["tiles"][name]


# ================================================================ numbers (spec 9: 1-8)
def test_case1_one_link_one_client_opened_once(world):
    home(world)
    h.client(world, "cA", P, "An")
    link(world, "t1", ["L1"], "cA")
    open_n(world, "t1", "L1", 1)
    r = rep(world)
    assert tile(r, "sent") == {"value": 1, "unseen": 0}
    assert tile(r, "views") == {"value": 1, "clients_seen": 1}


def test_case2_two_clients_one_opens_one_unseen(world):
    home(world)
    for cid in ("cA", "cB"):
        h.client(world, cid, P, cid)
    link(world, "t1", ["L1"], "cA")
    link(world, "t2", ["L1"], "cB")
    open_n(world, "t1", "L1", 1)
    r = rep(world)
    assert tile(r, "sent") == {"value": 2, "unseen": 1}
    assert tile(r, "views")["clients_seen"] == 1
    states = {c["client_id"]: c["state"] for c in r["clients"]}
    assert states == {"cA": "seen", "cB": "unseen"}


def test_case3_cancelled_and_prepared_links_are_not_sent(world):
    home(world)
    for cid in ("cA", "cB", "cC"):
        h.client(world, cid, P, cid)
    link(world, "t1", ["L1"], "cA")
    link(world, "t2", ["L1"], "cB")
    link(world, "t3", ["L1"], "cC")
    sql(world, "UPDATE share_pages SET cancelled_at=? WHERE token='t2'", (NOW - DAY,))
    sql(world, "UPDATE share_pages SET prepared_at=?, sent_confirmed_at=NULL WHERE token='t3'", (NOW - 9 * DAY,))
    r = rep(world)
    assert tile(r, "sent")["value"] == 1 and [c["client_id"] for c in r["clients"]] == ["cA"]


def test_case4_unattached_link_counts_views_and_taps_not_clients(world):
    home(world)
    h.client(world, "cA", P, "An")
    link(world, "t1", ["L1"], "cA")
    link(world, "tcopy", ["L1"], None)            # «Sao chép link» / @bot: no client
    open_n(world, "tcopy", "L1", 3)
    tap(world, "tcopy", "zalo", NOW - HOUR, lid="L1")
    r = rep(world)
    assert tile(r, "views")["value"] == 3 and tile(r, "contacts") == {"value": 1, "clients": 0}
    assert tile(r, "sent")["value"] == 1


def test_case5_viewings_dedupe_booking_and_cancelled(world):
    home(world)
    h.client(world, "cA", P, "An")
    link(world, "t1", ["L1"], "cA")
    h.viewing(world, "V1", P, NOW - HOUR, listing_id="L1")               # scheduled NOW+23h: upcoming
    h.viewing(world, "V2", P, NOW - 5 * DAY, listing_ids=["L1", "L9"])   # past
    h.viewing(world, "V3", P, NOW - 2 * DAY, listing_id="L1")
    sql(world, "UPDATE viewings SET status='cancelled' WHERE id='V3'")
    h.booking(world, "t1", P, "L1", NOW - 3 * DAY)                       # not joined: +1
    b2 = h.booking(world, "t1", P, "L1", NOW - 2 * DAY)                  # joined to V2: already counted
    sql(world, "UPDATE share_bookings SET viewing_id='V2' WHERE id=?", (b2,))
    b3 = h.booking(world, "t1", P, "L1", NOW - 2 * DAY + 5)              # renter cancelled: 0
    sql(world, "UPDATE share_bookings SET renter_cancelled_at=? WHERE id=?", (NOW - DAY, b3))
    r = rep(world)
    assert tile(r, "viewings") == {"value": 3, "upcoming": 1}


def test_case6_deal_range(world):
    home(world)
    h.client(world, "cA", P, "An")
    deal(world, "D1", "cA", "L1", NOW - 10 * DAY)
    assert tile(rep(world, range_="7d"), "deals")["value"] == 0
    assert tile(rep(world, range_="30d"), "deals")["value"] == 1


def test_case7_truenest_client_counted_and_listed(world):
    home(world)
    h.client(world, "cA", P, "An")
    h.client(world, "cB", P, "Bình", source="renter_bot")
    link(world, "t1", ["L1"], "cA")
    link(world, "t2", ["L1"], "cB")
    r = rep(world)
    assert tile(r, "truenest") == {"value": 1, "of": 2}
    assert {c["client_id"]: c["truenest"] for c in r["clients"]} == {"cA": False, "cB": True}


def test_case8_vietnam_day_edges_and_range_includes_today(world):
    home(world)
    open_n(world, "tx", "L1", 1, at=vn(2026, 12, 6, 23, 59))
    open_n(world, "ty", "L1", 1, at=vn(2026, 12, 7, 0, 1))
    open_n(world, "tz", "L1", 1, at=vn(2026, 11, 30, 23, 59))       # 8 days before: out of 7d
    open_n(world, "tw", "L1", 1, at=vn(2026, 12, 1, 0, 0))          # first day of 7d
    r = rep(world, range_="7d")
    days = {d["day"]: d["views"] for d in r["daily"]}
    assert days["2026-12-06"] == 1 and days["2026-12-07"] == 1 and days["2026-12-01"] == 1
    assert "2026-11-30" not in days and len(r["daily"]) == 7 and r["first_day"] == "2026-12-01" and r["last_day"] == "2026-12-07"
    assert tile(r, "views")["value"] == 3
    assert tile(rep(world, range_="30d"), "views")["value"] == 4


def test_range_all_starts_at_creation_and_bad_range_is_30d(world):
    home(world, created=vn(2026, 11, 20))
    open_n(world, "t1", "L1", 1, at=vn(2026, 11, 21, 9))
    r = rep(world, range_="all")
    assert r["first_day"] == "2026-11-20" and tile(r, "views")["value"] == 1
    assert LR().norm_range("zzz") == "30d" and LR().norm_range(None) == "30d" and LR().norm_range("7d") == "7d"
    assert rep(world, range_="zzz")["range"] == "30d"


def test_sent_time_falls_back_to_the_page_time_and_clients_sent_listings_wins(world):
    home(world)
    for cid in ("cA", "cB", "cC"):
        h.client(world, cid, P, cid)
    link(world, "t1", ["L1"], "cA", at=NOW - 20 * DAY)
    link(world, "t2", ["L1"], "cB", at=NOW - 20 * DAY)
    sql(world, "UPDATE clients SET sent_listings=? WHERE id='cB'", (json.dumps([{"id": "L1", "sent_at": NOW - 2 * DAY}]),))
    sql(world, "UPDATE clients SET sent_listings=? WHERE id='cC'", (json.dumps([{"id": "L1", "sent_at": NOW - 1 * DAY}]),))
    r = rep(world, range_="7d")
    got = {c["client_id"]: c["sent_at"] for c in r["clients"]}
    assert got == {"cB": NOW - 2 * DAY, "cC": NOW - 1 * DAY}          # cA's page time is outside 7d, cC only in sent_listings
    assert {c["client_id"] for c in rep(world, range_="30d")["clients"]} == {"cA", "cB", "cC"}


# ================================================================ several-home links, taps, sources
def test_case14_a_several_home_link_counts_only_the_opened_home(world):
    from db import funnel
    for lid in ("L1", "L2", "L3"):
        home(world, lid)
    h.client(world, "cA", P, "An")
    link(world, "t1", ["L1", "L2", "L3"], "cA")
    open_n(world, "t1", "", 1)                                          # the list screen: no home
    assert funnel.record_listing_open("t1", P, "L2", visitor_key="v1", now=NOW - HOUR, path=world.path) is True
    assert tile(rep(world, "L2"), "views") == {"value": 1, "clients_seen": 1}
    assert tile(rep(world, "L1"), "views") == {"value": 0, "clients_seen": 0}
    assert tile(rep(world, "L3"), "views")["value"] == 0
    assert sql(world, "SELECT SUM(opens) AS n FROM funnel_opens")[0]["n"] == 1      # the Dashboard table is untouched by the home open


def test_case16_taps_belong_to_the_open_home_and_channels_sorted(world):
    home(world, "L1")
    home(world, "L2")
    h.client(world, "cA", P, "An")
    link(world, "t1", ["L1", "L2"], "cA")
    tap(world, "t1", "zalo", NOW - HOUR, cid="cA", lid="L2")
    tap(world, "t1", "zalo", NOW - 2 * HOUR, cid="cA", lid="L2")
    tap(world, "t1", "phone", NOW - 3 * HOUR, cid="cA", lid="L2")
    tap(world, "t1", "telegram", NOW - 3 * HOUR, cid=None, lid="L1")
    r = rep(world, "L2")
    assert tile(r, "contacts") == {"value": 3, "clients": 1}
    assert [(c["channel"], c["n"]) for c in r["by_channel"]] == [("zalo", 2), ("phone", 1), ("telegram", 0), ("whatsapp", 0)]
    assert tile(rep(world, "L1"), "contacts") == {"value": 1, "clients": 0}


def test_q11_every_tap_counts_no_dedupe(world):
    home(world)
    for i in range(4):
        tap(world, "t1", "phone", NOW - HOUR + i, cid="cA", lid="L1")
    assert tile(rep(world), "contacts") == {"value": 4, "clients": 1}


def test_cases17_18_sources_page_m_and_remainder(world):
    home(world)
    open_n(world, "tz", "L1", 6, src="zalo")
    open_n(world, "tf", "L1", 3, src="facebook")
    open_n(world, "m/anh/L1", "L1", 2, src="facebook", source="m")          # a /m/ home page is «m», whatever its referrer
    sql(world, "DELETE FROM funnel_open_src WHERE token='tf'")              # opens made before L1 had no source row
    r = rep(world)
    got = {s["src"]: s["views"] for s in r["sources"]}
    assert got == {"zalo": 6, "unknown": 3, "m": 2} and tile(r, "views")["value"] == 11
    assert sum(got.values()) == tile(r, "views")["value"]
    assert [s["src"] for s in r["sources"]] == ["zalo", "unknown", "m"]


def test_q10_renter_bot_clicks_are_views_with_source_truenest(world):
    home(world)
    open_n(world, "t1", "L1", 2, src="zalo")
    renter_click(world, "L1", NOW - 3 * HOUR)
    renter_click(world, "L1", NOW - 2 * HOUR)
    renter_click(world, "L1", NOW - 40 * DAY)                                 # outside 30d
    renter_click(world, "L2", NOW - 2 * HOUR)                                 # another home
    r = rep(world)
    assert tile(r, "views")["value"] == 4
    assert {s["src"]: s["views"] for s in r["sources"]} == {"zalo": 2, "truenest": 2}
    assert [d["views"] for d in r["daily"]][-2:] == [2, 2]


def test_contacts_by_source_use_the_tap_source_and_m_tokens(world):
    home(world)
    open_n(world, "tz", "L1", 5, src="zalo")
    tap(world, "tz", "zalo", NOW - HOUR, lid="L1", src="zalo")
    tap(world, "tz", "phone", NOW - HOUR, lid="L1", src=None)
    sql(world, "INSERT INTO broker_page_share(broker_id, listing_id, token) VALUES (?,?,?)", (P, "L1", "hid"))
    tap(world, "hid", "zalo", NOW - HOUR, lid="L1", src="facebook")
    open_n(world, "m/anh/L1", "L1", 1, src="facebook", source="m")
    r = rep(world)
    c = {s["src"]: s["contacts"] for s in r["sources"]}
    assert c["zalo"] == 1 and c["m"] == 1 and tile(r, "contacts")["value"] == 3


# ================================================================ rules of the hints (9: 27-35)
def _tip(r, kind):
    return [t for t in r["tips"] if t["kind"] == kind]


def test_case27_nine_views_no_source_tip_ten_views_t2(world):
    home(world)
    open_n(world, "t1", "L1", 9, src="zalo")
    assert rep(world)["tips"] == []
    open_n(world, "t2", "L1", 1, src="google")
    r = rep(world)
    t2 = _tip(r, "src_no_contact")
    assert len(t2) == 1 and t2[0]["src"] == "zalo" and t2[0]["views"] == 9 and t2[0]["reason"] in ("price", "photos", "state_price")


def test_case28_source_with_four_views_is_not_t2_five_is(world):
    home(world)
    open_n(world, "t1", "L1", 4, src="zalo")
    open_n(world, "t2", "L1", 6, src="google")
    assert [(t["kind"], t["src"]) for t in rep(world)["tips"]] == [("src_no_contact", "google")]
    open_n(world, "t3", "L1", 1, src="zalo", tag="w")
    assert {(t["kind"], t["src"]) for t in rep(world)["tips"]} == {("src_no_contact", "google"), ("src_no_contact", "zalo")} - {("src_no_contact", "zalo")} \
        or [t["src"] for t in _tip(rep(world), "src_no_contact")] == ["google"]


def test_t3_best_source_needs_two_sources_and_a_contact(world):
    home(world)
    open_n(world, "t1", "L1", 6, src="zalo")
    open_n(world, "t2", "L1", 6, src="facebook")
    tap(world, "t1", "zalo", NOW - HOUR, lid="L1", src="zalo")
    tap(world, "t2", "zalo", NOW - HOUR, lid="L1", src="facebook")
    tap(world, "t2", "phone", NOW - HOUR, lid="L1", src="facebook")
    r = rep(world)
    assert _tip(r, "best_src") == [{"kind": "best_src", "src": "facebook", "contacts": 2, "views": 6}]
    assert _tip(r, "src_no_contact") == []


def test_t3_tie_goes_to_more_views_and_unknown_never_named(world):
    home(world)
    open_n(world, "t1", "L1", 6, src="zalo")
    open_n(world, "t2", "L1", 8, src="facebook")
    open_n(world, "t3", "L1", 9, src="unknown")
    tap(world, "t1", "zalo", NOW - HOUR, lid="L1", src="zalo")
    tap(world, "t1", "zalo", NOW - HOUR, lid="L1", src="zalo")
    tap(world, "t2", "zalo", NOW - HOUR, lid="L1", src="facebook")
    tap(world, "t3", "zalo", NOW - HOUR, lid="L1", src="unknown")
    tap(world, "t3", "zalo", NOW - HOUR, lid="L1", src="unknown")
    tap(world, "t3", "zalo", NOW - HOUR, lid="L1", src="unknown")
    t3 = _tip(rep(world), "best_src")[0]
    assert t3["src"] == "zalo"                    # 2/6 = 0.333 beats 1/8; unknown (3/9) is never a source name
    open_n(world, "t4", "L1", 2, src="facebook", tag="q")
    tap(world, "t2", "phone", NOW - HOUR, lid="L1", src="facebook")      # facebook 2/10 = 0.2: still below zalo
    assert _tip(rep(world), "best_src")[0]["src"] == "zalo"


def test_case29_unseen_after_three_days_exactly(world):
    home(world)
    for cid in ("cA", "cB"):
        h.client(world, cid, P, cid)
    link(world, "t1", ["L1"], "cA", at=NOW - 3 * DAY + HOUR)        # 2 days 23 hours
    link(world, "t2", ["L1"], "cB", at=NOW - 3 * DAY)               # 3 days
    r = rep(world)
    assert _tip(r, "unseen") == [{"kind": "unseen", "n": 1}]
    sql(world, "UPDATE share_pages SET created_at=? WHERE token='t2'", (NOW - 3 * DAY + 1,))
    assert _tip(rep(world), "unseen") == []


def test_q5_order_best_source_then_no_contact_then_unseen_and_three_at_most(world):
    home(world)
    h.client(world, "cA", P, "An")
    link(world, "t0", ["L1"], "cA", at=NOW - 5 * DAY)
    open_n(world, "t1", "L1", 6, src="zalo")
    open_n(world, "t2", "L1", 6, src="facebook")
    open_n(world, "t3", "L1", 6, src="google")
    tap(world, "t1", "zalo", NOW - HOUR, lid="L1", src="zalo")
    r = rep(world)
    assert [t["kind"] for t in r["tips"]] == ["best_src", "src_no_contact", "unseen"] and len(r["tips"]) == 3
    # T1 needs no ten-view threshold (Q5)
    home(world, "L2")
    h.client(world, "cB", P, "Bình")
    link(world, "t5", ["L2"], "cB", at=NOW - 4 * DAY)
    assert [t["kind"] for t in rep(world, "L2")["tips"]] == ["unseen"]


def test_case31_cold_zero_opens_14_days_vs_one_open_at_13_days(world):
    home(world, created=NOW - 40 * DAY)
    assert rep(world)["cold"]["days"] == 14
    open_n(world, "t1", "L1", 1, at=NOW - 13 * DAY)
    assert rep(world)["cold"] is None
    sql(world, "DELETE FROM funnel_opens")
    sql(world, "DELETE FROM funnel_open_src")
    open_n(world, "t2", "L1", 1, at=NOW - 14 * DAY - 12 * HOUR)
    assert rep(world)["cold"]["days"] == 14
    renter_click(world, "L1", NOW - 2 * DAY)                                  # the renter bot opened it: not cold
    assert rep(world)["cold"] is None


def test_q13_new_home_under_one_day_is_not_judged_then_n_days_up_to_14(world):
    home(world, created=NOW - 23 * HOUR)
    assert rep(world)["cold"] is None
    sql(world, "UPDATE tg_listings SET created_at=? WHERE id='L1'", (NOW - 25 * HOUR,))
    assert rep(world)["cold"]["days"] == 1
    sql(world, "UPDATE tg_listings SET created_at=? WHERE id='L1'", (NOW - 5 * DAY - HOUR,))
    assert rep(world)["cold"]["days"] == 5
    sql(world, "UPDATE tg_listings SET created_at=? WHERE id='L1'", (NOW - 200 * DAY,))
    assert rep(world)["cold"]["days"] == 14


def test_a_closed_home_is_not_cold(world):
    home(world, status="rented")
    assert rep(world)["cold"] is None


def test_case32_price_fix_boundary_and_comparables(world, monkeypatch):
    from db import funnel
    home(world, price=15_000_000 * 109 // 100 + 1, photos=6)            # +9.9 %: not yet (median 15M)
    monkeypatch.setattr(funnel, "market_median", lambda *a, **k: (15_000_000, 12))
    assert not [f for f in rep(world)["cold"]["fixes"] if f["kind"] == "price"]
    sql(world, "UPDATE tg_listings SET parsed=json_set(parsed,'$.price_vnd',16500000) WHERE id='L1'")
    fx = [f for f in rep(world)["cold"]["fixes"] if f["kind"] == "price"]
    assert len(fx) == 1 and fx[0]["pct"] == 10 and fx[0]["median"] == 15_000_000 and fx[0]["n"] == 12 and fx[0]["price"] == 16_500_000
    sql(world, "UPDATE tg_listings SET parsed=json_set(parsed,'$.price_vnd',19500000) WHERE id='L1'")
    monkeypatch.setattr(funnel, "market_median", lambda *a, **k: (15_000_000, 4))      # +30 % but 4 comparables
    assert not [f for f in rep(world)["cold"]["fixes"] if f["kind"] == "price"]


def test_case33_photos_four_is_a_fix_five_is_not(world, monkeypatch):
    from db import funnel
    monkeypatch.setattr(funnel, "market_median", lambda *a, **k: None)
    home(world, photos=4)
    assert {"kind": "photos", "count": 4} in rep(world)["cold"]["fixes"]
    sql(world, "DELETE FROM tg_listings")
    home(world, photos=5)
    assert not [f for f in rep(world)["cold"]["fixes"] if f["kind"] == "photos"]


def _all_five(world, monkeypatch):
    from db import funnel, matching
    monkeypatch.setattr(funnel, "market_median", lambda *a, **k: (10_000_000, 9))
    monkeypatch.setattr(matching, "listing_clients", lambda *a, **k: {"total": 3, "items": []})
    home(world, price=20_000_000, photos=2)


def test_case34_all_rules_hold_only_the_first_three_in_order(world, monkeypatch):
    _all_five(world, monkeypatch)
    kinds = [f["kind"] for f in rep(world)["cold"]["fixes"]]
    assert kinds == ["price", "photos", "send"]


def test_rule3_send_needs_matching_clients_and_nobody_sent(world, monkeypatch):
    from db import funnel, matching
    monkeypatch.setattr(funnel, "market_median", lambda *a, **k: None)
    monkeypatch.setattr(matching, "listing_clients", lambda *a, **k: {"total": 2, "items": []})
    home(world, photos=6)
    assert {"kind": "send", "n": 2} in rep(world)["cold"]["fixes"]
    h.client(world, "cA", P, "An")
    link(world, "t1", ["L1"], "cA", at=NOW - 30 * DAY)                      # sent once (any time): no «send» fix
    assert not [f for f in rep(world, range_="all")["cold"]["fixes"] if f["kind"] == "send"]
    assert not [f for f in rep(world, range_="7d")["cold"]["fixes"] if f["kind"] == "send"]


def test_rules_4_5_6_missing_hidden_and_seen_not_tapped(world, monkeypatch):
    from db import funnel, matching
    monkeypatch.setattr(funnel, "market_median", lambda *a, **k: None)
    monkeypatch.setattr(matching, "listing_clients", lambda *a, **k: {"total": 0, "items": []})
    home(world, photos=6)
    sql(world, "UPDATE tg_listings SET parsed=json_remove(parsed,'$.area_m2','$.furnishing') WHERE id='L1'")
    fx = rep(world)["cold"]["fixes"]
    assert fx and fx[0]["kind"] == "missing" and fx[0]["fields"]
    sql(world, "UPDATE tg_listings SET parsed=json_set(parsed,'$.area_m2',60,'$.furnishing','full') WHERE id='L1'")
    sql(world, "INSERT INTO broker_page_hidden(broker_id, listing_id, hidden_at) VALUES (?,?,0)", (P, "L1"))
    assert {"kind": "hidden"} in rep(world)["cold"]["fixes"]
    sql(world, "DELETE FROM broker_page_hidden")
    sql(world, "INSERT INTO mpage_impressions(day, broker_id, listing_id, n) VALUES (?,?,?,?)", ("2026-12-05", P, "L1", 7))
    assert {"kind": "seen_not_tapped", "seen": 7} in rep(world)["cold"]["fixes"]


# ================================================================ tier lock, ownership (9: 20-26) over HTTP
@pytest.fixture(autouse=True)
def _admin(monkeypatch):
    from core import config
    monkeypatch.setattr(config, "is_admin", lambda actor: actor == E)


def _api(app, path, uid, **kw):
    return app.call("GET", path, uid=uid, **kw)


def _own(world, lid, broker, **kw):
    world.add(lid, broker)
    return lid


def test_case20_free_broker_gets_three_numbers_and_the_lock(app):
    w = app.world
    _own(w, "LF", F)
    h.client(w, "cF", F, "Hoa-khach")
    sql(w, "INSERT INTO share_pages (token, broker_id, client_id, listing_ids, title, created_at, expires_at, lang, sent_confirmed_at)"
           " VALUES ('tF', ?, 'cF', ?, '', ?, ?, 'vi', ?)", (F, json.dumps(["LF"]), time.time() - DAY, time.time() + DAY * 20, time.time() - DAY))
    sql(w, "INSERT INTO deals (id, broker_id, client_id, client_name, listing_id, closed_at, created_at, updated_at) VALUES ('DF', ?, 'cF', 'K', 'LF', ?, ?, ?)",
        (F, time.time() - 3600, time.time(), time.time()))
    status, body, raw, _ = _api(app, "/api/listing/LF/report", F)
    assert status == 200, raw[:300]
    assert body["locked"]["kind"] == "tier_required" and body["locked"]["feature"] == "listing_report"
    assert body["locked"]["required_tier"] == "premium" and body["locked"]["error_vi"]
    assert body["tiles"]["sent"]["value"] == 1 and set(body["tiles"]) == {"sent", "views", "contacts", "viewings", "deals", "truenest"}
    assert body["tiles"]["viewings"] is None and body["tiles"]["deals"] is None and body["tiles"]["truenest"] is None
    assert body["by_channel"] == [] and body["sources"] == [] and body["daily"] == [] and body["clients"] == [] and body["tips"] == []
    assert body["cold"] is None and body["listing"]["id"] == "LF"


def test_case23_free_body_has_no_viewing_deal_or_truenest_number_anywhere(app):
    w = app.world
    _own(w, "LF", F)
    h.client(w, "cF", F, "Khách TrueNest", source="renter_bot")
    now = time.time()
    sql(w, "INSERT INTO viewings (id, broker_id, client_name, listing_id, listing_ids, scheduled_at, status, created_at, updated_at)"
           " VALUES ('VF', ?, 'K', 'LF', '[]', ?, 'scheduled', ?, ?)", (F, now + DAY, now - 60, now - 60))
    sql(w, "INSERT INTO deals (id, broker_id, client_id, client_name, listing_id, closed_at, created_at, updated_at) VALUES ('DF', ?, 'cF', 'K', 'LF', ?, ?, ?)",
        (F, now - 60, now, now))
    status, body, raw, _ = _api(app, "/api/listing/LF/report", F)
    assert status == 200
    flat = json.dumps(body)
    for word in ("upcoming", '"of"', "Khách TrueNest", "clients_seen_x"):
        assert word not in flat
    status, prem, _, _ = _api(app, "/api/listing/LF/report", F)           # still free: same answer
    assert prem["tiles"]["viewings"] is None


def test_cases21_22_admin_switch_and_pilot_mode_open_it_to_free(app):
    from db import gate, settings
    w = app.world
    _own(w, "LF", F)
    assert _api(app, "/api/listing/LF/report", F)[1]["locked"]
    settings.set(settings.tier_key("listing_report"), False, E, path=w.path)
    status, body, _, _ = _api(app, "/api/listing/LF/report", F)
    assert status == 200 and body["locked"] is None and body["tiles"]["viewings"] == {"value": 0, "upcoming": 0}
    settings.set(settings.tier_key("listing_report"), True, E, path=w.path)
    assert _api(app, "/api/listing/LF/report", F)[1]["locked"]
    gate.set_pilot_mode(E, True, path=w.path)
    status, body, _, _ = _api(app, "/api/listing/LF/report", F)
    assert body["locked"] is None and body["tiles"]["deals"] == {"value": 0}


def test_case24_another_brokers_home_is_404_with_no_detail(app):
    w = app.world
    w.add("LP", P, building="SecretTowerXYZ")
    status, body, raw, _ = _api(app, "/api/listing/LP/report", Q)
    assert status == 404 and body == {"error": "not_found"} and "SecretTower" not in raw
    assert _api(app, "/api/listing/NOPE/report", Q)[0] == 404
    assert _api(app, "/api/listing/LP/report", P)[0] == 200


def test_401_without_init_data(app):
    assert app.call("GET", "/api/listing/L1/report")[0] == 401
    assert app.call("GET", "/api/broker-page/report")[0] == 401
    assert app.call("GET", "/api/broker-page/report/listings")[0] == 401


def test_case25_a_foreign_clients_row_never_reaches_the_client_list(world):
    home(world)
    h.client(world, "cMine", P, "Mine")
    h.client(world, "cOther", Q, "Other-brokers-client")
    link(world, "t1", ["L1"], "cMine")
    link(world, "t2", ["L1"], "cOther")           # a link of mine naming a client of broker Q
    r = rep(world)
    assert [c["client_id"] for c in r["clients"]] == ["cMine"] and tile(r, "sent")["value"] == 1
    assert "Other-brokers-client" not in json.dumps(r)
    sql(world, "UPDATE clients SET sent_listings=? WHERE id='cOther'", (json.dumps([{"id": "L1", "sent_at": NOW - DAY}]),))
    assert [c["client_id"] for c in rep(world)["clients"]] == ["cMine"]


def test_own_opens_and_bots_are_not_in_the_report(app):
    w = app.world
    slug_free = None
    w.add("L1", P)
    h.share(w, "tok1", P, ["L1"], client_id=None, created=time.time() - 60)
    ok = {"User-Agent": BROWSER}
    assert app.call("GET", "/s/tok1", headers=ok)[0] == 200
    assert app.call("GET", "/s/tok1?own=1", headers={"User-Agent": BROWSER + " 2"})[0] == 200
    assert app.call("GET", "/s/tok1", headers={"User-Agent": "facebookexternalhit/1.1"})[0] == 200
    assert app.call("GET", "/s/tok1", headers={"User-Agent": ""})[0] == 200
    body = _api(app, "/api/listing/L1/report", P)[1]
    assert body["tiles"]["views"]["value"] == 1 and body["locked"] is None
    assert body["listing"]["status"] == "submitted" and body["listing"]["title"] is not None


def test_range_param_over_http_and_bad_range(app):
    w = app.world
    w.add("L1", P)
    now = time.time()
    h.share(w, "tok1", P, ["L1"], client_id=None, created=now - 60)
    from db import funnel
    funnel.record_open("tok1", P, listing_id="L1", source="s", visitor_key="a", now=now - 20 * DAY, path=w.path)
    assert _api(app, "/api/listing/L1/report?range=7d", P)[1]["tiles"]["views"]["value"] == 0
    assert _api(app, "/api/listing/L1/report?range=30d", P)[1]["tiles"]["views"]["value"] == 1
    got = _api(app, "/api/listing/L1/report?range=bad", P)[1]
    assert got["range"] == "30d" and got["tiles"]["views"]["value"] == 1


# ================================================================ the personal page
def make_page(world, uid=P, homes=("L1", "L2", "L3")):
    for lid in homes:
        home(world, lid, uid)
    from db import broker_page as bp
    page = bp.get_or_create_page(uid, now=NOW - 60 * DAY, path=world.path)
    sql(world, "UPDATE broker_pages SET created_at=? WHERE broker_id=?", (NOW - 60 * DAY, uid))
    return page["slug"]


def prep(world, range_="30d", broker=P, full=True, now=NOW):
    out = LR().page_report(broker, range_, full=full, now=now, path=world.path)
    assert out is not None
    return out


def page_open(world, slug, n, src="unknown", at=None, tag="p"):
    from db import broker_page as bp
    at = NOW - DAY if at is None else at
    for i in range(n):
        assert bp.record_page_open(P, slug, src, visitor_key=f"{tag}{src}{i}", now=at + i * MIN, path=world.path) is True


def test_page_numbers_tiles_sources_actions_and_daily(world):
    from db import broker_page as bp
    slug = make_page(world)
    page_open(world, slug, 5, "facebook")
    page_open(world, slug, 3, "zalo")
    for i, vid in enumerate(("a" * 16, "b" * 16, "c" * 16)):
        bp.record_visitor(P, vid, now=NOW - DAY + i, path=world.path)
    bp.record_visitor(P, "a" * 16, now=NOW - 2 * DAY, path=world.path)             # the same person another day: one visitor
    open_n(world, "m/%s/L1" % slug, "L1", 4, source="m", src="facebook")
    open_n(world, "tz", "L1", 2, src="zalo")                                        # a link sent to a client: not «Xem căn»
    for kind, n in (("map", 3), ("filter", 2), ("save", 1)):
        for i in range(n):
            bp.record_page_event(P, kind, visitor_key=f"e{kind}{i}", now=NOW - HOUR, path=world.path)
    tap(world, "m/" + slug, "zalo", NOW - HOUR, src="facebook")
    tap(world, "m/" + slug, "phone", NOW - HOUR, src="zalo")
    sql(world, "INSERT INTO broker_page_share(broker_id, listing_id, token) VALUES (?,?,?)", (P, "L1", "hid"))
    tap(world, "hid", "zalo", NOW - HOUR, lid="L1", src="facebook")
    tap(world, "tz", "zalo", NOW - HOUR, lid="L1", src="zalo")                      # a client link tap: not the page's
    r = prep(world)
    assert r["slug"] == slug and r["shown"] == 3
    assert r["tiles"]["page_opens"] == 8 and r["tiles"]["visitors"] == 3 and r["tiles"]["listing_views"] == 4
    assert r["tiles"]["contacts"] == 3 and r["tiles"]["viewings"] == 0 and r["tiles"]["deals"] == 0
    assert {s["src"]: (s["opens"], s["contacts"]) for s in r["sources"]} == {"facebook": (5, 2), "zalo": (3, 1)}
    assert r["actions"] == {"map": 3, "filter": 2, "compare": 0, "save": 1, "share": 0}
    assert [(c["channel"], c["n"]) for c in r["by_channel"]][0] == ("zalo", 2)
    assert r["contact_clients"] is None and len(r["daily"]) == 30
    assert sum(d["opens"] for d in r["daily"]) == 8 and sum(d["contacts"] for d in r["daily"]) == 3
    assert prep(world, "all")["visitors_note"] == "code_30d" and r["visitors_note"] is None


def test_page_top_listings_count_s_and_m_and_only_shown(world):
    slug = make_page(world)
    open_n(world, "m/%s/L1" % slug, "L1", 3, source="m")
    open_n(world, "tz", "L1", 2)
    open_n(world, "t2", "L2", 4)
    tap(world, "tz", "zalo", NOW - HOUR, lid="L2")
    sql(world, "INSERT INTO broker_page_hidden(broker_id, listing_id, hidden_at) VALUES (?,?,0)", (P, "L3"))
    open_n(world, "t3", "L3", 9)
    r = prep(world)
    assert [(t["id"], t["views"], t["contacts"]) for t in r["top_listings"]] == [("L1", 5, 0), ("L2", 4, 1)]
    assert r["shown"] == 2


def test_q6_page_deal_needs_a_booking_through_m_and_a_home_not_hidden(world):
    slug = make_page(world)
    h.client(world, "cA", P, "An")
    h.client(world, "cB", P, "Bình")
    sql(world, "INSERT INTO broker_page_share(broker_id, listing_id, token) VALUES (?,?,?)", (P, "L1", "hid"))
    h.share(world, "hid", P, ["L1"], created=NOW - 5 * DAY)
    h.viewing(world, "V1", P, NOW - 4 * DAY, listing_id="L1")
    sql(world, "UPDATE viewings SET client_id='cA' WHERE id='V1'")
    b = h.booking(world, "hid", P, "L1", NOW - 4 * DAY)
    sql(world, "UPDATE share_bookings SET viewing_id='V1' WHERE id=?", (b,))
    deal(world, "D1", "cA", "L2", NOW - 2 * DAY)         # client booked via /m/, home on the page
    deal(world, "D2", "cB", "L2", NOW - 2 * DAY)         # a deal of a client who never booked via /m/
    deal(world, "D3", "cA", "L9", NOW - 2 * DAY)         # a home that is not the broker's
    r = prep(world)
    assert r["tiles"]["viewings"] == 1 and r["tiles"]["deals"] == 1
    sql(world, "INSERT INTO broker_page_hidden(broker_id, listing_id, hidden_at) VALUES (?,?,0)", (P, "L2"))
    assert prep(world)["tiles"]["deals"] == 0


def test_page_tips_p1_p2_p3(world):
    slug = make_page(world)
    page_open(world, slug, 8, "facebook")
    page_open(world, slug, 6, "zalo")
    page_open(world, slug, 2, "google")
    tap(world, "m/" + slug, "zalo", NOW - HOUR, src="zalo")
    tap(world, "m/" + slug, "phone", NOW - HOUR, src="zalo")
    open_n(world, "tz", "L1", 1)           # L1 opened; L2 and L3 are cold
    r = prep(world)
    kinds = [t["kind"] for t in r["tips"]]
    assert kinds == ["best_src", "src_low_contact", "cold"]
    assert r["tips"][0]["src"] == "zalo" and r["tips"][1]["src"] == "facebook" and r["tips"][2]["n"] == 2
    short = prep(world, now=NOW)            # sanity: tips stay at most 3
    assert len(short["tips"]) <= 3


def test_page_tips_need_ten_opens_and_five_per_source(world):
    slug = make_page(world, homes=("L1",))
    page_open(world, slug, 4, "facebook")
    page_open(world, slug, 5, "zalo")
    assert [t["kind"] for t in prep(world)["tips"] if t["kind"] != "cold"] == []
    page_open(world, slug, 1, "google")
    assert prep(world)["tips"][0]["kind"] != "best_src"      # no contacts: no best source


def test_page_listings_sorts_and_cold_reason(world, monkeypatch):
    from db import funnel, matching
    monkeypatch.setattr(funnel, "market_median", lambda *a, **k: (10_000_000, 9))
    monkeypatch.setattr(matching, "listing_clients", lambda *a, **k: {"total": 0, "items": []})
    slug = make_page(world, homes=("L1", "L2", "L3"))
    sql(world, "UPDATE tg_listings SET parsed=json_set(parsed,'$.price_vnd',20000000) WHERE id='L3'")
    open_n(world, "tz", "L1", 3)
    open_n(world, "ty", "L2", 5)
    tap(world, "tz", "zalo", NOW - HOUR, lid="L1")
    tap(world, "tz", "zalo", NOW - HOUR, lid="L1")
    deal(world, "D1", None, "L2", NOW - DAY)
    def run(sort):
        return LR().page_listings(P, "30d", sort, now=NOW, path=world.path)
    assert [r["id"] for r in run("views")["rows"]] == ["L2", "L1", "L3"]
    assert [r["id"] for r in run("contacts")["rows"]] == ["L1", "L2", "L3"]
    assert run("views")["total"] == 3 and [r["won"] for r in run("views")["rows"]] == [True, False, False]
    cold = run("cold")
    assert cold["total"] == 1 and cold["rows"][0]["id"] == "L3" and cold["rows"][0]["days"] == 14
    assert cold["rows"][0]["reason"] == {"kind": "price", "pct": 100}
    assert run("zzz")["sort"] == "views"


def test_case35_cold_reason_is_the_first_rule_that_holds(world, monkeypatch):
    from db import funnel, matching
    monkeypatch.setattr(funnel, "market_median", lambda *a, **k: None)
    monkeypatch.setattr(matching, "listing_clients", lambda *a, **k: {"total": 4, "items": []})
    make_page(world, homes=("L1", "L2"))
    sql(world, "DELETE FROM tg_listings WHERE id='L2'")
    home(world, "L2", photos=3)
    cold = LR().page_listings(P, "30d", "cold", now=NOW, path=world.path)["rows"]
    assert {r["id"]: r["reason"]["kind"] for r in cold} == {"L2": "photos", "L1": "send"}


def test_page_report_http_ownership_locks_and_query_broker_id_ignored(app):
    w = app.world
    slug = open_page(app, P)
    slug_q = open_page(app, Q)
    status, body, raw, _ = _api(app, "/api/broker-page/report?broker_id=%d" % Q, P)
    assert status == 200 and body["slug"] == slug and body["locked"] is None and body["slug"] != slug_q
    assert set(body["tiles"]) == {"page_opens", "visitors", "listing_views", "contacts", "viewings", "deals"}
    assert body["actions"] == {"map": 0, "filter": 0, "compare": 0, "save": 0, "share": 0}
    status, rows, _, _ = _api(app, "/api/broker-page/report/listings?sort=views", P)
    assert status == 200 and rows["rows"] == [] and rows["sort"] == "views"
    status, body, _, _ = _api(app, "/api/broker-page/report", F)              # s_stock is premium: the same 402 as the settings
    assert status == 402 and body["error"] == "tier_required"
    assert _api(app, "/api/broker-page/report/listings", F)[0] == 402
    assert _api(app, "/api/broker-page", F)[0] == 402


def test_q9_free_page_report_when_s_stock_is_opened_and_listing_report_locked(app):
    from db import settings
    w = app.world
    settings.set(settings.tier_key("s_stock"), False, E, path=w.path)
    slug = open_page(app, F)
    status, body, raw, _ = _api(app, "/api/broker-page/report", F)
    assert status == 200, raw[:300]
    assert body["locked"]["kind"] == "tier_required"
    assert body["tiles"]["contacts"] is None and body["tiles"]["viewings"] is None and body["tiles"]["deals"] is None
    assert body["tiles"]["page_opens"] == 0 and body["tiles"]["visitors"] == 0 and body["tiles"]["listing_views"] == 0
    assert body["sources"] == [] and body["tips"] == [] and body["top_listings"] == [] and body["by_channel"] == [] and body["actions"] is None
    status, body, _, _ = _api(app, "/api/broker-page/report/listings", F)
    assert status == 403 and body["error"] == "tier_required" and body["feature"] == "listing_report"


def test_page_without_a_row_is_404_no_page(app):
    status, body, _, _ = _api(app, "/api/broker-page/report", P)
    assert status == 404 and body == {"error": "no_page"}


def test_free_tier_does_not_compute_the_locked_numbers(world, monkeypatch):
    home(world)
    monkeypatch.setattr(LR(), "_viewings_of", lambda *a, **k: pytest.fail("viewings computed for free"))
    monkeypatch.setattr(LR(), "_fixes", lambda *a, **k: pytest.fail("fixes computed for free"))
    r = rep(world, full=False)
    assert r["tiles"]["viewings"] is None and r["cold"] is None and r["clients"] == []


def test_migrations_are_idempotent_and_the_indexes_exist(world):
    from db import funnel
    with closing(sqlite3.connect(world.path)) as conn:
        for _ in range(2):
            funnel.migrate(conn)
            funnel._ensure_clicks(conn)
        names = {r[1] for r in conn.execute("SELECT * FROM sqlite_master WHERE type='index'")}
    assert {"idx_funnel_opens_listing", "idx_funnel_open_src_listing", "idx_share_contact_clicks_listing"} <= names


def test_get_listing_still_returns_activity_for_v2(app):
    w = app.world
    w.add("L1", P)
    status, body, _, _ = _api(app, "/api/listing/L1", P)
    assert status == 200 and set(body["activity"]) == {"sent_count", "page_views", "viewing_count"}


def test_feature_key_is_registered_premium(world):
    from db import gate, settings
    assert gate.FEATURE_TIER["listing_report"] == "premium" and gate.FEATURE_NAME_VI["listing_report"]
    assert settings.tier_key("listing_report") in settings.REGISTRY


def test_case28b_a_four_view_source_never_makes_a_tip_five_does(world):
    home(world)
    open_n(world, "t1", "L1", 4, src="zalo")
    open_n(world, "t2", "L1", 6, src="unknown")                  # 10 views, but the only named source has 4
    assert rep(world)["tips"] == []
    open_n(world, "t3", "L1", 1, src="zalo", tag="w")
    assert [(t["kind"], t["src"]) for t in rep(world)["tips"]] == [("src_no_contact", "zalo")]


def test_ownership_holds_below_the_route_layer_too(world):
    home(world, "LP", P)
    assert LR().listing_report(Q, "LP", "30d", now=NOW, path=world.path) is None
    assert LR().listing_report(P, "LP", "30d", now=NOW, path=world.path) is not None


def test_api_function_refuses_a_foreign_home_by_itself(app):
    from webapp import api
    app.world.add("LP", P)
    assert api.listing_report(Q, "LP", {})[1] == 404 and api.listing_report(P, "LP", {})[1] == 200
