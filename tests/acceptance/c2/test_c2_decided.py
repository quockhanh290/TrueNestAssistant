"""2C owner answers (popup 06/11, spec section "Đã quyết 06/11"): ended request shown read-only for 30 days then empty;
a "Home" web_app button in the bot /my opens /v2/me through the shared door rule; Skip on a shortlisted home unticks it,
a home with a confirmed viewing is 409; a "Skipped N homes" row ends the list; the stock (kho) cards carry the area price
position from the same function as the Offers cards (S6), "not enough data" without a market table."""
import re

import pytest

from c2_harness import *  # noqa: F401,F403
from c2_harness import (L, LANGS, RENTER_TG, Tapper, app, booked, end_closed, kinds, lang_ok, me_ok, page_of,  # noqa: F401
                        phone, pick_homes, prod, rw, skip)
from cb3_harness import home_keys  # noqa: E402
from kho_harness import good, market, stock_ok  # noqa: E402


def _my(rw, uid=RENTER_TG, code="vi"):
    """(label, path) of every web_app button in the bot's /my answer; [] when it has none."""
    out = Tapper(rw).my(uid=uid, code=code)
    found = []
    for entry in out:
        if not isinstance(entry, dict):
            continue
        for line in (getattr(entry.get("markup"), "inline_keyboard", None) or []):
            for b in line:
                if getattr(b, "web_app", None):
                    found.append((b.text, re.split(r"/v[23]", b.web_app.url, maxsplit=1)[-1].split("?")[0]))
    return found


# ---- 1. ended request: read-only for 30 days, then empty ---------------------------------------------------------

def test_an_ended_request_stays_on_the_hub_read_only(app, rw):
    rid, _, _ = rw.scene()
    end_closed(rw, rid)
    rw.tick()                                               # the S12 follow-up stamps ended_at
    assert rw.rr(rid)["ended_at"], "control: the request has ended"
    body = me_ok(app)
    assert body["request"]["id"] == rid and body["request"]["ended"] is True
    got = kinds(body["rows"])
    assert "request" in got and "privacy" in got, got
    assert "kho" not in got and "offers" not in got, got


def test_an_ended_request_older_than_30_days_gives_the_empty_hub(app, rw):
    rid, _, _ = rw.scene()
    end_closed(rw, rid)
    rw.tick()
    assert me_ok(app)["request"]["id"] == rid, "control: shown inside 30 days"
    rw.at(31, 12)
    body = me_ok(app)
    assert body["request"] is None and body["rows"] == [] and body["today"] == []


def test_the_newest_open_request_wins(app, rw, monkeypatch):
    from core import config
    monkeypatch.setattr(config, "UNLIMITED_TELEGRAM_IDS", set(config.UNLIMITED_TELEGRAM_IDS) | {9119079238})
    first = rw.request(tg=9119079238)                       # the unlimited test account may hold two open requests
    rw.clock.advance(60)
    second = rw.request(tg=9119079238)
    assert first != second
    assert me_ok(app, uid=9119079238)["request"]["id"] == second


# ---- 3. the bot /my gets a Home button (bot = web) ------------------------------------------------------------------

def test_bot_my_has_a_home_button_to_the_hub(app, rw):
    rw.scene()
    paths = [path for _, path in _my(rw)]
    assert "/me" in paths, paths


def test_bot_my_has_no_home_button_without_a_request(app, rw):
    assert "/me" not in [path for _, path in _my(rw)]
    rw.scene()
    assert "/me" in [path for _, path in _my(rw)], "the button appears once there is a request"


def test_home_button_follows_the_shared_rule(app, rw, monkeypatch):
    rw.scene()
    assert "/me" in [path for _, path in _my(rw)], "the Home button exists before the rule is switched off"
    hub = prod("renter.renter_hub")
    real = hub.doors
    monkeypatch.setattr(hub, "doors", lambda *a, **k: dict(real(*a, **k), home=False))
    assert "/me" not in [path for _, path in _my(rw)], "the button reads renter_hub.doors(...)['home']"


def test_home_button_label_in_five_languages(app, rw):
    text = prod("renter.renter_text")
    assert "btn_hub" in getattr(text, "KINDS", ()), "renter_text has the btn_hub kind (en first, 5 languages)"
    for i, lang in enumerate(LANGS):
        tg = 91000200 + i
        rw.request(tg=tg, lang=lang)
        labels = [label for label, path in _my(rw, uid=tg, code=lang) if path == "/me"]
        assert labels == [text.get("btn_hub", lang)], (lang, labels)
        assert lang_ok(labels[0], lang), (lang, labels[0])


# ---- 4. Skip on a shortlisted home --------------------------------------------------------------------------------

def test_skipping_a_shortlisted_home_unticks_it(app, rw):
    rid, _, ids = rw.scene()
    keys = pick_homes(app, rid, L)
    assert len(rw.shortlist(rid)) == 2, "control: Linh's two homes are ticked"
    status, body = skip(app, rid, keys[0])
    assert status == 200 and body.get("skipped") is True, (status, body)
    assert len(rw.shortlist(rid)) == 1
    page = page_of(app, rid)
    assert [h["in_shortlist"] for h in page["homes"] if h["key"] == keys[0]] == [False]


def test_skipping_a_home_with_a_confirmed_viewing_is_409(app, rw):
    s = booked(app, rw)                                     # Linh confirmed
    key = home_keys(page_of(app, s.rid), L)[0]
    before = len(rw.shortlist(s.rid))
    status, body = skip(app, s.rid, key)
    assert status == 409 and body.get("error") == "home_booked", (status, body)
    assert len(rw.shortlist(s.rid)) == before
    assert rw.q("SELECT * FROM renter_offer_skips WHERE request_id=?", s.rid) == []


# ---- 5. "Skipped N homes" row at the end of the list ------------------------------------------------------------------

def test_skipped_row_ends_the_list_and_brings_a_home_back(app, rw, phone):
    rid, _, _ = rw.scene()
    key = page_of(app, rid)["homes"][-1]["key"]
    assert skip(app, rid, key)[0] == 200
    p = phone()
    p.open(rid)
    p.wait("[data-view='list'] [data-skipped-row]")
    assert "1" in p.text("[data-skipped-row]")
    last = p.page.evaluate("() => { const l = document.querySelector(\"[data-view='list']\");"
                           " const kids = l ? [...l.querySelectorAll('[data-home],[data-skipped-row]')] : [];"
                           " return kids.length ? kids[kids.length - 1].hasAttribute('data-skipped-row') : false; }")
    assert last is True, "the row comes after every card"
    p.tap("[data-skipped-row]")
    p.tap(f"[data-unskip-home='{key}']")
    p.wait(f"[data-view='list'] [data-home='{key}']")
    assert [h["skipped"] for h in page_of(app, rid)["homes"] if h["key"] == key] == [False]


# ---- 8. area price position on the stock (kho) cards ------------------------------------------------------------------

def test_stock_cards_carry_the_area_price_position(app, rw, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path)                           # Hai Chau 2 bedrooms, median 12.0M
    rid = rw.request()
    good(rw, L, 11_000_000)
    good(rw, L, 13_200_000)
    items = stock_ok(app, rid)["items"]
    assert len(items) == 2, "control: both match"
    mc = prod("geo.market_cells")
    cells = mc.area_cells(rw.rr(rid)["parsed_fields"])
    for item in items:
        assert "price_position" in item, item
        same = mc.home_position(cells, item["price_vnd"], "Hải Châu", 2, "vi", "apartment")
        assert item["price_position"] == same, "one function for Offers and stock cards"
    states = {item["price_vnd"]: item["price_position"]["state"] for item in items}
    assert states == {11_000_000: "below", 13_200_000: "above"}, states


def test_stock_cards_say_not_enough_data_without_a_market_table(app, rw, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path, present=False)
    rid = rw.request()
    good(rw, L, 11_000_000)
    items = stock_ok(app, rid)["items"]
    assert items, "control"
    for item in items:
        assert item.get("price_position", {}).get("state") == "unknown", item
        assert "chưa đủ dữ liệu" in item["price_position"]["text"].lower()


def test_stock_page_shows_the_position_on_each_card(app, rw, phone, monkeypatch, tmp_path):
    market(monkeypatch, tmp_path)
    rid = rw.request()
    good(rw, L, 11_000_000)
    good(rw, L, 13_200_000)
    p = phone()
    p.page.goto(p.base + "/v2/kho/" + rid, wait_until="domcontentloaded")
    p.wait("[data-kho-page]")
    p.wait("[data-kho-page] [data-price-position]")
    states = p.page.eval_on_selector_all("[data-kho-page] [data-price-position]", "els => els.map(e => e.dataset.pricePosition)")
    assert sorted(states) == ["above", "below"], states


def test_home_button_is_the_last_row_and_reads_home_in_english(app, rw):
    tg = 91000300
    rw.request(tg=tg, lang="en")
    out = Tapper(rw).my(uid=tg, code="en")
    rows = [line for entry in out if isinstance(entry, dict)
            for line in (getattr(entry.get("markup"), "inline_keyboard", None) or [])]
    assert rows, "control: /my has buttons"
    last = rows[-1]
    hub = [b for b in last if getattr(b, "web_app", None) and b.web_app.url.split("?")[0].endswith("/v3/me")]
    assert len(hub) == 1, [getattr(b, "text", "") for b in last]
    assert hub[0].text == "Home"
