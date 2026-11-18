"""READER-EN gate round 1 tests (NEW, rule G1: each one reproduces a product bug
of the round 1 code on main 03ef898 plus the lane).

Spec: _spec_reader_en.md 3.2 (floor words alone = minimum, upper bound words =
maximum, approximate words) and 6 Q3 / Q5 (coordinator default kept by the owner
23/10: "around / about X" sets budget_approx like "tam / khoang").
Fix list: _gate_reader_en_round1.md at the worktree root.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail anything in this folder; make the tests pass in product code.

Every text is written for these tests; none is copied from a real post, and
every phone number is a made-up 0905 111 xxx test number.
"""
import pytest

from broker_clients import client_request
from re_harness import Harness, req_budget, row_budget, same


TR = 1_000_000
BASE = "Khách {name} {phone}: looking for 2PN in Sơn Trà, {tail}"

# Item 1: a floor word on one amount and an upper bound word on another amount
# keep BOTH ends. Round 1 drops the maximum (renter reader on main kept it).
FLOOR_AND_CAP = [
    ("from_then_max", "budget from 10 million, max 15 million", (10 * TR, 15 * TR)),
    ("at_least_no_more", "at least 10 million and no more than 15 million", (10 * TR, 15 * TR)),
    ("under_then_from", "under 15 million, from 10 million", (10 * TR, 15 * TR)),
    ("min_up_to_usd", "minimum $400, up to $600 a month", (400 * 26_000, 600 * 26_000)),
]

# Item 1b: a floor amount ABOVE the other amount is not a minimum of the same
# budget (two flats with two prices): never store a minimum above the maximum,
# and never drop the only cap. The renter reader on main keeps the highest
# amount as the maximum (spec 1.4); keep that reading.
FLOOR_ABOVE_CAP = [
    ("two_flats", "2br for 15 million, 3br from 20 million", (None, 20 * TR)),
]

# Item 1c: "no more than / not more than X" is an upper bound word (spec 3.2),
# never a floor. Round 1 reads it as a minimum (the floor pattern "more than"
# matches inside "no more than").
NO_MORE_THAN = [
    ("no_more_than", "budget no more than 15 million", (None, 15 * TR)),
    ("not_more_than", "not more than 9 million per month", (None, 9 * TR)),
]

# Item 2: approximate words set budget_approx (Q5), like "tầm / khoảng".
APPROX = [
    ("around", "around 15 million a month", 15 * TR),
    ("about_usd", "about $600 a month", 600 * 26_000),
    ("approximately", "budget approximately 12 million", 12 * TR),
    ("roughly", "roughly 9 million per month", 9 * TR),
]
# ... and an exact or upper bound amount does not.
NOT_APPROX = [
    ("up_to", "up to 15 million a month", 15 * TR),
    ("bare", "budget 12 million", 12 * TR),
    ("max_usd", "max 700 USD", 700 * 26_000),
]


def _text(i, tail):
    return BASE.format(name=f"Gate{i}", phone=f"0905 111 {300 + i:03d}", tail=tail)


@pytest.mark.parametrize("case_id,tail,expected", FLOOR_AND_CAP + FLOOR_ABOVE_CAP + NO_MORE_THAN,
                         ids=[c[0] for c in FLOOR_AND_CAP + FLOOR_ABOVE_CAP + NO_MORE_THAN])
def test_floor_word_and_cap_word_keep_both_ends_on_bot_web_and_renter(
        monkeypatch, tmp_path, case_id, tail, expected):
    h = Harness(monkeypatch, tmp_path)
    text = _text(len(case_id), tail)
    row = h.paste_client(text)
    assert row is not None
    bot = row_budget(row)
    web = req_budget(h.web_requirements(text))
    renter = req_budget(client_request.parse_client_request(text))
    assert same(bot, expected), (case_id, bot, expected)
    assert same(web, expected), (case_id, web, expected)
    assert same(renter, expected), (case_id, renter, expected)


@pytest.mark.parametrize("case_id,tail,maximum", APPROX, ids=[c[0] for c in APPROX])
def test_english_approximate_word_sets_budget_approx_on_bot_and_web(
        monkeypatch, tmp_path, case_id, tail, maximum):
    h = Harness(monkeypatch, tmp_path)
    text = _text(len(case_id) + 20, tail)
    req = h.web_requirements(text)
    assert same(req_budget(req), (None, maximum)), (case_id, req)
    assert req.get("budget_approx") is True, (case_id, "web", req)
    row = h.paste_client(text)
    assert row is not None
    assert same(row_budget(row), (None, maximum)), (case_id, row_budget(row))
    assert row.get("budget_approx") is True, (case_id, "bot", row.get("budget_approx"))


@pytest.mark.parametrize("case_id,tail,maximum", NOT_APPROX, ids=[c[0] for c in NOT_APPROX])
def test_exact_or_capped_english_amount_is_not_approximate(
        monkeypatch, tmp_path, case_id, tail, maximum):
    # Guard (R17 pair of the test above): passes on round 1 already.
    # Cập nhật 17/11 theo V6.2 ca0ecf6f: một số tròn không có từ trần ("budget 12 million")
    # nay là "khoảng" (budget_approx True); chỉ từ trần (up to / max) giữ trần cứng.
    want_approx = case_id == "bare"
    h = Harness(monkeypatch, tmp_path)
    text = _text(len(case_id) + 40, tail)
    req = h.web_requirements(text)
    assert same(req_budget(req), (None, maximum)), (case_id, req)
    assert bool(req.get("budget_approx")) is want_approx, (case_id, req)
    row = h.paste_client(text)
    assert bool(row.get("budget_approx")) is want_approx, (case_id, row.get("budget_approx"))


def test_parse_query_without_the_flag_reads_no_english_budget():
    # Guard, spec 3.1 and 8 (Q4): the listing search keeps the old reading.
    # Passes on round 1; a default of True (gate mutation G-M1) turns it red.
    from intake import parser as listing_parser
    for text in ("budget 15 million", "around $600 a month", "between 10 and 12 million",
                 "from 10 million, max 15 million"):
        q = listing_parser.parse_query(text)
        assert q.get("min_price") is None and q.get("max_price") is None, (text, q)
        assert not q.get("budget_approx"), (text, q)
    assert listing_parser.parse_query("dưới 15tr").get("max_price") == 15 * TR


def test_usd_range_and_usd_word_read_the_rate_at_call_time(monkeypatch):
    # Guard, spec 3.4 (gate mutation G-M2: the "$A-B" and "A-B usd" ranges keep
    # an import-time copy of the rate while "$500" reads config). Passes on round 1.
    from core import config
    monkeypatch.setattr(config, "USD_TO_VND", 20_000)
    for tail, expected in (("budget $500-700", (500 * 20_000, 700 * 20_000)),
                           ("budget 500-700 usd", (500 * 20_000, 700 * 20_000)),
                           ("max 700 USD", (None, 700 * 20_000))):
        text = _text(55, tail)
        assert same(req_budget(client_request.parse_client_request(text)), expected), tail
        from intake import parser as listing_parser
        assert same(req_budget(listing_parser.parse_query(text, read_budget=True)), expected), tail


def test_bot_extra_requirement_step_reads_an_english_budget(monkeypatch, tmp_path):
    # Guard, spec 3.1 (the extra requirement step after saving a pasted client,
    # feat_clients._handle_extra_req; gate mutation G-M5 drops its flag and no
    # round 0 test turned red). Passes on round 1.
    h = Harness(monkeypatch, tmp_path)
    row = h.paste_client(_text(66, "no budget given yet"))
    assert row is not None and row_budget(row) == (None, None), row_budget(row)
    h.text(7501, "budget up to 12 million, needs a balcony")
    import db
    assert same(row_budget(db.get_client(row["id"])), (None, 12 * TR)), row_budget(db.get_client(row["id"]))


def test_bot_confirm_screen_shows_vnd_for_a_usd_budget(monkeypatch, tmp_path):
    # Guard, spec 3.4: the broker sees the VND figure before saving (passes on
    # round 1).
    h = Harness(monkeypatch, tmp_path)
    h.tap(7501, "clients:new")
    h.tap(7501, "clients:addmode:paste")
    sent = h.texts(h.text(7501, _text(77, "budget $500/month")))
    assert "Ngân sách" in sent
    assert "13" in sent.split("Ngân sách", 1)[1].split("\n", 1)[0], sent
    assert "$" not in sent.split("Ngân sách", 1)[1].split("\n", 1)[0], sent
