"""FEETOGGLE spec 4 (Q4 notice when switched on), the switch across two processes, audit + admin rights,
and the approved copy C2/C3/C4 (docs/research/fee-toggle-copy-2026-12-04.md, verbatim after filling the blanks).
"""
import json

import pytest

from feetoggle_harness import (A, ADMIN, B, C, C2_OFF_EN, C2_OFF_VI, C2_ON_EN_HEAD, C2_ON_VI_HEAD, C3_BUTTON_VI,
                               C3_VI, C4_ASK_OFF, C4_ASK_ON_HEAD, C4_ASK_ON_TAIL, C4_FEE_HELP, C4_PILOT_HELP,
                               FEE_KEY, markup_buttons, need, static, vn_date, w)  # noqa: F401

CHILD_FEE_ENFORCED = ("from db import deal_source\n"
                      "print(deal_source.fee_enforced())")


# --- two processes (bot + webapp on one DB file) ------------------------------------------------------------------

def _past_cache(w):
    from db import settings
    import time as _t
    real = _t.monotonic
    w.mp.setattr(settings, "_clock", lambda: real() + float(settings.CACHE_SECONDS) + 1.0)


def test_switch_set_by_another_process_is_read_after_the_cache_window(w):
    """Khoá hành vi có sẵn (ADMINCFG): settings.get sees the other process's write once the cache expires."""
    from db import settings
    assert settings.get(FEE_KEY) is False          # primes this process's cache
    out = w.child("from core import config\nfrom db import settings\n"
                  "print(settings.set('TRUENEST_FEE_ENABLED', True, config.ADMIN_TELEGRAM_ID, source='bot')"
                  "['changed'])")
    assert out == "True", out
    _past_cache(w)
    assert settings.get(FEE_KEY) is True


def test_fee_enforced_sees_another_process_write_after_the_cache_window(w):
    fee_enforced = need("db.deal_source", "fee_enforced")
    from db import settings
    assert fee_enforced() is False
    w.child("from core import config\nfrom db import settings\n"
            "settings.set('TRUENEST_FEE_ENABLED', True, config.ADMIN_TELEGRAM_ID, source='bot')\nprint('ok')")
    _past_cache(w)
    assert fee_enforced() is True
    settings.set(FEE_KEY, False, ADMIN)
    assert w.child(CHILD_FEE_ENFORCED) == "False", "the other process reads this process's write"


# --- audit + rights (khoá hành vi có sẵn) -------------------------------------------------------------------------

def test_admin_on_then_off_writes_two_audit_rows(w):
    w.fee(True)
    w.fee(False)
    got = [(r["actor_id"], json.loads(r["old_value"]), json.loads(r["new_value"])) for r in w.audit()]
    assert got == [(ADMIN, False, True), (ADMIN, True, False)], got


def test_non_admin_cannot_switch_and_nothing_is_written(w):
    from db import settings
    with pytest.raises(settings.SettingError) as err:
        settings.set(FEE_KEY, True, A)
    assert err.value.code == "not_admin"
    assert w.audit() == [] and settings.get(FEE_KEY) is False


def test_admin_api_put_from_a_non_admin_is_403(w):
    from webapp import api_admin
    body, status = api_admin.put_setting_api(A, {"key": FEE_KEY, "value": True})
    assert status == 403, (status, body)
    assert w.audit() == [] and w.outbox() == []


# --- Q4: one notice per agreed broker when the switch goes off -> on ----------------------------------------------

def _fee_on_rows(w):
    return [r for r in w.outbox() if str(r["id"]).startswith("fee-on:")]


def test_switching_on_queues_one_notice_per_agreed_broker_with_the_rate_and_a_button(w):
    w.setting("TRUENEST_FEE_RATE", 0.25)
    assert w.outbox() == [], "setup: changing the rate sends nothing"
    w.fee(True)
    notes = w.outbox()
    assert len(notes) == 2, "one broker_text per DISTINCT broker in broker_terms_acceptance (A twice, B; not C): %r" \
        % [(n["id"], n["payload"].get("broker_id")) for n in notes]
    assert sorted(n["payload"].get("broker_id") for n in notes) == sorted([A, B])
    assert len(_fee_on_rows(w)) == 2, "ids fee-on:{at}:{broker_id} (spec 4)"
    for n in notes:
        p = n["payload"]
        assert "25" in (p.get("text") or ""), "the notice names the rate set now (25%%): %r" % p.get("text")
        assert isinstance(p.get("reply_markup"), dict), p
        urls = [u for _, _, u in markup_buttons(p["reply_markup"])]
        assert any("/v3/terms" in u for u in urls), urls


def test_switching_on_when_already_on_or_switching_off_sends_nothing(w):
    w.fee(True)
    first = len(w.outbox())
    assert first == 2, "premise: the off->on notice (see the test above)"
    w.setting(FEE_KEY, True)                  # on -> on: no change, no notice
    assert len(w.outbox()) == first
    w.fee(False)                              # on -> off: Khanh chose to notify only when switching on
    assert len(w.outbox()) == first


def test_reset_to_default_off_sends_nothing(w):
    from db import settings
    w.fee(True)
    first = len(w.outbox())
    settings.reset(FEE_KEY, ADMIN)
    assert settings.get(FEE_KEY) is False and len(w.outbox()) == first


def test_non_agreed_broker_gets_no_notice(w):
    w.fee(True)
    assert len(w.outbox()) == 2, "premise: the off->on notices exist"
    assert C not in [n["payload"].get("broker_id") for n in w.outbox()]
    assert ADMIN not in [n["payload"].get("broker_id") for n in w.outbox()]


# --- approved copy, verbatim ---------------------------------------------------------------------------------------

def test_c3_notice_text_and_button_are_verbatim(w):
    from db import broker_terms
    from db.brokers import broker_pronoun
    w.fee(True)
    at = w.audit()[-1]["at"]
    rate = broker_terms.numbers()["rate_text"]
    window = broker_terms.numbers()["window_days"]
    by = {n["payload"].get("broker_id"): n["payload"] for n in w.outbox()}
    assert set(by) == {A, B}, by
    for bid, p in by.items():
        want = C3_VI.format(date=vn_date(at), rate=rate, window=window, pn=broker_pronoun(bid))
        assert p.get("text") == want, "C3 vi for %s:\n got %r\nwant %r" % (bid, p.get("text"), want)
        assert p.get("parse_mode") is None
        buttons = markup_buttons(p.get("reply_markup"))
        assert len(buttons) == 1 and buttons[0][0] == C3_BUTTON_VI and "/v3/terms" in buttons[0][2], buttons
    assert "chị" in by[A]["text"] and " anh " in by[B]["text"], "pronoun per broker"


def test_c3_fee_on_text_function_fills_the_blanks(w):
    fee_on_text = need("db.broker_terms", "fee_on_text")
    from db import broker_terms
    w.setting("TRUENEST_FEE_RATE", 0.25)
    at = 1_796_000_000.0
    want = C3_VI.format(date=vn_date(at), rate=broker_terms.numbers()["rate_text"], window=90, pn="chị")
    assert broker_terms.numbers()["rate_text"] == "25%"
    assert fee_on_text(A, at) == want


def test_c4_admin_help_lines_are_verbatim(w):
    from db import settings
    assert settings.REGISTRY[FEE_KEY].help_vi == C4_FEE_HELP
    assert settings.REGISTRY["PILOT_MODE"].help_vi == C4_PILOT_HELP


def test_c4_admin_confirm_questions_are_in_pages_admin3_source():
    """KIỂM NGUỒN: the on/off questions for TRUENEST_FEE_ENABLED sit in pages-admin3.js ({rate} filled by the page)."""
    src = static("pages-admin3.js")
    assert C4_ASK_OFF in src
    assert C4_ASK_ON_HEAD in src and C4_ASK_ON_TAIL in src
    assert src.index(C4_ASK_ON_HEAD) < src.index(C4_ASK_ON_TAIL)


def test_c2_status_line_vi_and_en_are_in_the_page_sources():
    """KIỂM NGUỒN only, no page structure (the legal branch is rebuilding pages-terms.js): the C2 strings exist;
    {date} may be joined either way, so only the text before it is matched."""
    terms = static("pages-terms.js")
    assert C2_OFF_VI in terms and C2_ON_VI_HEAD in terms
    en = static("i18n-en.js")
    assert C2_OFF_EN in en and C2_ON_EN_HEAD in en
