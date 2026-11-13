"""READER-EN acceptance, part B: a USD budget ("$500", "500 usd", "500$",
"under $600", "max 700 USD", "$400-600") is converted to VND at ONE fixed rate
read from config at call time, on the bot paste and in the renter reader
(gate round 0, rules G1/G9).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail these
tests. Make them pass by changing product code only. If a test looks wrong,
stop and report file:line and the reason.

OWNER DECISION Q1 (23/10/2026, spec section 6): convert USD to VND at one
fixed rate config.USD_TO_VND = 26,000 and store VND ("$500/month" ->
13,000,000). The tests read the shipped config value; only the two call-time checks
switch it to 20,000 through monkeypatch.
Measured 23/10 on 0f503be: three different
hard-coded rates exist today, parser.py:92 (25,000, listing price),
normalize.py:29 (25,500) and client_request.py:12 (26,000, renter reader);
the broker reader reads no USD at all (parser.py:792-804). Of the 979 leads,
59 carry a USD amount and 58 of them get no budget today.

Rule R17: must-read and must-stay-empty texts are paired.
"""
import pytest

from core import config
from re_harness import Harness, row_budget, same


RATE = 26_000
BASE = "Khách {name} {phone}: looking for 2PN in Sơn Trà, {tail}"

# (id, must-read tail, expected (min, max) in USD), must-stay-empty tail
PAIRS = [
    (("dollar_before", "budget $500", (None, 500)), "$40 per night for the first week"),
    (("usd_after", "500 usd", (None, 500)), "taxi 5 usd from the airport"),
    (("dollar_after", "500$ per month", (None, 500)), "30$ a night"),
    (("under_dollar", "under $600", (None, 600)), "2 people, 1 cat"),
    (("max_usd", "max 700 USD", (None, 700)), "max 2 motorbikes"),
    (("dollar_range", "$400-600", (400, 600)), "4-6 months"),
]
IDS = [p[0][0] for p in PAIRS]


@pytest.fixture
def h(monkeypatch, tmp_path):
    # config.USD_TO_VND is the one rate (spec section 3.4); absent at 0f503be.
    return Harness(monkeypatch, tmp_path)


def _vnd(pair_usd, rate=RATE):
    return tuple(None if x is None else x * rate for x in pair_usd)


def test_owner_rate_is_26000_and_500_dollars_a_month_is_13_million(h):
    """Owner Q1: the shipped rate is 26,000 and the bot and the web store
    "$500/month" as 13,000,000."""
    assert getattr(config, "USD_TO_VND", None) == RATE, getattr(config, "USD_TO_VND", None)
    bot = h.paste_client(BASE.format(name="Ida", phone="0905111321", tail="budget $500/month"))
    assert bot is not None
    assert same(row_budget(bot), (None, 13_000_000)), row_budget(bot)
    web = h.web_requirements(BASE.format(name="Jan", phone="0905111322", tail="budget $500/month"))
    assert web.get("max_price") == pytest.approx(13_000_000), web


@pytest.mark.parametrize("pair", PAIRS, ids=IDS)
def test_bot_paste_converts_usd_and_ignores_non_monthly_amounts(h, pair):
    (_id, tail, usd), empty_tail = pair
    saved = h.paste_client(BASE.format(name="Kim", phone="0905111301", tail=tail))
    assert saved is not None, "paste flow saved nothing"
    assert same(row_budget(saved), _vnd(usd)), (tail, row_budget(saved), _vnd(usd))
    other = h.paste_client(BASE.format(name="Lee", phone="0905111302", tail=empty_tail))
    assert other is not None
    assert row_budget(other) == (None, None), (empty_tail, row_budget(other))


def test_usd_rate_is_read_from_config_at_call_time(h, monkeypatch):
    """No rate copied into a module constant at import: changing
    config.USD_TO_VND changes the next reading on the bot and the web."""
    first = h.paste_client(BASE.format(name="May", phone="0905111311", tail="budget $500"))
    assert same(row_budget(first), (None, 500 * RATE)), row_budget(first)
    monkeypatch.setattr(config, "USD_TO_VND", 20_000, raising=False)
    second = h.paste_client(BASE.format(name="Ned", phone="0905111312", tail="budget $500"))
    assert same(row_budget(second), (None, 500 * 20_000)), row_budget(second)
    web = h.web_requirements(BASE.format(name="Ola", phone="0905111313", tail="budget $500"))
    assert web.get("max_price") == pytest.approx(500 * 20_000), web


def test_renter_reader_uses_the_same_rate(h, monkeypatch):
    """client_request.py:12 USD_TO_VND = 26,000 today; the renter reader must
    use the one config rate (read at call time) so a tenant and a broker read
    the same VND."""
    from broker_clients import client_request
    monkeypatch.setattr(config, "USD_TO_VND", 20_000, raising=False)
    assert client_request.parse_client_request(
        "Looking for 2PN in Son Tra, budget $500").get("max_price") == pytest.approx(500 * 20_000)
    monkeypatch.setattr(config, "USD_TO_VND", RATE, raising=False)
    got = client_request.parse_client_request("Looking for 2PN in Son Tra, budget $500")
    # client_request.py:837-838 max_price
    assert got.get("max_price") == pytest.approx(500 * RATE), got
    assert "max_price" not in client_request.parse_client_request(
        "Looking for 2PN in Son Tra, $40 per night"), "per night is not a monthly budget"
