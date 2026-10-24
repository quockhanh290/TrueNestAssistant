"""SMALLFIX known gaps for after A+B (coordinator 24/10): strict xfail, they stay
red until a later lane fixes them. Written by the gate (R21): do not edit.

Measured 24/10 on main ceefb48 plus SMALLFIX:
  a dollar price is converted at parser.parse_price's 25,000 rate on bot and
    web ("$500" saves 12,500,000), while the owner READER-EN decision
    (23/10) fixes 26,000 (client_request.USD_TO_VND).
  Checked and NOT a gap: "1,5 tỷ", "500M" and "15.000" are refused by the
    bot edit, the bot intake answer and the mini app box alike (the raw reader
    returns a number, the shared range check refuses it).
"""
import pytest

import db
from sf_harness import OWNER, Harness

pytestmark = pytest.mark.xfail(strict=True, reason="after A+B: known gap kept by the coordinator 24/10")


@pytest.fixture
def h(monkeypatch, tmp_path):
    return Harness(monkeypatch, tmp_path)


def _stored(lid):
    return db.get_listing(lid)["parsed"].get("price_vnd")


def _bot_edit(h, lid, typed):
    h.tap(OWNER, f"editfield:{lid}:price_vnd:0")
    try:
        h.texts(h.text(OWNER, typed))
    except Exception:
        pass
    return _stored(lid)


def test_dollar_price_uses_the_owner_rate_of_26000(h):
    lid = h.listing()
    status, body = h.web("PUT", f"/api/listing/{lid}", {"fields": {"price_vnd": "$500"}})
    assert status == 200 and _stored(lid) == 13_000_000, (status, body, _stored(lid))
    assert _bot_edit(h, h.listing(), "$500") == 13_000_000
