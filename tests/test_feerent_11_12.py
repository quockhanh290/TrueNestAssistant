"""FEERENT 11/12 (Khanh: «25%», «Ok vậy để trần 30tr»; popup 11/12): referral fee = 25% of ONE month of the listed
rent, floor min(1tr; 25% rent), cap 30tr, lease < 6 months half, blank lease = full. Spec:
docs/design/feerent-spec-2026-12-11.md. Acceptance tests (Opus); the product switch deal_source.FEE_BASIS stays
"commission" until Khanh approves the texts, so every rent-path test patches it to "rent"."""
import pathlib
import sqlite3
import sys
from contextlib import closing

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import db  # noqa: E402
from core import config  # noqa: E402
from db import deal_source, gate  # noqa: E402
from deal30_harness import ADMIN, COMMISSION, OWNER, fee_on, h, record, setting, truenest_renter  # noqa: E402,F401

M = 1_000_000


# --- 1. the pure formula -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("rent,lease,want", [
    (8 * M, None, 2 * M),
    (8 * M, 12, 2 * M),
    (8 * M, 5, 1 * M),
    (8 * M, 6, 2 * M),
    (3 * M, None, 700_000),           # 750k: rounding up to 800k would pass 25% -> down
    (3 * M, 3, 400_000),
    (7_500_000, 3, 900_000),          # rounds to the nearest 100.000 (Khanh 11/12)
    (9_500_000, None, 2_300_000),
    (9_500_000, 3, 1_200_000),
    (6 * M, None, 1_500_000),
    (8_200_000, 5, 1_000_000),        # 1.025.000 -> 1.000.000
    (200 * M, None, 30 * M),          # cap
    (200 * M, 2, 15 * M),             # half after the cap
    (0, None, 0),
    (None, 3, 0),
])
def test_rent_fee_formula(rent, lease, want):
    assert deal_source.rent_fee_vnd(rent, lease, 0.25, 1 * M, 30 * M) == want


def test_floor_only_bites_below_25_percent_and_never_above_25_percent_of_rent():
    f = deal_source.rent_fee_vnd
    assert f(4 * M, None, 0.20, 1 * M, 30 * M) == 1 * M           # 800k -> floor min(1tr; 1tr)
    assert f(3 * M, None, 0.20, 1 * M, 30 * M) == 700_000         # floor min(1tr; 750k), rounded never above 25%
    assert deal_source.FEE_MAX_SHARE == 0.25


def test_cap_zero_means_no_cap():
    assert deal_source.rent_fee_vnd(200 * M, None, 0.25, 1 * M, 0) == 50 * M


# --- 2. settings ---------------------------------------------------------------------------------------------------

def test_floor_and_cap_settings_exist_with_defaults_and_wait_seven_days(h):
    from db import settings, terms_sync
    assert settings.get("TRUENEST_FEE_FLOOR_VND") == 1 * M
    assert settings.get("TRUENEST_FEE_CAP_VND") == 0                       # FEEMONTH 13/12: Khanh bỏ trần (0 = không trần)
    assert {"TRUENEST_FEE_FLOOR_VND", "TRUENEST_FEE_CAP_VND"} <= set(terms_sync.KEYS)
    assert settings.MENU_OF["TRUENEST_FEE_FLOOR_VND"] == "money" == settings.MENU_OF["TRUENEST_FEE_CAP_VND"]
    out = terms_sync.schedule({"TRUENEST_FEE_CAP_VND": 20 * M}, ADMIN)
    assert out["pending"] and out["changes"] == {"TRUENEST_FEE_CAP_VND": [0, 20 * M]}
    assert settings.get("TRUENEST_FEE_CAP_VND") == 0                       # not before 7 days
    h.clock.advance(7 * 86400 + 1)
    terms_sync.apply_due()
    assert settings.get("TRUENEST_FEE_CAP_VND") == 20 * M
    assert terms_sync.change_text("TRUENEST_FEE_CAP_VND", 30 * M, 20 * M)          # a label exists (draft text)
    assert terms_sync.change_text("TRUENEST_FEE_FLOOR_VND", 1 * M, 2 * M)


# --- 3. the switch: commission stays exactly as before ---------------------------------------------------------------

def test_switch_ships_off(h):
    from db import settings
    assert settings.get("TRUENEST_FEE_ON_RENT") is False and deal_source.fee_basis() == "commission"
    assert not hasattr(deal_source, "FEE_BASIS")              # one switch only: the admin setting


def test_commission_basis_unchanged(h):
    lid = h.listing(building_name="Toà Cũ")
    tn = truenest_renter(h, [lid])
    fee_on(rate=0.25)
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid, lease_months=3, rent_price_vnd=2 * M)
    assert deal["fee_vnd"] == round(COMMISSION * 0.25) and deal["fee_basis"] == "commission"


# --- 4. rent basis on a real deal ------------------------------------------------------------------------------------

@pytest.fixture
def rent(h):
    setting("TRUENEST_FEE_ON_RENT", True)                     # direct set = in force at once (admin page waits 7 days)
    assert deal_source.fee_basis() == "rent"


def _charged_deal(h, price=9_500_000, **kw):
    lid = h.listing(building_name="Toà Mới", price_vnd=price)
    tn = truenest_renter(h, [lid])
    fee_on(rate=0.25)
    return record(h, client_id=tn["client_id"], listing_id=lid, **kw)[1]


def test_charged_deal_uses_listed_rent_and_freezes_terms(h, rent):
    deal = _charged_deal(h, rent_price_vnd=5 * M)             # typed rent is ignored when the home has a price
    assert deal["fee_basis"] == "rent" and deal["fee_base_source"] == "listing"
    assert deal["fee_base_vnd"] == 9_500_000 and deal["fee_vnd"] == 2_300_000
    # FEEMONTH 13/12: default cap is 0 (no cap); the deal freezes the by-month rule (fee_full_months = 12)
    assert (deal["fee_rate"], deal["fee_floor_vnd"], deal["fee_cap_vnd"]) == (0.25, 1 * M, 0)
    assert deal["fee_full_months"] == 12
    assert deal_source.deal_fee_vnd(deal, 99 * M) == 2_300_000      # commission no longer moves the fee


def test_short_lease_halves_and_edit_recomputes_with_frozen_numbers(h, rent):
    deal = _charged_deal(h, lease_months=3)
    # FEEMONTH 13/12: 25% x 9.500.000 x 3/12 = 593.750 -> rounded down 500.000 (no more half fee)
    assert deal["fee_vnd"] == 500_000
    setting("TRUENEST_FEE_RATE", 0.40)                        # a later admin change never reaches this deal
    db.update_deal(deal["id"], OWNER, OWNER, "web", lease_months=12)
    assert db.get_deal(deal["id"])["fee_vnd"] == 2_300_000
    db.update_deal(deal["id"], OWNER, OWNER, "web", commission_vnd=COMMISSION * 3)
    assert db.get_deal(deal["id"])["fee_vnd"] == 2_300_000
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        audit = conn.execute("SELECT fee_old, fee_new FROM deal_audit WHERE deal_id=? AND field='lease_months'",
                             (deal["id"],)).fetchone()
    assert tuple(audit) == (500_000, 2_300_000)              # FEEMONTH 13/12


def test_listed_price_change_after_deal_does_not_move_fee(h, rent):
    deal = _charged_deal(h)
    db.update_deal(deal["id"], OWNER, OWNER, "web", rent_price_vnd=20 * M)
    assert db.get_deal(deal["id"])["fee_vnd"] == 2_300_000


def test_no_listing_needs_typed_rent_when_charged(h, rent):
    from db.deals import FieldError
    from listings import write_core
    tn = truenest_renter(h, [h.listing(building_name="Toà Xem")])
    fee_on(rate=0.25)
    with pytest.raises(FieldError) as err:
        write_core.record_deal(OWNER, client_id=tn["client_id"], commission_vnd=COMMISSION)
    assert (err.value.field, err.value.reason) == ("rent_price_vnd", "required")
    assert not db.list_deals(OWNER)                                        # nothing written
    _r, deal = record(h, client_id=tn["client_id"], rent_price_vnd=6 * M)
    assert deal["fee_base_source"] == "declared" and deal["fee_vnd"] == 1_500_000


def test_typed_rent_never_below_renter_budget_min(h, rent):
    tn = truenest_renter(h, [h.listing(building_name="Toà Ngân Sách")])
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE clients SET budget_min=? WHERE id=?", (8 * M, tn["client_id"]))
        conn.commit()
    fee_on(rate=0.25)
    _r, deal = record(h, client_id=tn["client_id"], rent_price_vnd=4 * M)
    assert deal["fee_base_vnd"] == 8 * M and deal["fee_vnd"] == 2 * M
    db.update_deal(deal["id"], OWNER, OWNER, "web", rent_price_vnd=10 * M)       # declared: edit re-bases
    d2 = db.get_deal(deal["id"])
    assert d2["fee_base_vnd"] == 10 * M and d2["fee_vnd"] == 2_500_000


def test_listing_without_price_falls_back_to_typed_rent(h, rent):
    lid = h.listing(building_name="Toà Không Giá")
    with closing(sqlite3.connect(config.DB_PATH)) as conn:        # a home whose price was removed (db refuses 0)
        conn.execute("UPDATE tg_listings SET parsed=json_remove(parsed,'$.price_vnd') WHERE id=?", (lid,))
        conn.commit()
    tn = truenest_renter(h, [lid])
    fee_on(rate=0.25)
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid, rent_price_vnd=12 * M)
    assert deal["fee_base_source"] == "declared" and deal["fee_vnd"] == 3 * M


def test_pilot_never_blocks_and_records_shadow_on_rent(h, rent):
    lid = h.listing(building_name="Toà Thử", price_vnd=10 * M)
    tn = truenest_renter(h, [lid])
    setting("TRUENEST_FEE_RATE", 0.25)
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid, lease_months=2)
    # FEEMONTH 13/12: 25% x 10.000.000 x 2/12 = 416.667 -> rounded down 400.000 (was 1.300.000: floor then half)
    assert deal["fee_reason"] == "pilot" and deal["fee_vnd"] == 0 and deal["fee_shadow_vnd"] == 400_000
    tn2 = truenest_renter(h, [h.listing(building_name="Toà Thử 2")], tg=88007002, name="Lan")
    _r, d2 = record(h, client_id=tn2["client_id"])                          # no home, no rent: still recorded
    assert d2["fee_base_source"] == "missing" and d2["fee_shadow_vnd"] == 0


def test_own_client_owes_nothing_and_needs_no_rent(h, rent):
    fee_on(rate=0.25)
    cid = db.create_client(OWNER, name="Khách Riêng", phone="0911222333", status="new")
    _r, deal = record(h, client_id=cid)
    assert deal["source"] == "own" and deal["fee_vnd"] == 0


def test_old_deal_keeps_commission_rule_after_switch(h, monkeypatch):
    lid = h.listing(building_name="Toà Trước", price_vnd=9_500_000)
    tn = truenest_renter(h, [lid])
    fee_on(rate=0.25)
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    setting("TRUENEST_FEE_ON_RENT", True)
    db.update_deal(deal["id"], OWNER, OWNER, "web", commission_vnd=COMMISSION * 2)
    assert db.get_deal(deal["id"])["fee_vnd"] == round(COMMISSION * 2 * 0.25)


# --- 5. FEERENT 4 (Khanh 11/12 tối): every level on the admin page, the switch too, all through the 7-day wait ------

NEW_KEYS = {"TRUENEST_FEE_ON_RENT": False, "TRUENEST_FEE_SHORT_LEASE_MONTHS": 6,
            "TRUENEST_FEE_ROUND_VND": 100_000, "TRUENEST_FEE_MAX_SHARE": 0.25}


def test_new_levels_exist_wait_seven_days_and_carry_approved_labels(h):
    from db import settings, terms_sync
    for key, default in NEW_KEYS.items():
        assert settings.get(key) == default, key
        assert key in terms_sync.KEYS and settings.MENU_OF[key] == "money", key
    assert terms_sync.change_text("TRUENEST_FEE_ON_RENT", False, True) ==         "cách tính phí giới thiệu: theo hoa hồng → theo một tháng tiền nhà"
    assert terms_sync.change_text("TRUENEST_FEE_SHORT_LEASE_MONTHS", 6, 4) ==         "hợp đồng ngắn được nửa phí: dưới 6 → dưới 4 tháng"
    assert terms_sync.change_text("TRUENEST_FEE_ROUND_VND", 100_000, 50_000) ==         "làm tròn phí tới 100.000 ₫ → 50.000 ₫"
    assert terms_sync.change_text("TRUENEST_FEE_MAX_SHARE", 0.25, 0.20) ==         "phí tối thiểu không quá 25% → 20% tiền nhà"
    assert terms_sync.change_text("TRUENEST_FEE_ON_RENT", False, True, "en") == "fee basis: commission → one month's rent"
    assert terms_sync.change_text("TRUENEST_FEE_SHORT_LEASE_MONTHS", 6, 4, "en") ==         "half fee for leases under 6 → 4 months"
    assert terms_sync.change_text("TRUENEST_FEE_ROUND_VND", 100_000, 50_000, "en") ==         "fee rounded to 100,000 ₫ → 50,000 ₫"
    assert terms_sync.change_text("TRUENEST_FEE_MAX_SHARE", 0.25, 0.20, "en") == "minimum fee at most 25% → 20% of rent"
    terms_sync.schedule({"TRUENEST_FEE_ON_RENT": True}, ADMIN)
    assert deal_source.fee_basis() == "commission"                       # the switch waits too
    h.clock.advance(7 * 86400 + 1)
    terms_sync.apply_due()
    assert deal_source.fee_basis() == "rent"


def test_formula_reads_the_three_levels():
    f = deal_source.rent_fee_vnd
    assert f(8 * M, 5, 0.25, 1 * M, 30 * M, short_months=4) == 2 * M               # 5 months is not short any more
    assert f(9_500_000, None, 0.25, 1 * M, 30 * M, round_vnd=50_000) == 2_350_000   # 2.375.000 -> 2.4tr passes 25%
    assert f(3 * M, None, 0.20, 1 * M, 30 * M, max_share=0.30) == 900_000           # floor min(1tr; 900k)


def test_deal_freezes_the_three_levels(h, rent):
    setting("TRUENEST_FEE_SHORT_LEASE_MONTHS", 4)
    setting("TRUENEST_FEE_ROUND_VND", 50_000)
    deal = _charged_deal(h, lease_months=5)
    assert (deal["fee_short_months"], deal["fee_round_vnd"], deal["fee_max_share"]) == (4, 50_000, 0.25)
    # FEEMONTH 13/12: 25% x 9.500.000 x 5/12 = 989.583 -> rounded down to 50.000: 950.000 (short_months unused now)
    assert deal["fee_vnd"] == 950_000
    setting("TRUENEST_FEE_SHORT_LEASE_MONTHS", 12)                     # later admin change: frozen numbers win
    db.update_deal(deal["id"], OWNER, OWNER, "web", lease_months=3)
    # FEEMONTH 13/12: 593.750 -> down to the frozen 50.000 step: 550.000 (the live 100.000 step would give 500.000)
    assert db.get_deal(deal["id"])["fee_vnd"] == 550_000
