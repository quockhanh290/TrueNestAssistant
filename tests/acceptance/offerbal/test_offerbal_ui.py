"""OFFERBAL on the renter mini app page (spec 2.1, 2.2.3-2.2.5, 5; approved mock C:/tmp/offerbal-mock-0707/shots
01-07, 10-13). The real v3 page runs in headless Chromium; the test answers every /api/ call with the JSON shape of
spec 2.1-2.2 and the texts of the real renter_text tables, so the approved sentences must come from the product.
Only visible text, the bottom bar and the existing hooks data-offer-card / data-offers-state / data-price are read.

Contracts chosen here (README «Cách hiểu»): OB1 {n} = min(10, homes not shown yet); «So sánh N» = homes shown now;
chip «Tất cả N» = every active home (not only the shown ones); «Giá thấp nhất» only when the shown price is strictly
below every other copy; OB4 is the SECONDARY bottom button next to «Chọn căn này» (mock 05); OB5 in the page is read
from the page texts and shown when request.auto_more is truthy (mock 07).
"""
import os
import re

import pytest

from offerbal_harness import (  # noqa: F401
    RID, ROOT, browser, mini, money, no_hex, ob, page_texts, ui_detail, ui_offers,
)

LIST = "/offers/" + RID
API = "GET /api/renter/offers/" + RID
V3 = ROOT / "webapp" / "static" / "v3"


def compare_label(n):
    return page_texts()["offer_view_compare"] + " " + str(n)


def open_list(mini, body):
    m = mini(LIST, {API: (200, body)})
    m.wait("[data-offers-state=ready]")
    return m


# ---- 2.1: ten at a time ---------------------------------------------------------------------------------------------

def test_t1_twelve_homes_show_ten_then_ob1_opens_the_last_two(mini):
    m = open_list(mini, ui_offers(12))
    assert m.visible("[data-offer-card]") == 10, "decision 1: ten homes at a time"
    assert ob("OB1", n=2) in m.text(), "OB1 {n} = min(10, 2 left)"
    assert compare_label(10) in m.buttons(), ("«So sánh N» counts the homes shown", m.buttons())
    m.click_text(ob("OB1", n=2))
    assert m.visible("[data-offer-card]") == 12
    assert "Xem thêm" not in m.text(), "no OB1 once every home is shown"
    assert compare_label(12) in m.buttons(), m.buttons()


def test_t1_twenty_five_homes_open_ten_more_at_a_time(mini):
    m = open_list(mini, ui_offers(25))
    assert m.visible("[data-offer-card]") == 10 and ob("OB1", n=10) in m.text()
    m.click_text(ob("OB1", n=10))
    assert m.visible("[data-offer-card]") == 20 and ob("OB1", n=5) in m.text()
    m.click_text(ob("OB1", n=5))
    assert m.visible("[data-offer-card]") == 25 and "Xem thêm" not in m.text()


def test_t1_ten_homes_or_fewer_have_no_ob1_and_the_all_chip_counts_every_home(mini):
    m = open_list(mini, ui_offers(7))
    assert m.visible("[data-offer-card]") == 7 and "Xem thêm" not in m.text()
    m2 = open_list(mini, ui_offers(12))
    chip = page_texts()["offer_chip_all"].replace("{n}", "12")
    assert chip in m2.text(), "contract: the chip «Tất cả N» counts every active home, not only the ten shown"


# ---- 2.2.3: OB2 on the row -------------------------------------------------------------------------------------------

def test_t2_a_home_with_other_brokers_shows_ob2_with_the_lowest_other_price(mini):
    body = ui_offers(12, copies={0: 2, 3: 1})
    m = open_list(mini, body)
    text = m.text()
    first, fourth = body["homes"][0], body["homes"][3]
    assert ob("OB2", n=2, price=first["copies"][0]["price_text"]) in text, text[:600]
    assert ob("OB2", n=1, price=fourth["copies"][0]["price_text"]) in text
    assert text.count("môi giới khác") == 2, "only homes with copies get the OB2 line"


# ---- 2.2.4-2.2.5: OB3 / OB4 on the home page -------------------------------------------------------------------------

def _detail(mini, body):
    m = mini(LIST + "/home/h1", {API + "/home/h1": (200, body)})
    m.wait("[data-offers-state=ready]")
    return m


def test_t3_the_home_page_lists_every_broker_and_marks_the_lowest_price_once(mini):
    body = ui_detail(copies=2)
    m = _detail(mini, body)
    text = m.text()
    assert ob("OB3") in text, "OB3 block on the home page"
    assert text.count(ob("OB3b")) == 1, "«Giá thấp nhất» once, on the cheapest broker"
    for c in body["home"]["copies"]:
        assert c["broker_name"] in text and c["price_text"] in text, c


def test_b2_equal_prices_mark_no_lowest_price(mini):
    home = ui_detail(copies=0)["home"]
    same = [{"key": "h1c1", "broker_key": "b1", "broker_name": "Trần Minh Anh", "price_vnd": home["price_vnd"],
             "price_text": home["price_text"]}]
    body = ui_detail(copies=same)
    m = _detail(mini, body)
    assert ob("OB3") in m.text() and ob("OB3b") not in m.text(), "B2: a tie marks nobody as the lowest price"


def test_t3_tapping_another_broker_shows_ob4_next_to_choose_this_home_and_saves_that_copy(mini):
    """Mock 05/06: the price on top follows the tapped broker; OB4 is the secondary bottom button beside «Chọn căn
    này». OB4 picks the tapped broker's copy: the shortlist the app saves (POST .../shortlist, right away or, like
    «Chọn căn này» today, from the list's «Đặt lịch xem 1 căn») names that copy's key and not the shown copy's."""
    body = ui_detail(copies=2)
    other = body["home"]["copies"][1]
    m = mini(LIST + "/home/h1", {API + "/home/h1": (200, body), API: (200, ui_offers(12, copies={0: 2}))})
    m.wait("[data-offers-state=ready]")
    assert ob("OB4") not in m.buttons(), "OB4 only after tapping another broker"
    m.click_text(other["broker_name"])
    buttons = m.buttons()
    assert ob("OB4") in buttons and page_texts()["offer_pick_home"] in buttons, buttons
    price = m.page.locator("[data-price]").first.inner_text().strip()
    assert price == other["price_text"], (price, other["price_text"])
    m.page.get_by_role("button", name=ob("OB4")).first.click()
    m.page.wait_for_timeout(800)
    saved = [b for k, b in m.posts if k.endswith("/shortlist")]
    if not saved:
        schedule = page_texts()["btn_schedule_n"].replace("{n}", "1")
        m.wait("[data-offer-card]")
        assert schedule in m.buttons(), ("back on the list, the picked home is selected", m.buttons())
        m.page.get_by_role("button", name=schedule).first.click()
        m.page.wait_for_timeout(800)
        saved = [b for k, b in m.posts if k.endswith("/shortlist")]
    assert saved, ("the pick is saved through POST .../shortlist", m.posts)
    keys = saved[-1].get("keys") if isinstance(saved[-1], dict) else None
    assert keys and other["key"] in keys and "h1" not in keys, saved[-1]


# ---- OB5 in the page -------------------------------------------------------------------------------------------------

def test_ob5_shows_at_the_top_of_the_list_only_after_the_rule_ran(mini):
    assert ob("OB5") in open_list(mini, ui_offers(3, auto_more=True)).text(), "mock 07: OB5 above the list"
    assert ob("OB5") not in open_list(mini, ui_offers(3, auto_more=False)).text()


# ---- four states (rule B.13) -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("reply,state", [("hang", "loading"), ("network", "error"),
                                         ((401, {"error": "unauthorized"}), "expired"),
                                         ("empty", "empty")])
def test_the_list_keeps_its_four_states(mini, reply, state):
    if reply == "empty":
        reply = (200, dict(ui_offers(0), brokers=[]))
    m = mini(LIST, {API: reply})
    m.wait("[data-offers-state=%s]" % state)
    assert m.visible("[data-offer-card]") == 0
    assert "Xem thêm" not in m.text()


# ---- texts and source gates ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("lang", ["vi", "en"])
def test_the_approved_sentences_reach_the_page_word_for_word(lang):
    """Section 9: OB1-OB5 and «Giá thấp nhất» approved word for word (vi + en). Templates keep {n} / {price}."""
    values = set(page_texts(lang).values())
    missing = [code for code in ("OB1", "OB2", "OB3", "OB3b", "OB4", "OB5") if ob(code, lang) not in values]
    assert not missing, f"{lang}: not in the offers page texts: {missing}"


def _r3_sources():
    return [p for p in sorted(V3.glob("pages-r3-*.js"))] + [V3 / "renter3.css"]


def test_no_hex_colour_outside_tokens_css():
    bad = {p.name: no_hex(p.read_text(encoding="utf-8")) for p in _r3_sources()}
    assert not {k: v for k, v in bad.items() if v}, bad


def test_no_fetch_or_telegram_outside_the_api_and_platform_layers():
    for p in sorted(V3.glob("pages-r3-*.js")):
        src = re.sub(r"(?m)^\s*//.*$", "", p.read_text(encoding="utf-8"))
        for banned in ("fetch(", "window.Telegram", "location.search", "XMLHttpRequest"):
            assert banned not in src, (p.name, banned)
    assert os.path.exists(V3 / "tokens.css")
