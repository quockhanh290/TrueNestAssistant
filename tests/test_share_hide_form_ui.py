"""Public /s/<token> page: the booking form hides while a pending/confirmed booking exists (Khanh 24/11).

Rule: pending / confirmed -> the form section of THAT listing is hidden (the Call button in the broker block
stays); cancelled / expired / declined / too late (can_cancel=false) -> the form is back so the renter can
book again; loading and network error never hide the form. Same harness as test_share_status_card_ui.py.
SNOBAR 07/12 (Khanh: "Sao có 2 nút vậy? Vậy bỏ nút ở đáy đi"): the page has no pinned bar in any state; the in-page
form is the only way to book.
M-MAUD 11/12 (Khanh duyệt s-2/s-4): a one-home link has NO in-page form any more; its booking way is ONE bottom button
«Đặt lịch xem» that opens the shared confirm step. The rule of this file is unchanged and now applies to that button:
pending / confirmed (still cancellable) -> hidden; cancelled / expired / declined / too late / loading / network error ->
shown. «form_hidden» / «visible_form» below therefore read the bottom button. SNOBAR's "no bar" still holds for the old
action bar / jump button ([data-actionbar], [data-book-jump]), which stay gone.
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
BOOK = "[data-bar-book]"            # M-MAUD 11/12: the one booking way of a one-home link


def form_hidden(site, lid=None):
    """The booking way of the home is hidden (the bottom «Đặt lịch xem», or the whole bar)."""
    site.page.wait_for_timeout(150)
    return not site.page.locator(BOOK).first.is_visible()


def no_bar(site):
    """SNOBAR 07/12: không có thanh đáy trong trang (kể cả ẩn), không có nút nhảy «Đặt lịch xem»."""
    return (site.page.locator('[data-actionbar]').count() == 0
            and site.page.locator('[data-book-jump]').count() == 0)


def visible_form(site):
    site.page.wait_for_timeout(150)
    return site.page.locator(BOOK).first.is_visible()


def open_confirm(site):
    """Tap «Đặt lịch xem»: the shared confirm step with its form (fresh fields)."""
    site.page.locator(BOOK).first.click()
    site.page.locator("#v-bk").wait_for(state="visible")
    return site.page.locator('#v-bk form[data-form="bookall"]')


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
    assert no_bar(site) and site.page.locator(BOOKBTN).count() == 0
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
    assert not form_hidden(site) and visible_form(site) and no_bar(site)


@pytest.mark.parametrize("key,shown", [("expired", "expired"), ("past", "confirmed")])
def test_expired_and_past_viewing_show_form_again(h, site, key, shown):
    b = booked(h)
    _stub(site, STATE[key])
    open_with_code(site, b["token"], b["lid"], b["code"])
    assert card(site).get_attribute("data-bk-card") == shown
    assert not form_hidden(site) and visible_form(site) and no_bar(site)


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
    assert visible_form(site) and no_bar(site)
    form = open_confirm(site)
    assert form.locator("[data-fields]").first.is_visible(), "fresh fields, not the old sent message"
    assert form.locator("[data-state=sent]").first.is_hidden()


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
    form = open_confirm(site)
    form.locator('input[name="name"]').fill("Khach Thu")
    form.locator('input[name="phone"]').fill("0938471256")
    form.locator("[data-day]:not([data-band]):not([disabled])").first.click()
    form.locator("[data-band]:visible:not([disabled])").first.click()
    form.locator('[data-channel="call"]').click()  # VIEWINGTIME 1a: khach phai chon kenh
    form.locator('input[name="consent"]').check()  # RCONSENT C14: khach phai tich o dong y
    form.locator('button[type="submit"]').click()
    site.page.locator("[data-sent-back]").click()                      # the shared sent screen, then back to the home
    site.page.locator('#v-can-1 [data-bk-card="pending"]').wait_for(state="visible")
    assert form_hidden(site) and no_bar(site)
    card(site).locator("[data-bk-cancel]").click()
    card(site).locator("[data-bk-cancel-yes]").click()
    site.page.locator('[data-bk-card="cancelled"]').wait_for(state="visible")
    assert visible_form(site) and no_bar(site)


def test_network_error_does_not_hide_the_form(h, site):
    b = booked(h)
    site.page.route("**/booking-status", lambda r: r.abort())
    open_with_code(site, b["token"], b["lid"], b["code"])
    assert card(site).get_attribute("data-bk-card") == "error"
    assert not form_hidden(site) and visible_form(site) and no_bar(site)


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
    # BOOKALL 08/12: a many-homes link has no per-home form any more (the one form is on the list page); the same rule
    # shows as: the booked home carries its request (card on the list, mark locked, state on its detail), the other
    # home can still be added to the viewing list.
    site.page.locator('[data-bk-card="pending"]').wait_for(state="attached")
    assert site.page.locator('[data-form="book"]').count() == 0
    assert site.page.locator(f'#v-list .bk2-bm[data-bm="{l1}"]').get_attribute("aria-pressed") == "true"
    assert site.page.locator(f'#v-list .bk2-bm[data-bm="{l2}"]').get_attribute("aria-pressed") == "false"
    site.page.evaluate("location.hash='can-1'")
    assert site.page.locator('#v-can-1 [data-pick-state]').is_visible()
    assert site.page.locator('[data-bar-pill]').is_disabled()              # P1: the pinned bar shows the state, no add button
    site.page.evaluate("location.hash='can-2'")
    assert site.page.locator(f'[data-bar-pill][data-bm="{l2}"]').is_visible()
    assert no_bar(site)


def test_no_bottom_bar_and_call_icon_stays_in_broker_box(h, site):
    b = booked(h)
    open_with_code(site, b["token"], b["lid"], b["code"])
    card(site)
    assert no_bar(site)
    assert site.page.locator('[data-broker-card] [data-action="call"][data-contact="phone"][href^="tel:"]').count() >= 1


def test_form_is_the_only_booking_way_while_hidden_and_shown_again(h, site):
    """SNOBAR 07/12: không còn nút nhảy/thanh đáy; form ẩn khi lịch chờ, hiện lại khi huỷ, lúc nào cũng không có thanh."""
    b = booked(h)
    open_with_code(site, b["token"], b["lid"], b["code"])
    card(site)
    assert form_hidden(site) and no_bar(site)
    _stub(site, STATE["cancelled_call"])
    open_with_code(site, b["token"], b["lid"], b["code"])
    card(site)
    assert visible_form(site) and no_bar(site)
    assert site.page.locator(BOOK).first.get_attribute("data-bar-book") == b["lid"]


def test_call_icon_stays_when_booking_is_confirmed(h, site):
    b = booked(h)
    set_vn_clock(h, 2026, 11, 10, 10, 0)
    confirm_at_14(h, b)
    set_vn_clock(h, 2026, 11, 10, 11, 0)
    open_with_code(site, b["token"], b["lid"], b["code"])
    assert card(site).get_attribute("data-bk-card") == "confirmed"
    assert form_hidden(site)
    assert site.page.locator('[data-broker-card] [data-action="call"][data-contact="phone"][href^="tel:"]').count() >= 1
