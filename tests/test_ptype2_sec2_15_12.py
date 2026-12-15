"""PTYPE2 15/12 part C (2/2): the secretary's matcher reads the chosen types; never the sponsored step; mutations."""
import json

import pytest

import db
from test_secember_14_12 import (  # noqa: F401  (fixtures + helpers)
    A, ACT, CONN, CUST1, NOTYPE, NO_BUDGET, WAIT, auto_on, bot, clock, connect_broker, data_of, fa, feat, flow_row, fresh_db,
    labels, no_ai, no_renter_writes, press, says, sql, start_full, sweep, tap, to_customer)
from test_ptype2_sec_15_12 import TYPED, test_a_first_text_with_a_type_skips_the_question   # noqa: F401


# ------------------------------------------------------------------ the matcher
def _listing(kind, uid=A):
    parsed = {"district": "Sơn Trà", "bedrooms": 2, "price_vnd": 9_000_000, "property_type": kind}
    return db.create_listing(uid, status="submitted", parsed=parsed, photo_file_ids=["photo"])


def _matched_kinds(parsed):
    req = db.secretary.requirements_from(dict(parsed), {"district": "Sơn Trà", "ward": None, "accepted_areas": []})
    items = db.secretary.broker_matches(A, req)
    return sorted((i["listing"].get("parsed") or {}).get("property_type") for i in items)


def test_the_matcher_keeps_only_the_chosen_types(feat, bot, clock):
    connect_broker(feat, bot, clock)
    for kind in ("apartment", "villa", "room", "house"):
        _listing(kind)
    base = {"max_price": 15_000_000, "bedrooms": 2}
    assert _matched_kinds(dict(base, property_types=["apartment", "room"])) == ["apartment", "room"]
    assert _matched_kinds(dict(base, property_type="room")) == ["room"]
    assert _matched_kinds(base) == ["apartment", "house", "room", "villa"]                 # any type: nothing filtered
    # an answered "Nhà" is a house (and a villa), not "every type" as the free-text "tìm nhà" is
    assert _matched_kinds(dict(base, property_type="house", kho_ptype_asked=True)) == ["house", "villa"]
    assert _matched_kinds(dict(base, property_type="house")) == ["apartment", "house", "room", "villa"]


# ------------------------------------------------------------------ never sponsored
def test_the_secretary_never_asks_the_sponsored_question(feat, fa, bot, clock, auto_on, monkeypatch):
    from db import sponsor_offers
    monkeypatch.setattr(sponsor_offers, "enabled", lambda path=None: True)
    monkeypatch.setattr(sponsor_offers, "has_chosen", lambda tg_id, path=None: False)
    first = start_full(feat, bot, clock, NOTYPE)
    press(fa, bot, data_of(first["markup"], ":t:any"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":m:this"))
    press(fa, bot, data_of(bot.edits[-1]["markup"], ":fs"))
    everything = " ".join(str(e["text"]) for e in bot.edits) + " " + " ".join(c["text"] for c in to_customer(bot))
    assert "tài trợ" not in everything.lower() and "sponsored" not in everything.lower()
    assert bot.edits[-1]["text"].startswith("Em ghi lại")                   # straight to the review
    from db import secretary_auto
    for parsed in ({}, {"max_price": 1}, {"max_price": 1, "property_type": "house", "bedrooms": 1, "district": "X",
                                          "move_in": None, "free_asked": True}):
        assert secretary_auto.next_step(parsed) != "sponsored"
    assert "sponsored" not in secretary_auto.FIELDS and "ptype" in secretary_auto.FIELDS


# ------------------------------------------------------------------ mutations
def test_mutation_the_secretary_that_asks_sponsored_goes_red(feat, fa, bot, clock, auto_on, monkeypatch):
    from db import secretary_auto
    real = secretary_auto.next_step
    monkeypatch.setattr(secretary_auto, "next_step", lambda parsed: "sponsored" if real(parsed) == "review" else real(parsed))
    with pytest.raises(Exception):
        test_the_secretary_never_asks_the_sponsored_question(feat, fa, bot, clock, auto_on, monkeypatch)


def test_mutation_asking_the_type_when_the_first_text_has_one_goes_red(feat, fa, bot, clock, auto_on, monkeypatch):
    from renter import renter_rules
    monkeypatch.setattr(renter_rules, "ptype_due", lambda parsed: True)
    with pytest.raises(AssertionError):
        test_a_first_text_with_a_type_skips_the_question(feat, fa, bot, clock, auto_on)


def test_mutation_a_matcher_that_drops_the_list_goes_red(feat, bot, clock, monkeypatch):
    real = db.secretary.requirements_from
    monkeypatch.setattr(db.secretary, "requirements_from",
                        lambda parsed, area: {k: v for k, v in real(parsed, area).items() if k != "property_types"})
    with pytest.raises(AssertionError):
        test_the_matcher_keeps_only_the_chosen_types(feat, bot, clock)
