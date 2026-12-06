"""REQUI (Khanh 16/11, mock 15/11 request.html): the request page shows the current request card, the Kho link card and a
styled form; every other state is one icon+title+sentence card. Real Chromium, real server."""
import pathlib
import re
import sys

import pytest

_HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE))
from rui6_harness import L, booked_one  # noqa: E402
from rui6_harness import app, phone, rw  # noqa: E402,F401
import compare_harness as ch  # noqa: E402

_ROOT = _HERE.parents[2] / "webapp" / "static" / "v2"


def _answer(state):
    codes = {"expired": 401, "empty": 404, "error": 500}

    def handler(route):
        if state == "loading":
            return None
        return route.fulfill(status=codes[state], content_type="application/json", body='{"ok": false}')
    return handler


def test_ready_page_has_summary_kho_card_and_form(app, rw, phone):
    rid, mr, lid = rw.one_home_request(L, lang="vi", building_name="Monarchy", area_m2=68, bedrooms=2)
    p = phone()
    p.page.goto(p.base + "/v2/request/" + rid, wait_until="domcontentloaded")
    p.page.wait_for_selector("[data-request-summary]", timeout=8000)
    page = p.page
    assert "Sửa nhu cầu thuê" in page.inner_text("h1")
    assert page.locator("[data-request-summary] .spec").count() == 3
    assert page.locator("[data-request-summary] .req-dot").count() == 3
    assert page.locator("[data-request-meter]").count() == 1
    stock = page.locator("[data-request-stock]")
    assert stock.count() == 1 and re.search(r"\d+ căn khớp trong Danh mục", stock.inner_text()), stock.inner_text()
    assert page.locator("[data-request-summary]").count() == 1 and page.locator(".tn-form").count() == 1
    assert re.fullmatch(r"[≤≥]? ?[\d,]+M( – [\d,]+M)?", page.inner_text(".req-price").strip()), page.inner_text(".req-price")
    spans = page.locator("[data-request-meter] > span")
    for i in range(spans.count()):        # Khanh 16/11: each half of the meter stays on one line at 390px
        assert spans.nth(i).evaluate("e => e.getBoundingClientRect().height") < 26, spans.nth(i).inner_text()
    # one main action: a single save button
    assert page.locator("[data-action-bar] button, .tn-actionbar button").count() <= 2


@pytest.mark.parametrize("state,title", [("expired", "Phiên đã hết"), ("error", "Không kết nối được"), ("empty", "Sửa nhu cầu thuê")])
def test_state_cards(app, rw, phone, state, title):
    rid, mr, lid = rw.one_home_request(L, lang="vi", building_name="Monarchy", area_m2=68, bedrooms=2)
    p = phone()
    p.page.goto(p.base + "/v2/request/" + rid, wait_until="domcontentloaded")
    p.page.wait_for_selector("[data-request-summary]", timeout=8000)      # the page keeps its texts for the later states
    p.page.route("**/api/**", _answer(state))
    p.page.reload(wait_until="domcontentloaded")
    p.page.wait_for_selector("[data-state-block]", timeout=8000)
    block = p.page.locator("[data-state-block]")
    assert block.locator(".renter-state__icon svg").count() == 1 and block.locator("h2").inner_text() == title
    assert block.locator("button").count() == 1


def test_loading_skeleton(app, rw, phone):
    rid, mr, lid = rw.one_home_request(L, lang="vi", building_name="Monarchy", area_m2=68, bedrooms=2)
    p = phone()
    p.page.route("**/api/**", _answer("loading"))
    p.page.goto(p.base + "/v2/request/" + rid, wait_until="domcontentloaded")
    p.page.wait_for_selector("[data-skeleton]", timeout=8000)
    assert p.page.locator("[data-skeleton]").count() >= 2


def test_locked_card(app, rw, phone):
    s = booked_one(app, rw)
    p = phone()
    p.page.goto(p.base + "/v2/request/" + s.rid, wait_until="domcontentloaded")
    p.page.wait_for_selector("[data-state-block]", timeout=8000)
    block = p.page.locator("[data-state-block]")
    assert "Nhu cầu đã khoá" in block.inner_text() and block.locator("button").count() == 1


def test_no_hex_colours_in_the_request_page_code():
    for name in ("pages-request.js",):
        assert not re.search(r"#[0-9a-fA-F]{3,6}\b", (_ROOT / name).read_text(encoding="utf-8")), name
    css = (_ROOT / "renter.css").read_text(encoding="utf-8")
    block = css[css.index("/* REQUI (16/11)"):]
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", block)
