"""KHO part 2 (owner decisions 05/11): the area price numbers. A cell with fewer than 10 listings, or no market store at
all, shows "not enough price data" on the cards and NOTHING in the two-hour message; with data the lines appear by
themselves. S2 = confirmation card in the bot, S6 = price position on every home of the offers page, S3b = one line in
the two-hour message. One shared function decides the position. Spec: .coord/clientbot/kho-spec.md.

DOM CONTRACT (offers page): every home card has an element [data-price-position="below"|"about"|"above"|"unknown"].
"""
import re

import pytest

from kho_harness import (AS_OF, L, MAIN, OFFERS, POINTS, RENTER_TG, app, good, lang_ok, market, need, phone, rw,  # noqa: F401
                         web_urls, walk_dicts, stock_world)

FEW = POINTS[:9]                                           # 9 < 10: not enough


def money(vnd, lang="vi"):
    from renter.renter_text import money as fmt
    return fmt(vnd / 1_000_000, lang, short=True)


def saved_card(rid, lang="vi"):
    feat = need("renter.feat_renter", "_saved_view")
    body, _ = feat(rid, lang)
    return body


def step_card(lang="vi"):
    """The confirmation card of the question flow, built from a draft at the summary step."""
    from kho_harness import prod
    feat = prod("renter.feat_renter")
    from reqedit_harness import bot_fields
    draft = {"language": lang, "token": "tok", "step": "summary", "parsed_fields": bot_fields()}
    body, _ = feat._step_view(draft)
    return body


NOT_ENOUGH = {"vi": "chưa đủ dữ liệu", "en": "not enough price data"}


# ---- the one shared function -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("price, state, pct", [
    (12_000_000, "about", 0), (12_600_000, "about", None), (11_400_000, "about", None),     # exactly +-5% is "about"
    (12_700_000, "above", 6), (13_000_000, "above", 8), (11_300_000, "below", 6), (10_800_000, "below", 10),
])
def test_price_position_thresholds(price, state, pct):
    fn = need("geo.market_cells", "price_position")
    got = fn(price, 12_000_000)
    assert got["state"] == state, got
    if pct is not None:
        assert got["pct"] == pct, got


def test_price_position_unknown_without_a_median():
    fn = need("geo.market_cells", "price_position")
    for median in (None, 0):
        assert fn(12_000_000, median)["state"] == "unknown"
    assert fn(None, 12_000_000)["state"] == "unknown"


# ---- S2: the confirmation card -----------------------------------------------------------------------------------------

def test_s2_card_with_data_has_typical_price_range_count_and_date(app, rw, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path)
    rid = rw.request(bridge=False)
    for body in (saved_card(rid), step_card()):
        assert money(12_000_000) in body and money(11_500_000) in body and money(12_500_000) in body, body
        assert "13" in body, "the number of listings"
        assert re.search(r"0?2/11", body), "the data date"
        assert NOT_ENOUGH["vi"] not in body.lower()


def test_s2_card_english(app, rw, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path)
    rid = rw.request(bridge=False, lang="en")
    body = saved_card(rid, "en")
    assert money(12_000_000, "en") in body and "13" in body and lang_ok(body, "en"), body


@pytest.mark.parametrize("how", ["few", "no_store"])
def test_s2_card_without_enough_data_drops_the_line_and_shows_no_number(app, rw, monkeypatch, tmp_path, how):
    # MKTLINE 13/12 (Khanh): like the two-hour message, the confirmation card has no line at all (no replacement sentence)
    market(monkeypatch, tmp_path, points=FEW, present=(how == "few"))
    rid = rw.request(bridge=False)
    for body in (saved_card(rid), step_card()):
        assert NOT_ENOUGH["vi"] not in body.lower(), body
        assert money(12_000_000) not in body and money(11_500_000) not in body
        assert chr(10) * 3 not in body, repr(body)
    en = saved_card(rid, "en")
    assert NOT_ENOUGH["en"] not in en.lower(), en


# ---- S6: the position on every home of the offers page ---------------------------------------------------------------

def positions(app, rid):
    body = app.call("GET", OFFERS + rid, uid=RENTER_TG)[1]
    homes = [d for d in walk_dicts(body) if "key" in d and "price_vnd" in d]
    assert homes, str(body)[:300]
    return {h["price_vnd"]: h["price_position"] for h in homes}


def scene_with_prices(rw):
    rid, mr, ids = rw.scene()                              # Son Tra, 2 bedrooms; a 11.0M, d 12.0M, c 12.5M, b 10.5M, e 12.0M
    rw.set_parsed(ids["c"], price_vnd=13_000_000)          # +8.3% against a 12.0M median
    return rid, ids


def test_s6_each_home_is_below_about_or_above(app, rw, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path, district="son tra")
    rid, ids = scene_with_prices(rw)
    got = positions(app, rid)
    assert got[11_000_000]["state"] == "below" and got[11_000_000]["pct"] == 8
    assert got[10_500_000]["state"] == "below" and got[10_500_000]["pct"] in (12, 13)
    assert got[12_000_000]["state"] == "about"
    assert got[13_000_000]["state"] == "above" and got[13_000_000]["pct"] == 8
    for position in got.values():
        assert position["text"] and lang_ok(position["text"], "vi")
    below = got[11_000_000]["text"]
    assert "8" in below and "%" in below


def test_s6_without_enough_data_every_home_is_unknown_with_the_not_enough_text(app, rw, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path, district="son tra", points=FEW)
    rid, ids = scene_with_prices(rw)
    got = positions(app, rid)
    assert {p["state"] for p in got.values()} == {"unknown"}
    assert all(NOT_ENOUGH["vi"] in p["text"].lower() and p["pct"] is None for p in got.values())


def test_s6_page_on_the_phone_shows_the_state_on_each_card(app, rw, phone, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path, district="son tra")
    rid, ids = scene_with_prices(rw)
    p = phone()
    p.open(rid)
    p.wait("[data-price-position]")
    states = p.page.eval_on_selector_all("[data-price-position]", "els => els.map(e => e.dataset.pricePosition)")
    assert len(states) == 5 and set(states) == {"below", "about", "above"}, states
    assert states.count("below") == 2 and states.count("above") == 1


# ---- S3b: one line in the two-hour message ----------------------------------------------------------------------------

def two_hour_text(rw, rid):
    rw.tick()
    rw.at(0, 10, 1)
    bot = rw.tick()
    assert rw.log(rid, "notice:no_offer"), "the 2 hour notice was not sent"
    calls = rw.told_calls(bot)
    assert len(calls) == 1, [c["text"][:40] for c in calls]
    return calls[0]


def test_two_hour_message_with_data_has_the_area_price_line(app, rw, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path)
    good(rw, L, 11_000_000)
    rid = rw.request()
    call = two_hour_text(rw, rid)
    text = call["text"]
    assert money(12_000_000) in text and money(11_500_000) in text and money(12_500_000) in text, text
    assert "13" in text and re.search(r"0?2/11", text), text
    assert any("/kho/" + rid in u for u in web_urls(call))


@pytest.mark.parametrize("how", ["few", "no_store"])
def test_two_hour_message_without_data_drops_the_line_completely(app, rw, monkeypatch, tmp_path, how):
    market(monkeypatch, tmp_path, points=FEW, present=(how == "few"))
    good(rw, L, 11_000_000)
    rid = rw.request()
    call = two_hour_text(rw, rid)
    text = call["text"]
    assert not re.search(r"\d", text) and NOT_ENOUGH["vi"] not in text.lower(), text
    assert any("/kho/" + rid in u for u in web_urls(call)), "the stock button stays"


def test_two_hour_message_english_line(app, rw, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path)
    good(rw, L, 11_000_000)
    rid = rw.request(lang="en")
    text = two_hour_text(rw, rid)["text"]
    assert money(12_000_000, "en") in text and lang_ok(text, "en"), text
