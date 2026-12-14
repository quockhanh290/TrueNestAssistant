"""FEEMONTH 13/12 (Khanh «Làm luôn đi»): a new rent-basis deal pays rate x rent x months / 12, real months,
blank = 12, real months above 12 (Khanh 13/12); no floor, no half fee, no cap by default; a deal recorded before keeps the old half-fee rule (fee_full_months NULL)."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import pytest  # noqa: E402

from db.deal_source import FULL_LEASE_MONTHS, recompute_rent_fee, rent_fee_vnd  # noqa: E402

MIL = 1_000_000


def new_fee(rent, months, rate=0.25, floor=MIL, cap=0):
    return rent_fee_vnd(rent, months, rate, floor, cap, max_share=0.25, full_months=FULL_LEASE_MONTHS)


@pytest.mark.parametrize("rent, months, want", [
    (10 * MIL, 12, 2_500_000),       # one month of commission (= one month of rent) x 25%
    (10 * MIL, 24, 5 * MIL),         # the real months: twice the 12-month fee
    (10 * MIL, 18, 3_700_000),       # 3.75 tr; up to 3.8 tr would pass it: down
    (10 * MIL, None, 2_500_000),     # blank = 12 months
    (10 * MIL, 0, 2_500_000),        # not a lease length: 12 months
    (10 * MIL, 9, 1_800_000),        # 1.875 tr; rounding up to 1.9 tr passes 25% of the 9-month commission: down
    (10 * MIL, 6, 1_200_000),        # 1.25 tr; up to 1.3 tr would pass it: down
    (10 * MIL, 3, 600_000),          # 625 nghìn, rounded down
    (5 * MIL, 1, 100_000),           # 104 nghìn: no 1 tr floor any more
    (200 * MIL, 12, 50 * MIL),       # no 30 tr cap any more (Khanh 13/12)
])
def test_fee_follows_lease_months(rent, months, want):
    fee = new_fee(rent, months)
    assert fee == want
    m = months if isinstance(months, int) and months > 0 else 12
    assert fee <= 0.25 * rent * m / 12, "never above a quarter of the market commission"


def test_a_cap_set_in_admin_still_applies():
    assert new_fee(200 * MIL, 12, cap=30 * MIL) == 30 * MIL


def test_rate_above_max_share_is_held_at_a_quarter_of_the_commission():
    assert new_fee(10 * MIL, 6, rate=0.30) == 1_200_000


def test_no_half_fee_step_at_six_months():
    assert new_fee(12 * MIL, 5) < new_fee(12 * MIL, 6) < new_fee(12 * MIL, 7)
    assert new_fee(12 * MIL, 6) * 2 == new_fee(12 * MIL, 12)


def test_old_rule_without_full_months_is_unchanged():
    assert rent_fee_vnd(10 * MIL, 3, 0.25, MIL, 30 * MIL, max_share=0.25) == 1_300_000   # half of 2.5 tr, rounded
    assert rent_fee_vnd(10 * MIL, 6, 0.25, MIL, 30 * MIL, max_share=0.25) == 2_500_000   # full from 6 months


def _deal(full_months):
    return {"fee_rate": 0.25, "fee_floor_vnd": MIL, "fee_cap_vnd": 30 * MIL, "fee_short_months": 6,
            "fee_round_vnd": 100_000, "fee_max_share": 0.25, "fee_full_months": full_months}


def test_recompute_keeps_the_rule_frozen_on_the_deal():
    assert recompute_rent_fee(_deal(None), 6, 10 * MIL) == 2_500_000      # recorded before FEEMONTH: old rule
    assert recompute_rent_fee(_deal(12), 6, 10 * MIL) == 1_200_000        # recorded after: by the month


def test_fee_terms_freezes_full_months_on_a_new_rent_deal(monkeypatch):
    from db import deal_source

    monkeypatch.setattr(deal_source, "truenest_link",
                        lambda *a, **k: {"request_id": "r1", "viewing_id": None, "client_id": "c1"})
    monkeypatch.setattr(deal_source, "fee_basis", lambda path=None: "rent")
    monkeypatch.setattr(deal_source, "fee_reason_now", lambda path=None: "charged")
    monkeypatch.setattr(deal_source, "_listing_price", lambda listing_id, path=None: 10 * MIL)
    values = {"TRUENEST_FEE_RATE": 0.25, "TRUENEST_FEE_FLOOR_VND": MIL, "TRUENEST_FEE_CAP_VND": 30 * MIL,
              "TRUENEST_FEE_SHORT_LEASE_MONTHS": 6, "TRUENEST_FEE_ROUND_VND": 100_000, "TRUENEST_FEE_MAX_SHARE": 0.25}
    monkeypatch.setattr(deal_source.settings, "get", lambda key, path=None: values[key])
    terms = deal_source.fee_terms(1, "c1", "l1", None, lease_months=6)
    assert terms["fee_full_months"] == 12
    assert terms["fee_vnd"] == 1_200_000
