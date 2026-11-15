"""RUIFIX7 gate 1 (Opus, 11/11/2026) - three blockers found on be220af.  R21: the coder must not edit this file.

B1  the deposit/fee rule must not eat the rent when the renter writes "no deposit" (shared read_budget: renter + broker);
B2  the renter x/5 uses the `today` it is given, never the machine clock (matching.soft_fit move-in);
B3  the real edit path renter_rules.edit_request re-ranks leads with the renter's soft wants, move-in day and stay.
Meaning only (G10).
"""
import datetime as dt

import pytest

import rf7_harness  # noqa: F401  (sys.path)
from mc_harness import fresh_db  # noqa: F401

NOW = dt.datetime(2026, 11, 10, 9, 0).timestamp()


def renter(text):
    from renter import renter_rules
    return renter_rules.read_request(text, NOW)["parsed"]


def broker(text):
    from db import client_rules
    return client_rules.read_client_requirements(text)


# ---- B1 -------------------------------------------------------------------------------------------------------------

NO_DEPOSIT = [
    ("2PN Sơn Trà, không cọc, 10tr/tháng", 10_000_000),
    ("Cần căn không cần cọc 10tr", 10_000_000),
    ("2 bedrooms Son Tra, no deposit, 12m per month", 12_000_000),
    ("2PN Sơn Trà cọc, 10tr", 10_000_000),          # a comma ends the deposit phrase
    # gate 2: more ways to say "no deposit" (Vietnamese + English)
    ("Cần 2PN không yêu cầu cọc 10tr", 10_000_000),
    ("Cần 2PN miễn cọc 10tr", 10_000_000),
    ("Cần 2PN Không có cọc 10tr", 10_000_000),
    ("2 bedrooms Son Tra, no need deposit, 12m per month", 12_000_000),
]


@pytest.mark.parametrize("text,rent", NO_DEPOSIT)
def test_b1_rent_survives_a_no_deposit_phrase_for_the_renter(text, rent):
    assert renter(text).get("max_price") == rent, (text, renter(text))


@pytest.mark.parametrize("text,rent", NO_DEPOSIT)
def test_b1_rent_survives_a_no_deposit_phrase_for_the_broker(text, rent):
    assert broker(text).get("max_price") == rent, (text, broker(text))


@pytest.mark.parametrize("text", ["Cần 2PN Sơn Trà, đặt cọc 2tr", "Cần 2PN Sơn Trà, cọc: 2tr", "2 bedrooms, deposit 5m",
                                  # gate 2: be220af read these right, 18255c7 turned the deposit into the budget
                                  "Cần 2PN Sơn Trà, đặt cọc - 2tr", "2PN, cọc (2tr)"])
def test_b1_a_real_deposit_amount_is_still_not_a_budget(text):
    assert renter(text).get("max_price") is None and broker(text).get("max_price") is None, text


# ---- B2 -------------------------------------------------------------------------------------------------------------

def test_b2_renter_score_follows_the_given_today_not_the_clock(monkeypatch):
    from renter import renter_offers
    from db import vntime
    today = dt.date(2026, 11, 10)
    home = {"parsed": {"price_vnd": 10_000_000, "bedrooms": 2, "district": "Sơn Trà",
                       "available_from": "2026-11-20"}, "status": "submitted"}
    fields = {"move_in": "2026-11-10", "max_price": 12_000_000, "bedrooms": 2}
    seen = []
    for clock in (dt.date(2026, 11, 10), dt.date(2026, 11, 11), dt.date(2026, 11, 25), dt.date(2027, 3, 1)):
        monkeypatch.setattr(vntime, "today", lambda *a, _c=clock, **k: _c)
        rows = {r["key"]: r["fit"] for r in renter_offers.fit_criteria(home, fields, today)}
        seen.append((clock.isoformat(), rows.get("move_in"), renter_offers.fit_score(home, fields, today)))
    assert len({(fit, score) for _c, fit, score in seen}) == 1, ("score moved with the machine clock", seen)
    assert seen[0][1] == 0, ("home free on 20/11 misses a 10/11 move-in", seen)


# ---- B3 -------------------------------------------------------------------------------------------------------------

def test_b3_edit_keeps_wants_move_in_and_stay_in_the_lead_criteria(fresh_db, monkeypatch):
    from renter import renter_rules
    from db import renter, renter_scan
    text = "Need 2 bedrooms in Son Tra under 15m, with a swimming pool, move in 2026-12-01, stay 12 months"
    rid = renter.create_request(70031, "Lan", renter_rules.read_request(text, NOW)["parsed"], text,
                                language="en", now=NOW)
    renter.add_match_request(rid, "mr:rf7fix1")
    calls = []

    def spy(match_request_id, **kw):
        calls.append(kw)
        return []
    monkeypatch.setattr(renter_scan, "refresh_leads", spy)
    got = renter_rules.edit_request(70031, rid, {"max_price": 12_000_000}, NOW + 60)
    assert got.get("ok"), got
    planned = [kw["criteria"] for kw in calls if kw.get("criteria") is not None]
    assert planned, ("edit did not plan the leads", calls)
    c = planned[0]
    assert c.get("budget_max") == 12_000_000, c                      # control: the edit itself is in
    assert "pool" in (c.get("want_amenities") or []), c
    assert c.get("move_in_date") == "2026-12-01", c
    assert c.get("lease_months") == 12, c
