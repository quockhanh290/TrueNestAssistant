"""DEALMONTHS 12/12 (readiness N10): recording a deal in the bot asks the lease months, like the mini app form, so the
«lease under 6 months: half fee» rule reaches bot deals. Asked when the months move the fee: a TrueNest renter's deal
with the rent fee basis on (also during the free trial, where it sets the shadow fee). Own clients: unchanged."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))

import db  # noqa: E402
from db import gate  # noqa: E402
from deal30_harness import ADMIN, BANK, OWNER, fee_on, h, setting, truenest_renter  # noqa: E402,F401

M = 1_000_000


def _cbs(entries):
    out = []
    for e in entries:
        for row in getattr(e.get("markup"), "inline_keyboard", None) or []:
            out += [b.callback_data for b in row if getattr(b, "callback_data", None)]
    return out


def _texts(entries):
    return "\n".join(e.get("text") or "" for e in entries)


@pytest.fixture
def tn(h):
    setting("TRUENEST_FEE_ON_RENT", True)
    fee_on(rate=0.25)
    lid = h.listing(building_name="Toà Mới", price_vnd=9_500_000)
    renter = truenest_renter(h, [lid])
    h.ctx(OWNER).user_data["adding_deal"] = {"client_id": renter["client_id"], "listing_id": lid,
                                             "client_name": "Hoa Renter"}
    return renter


def _only_deal(renter):
    import sqlite3
    from contextlib import closing
    from core import config
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        ids = [r[0] for r in conn.execute("SELECT id FROM deals WHERE broker_id=? AND client_id=?",
                                          (OWNER, renter["client_id"]))]
    assert len(ids) <= 1, ids
    return db.get_deal(ids[0]) if ids else None


def test_amount_then_months_question_with_quick_picks_nothing_saved_yet(h, tn):
    out = h.text(OWNER, "15tr")
    text = _texts(out)
    assert "Thời hạn thuê bao nhiêu tháng" in text, text
    assert "Phí tính theo số tháng thuê: 6 tháng bằng nửa phí 12 tháng." in text, text   # FEEMONTH 13/12
    cbs = _cbs(out)
    for n in (3, 6, 12, 24):
        assert f"deal:lm:{n}" in cbs, cbs
    assert "deal:lm:skip" in cbs, cbs
    assert _only_deal(tn) is None


def test_short_lease_button_halves_the_fee(h, tn):
    h.text(OWNER, "15tr")
    out = h.tap(OWNER, "deal:lm:3")
    deal = _only_deal(tn)
    assert deal and deal["lease_months"] == 3 and deal["commission_vnd"] == 15 * M
    assert deal["fee_vnd"] == 500_000, deal                      # FEEMONTH: 25% x 9,5tr x 3/12 = 593.750 -> down 500.000
    assert "Đã lưu giao dịch" in _texts(out)
    assert "adding_deal" not in h.ctx(OWNER).user_data


def test_typed_months_and_bad_months(h, tn):
    h.text(OWNER, "15tr")
    bad = h.text(OWNER, "abc")
    assert "Thời hạn thuê từ 1 đến 60 tháng" in _texts(bad) and _only_deal(tn) is None
    h.text(OWNER, "4")
    deal = _only_deal(tn)
    assert deal["lease_months"] == 4 and deal["fee_vnd"] == 700_000      # FEEMONTH: 791.667 -> down 700.000


def test_long_lease_and_skip_pay_full_fee(h, tn):
    h.text(OWNER, "15tr")
    h.tap(OWNER, "deal:lm:skip")
    deal = _only_deal(tn)
    assert deal["lease_months"] is None and deal["fee_vnd"] == 2_300_000


def test_trial_still_records_months_fee_zero_no_payment_reminder(h, tn):
    assert gate.set_pilot_mode(ADMIN, True)["kind"] == "ok"
    asked = h.text(OWNER, "15tr")
    assert "deal:lm:3" in _cbs(asked)
    out = h.tap(OWNER, "deal:lm:3")
    deal = _only_deal(tn)
    assert deal["lease_months"] == 3 and deal["fee_vnd"] == 0 and deal["fee_shadow_vnd"] == 500_000
    assert BANK not in _texts(out), _texts(out)


def test_own_client_is_not_asked(h):
    setting("TRUENEST_FEE_ON_RENT", True)
    fee_on(rate=0.25)
    cid = db.create_client(OWNER, name="Khách Riêng", phone="0911222333", status="new")
    h.ctx(OWNER).user_data["adding_deal"] = {"client_id": cid, "listing_id": None, "client_name": "Khách Riêng"}
    out = h.text(OWNER, "15tr")
    assert "Đã lưu giao dịch" in _texts(out) and not any(c.startswith("deal:lm:") for c in _cbs(out))


def test_bad_amount_is_refused_before_the_months_question(h, tn):
    out = h.text(OWNER, "0")
    assert "Thời hạn thuê bao nhiêu" not in _texts(out)
    assert h.ctx(OWNER).user_data["adding_deal"].get("step") != "months"


def test_english_broker_sees_one_language(h, tn, monkeypatch):
    from broker_clients import deal_months_text as dm
    assert dm.QUESTION_EN_APPROVED is True                       # Khanh duyet nguyen van vi + en 12/12
    db.core.set_broker_ui_lang(OWNER, "en")

    def labels(out):
        return [b.text for e in out for row in (getattr(e.get("markup"), "inline_keyboard", None) or []) for b in row]
    out = h.text(OWNER, "15tr")
    assert dm.QUESTION_EN in _texts(out), _texts(out)
    assert "The fee follows the lease months: 6 months is half the 12-month fee." in _texts(out)   # FEEMONTH 13/12
    assert {"3 months", "6 months", "12 months", "24 months", "Skip", "❌ Cancel"} <= set(labels(out)), labels(out)
    assert "tháng" not in _texts(out)
    bad = h.text(OWNER, "abc")
    assert "Lease term must be 1 to 60 months" in _texts(bad)
    h.ctx(OWNER).user_data["adding_deal"].pop("step", None)
    monkeypatch.setattr(dm, "QUESTION_EN_APPROVED", False)      # flag off: the whole step falls back to Vietnamese
    out = h.text(OWNER, "15tr")
    assert dm.QUESTION in _texts(out) and "3 tháng" in labels(out) and "3 months" not in labels(out)


def test_vietnamese_broker_unchanged(h, tn):
    from broker_clients import deal_months_text as dm
    out = h.text(OWNER, "15tr")
    assert dm.QUESTION in _texts(out) and dm.QUESTION_EN not in _texts(out)
