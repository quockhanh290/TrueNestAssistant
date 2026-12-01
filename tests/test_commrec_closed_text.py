"""COMMREC 29/11 (Khanh, item 4): after "closed" on a TrueNest viewing the bot says "để TrueNest tính phí" only when
a fee would really be charged (trial off and fee switch on); otherwise only "Ghi giao dịch luôn nhé?"."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent / "acceptance" / "deal30"))

from db import gate  # noqa: E402
from deal30_harness import OWNER, at, fee_on, h, set_clock, tick, truenest_renter, with_prefix  # noqa: E402,F401

FEE_WORDS = "để TrueNest tính phí"


def _closed_reply(h):
    lid = h.listing(building_name="Toà Chốt")
    tn = truenest_renter(h, [lid], viewing_at=at(10, 0))
    assert with_prefix(tick(h, at(12, 5)), "dol:"), "setup: no outcome question"
    set_clock(h, at(12, 7))
    after = h.tap(OWNER, f"dol:closed:{tn['viewing_id']}:0")
    text = " ".join(e.get("text") or "" for e in after)
    assert "Ghi giao dịch luôn" in text, text
    return text


def test_switch_off_default_no_fee_promise(h):
    assert FEE_WORDS not in _closed_reply(h)


def test_switch_on_keeps_the_fee_words(h):
    fee_on()
    assert FEE_WORDS in _closed_reply(h)


def test_trial_mode_no_fee_promise(h, monkeypatch):
    fee_on()
    monkeypatch.setattr(gate, "pilot_mode_status", lambda path=None: {"enabled": True})
    assert FEE_WORDS not in _closed_reply(h)


CONGRATS = "Chúc mừng"


def _tap_text(h, outcome):
    lid = h.listing(building_name="Toà " + outcome)
    tn = truenest_renter(h, [lid], viewing_at=at(10, 0))
    assert with_prefix(tick(h, at(12, 5)), "dol:"), "setup: no outcome question"
    set_clock(h, at(12, 7))
    after = h.tap(OWNER, f"dol:{outcome}:{tn['viewing_id']}:0")
    return " ".join(e.get("text") or "" for e in after)


def test_closed_congratulates_before_the_deal_prompt(h):
    text = _tap_text(h, "closed")
    assert CONGRATS in text and "chốt được căn này" in text, text
    assert text.index(CONGRATS) < text.index("Ghi giao dịch luôn"), text


def test_other_outcomes_do_not_congratulate(h):
    for outcome in ("closing", "considering", "dropped"):
        text = _tap_text(h, outcome)
        assert "đã ghi" in text and CONGRATS not in text, (outcome, text)
