"""Public /s/<token> page: booking STATUS CARD in a real Chromium (390 x 844) against the real server.

UX-FIX2 24/11 (docs/specs/ux-fix2-2026-11-24.md section 1.3) + UX-FIX 23/11 section 7.2 (cancel button).
Server, fake clock and temporary SQLite come from the acceptance harness (never broker_bot.db). Where a case
needs a state the real backend cannot reach in one step (409 too late, 404, a dropped network) the browser
route answers instead of the server; everything else runs end to end.
"""
import json
import pathlib
import sys
import threading

import pytest

pw = pytest.importorskip("playwright.sync_api")
_ACC = pathlib.Path(__file__).resolve().parent / "acceptance"
for _sub in ("ux_fix2_2026_11_24", "ux_fix_2026_11_23"):
    if str(_ACC / _sub) not in sys.path:
        sys.path.insert(0, str(_ACC / _sub))

from fix2_harness import BROKER, booked, listing, set_vn_clock, share_page, status_of  # noqa: E402
from ux_harness import world  # noqa: E402

CARD = "[data-bk-card]"


@pytest.fixture
def h(monkeypatch, tmp_path):
    return world(monkeypatch, tmp_path, hour=8)


@pytest.fixture
def site(h):
    import server
    from playwright.sync_api import sync_playwright
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%s" % srv.server_address[1]
    play = sync_playwright().start()
    browser = play.chromium.launch(headless=True)
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True,
                              locale="vi-VN")
    page = ctx.new_page()
    page.set_default_timeout(4000)
    page.route("**/*", lambda r: r.continue_() if r.request.url.startswith(base) else r.abort())

    class Site:
        pass
    s = Site()
    s.base, s.page = base, page
    yield s
    browser.close()
    play.stop()
    srv.shutdown()
    srv.server_close()


def open_with_code(site, token, lid, code):
    """Open the page, store the booking code like a returning renter has it, reload."""
    site.page.goto(f"{site.base}/s/{token}")
    site.page.evaluate("([k,v])=>localStorage.setItem(k,v)",
                       [f"tn_bk_{token}", json.dumps([{"l": lid, "c": code, "t": 1}])])
    site.page.reload()


def card(site):
    loc = site.page.locator(CARD)
    loc.first.wait_for(state="visible")
    return loc.first


def stored(site, token):
    return site.page.evaluate("k=>localStorage.getItem(k)", f"tn_bk_{token}")


def confirm_at_14(h, b):
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")


# ------------------------------------------------------------------ pending
def test_pending_card_has_text_and_cancel_button(h, site):
    b = booked(h)
    open_with_code(site, b["token"], b["lid"], b["code"])
    c = card(site)
    assert c.get_attribute("data-bk-card") == "pending"
    assert "chờ môi giới xác nhận" in c.inner_text()
    assert c.locator("[data-bk-cancel]").count() == 1
    assert c.locator("[data-bk-call]").count() == 0, "pending: no call button yet"


def test_no_code_means_no_card_and_no_request(h, site):
    b = booked(h)
    calls = []
    site.page.on("request", lambda r: calls.append(r.url) if "booking-status" in r.url else None)
    site.page.goto(f"{site.base}/s/{b['token']}")
    site.page.wait_for_timeout(400)
    assert site.page.locator(CARD).count() == 0 and calls == []


def test_storage_blocked_does_not_crash(h, site):
    b = booked(h)
    errors = []
    site.page.on("pageerror", lambda e: errors.append(str(e)))
    site.page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})")
    site.page.goto(f"{site.base}/s/{b['token']}")
    site.page.wait_for_timeout(300)
    assert errors == [] and site.page.locator(CARD).count() == 0
    # M-MAUD 11/12: a one-home link books through its bottom «Đặt lịch xem» (no in-page form any more)
    assert site.page.locator("[data-bar-book]").first.is_visible()


# ---------------------------------------------------------------- confirmed
def test_confirmed_card_shows_hour_and_call_button_after_the_wait(h, site):
    b = booked(h)
    set_vn_clock(h, 2026, 11, 10, 10, 0)
    confirm_at_14(h, b)
    set_vn_clock(h, 2026, 11, 10, 11, 0)       # one contact-hour later -> show_call
    open_with_code(site, b["token"], b["lid"], b["code"])
    c = card(site)
    assert c.get_attribute("data-bk-card") == "confirmed"
    assert "14:00" in c.inner_text()
    call = c.locator("[data-bk-call]")
    assert call.count() == 1 and (call.get_attribute("href") or "").startswith("tel:")
    assert "Gọi môi giới" in call.inner_text()
    assert c.locator("[data-bk-cancel]").count() == 1, "before the viewing hour the renter may cancel"


def test_confirmed_card_hides_call_button_before_the_wait(h, site):
    b = booked(h)
    set_vn_clock(h, 2026, 11, 10, 10, 0)
    confirm_at_14(h, b)
    set_vn_clock(h, 2026, 11, 10, 10, 30)
    open_with_code(site, b["token"], b["lid"], b["code"])
    c = card(site)
    assert c.get_attribute("data-bk-card") == "confirmed"
    assert c.locator("[data-bk-call]").count() == 0


# --------------------------------------------------------------- cancelling
def test_cancel_asks_first_then_draws_the_cancelled_card(h, site):
    b = booked(h)
    open_with_code(site, b["token"], b["lid"], b["code"])
    card(site).locator("[data-bk-cancel]").click()
    c = card(site)
    assert "Môi giới sẽ không còn thấy số của bạn" in c.inner_text() and c.locator("[data-cancel-confirm]").count() == 1, "asked again before cancelling"
    assert status_of(b["token"], b["code"])[1]["state"] == "pending", "nothing cancelled before the answer"
    c.locator("[data-bk-cancel-no]").click()
    assert status_of(b["token"], b["code"])[1]["state"] == "pending"
    assert card(site).locator("[data-bk-cancel]").count() == 1, "Giữ lịch goes back to the plain card"
    card(site).locator("[data-bk-cancel]").click()
    card(site).locator("[data-bk-cancel-yes]").click()
    site.page.locator('[data-bk-card="cancelled"]').wait_for(state="visible")
    c = card(site)
    assert "đã bị hủy" in c.inner_text()
    assert c.locator("[data-bk-cancel]").count() == 0 and c.locator("[data-bk-cancel-yes]").count() == 0
    assert status_of(b["token"], b["code"])[1]["state"] == "cancelled"


def test_declined_card_has_call_and_no_cancel(h, site):
    b = booked(h)
    h.tap(BROKER, f"vw:dc:{b['viewing_id']}")
    open_with_code(site, b["token"], b["lid"], b["code"])
    c = card(site)
    assert c.get_attribute("data-bk-card") == "declined"
    assert c.locator("[data-bk-call]").count() == 1 and c.locator("[data-bk-cancel]").count() == 0


def _stub(site, status_body, cancel=None, status_code=200):
    def handler(route):
        url = route.request.url
        if url.endswith("/booking-cancel") and cancel is not None:
            code, body = cancel
            return route.fulfill(status=code, content_type="application/json", body=json.dumps(body))
        if url.endswith("/booking-status"):
            return route.fulfill(status=status_code, content_type="application/json",
                                 body=json.dumps(status_body))
        return route.continue_()
    site.page.route("**/booking-*", handler)


def test_409_too_late_shows_the_sentence_instead_of_the_button(h, site):
    b = booked(h)
    state = {"state": "confirmed", "text": "Lịch xem đã xác nhận: T4 11/11 14:00.",
             "call_hint": "Chưa thấy liên hệ? Gọi môi giới",
             "show_call": False, "can_cancel": True, "scheduled_at": 1}
    _stub(site, state, cancel=(409, {"error": "too_late", "message": "Lịch đã tới giờ, vui lòng liên hệ môi giới."}))
    open_with_code(site, b["token"], b["lid"], b["code"])
    card(site).locator("[data-bk-cancel]").click()
    card(site).locator("[data-bk-cancel-yes]").click()
    site.page.locator(".bk-card__late").wait_for(state="visible")
    c = card(site)
    assert "Lịch đã tới giờ" in c.inner_text()
    assert c.locator("[data-bk-cancel]").count() == 0 and c.locator("[data-bk-cancel-yes]").count() == 0


# ------------------------------------------------------- the four states
def test_network_error_shows_retry_and_retry_recovers(h, site):
    b = booked(h)
    fail = {"on": True}

    def handler(route):
        if fail["on"]:
            return route.abort()
        return route.continue_()
    site.page.route("**/booking-status", handler)
    open_with_code(site, b["token"], b["lid"], b["code"])
    c = card(site)
    assert c.get_attribute("data-bk-card") == "error"
    assert "Chưa kiểm tra được" in c.inner_text()
    fail["on"] = False
    c.locator("[data-bk-retry]").click()
    site.page.locator('[data-bk-card="pending"]').wait_for(state="visible")
    assert stored(site, b["token"]), "a dropped network must not erase the saved code"


def test_loading_state_is_shown_while_waiting(h, site):
    b = booked(h)
    site.page.goto(f"{site.base}/s/{b['token']}")
    site.page.evaluate("([k,v])=>localStorage.setItem(k,v)",
                       [f"tn_bk_{b['token']}", json.dumps([{"l": b["lid"], "c": b["code"], "t": 1}])])
    release = threading.Event()

    def handler(route):
        route.fulfill(status=200, content_type="application/json", body="{}") if False else None
        # park the request until the loading card was seen (route handlers run on the playwright thread)
        site.page.wait_for_timeout(700)
        route.continue_()
    site.page.route("**/booking-status", handler)
    site.page.reload()
    site.page.locator('[data-bk-card="loading"]').wait_for(state="attached", timeout=3000)
    assert "Đang kiểm tra" in site.page.locator('[data-bk-card="loading"]').inner_text()
    release.set()
    site.page.locator('[data-bk-card="pending"]').wait_for(state="visible")


@pytest.mark.parametrize("code", [404, 401])
def test_gone_booking_clears_code_and_hides_card(h, site, code):
    b = booked(h)
    _stub(site, {"error": "not_found", "message": "Không tìm thấy lịch đặt này."}, status_code=code)
    open_with_code(site, b["token"], b["lid"], b["code"])
    site.page.wait_for_timeout(500)
    assert site.page.locator(CARD).count() == 0
    assert json.loads(stored(site, b["token"]) or "[]") == []


def test_cancel_answered_404_removes_the_card(h, site):
    b = booked(h)
    state = {"state": "pending", "text": "Yêu cầu đang chờ môi giới xác nhận.", "call_hint": "x",
             "show_call": False, "can_cancel": True, "scheduled_at": None}
    _stub(site, state, cancel=(404, {"error": "not_found"}))
    open_with_code(site, b["token"], b["lid"], b["code"])
    card(site).locator("[data-bk-cancel]").click()
    card(site).locator("[data-bk-cancel-yes]").click()
    site.page.wait_for_function("()=>!document.querySelector('[data-bk-card]')")
    assert json.loads(stored(site, b["token"]) or "[]") == []


# ------------------------------------------------------------- book form
def test_band_error_clears_as_soon_as_a_part_of_day_is_picked(h, site):
    lid = listing("UXFIX2 Toa B")
    token = share_page([lid])
    site.page.goto(f"{site.base}/s/{token}")
    # M-MAUD 11/12: the form is the shared confirm step opened by the bottom «Đặt lịch xem» (no in-page form any more)
    site.page.locator("[data-bar-book]").first.click()
    form = site.page.locator('#v-bk form[data-form="bookall"]')
    form.locator('input[name="name"]').fill("Khach Thu")
    form.locator('input[name="phone"]').fill("0938471256")
    form.locator('button[type="submit"]').click()
    err = form.locator('[data-error="band"]')
    assert err.inner_text().strip(), "guard: the error shows when nothing is picked"
    form.locator("[data-day]:not([data-band]):not([disabled])").first.click()
    assert err.inner_text().strip() == "", "picking a day clears the error"
    form.locator('button[type="submit"]').click()
    assert err.inner_text().strip(), "guard: still no part of day -> error again"
    form.locator("[data-band]:visible:not([disabled])").first.click()
    assert err.inner_text().strip() == "", "picking a part of day clears the error"


def test_card_does_not_overflow_the_screen(h, site):
    b = booked(h)
    open_with_code(site, b["token"], b["lid"], b["code"])
    c = card(site)
    box = c.bounding_box()
    assert box["x"] >= 0 and box["x"] + box["width"] <= 390.5
    assert site.page.evaluate("document.documentElement.scrollWidth") <= 390
    c.locator("[data-bk-cancel]").click()
    for sel in ("[data-bk-cancel-yes]", "[data-bk-cancel-no]"):
        bb = card(site).locator(sel).bounding_box()
        assert bb["x"] >= 0 and bb["x"] + bb["width"] <= 390.5


def test_new_strings_exist_in_all_five_languages_with_hu_spelling():
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "webapp"))
    import share_text
    for key in ("r_bk_keep", "r_bk_loading", "r_bk_net"):
        vals = [share_text.text(lang, key) for lang in ("vi", "en", "ko", "zh", "ru")]
        assert all(v and v != key for v in vals) and len(set(vals)) == 5, (key, vals)
    assert "huỷ" not in share_text.text("vi", "r_bk_cancel").lower()
