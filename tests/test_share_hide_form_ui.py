"""Public /s/<token> page: the booking form hides while a pending/confirmed booking exists (Khanh 24/11).

Rule: pending / confirmed -> the form section of THAT listing and the bottom "Book" button are hidden (the Call
button stays); cancelled / expired / declined / too late (can_cancel=false) -> the form is back so the renter can
book again; loading and network error never hide the form. Same harness as test_share_status_card_ui.py.
"""
import pathlib
import sys

import pytest

pytest.importorskip("playwright.sync_api")
_HERE = pathlib.Path(__file__).resolve().parent
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

from test_share_status_card_ui import (BROKER, _stub, booked, card, confirm_at_14, h, listing,  # noqa: E402,F401
                                       open_with_code, set_vn_clock, share_page, site)

FORM = '[data-form="book"]'
BOOKBTN = '[data-action="book"]'

_FORM_OF = """var f=[].slice.call(document.querySelectorAll('[data-form="book"]'))
.filter(function(x){return !lid||x.dataset.listing===lid})[0];"""


def form_hidden(site, lid=None):
    return site.page.evaluate("lid=>{" + _FORM_OF + "return f.closest('section').hidden;}", lid)


def no_bar(site):
    """Thiết kế mẫu D (07/12) có lại thanh đáy «Đặt lịch xem»; form ẩn thì thanh phải không hiển thị."""
    return site.page.locator('[data-actionbar]:visible').count() == 0


def bar_shown(site):
    """Form hiện thì thanh đáy «Đặt lịch xem» hiện lại (nút nhảy tới form)."""
    return site.page.locator('[data-actionbar]:visible [data-action="book"]').count() >= 1


def visible_form(site):
    return site.page.locator(FORM).first.is_visible()


STATE = {"expired": {"state": "expired", "text": "Yêu cầu đã hết hạn.", "call_hint": "Gọi môi giới",
                     "show_call": True, "can_cancel": False, "scheduled_at": None},
         "past": {"state": "confirmed", "text": "Lịch xem đã xác nhận: T4 11/11 14:00.",
                  "call_hint": "Gọi môi giới", "show_call": True, "can_cancel": False, "scheduled_at": 1},
         "cancelled_call": {"state": "cancelled", "text": "Lịch đã bị hủy.", "call_hint": "Gọi môi giới",
                            "show_call": True, "can_cancel": False, "scheduled_at": None}}


def test_pending_hides_form_and_book_button_keeps_call(h, site):
    b = booked(h)
    open_with_code(site, b["token"], b["lid"], b["code"])
    assert card(site).get_attribute("data-bk-card") == "pending"
    assert form_hidden(site) and not visible_form(site)
    assert no_bar(site) and site.page.locator(BOOKBTN + ":visible").count() == 0
    assert site.page.locator(FORM + " input[name=name]").first.is_hidden()


def test_confirmed_hides_form_and_book_button(h, site):
    b = booked(h)
    set_vn_clock(h, 2026, 11, 10, 10, 0)
    confirm_at_14(h, b)
    set_vn_clock(h, 2026, 11, 10, 11, 0)
    open_with_code(site, b["token"], b["lid"], b["code"])
    assert card(site).get_attribute("data-bk-card") == "confirmed"
    assert form_hidden(site) and no_bar(site)


def test_declined_shows_form_again(h, site):
    b = booked(h)
    h.tap(BROKER, f"vw:dc:{b['viewing_id']}")
    open_with_code(site, b["token"], b["lid"], b["code"])
    assert card(site).get_attribute("data-bk-card") == "declined"
    assert not form_hidden(site) and visible_form(site) and bar_shown(site)


@pytest.mark.parametrize("key,shown", [("expired", "expired"), ("past", "confirmed")])
def test_expired_and_past_viewing_show_form_again(h, site, key, shown):
    b = booked(h)
    _stub(site, STATE[key])
    open_with_code(site, b["token"], b["lid"], b["code"])
    assert card(site).get_attribute("data-bk-card") == shown
    assert not form_hidden(site) and visible_form(site) and bar_shown(site)


def test_cancel_409_too_late_shows_form_again(h, site):
    b = booked(h)
    state = {"state": "confirmed", "text": "Lịch xem đã xác nhận: T4 11/11 14:00.", "call_hint": "x",
             "show_call": False, "can_cancel": True, "scheduled_at": 1}
    _stub(site, state, cancel=(409, {"error": "too_late", "message": "Lịch đã tới giờ."}))
    open_with_code(site, b["token"], b["lid"], b["code"])
    assert form_hidden(site), "guard: confirmed + cancellable hides the form"
    card(site).locator("[data-bk-cancel]").click()
    card(site).locator("[data-bk-cancel-yes]").click()
    site.page.locator(".bk-card__late").wait_for(state="visible")
    assert not form_hidden(site) and visible_form(site)


def test_cancel_brings_the_form_back_and_cancelled_card_has_no_call(h, site):
    b = booked(h)
    open_with_code(site, b["token"], b["lid"], b["code"])
    assert form_hidden(site)
    card(site).locator("[data-bk-cancel]").click()
    assert form_hidden(site), "still hidden while the renter is only being asked"
    card(site).locator("[data-bk-cancel-yes]").click()
    site.page.locator('[data-bk-card="cancelled"]').wait_for(state="visible")
    assert card(site).locator("[data-bk-call]").count() == 0
    assert visible_form(site) and bar_shown(site)
    assert site.page.locator(FORM + " [data-fields]").first.is_visible(), "fresh fields, not the old sent message"
    assert site.page.locator(FORM + " [data-state=sent]").first.is_hidden()


def test_cancelled_card_without_call_even_if_api_says_show_call(h, site):
    b = booked(h)
    _stub(site, STATE["cancelled_call"])
    open_with_code(site, b["token"], b["lid"], b["code"])
    c = card(site)
    assert c.get_attribute("data-bk-card") == "cancelled"
    assert c.locator("[data-bk-call]").count() == 0
    assert visible_form(site)


def test_booking_from_the_form_hides_it_and_booking_again_after_cancel_is_possible(h, site):
    lid = listing("HIDE Toa C")
    token = share_page([lid])
    site.page.goto(f"{site.base}/s/{token}")
    form = site.page.locator(FORM).first
    form.locator('input[name="name"]').fill("Khach Thu")
    form.locator('input[name="phone"]').fill("0938471256")
    form.locator("[data-day]:not([data-band]):not([disabled])").first.click()
    form.locator("[data-band]:visible:not([disabled])").first.click()
    form.locator('[data-channel="call"]').click()  # VIEWINGTIME 1a: khach phai chon kenh
    form.locator('input[name="consent"]').check()  # RCONSENT C14: khach phai tich o dong y
    form.locator('button[type="submit"]').click()
    site.page.locator('[data-bk-card="pending"]').wait_for(state="visible")
    assert form_hidden(site) and no_bar(site)
    card(site).locator("[data-bk-cancel]").click()
    card(site).locator("[data-bk-cancel-yes]").click()
    site.page.locator('[data-bk-card="cancelled"]').wait_for(state="visible")
    assert visible_form(site) and bar_shown(site)


def test_network_error_does_not_hide_the_form(h, site):
    b = booked(h)
    site.page.route("**/booking-status", lambda r: r.abort())
    open_with_code(site, b["token"], b["lid"], b["code"])
    assert card(site).get_attribute("data-bk-card") == "error"
    assert not form_hidden(site) and visible_form(site) and bar_shown(site)


def test_error_then_retry_recovers_to_hidden(h, site):
    b = booked(h)
    state = {"fail": True}
    site.page.route("**/booking-status", lambda r: r.abort() if state["fail"] else r.continue_())
    open_with_code(site, b["token"], b["lid"], b["code"])
    assert card(site).get_attribute("data-bk-card") == "error" and visible_form(site)
    state["fail"] = False
    card(site).locator("[data-bk-retry]").click()
    site.page.locator('[data-bk-card="pending"]').wait_for(state="visible")
    assert form_hidden(site) and no_bar(site)


def test_gone_booking_404_keeps_the_form(h, site):
    b = booked(h)
    _stub(site, {"error": "not_found"}, status_code=404)
    open_with_code(site, b["token"], b["lid"], b["code"])
    site.page.wait_for_timeout(400)
    assert not form_hidden(site) and visible_form(site)


def test_hiding_is_per_listing_on_a_multi_listing_page(h, site):
    l1, l2 = listing("HIDE Toa 1"), listing("HIDE Toa 2")
    token = share_page([l1, l2])
    b = booked(h, lid=l1, token=token)
    open_with_code(site, token, l1, b["code"])
    site.page.locator('[data-bk-card="pending"]').wait_for(state="attached")
    assert form_hidden(site, l1)
    assert not form_hidden(site, l2)
    site.page.evaluate("location.hash='can-2'")
    assert site.page.locator('#v-can-2 [data-form="book"]').is_visible()
    assert site.page.locator('#v-can-2 [data-actionbar]:visible [data-action="book"]').count() == 1


def test_no_bottom_bar_and_call_icon_stays_in_broker_box(h, site):
    b = booked(h)
    open_with_code(site, b["token"], b["lid"], b["code"])
    card(site)
    assert no_bar(site)
    assert site.page.locator('[data-broker-card] [data-action="call"][data-contact="phone"][href^="tel:"]').count() >= 1


def test_book_jump_button_in_broker_box_scrolls_to_form_and_hides_with_it(h, site):
    b = booked(h)
    open_with_code(site, b["token"], b["lid"], b["code"])
    card(site)
    # lịch đang chờ -> form ẩn -> nút nhảy cũng ẩn
    assert form_hidden(site)
    assert site.page.locator("[data-book-jump]").first.is_hidden()
    # form hiện lại (huỷ) -> nút hiện, trỏ đúng form, bấm thì cuộn tới form
    _stub(site, STATE["cancelled_call"])
    open_with_code(site, b["token"], b["lid"], b["code"])
    card(site)
    btn = site.page.locator("[data-book-jump]").first
    assert btn.is_visible() and btn.get_attribute("data-book-jump") == b["lid"] and "Đặt lịch xem" in btn.inner_text()
    site.page.evaluate("window.scrollTo(0,0)")
    btn.click()
    site.page.wait_for_function("()=>{var r=document.querySelector('[data-form=book]').closest('section').getBoundingClientRect();return r.top<window.innerHeight*0.6;}", timeout=5000)


def test_call_icon_stays_when_booking_is_confirmed(h, site):
    b = booked(h)
    set_vn_clock(h, 2026, 11, 10, 10, 0)
    confirm_at_14(h, b)
    set_vn_clock(h, 2026, 11, 10, 11, 0)
    open_with_code(site, b["token"], b["lid"], b["code"])
    assert card(site).get_attribute("data-bk-card") == "confirmed"
    assert form_hidden(site)
    assert site.page.locator('[data-broker-card] [data-action="call"][data-contact="phone"][href^="tel:"]').count() >= 1
