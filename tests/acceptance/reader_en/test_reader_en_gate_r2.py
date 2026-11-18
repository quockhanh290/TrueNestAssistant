"""READER-EN gate round 2 guards (rule G1: written by the gate, do not edit, R21).

These pin behaviour that round 2 already has but no earlier test held: three
gate mutations of round 2 survived the round 0 and round 1 tests.
- N6: the maximum next to a floor is the HIGHEST non-floor amount (fix list
  round 1 item 1), not the lowest.
- N9: a range after an approximate word is not approximate (fix list round 1
  item 2: "a range is not approximate", like the tam rule of MATCHFIX B2).
- N12: the approximate word must sit right before the amount (item 2: "a single
  amount right after an approximate word"), not anywhere in the 24 characters.
"""
import pytest

from re_harness import Harness, req_budget, row_budget, same

TR = 1_000_000
BASE = "Khách {name} {phone}: looking for 2PN in Sơn Trà, {tail}"


def _text(i, tail):
    return BASE.format(name=f"Gate{i}", phone=f"0905 222 {400 + i:03d}", tail=tail)


@pytest.mark.parametrize("tail", ["around 10-12 million", "about 10 to 12 million a month"])
def test_a_range_after_an_approximate_word_is_not_approximate(monkeypatch, tmp_path, tail):
    h = Harness(monkeypatch, tmp_path)
    text = _text(len(tail), tail)
    req = h.web_requirements(text)
    assert same(req_budget(req), (10 * TR, 12 * TR)), (tail, req)
    assert not req.get("budget_approx"), (tail, "web", req)
    row = h.paste_client(text)
    assert row is not None
    assert same(row_budget(row), (10 * TR, 12 * TR)), (tail, row_budget(row))
    assert not row.get("budget_approx"), (tail, "bot", row.get("budget_approx"))


def test_approximate_word_away_from_the_amount_does_not_set_budget_approx(monkeypatch, tmp_path):
    """Cập nhật 17/11 theo V6.2 ca0ecf6f: "budget 10 million" (một số tròn, không từ trần) nay là
    khoảng (budget_approx True) dù có hay không chữ "about" ở xa. Ý gốc (chữ "about" ở xa không
    đổi cách đọc) giữ bằng ca có từ trần "up to": vẫn trần cứng, không approx."""
    h = Harness(monkeypatch, tmp_path)
    text = _text(3, "about 2 people, budget 10 million")
    req = h.web_requirements(text)
    assert same(req_budget(req), (None, 10 * TR)), req
    assert req.get("budget_approx") is True, req
    row = h.paste_client(text)
    assert row is not None and bool(row.get("budget_approx")) is True, row.get("budget_approx")
    capped = _text(5, "about 2 people, budget up to 10 million")
    req = h.web_requirements(capped)
    assert same(req_budget(req), (None, 10 * TR)), req
    assert not req.get("budget_approx"), req
    row = h.paste_client(capped)
    assert row is not None and not row.get("budget_approx"), row.get("budget_approx")


def test_floor_with_two_other_amounts_keeps_the_highest_as_maximum(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    text = _text(4, "from 8 million, ideally 10 million, max 12 million")
    req = h.web_requirements(text)
    assert same(req_budget(req), (8 * TR, 12 * TR)), req
    row = h.paste_client(text)
    assert row is not None
    assert same(row_budget(row), (8 * TR, 12 * TR)), row_budget(row)
