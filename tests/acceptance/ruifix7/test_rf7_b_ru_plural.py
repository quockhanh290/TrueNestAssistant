"""RUIFIX7 B - Russian count words in renter texts (spec section B).

Measured 10/11 on 29a0a54: renter_text.offer_block_meta already picks объект/объекта/объектов (guard below stays
green); the renter bot notice "У вас {n} новых предложений жилья." is wrong for 1, 2-4, 21, 22 ... (red).
Checked through the real bot content builder feat_renter_outbox._content (what the renter receives).
"""
import json
import re

import pytest

from rf7_harness import ROOT, ru_form

COUNTS = (1, 2, 3, 4, 5, 11, 12, 14, 21, 22, 25, 101, 111)


def _notice(n, lang="ru"):
    from renter import feat_renter_outbox
    row = {"kind": "notice:proposals", "payload": json.dumps({"count": n})}
    request = {"id": "rr:rf7plural0001", "language": lang, "renter_telegram_id": 1}
    body, _markup = feat_renter_outbox._content(row, request)
    return body


@pytest.mark.parametrize("n", COUNTS)
def test_b_new_offers_notice_uses_the_right_russian_form(n):
    body = _notice(n)
    noun = ru_form(n, "предложение", "предложения", "предложений")
    adj = ru_form(n, "новое", "новых", "новых")
    assert re.search(r"(?<!\d)%d\s+%s\s+%s(?!\w)" % (n, adj, noun), body), (n, body)


@pytest.mark.parametrize("lang", ("en", "vi", "zh", "ko"))
def test_b_other_languages_still_carry_the_number(lang):
    assert "3" in _notice(3, lang)


@pytest.mark.parametrize("n", COUNTS)
def test_b_offer_block_meta_guard(n):
    from renter import renter_text
    text = renter_text.offer_block_meta(n, "ru", "10 млн")
    assert re.match(r"%d %s\b" % (n, ru_form(n, "объект", "объекта", "объектов")), text), text


def test_b_no_new_copy_of_the_russian_rule_in_renter_text():
    """One rule: the count rule is reused (post_template._ru_count_form or one shared helper), not pasted again.
    Baseline 29a0a54: renter_text.py holds one copy (inside offer_block_meta, kept because the file is add-only)."""
    src = (ROOT / "renter/renter_text.py").read_text(encoding="utf-8")
    assert len(re.findall(r"%\s*100", src)) <= 1, "a second Russian plural rule was pasted into renter_text.py"
