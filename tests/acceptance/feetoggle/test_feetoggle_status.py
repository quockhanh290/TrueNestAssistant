"""FEETOGGLE spec 1 + 3 (Q5): the two read functions, the fee sentence on plan cards and terms_payload.fee_status.

Run: python -m pytest tests/acceptance/feetoggle -q --timeout=120 -p no:cacheprovider
"""
import numbers as _num

from feetoggle_harness import (A, ADMIN, FEE_KEY, PLAN_FEE_HEAD, PLAN_PREMIUM, need, w)  # noqa: F401


def _rate_text():
    from db import broker_terms
    return broker_terms.numbers()["rate_text"]


# --- spec 1: fee_enforced / fee_started_at -----------------------------------------------------------------------

def test_fee_enforced_follows_only_the_switch(w):
    fee_enforced = need("db.deal_source", "fee_enforced")
    assert fee_enforced() is False, "default switch is off"
    w.fee(True)
    assert fee_enforced() is True
    w.setting("PILOT_MODE", True)
    assert fee_enforced() is True, "trial mode does not change the debt rules (spec 1: only the switch)"
    w.fee(False)
    assert fee_enforced() is False


def test_fee_started_at_is_the_newest_audit_row_that_turned_the_switch_on(w):
    fee_started_at = need("db.deal_source", "fee_started_at")
    assert fee_started_at() is None, "switch off -> None"
    w.fee(True)
    first = w.audit()[-1]["at"]
    got = fee_started_at()
    assert isinstance(got, _num.Real) and not isinstance(got, bool), got
    assert abs(float(got) - float(first)) < 1.0, (got, first)
    w.fee(False)
    assert fee_started_at() is None, "switch off -> None even with an old 'on' row"
    w.mp.setattr("time.time", lambda: float(first) + 5 * 86400)
    w.fee(True)
    second = w.audit()[-1]["at"]
    assert abs(float(fee_started_at()) - float(second)) < 1.0, "the NEWEST on-row, not the first"


def test_fee_started_at_is_none_when_the_switch_comes_from_env_only(w):
    fee_started_at = need("db.deal_source", "fee_started_at")
    w.mp.setenv(FEE_KEY, "1")
    from db import settings
    assert settings.get(FEE_KEY) is True, "setup: env switch on"
    assert fee_started_at() is None


# --- spec 3: plan_note_vi + terms_payload.fee_status --------------------------------------------------------------

def test_switch_off_plan_note_has_no_fee_promise_but_keeps_the_premium_sentence(w):
    from db import broker_terms
    note = broker_terms.plan_note_vi()
    assert PLAN_PREMIUM in note, note
    assert PLAN_FEE_HEAD not in note and _rate_text() not in note, \
        "switch off: no fee promise sentence on plan cards (C5): " + repr(note)


def test_switch_off_terms_payload_fee_status_not_charging(w):
    from db import broker_terms
    body = broker_terms.terms_payload(A)
    assert "fee_status" in body, "terms_payload has no fee_status (spec 3)"
    assert body["fee_status"] == {"charging": False, "since": None}, body["fee_status"]


def test_switch_on_plan_note_promises_the_fee_and_payload_says_charging_since_a_number(w):
    from db import broker_terms
    w.fee(True)
    note = broker_terms.plan_note_vi()
    assert PLAN_PREMIUM in note and PLAN_FEE_HEAD in note and _rate_text() in note, note
    body = broker_terms.terms_payload(A)
    assert "fee_status" in body, "terms_payload has no fee_status (spec 3)"
    st = body["fee_status"]
    assert st.get("charging") is True, st
    assert isinstance(st.get("since"), _num.Real) and not isinstance(st.get("since"), bool), st
    assert abs(float(st["since"]) - float(w.audit()[-1]["at"])) < 1.0, st


def test_trial_mode_with_switch_on_is_not_charging_and_hides_the_fee_sentence(w):
    from db import broker_terms
    w.fee(True)
    w.setting("PILOT_MODE", True)
    note = broker_terms.plan_note_vi()
    assert PLAN_FEE_HEAD not in note and PLAN_PREMIUM in note, note
    body = broker_terms.terms_payload(A)
    assert "fee_status" in body, "terms_payload has no fee_status (spec 3)"
    assert body["fee_status"].get("charging") is False, body["fee_status"]
