"""FEEONLYRENT 12/12 (Khanh): the referral fee is ALWAYS on one month of rent. The commission basis and its admin
switch TRUENEST_FEE_ON_RENT are gone; the default rate is 25%; the fee never passes max_share x rent, whatever the rate.
Deals recorded earlier keep the basis stored on them."""
import pathlib
import sqlite3
import sys
from contextlib import closing

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import db  # noqa: E402
from core import config  # noqa: E402
from db import deal_source, gate, settings, terms_sync  # noqa: E402
from deal30_harness import ADMIN, COMMISSION, OWNER, fee_on, h, record, setting, truenest_renter  # noqa: E402,F401

M = 1_000_000


# --- 1. the 30% hole: the fee never passes max_share x rent ----------------------------------------------------------

def test_rate_above_max_share_is_held_at_max_share():
    f = deal_source.rent_fee_vnd
    assert f(20 * M, None, 0.30, 1 * M, 30 * M) == 5 * M               # was 6.000.000 = 30% of the rent
    assert f(20 * M, 12, 0.30, 1 * M, 30 * M) == 5 * M
    assert f(20 * M, 3, 0.30, 1 * M, 30 * M) == 2_500_000              # half of the held fee
    assert f(20 * M, None, 0.50, 1 * M, 0) == 5 * M                    # no cap: still 25%
    assert f(9_500_000, None, 0.30, 1 * M, 30 * M) == 2_300_000        # 2.375.000 held, 2,4tr would pass 25% -> down
    assert f(20 * M, None, 0.30, 1 * M, 30 * M, max_share=0.20) == 4 * M


@pytest.mark.parametrize("rate", [0.05, 0.10, 0.2, 0.25, 0.26, 0.3, 0.33, 0.4, 0.5])
@pytest.mark.parametrize("share", [0.05, 0.2, 0.25, 0.3, 1.0])
@pytest.mark.parametrize("round_vnd", [1_000, 50_000, 100_000, 1_000_000])
def test_fee_is_never_above_max_share_of_rent(rate, share, round_vnd):
    rents = [1, 999, 150_000, 999_999, 1 * M, 3 * M, 3_333_333, 7_500_000, 9_500_000, 12_345_678, 20 * M, 200 * M]
    for rent in rents:
        for lease in (None, 1, 5, 6, 12):
            for floor in (0, 1 * M, 5 * M):
                for cap in (0, 30 * M):
                    fee = deal_source.rent_fee_vnd(rent, lease, rate, floor, cap, short_months=6,
                                                   round_vnd=round_vnd, max_share=share)
                    assert 0 <= fee <= share * rent, (rent, lease, rate, floor, cap, round_vnd, share, fee)


def test_charged_deal_at_30_percent_owes_25_percent_of_rent(h):
    lid = h.listing(building_name="Toà Ba Mươi", price_vnd=20 * M)
    tn = truenest_renter(h, [lid])
    fee_on(rate=0.30)
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    assert deal["fee_basis"] == "rent" and deal["fee_base_vnd"] == 20 * M
    assert deal["fee_rate"] == 0.30 and deal["fee_vnd"] == 5 * M
    db.update_deal(deal["id"], OWNER, OWNER, "web", lease_months=12)     # recompute keeps the hold
    assert db.get_deal(deal["id"])["fee_vnd"] == 5 * M


# --- 2. no switch, rent only, default 25% ---------------------------------------------------------------------------

def test_switch_is_gone_and_rate_default_is_25_percent(h):
    assert "TRUENEST_FEE_ON_RENT" not in settings.REGISTRY and "TRUENEST_FEE_ON_RENT" not in settings.MENU_OF
    assert "TRUENEST_FEE_ON_RENT" not in terms_sync.KEYS
    assert settings.REGISTRY["TRUENEST_FEE_RATE"].default == 0.25 == config.PLATFORM_FEE_RATE
    assert "hoa hồng" not in settings.REGISTRY["TRUENEST_FEE_RATE"].help_vi
    assert "một tháng tiền nhà" in settings.REGISTRY["TRUENEST_FEE_RATE"].help_vi
    assert deal_source.fee_basis() == "rent"
    with pytest.raises(settings.SettingError):
        settings.get("TRUENEST_FEE_ON_RENT")
    with pytest.raises(settings.SettingError):
        settings.set("TRUENEST_FEE_ON_RENT", False, ADMIN)


def test_left_behind_row_and_env_of_the_old_switch_are_ignored(h, monkeypatch):
    monkeypatch.setenv("TRUENEST_FEE_ON_RENT", "0")
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        settings._ensure_tables(conn)
        conn.execute("INSERT OR REPLACE INTO settings (key, value, updated_at, updated_by) VALUES (?,?,?,?)",
                     ("TRUENEST_FEE_ON_RENT", "false", 1.0, ADMIN))
        conn.commit()
    settings._invalidate(None)
    assert all(item["key"] != "TRUENEST_FEE_ON_RENT" for item in settings.describe())
    from db import broker_terms, landing_public
    assert "on_rent" not in broker_terms.numbers() and "fee_on_rent" not in landing_public.public_numbers()
    lid = h.listing(building_name="Toà Hàng Cũ", price_vnd=8 * M)
    tn = truenest_renter(h, [lid])
    fee_on(rate=0.25)
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    assert deal["fee_basis"] == "rent" and deal["fee_vnd"] == 2 * M


def test_older_pending_version_carrying_the_switch_is_read_without_it(h):
    import json
    terms_sync.schedule({"TRUENEST_FEE_CAP_VND": 20 * M}, ADMIN)
    pend = terms_sync.pending()
    values = dict(pend["values"], TRUENEST_FEE_ON_RENT=True)
    changes = dict(pend["changes"], TRUENEST_FEE_ON_RENT=[False, True])
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE fee_terms_versions SET values_json=?, changes_json=? WHERE version=?",
                     (json.dumps(values), json.dumps(changes), pend["version"]))
        conn.commit()
    pend = terms_sync.pending()
    assert terms_sync.changes_text(pend["changes"]) == "phí tối đa 30.000.000 ₫ → 20.000.000 ₫"
    assert terms_sync.changes_text(pend["changes"], "en") == "maximum fee 30,000,000 ₫ → 20,000,000 ₫"
    out = terms_sync.schedule({"TRUENEST_FEE_FLOOR_VND": 2 * M}, ADMIN)    # a second save on top of it
    assert "TRUENEST_FEE_ON_RENT" not in out["values"] and "TRUENEST_FEE_ON_RENT" not in out["changes"]
    h.clock.advance(7 * 86400 + 1)
    terms_sync.apply_due()
    assert settings.get("TRUENEST_FEE_CAP_VND") == 20 * M and settings.get("TRUENEST_FEE_FLOOR_VND") == 2 * M
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        assert conn.execute("SELECT COUNT(*) FROM settings WHERE key='TRUENEST_FEE_ON_RENT'").fetchone()[0] == 0


# --- 3. trial mode: the shadow fee is on rent -----------------------------------------------------------------------

def test_pilot_shadow_is_on_rent_and_held_at_max_share(h):
    lid = h.listing(building_name="Toà Bóng", price_vnd=20 * M)
    tn = truenest_renter(h, [lid])
    setting("TRUENEST_FEE_RATE", 0.30)
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    assert deal["fee_reason"] == "pilot" and deal["fee_vnd"] == 0 and deal["fee_shadow_vnd"] == 5 * M
    db.update_deal(deal["id"], OWNER, OWNER, "web", commission_vnd=COMMISSION * 3)
    assert db.get_deal(deal["id"])["fee_shadow_vnd"] == 5 * M              # the commission moves nothing
    assert deal_source.shadow_fee_vnd(8 * M) == 2 * M and deal_source.shadow_fee_vnd(0) == 0


def test_backfill_fills_the_shadow_from_rent_not_commission(h):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "backfill_fee_shadow", pathlib.Path(__file__).resolve().parent.parent / "scripts" / "ops" / "backfill_fee_shadow.py")
    backfill_fee_shadow = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(backfill_fee_shadow)
    setting("TRUENEST_FEE_RATE", 0.25)
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    tn = truenest_renter(h, [h.listing(building_name="Toà Thiếu Giá")])
    _r, deal = record(h, client_id=tn["client_id"])                         # no home, no rent: shadow 0
    assert deal["fee_shadow_vnd"] == 0
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE deals SET rent_price_vnd=? WHERE id=?", (8 * M, deal["id"]))
        conn.commit()
    assert backfill_fee_shadow.backfill(apply=False) == (1, 2 * M)
    assert db.get_deal(deal["id"])["fee_shadow_vnd"] == 0                   # dry run writes nothing
    assert backfill_fee_shadow.backfill(apply=True) == (1, 2 * M)
    assert db.get_deal(deal["id"])["fee_shadow_vnd"] == 2 * M
    assert backfill_fee_shadow.backfill(apply=True) == (0, 0)


# --- 4. a deal recorded on the old commission basis keeps it ------------------------------------------------------

def _as_old_commission_deal(deal_id, reason="charged", rate=0.30, shadow=0):
    fee = round(COMMISSION * rate) if reason == "charged" else 0
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE deals SET fee_basis='commission', fee_reason=?, fee_rate=?, fee_vnd=?, fee_shadow_vnd=?,"
                     " fee_base_vnd=NULL, fee_base_source=NULL, fee_floor_vnd=NULL, fee_cap_vnd=NULL,"
                     " fee_short_months=NULL, fee_round_vnd=NULL, fee_max_share=NULL WHERE id=?",
                     (reason, rate if reason == "charged" else 0.0, fee, shadow, deal_id))
        conn.commit()
    return db.get_deal(deal_id)


def test_old_commission_deal_is_read_on_its_own_basis(h):
    from account.feat_payment import payment_instructions_text
    lid = h.listing(building_name="Toà Hoa Hồng", price_vnd=20 * M)
    tn = truenest_renter(h, [lid])
    fee_on(rate=0.25)
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    old = _as_old_commission_deal(deal["id"])
    assert deal_source.deal_fee_vnd(old) == 3 * M
    assert "(30% hoa hồng)" in payment_instructions_text(old)
    db.update_deal(deal["id"], OWNER, OWNER, "web", commission_vnd=COMMISSION * 2)
    assert db.get_deal(deal["id"])["fee_vnd"] == 6 * M                    # the stored 30% x the new commission
    assert db.get_deal(deal["id"])["fee_basis"] == "commission"


def test_old_commission_trial_deal_keeps_its_shadow(h):
    lid = h.listing(building_name="Toà Thử Cũ", price_vnd=20 * M)
    tn = truenest_renter(h, [lid])
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    _r, deal = record(h, client_id=tn["client_id"], listing_id=lid)
    _as_old_commission_deal(deal["id"], reason="pilot", shadow=3 * M)
    db.update_deal(deal["id"], OWNER, OWNER, "web", commission_vnd=COMMISSION * 2)
    assert db.get_deal(deal["id"])["fee_shadow_vnd"] == 3 * M


# --- 5. the texts: only the approved rent wording, no switch ---------------------------------------------------------

def test_no_commission_fee_wording_left_in_the_switchable_places(h):
    from db import broker_terms
    from core.hints import get_hint_text
    fee_on(rate=0.25)
    text = "\n".join(c["text"] for a in broker_terms.articles(lang="vi") for c in a["clauses"])
    assert "phí bằng 25% một tháng tiền nhà niêm yết" in text and "phí bằng 25% hoa hồng" not in text
    en = "\n".join(c["text"] for a in broker_terms.articles(lang="en") for c in a["clauses"])
    assert "a fee equal to 25% of one month's rent." in en and "of the commission you receive" not in en
    assert "(25% một tháng tiền nhà)" in broker_terms.plan_note_vi()
    assert "có phí 25% một tháng tiền nhà" in get_hint_text("deals", pronoun="bạn")
    root = pathlib.Path(__file__).resolve().parent.parent
    for rel in ("landing/src/strings.json", "landing/build.py", "landing/lib/logic.mjs", "landing/src/numbers.json",
                "webapp/static/v3/pages-terms.js", "webapp/static/v3/pages-admin3.js",
                "webapp/static/v3/pages-forms-more.js"):
        src = (root / rel).read_text(encoding="utf-8")
        assert "fee_on_rent" not in src and "fee_off_rent" not in src and "on_rent" not in src, rel
        assert "TRUENEST_FEE_ON_RENT" not in src and "tosRent" not in src, rel
