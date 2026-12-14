"""R2: /s/ booking form = 3 quick day chips (Hom nay / Mai / Kia) + "Ngay khac" opening the self-drawn calendar sheet.
Real server (fake VN clock Tue 10/11/2026 08:00 unless a test moves it) + real Chromium 390x844 (tests/test_share_status_card_ui.py).
The device clock is NOT the server clock (real date is later), so every "today" below proves the server date is used.
"""
import json
import re

import pytest

from cal_harness import (HEX, SHEET, appear, day_cells, gone, h, listing, set_vn_clock, share_page, site)  # noqa: F401
from ux_harness import Web

FORM = '[data-form="bookall"]'   # BOOKALL 08/12: the confirm step's form (multi) is data-form="bookall"
QUICK = FORM + " [data-day]:not([data-band])"
MORE = FORM + " [data-day-more]"
PHONE = "0901234567"


def open_share(h, site, lang=None, clock=None):
    if clock:
        set_vn_clock(h, *clock)
    lid = listing("CAL Toa A")
    token = share_page([lid])
    site.taps = 0
    site.page.goto(f"{site.base}/s/{token}" + (f"?lang={lang}" if lang else ""))
    # BOOKALL 08/12 (6ee822cb) + M-MAUD 11/12: the form lives in the confirm step (#v-bk, hidden). A one-home link
    # opens on the home's detail whose pinned bar has «Đặt lịch xem» ([data-bar-book]): one tap adds the home and
    # opens the confirm step. That tap is the page's own entry to the form, not a tap of the day picker.
    site.page.locator("[data-bar-book]:visible").first.click()
    site.page.wait_for_selector(FORM)
    site.token = token
    return token


def tap(site, selector):
    site.page.locator(selector).first.click()
    site.taps += 1


def open_sheet(site):
    assert site.page.locator(MORE).count() == 1, "no 'Ngày khác' chip ([data-day-more]) in the booking form"
    tap(site, MORE)
    appear(site.page, SHEET, "'Ngày khác' did not open the calendar sheet (.dpk[data-dpk])")


def submit_capture(site, day, band):
    tap(site, f'[data-band="{band}"][data-day="{day}"]')
    site.page.fill(FORM + ' [name="name"]', "Khach Cal")
    site.page.fill(FORM + ' [name="phone"]', PHONE)
    site.page.click(FORM + ' [data-channel="call"]')  # VIEWINGTIME 1a: khach phai chon kenh
    site.page.check(FORM + ' input[name="consent"]')  # RCONSENT C14: khach phai tich o dong y
    with site.page.expect_request(lambda r: r.url.endswith("/book") and r.method == "POST") as info:
        site.page.click(FORM + ' button[type="submit"]')
    return json.loads(info.value.post_data)


# ---------------------------------------------------------------- GUARDS (green now, must stay green)
def test_guard_day_chip_then_band_posts_preferred_date_and_band(h, site):
    open_share(h, site)
    tap(site, FORM + ' [data-day="2026-11-11"]:not([data-band])')
    assert site.page.locator('[data-slots-for="2026-11-11"]').is_visible()
    body = submit_capture(site, "2026-11-11", "afternoon")
    assert body.get("preferred_date") == "2026-11-11" and body.get("band") == "afternoon", body


def test_guard_band_buttons_keep_data_day_and_disabled_for_passed_part(h, site):
    """08:00: today's morning (09-11h, needs 4 h notice) is not bookable, afternoon is; all 7 days keep slot groups."""
    open_share(h, site)
    assert site.page.locator('[data-band="morning"][data-day="2026-11-10"]').is_disabled()
    assert site.page.locator('[data-band="afternoon"][data-day="2026-11-10"]').is_enabled()
    assert site.page.locator("[data-slots-for]").count() == 7


# ---------------------------------------------------------------- the quick chips
def test_three_quick_chips_and_one_more_chip(h, site):
    """RED: today the form has 7 weekday chips and no 'Ngay khac' chip."""
    open_share(h, site)
    days = site.page.eval_on_selector_all(QUICK, "els => els.map(e => e.dataset.day)")
    assert days == ["2026-11-10", "2026-11-11", "2026-11-12"], days
    texts = site.page.eval_on_selector_all(QUICK, "els => els.map(e => e.innerText)")
    assert "Hôm nay" in texts[0] and "Mai" in texts[1] and "Kia" in texts[2], texts
    assert site.page.locator(MORE).count() == 1 and "Ngày khác" in site.page.locator(MORE).inner_text()


def test_server_sends_today_last_day_and_usable_days(h):
    """RED: the form has no data-today / data-last / data-usable-days yet (today comes from the server, not Date)."""
    lid = listing("CAL Toa B")
    token = share_page([lid])
    with Web() as w:
        st, html = w.page(token)
    assert st == 200
    form = re.search(r"<form[^>]*data-form=\"bookall\"[^>]*>", html).group(0)       # BOOKALL 08/12: the confirm step's form
    assert 'data-today="2026-11-10"' in form, form
    assert 'data-last="2026-11-16"' in form, form
    m = re.search(r'data-usable-days="([^"]*)"', form)
    assert m, form
    assert m.group(1).split(",") == [f"2026-11-{d}" for d in range(10, 17)], m.group(1)


# ---------------------------------------------------------------- the sheet
def test_more_chip_opens_sheet_with_server_today(h, site):
    """RED: no sheet. Device date is not 10/11/2026, so a today marker on 2026-11-10 proves the server date."""
    open_share(h, site)
    open_sheet(site)
    p = site.page
    assert p.get_attribute(SHEET + " [data-dpk-today]", "data-dpk-day") == "2026-11-10"
    assert p.get_attribute(SHEET + " [data-dpk-month]", "data-dpk-month") == "2026-11"
    assert set(day_cells(p, "on")) == {f"2026-11-{d}" for d in range(10, 17)}, day_cells(p, "on")


def test_pick_in_sheet_applies_at_once_in_two_taps_and_posts_it(h, site):
    """RED: 'Ngay khac' (tap 1) + a day (tap 2) = chosen; no OK button; sheet closes; payload carries the day."""
    open_share(h, site)
    open_sheet(site)
    assert site.page.locator(SHEET + " [data-dpk-ok]").count() == 0, "no OK button: a day tap applies at once"
    tap(site, SHEET + ' [data-dpk-day="2026-11-14"]')
    gone(site.page, SHEET, "sheet did not close after the day tap")
    assert site.taps == 2, site.taps
    assert site.page.locator('[data-slots-for="2026-11-14"]').is_visible()
    assert site.page.locator('[data-slots-for="2026-11-10"]').is_hidden()
    more = site.page.locator(MORE)
    assert more.get_attribute("aria-pressed") == "true" and "14/11" in more.inner_text()
    assert site.page.locator(QUICK + '[aria-pressed="true"]').count() == 0
    body = submit_capture(site, "2026-11-14", "morning")
    assert body.get("preferred_date") == "2026-11-14" and body.get("band") == "morning", body


def test_pick_a_quick_day_inside_the_sheet_lights_the_quick_chip(h, site):
    """RED: picking Mai (11-11) in the sheet selects the Mai chip, not 'Ngay khac'."""
    open_share(h, site)
    open_sheet(site)
    tap(site, SHEET + ' [data-dpk-day="2026-11-11"]')
    gone(site.page, SHEET, "sheet did not close")
    assert site.page.locator(FORM + ' [data-day="2026-11-11"]:not([data-band])').get_attribute("aria-pressed") == "true"
    assert site.page.locator(MORE).get_attribute("aria-pressed") != "true"


def test_days_outside_the_7_day_window_are_locked_and_do_nothing(h, site):
    """RED: 09/11 (past) and 17/11 (day 8) disabled; both neighbour months fully locked; tapping a locked day is a no-op."""
    open_share(h, site)
    open_sheet(site)
    p = site.page
    off = set(day_cells(p, "off"))
    assert {"2026-11-09", "2026-11-17", "2026-11-01", "2026-11-30"} <= off, off
    assert p.is_disabled(SHEET + " [data-dpk-prev]") and p.is_disabled(SHEET + " [data-dpk-next]")
    p.locator(SHEET + ' [data-dpk-day="2026-11-17"]').click(force=True)
    assert p.locator(SHEET).is_visible(), "a locked day must not close or apply"
    assert p.locator(FORM + " [data-slots-for]:not([hidden])").get_attribute("data-slots-for") == "2026-11-10"


def test_today_at_2100_is_locked_and_default_moves_to_tomorrow(h, site):
    """RED: 21:00 VN, every part of today needs 4 h notice -> Hom nay chip + sheet cell locked, default day = Mai."""
    open_share(h, site, clock=(2026, 11, 10, 21, 0))
    assert site.page.locator(FORM + ' [data-day="2026-11-10"]:not([data-band])').is_disabled()
    assert site.page.locator(FORM + ' [data-day="2026-11-11"]:not([data-band])').get_attribute("aria-pressed") == "true"
    open_sheet(site)
    assert "2026-11-10" in day_cells(site.page, "off")
    assert site.page.locator(SHEET + " [data-dpk-today]").get_attribute("data-dpk-day") == "2026-11-10"


def test_saturday_window_crosses_the_month(h, site):
    """RED: Sat 28/11 + 6 days = Fri 04/12. Next month enabled; only 01-04/12 are tappable there."""
    open_share(h, site, clock=(2026, 11, 28, 8, 0))
    assert site.page.eval_on_selector_all(QUICK, "els => els.map(e => e.dataset.day)") == \
        ["2026-11-28", "2026-11-29", "2026-11-30"]
    open_sheet(site)
    p = site.page
    assert p.is_enabled(SHEET + " [data-dpk-next]")
    tap(site, SHEET + " [data-dpk-next]")
    assert p.get_attribute(SHEET + " [data-dpk-month]", "data-dpk-month") == "2026-12"
    assert set(day_cells(p, "on")) == {f"2026-12-0{d}" for d in range(1, 5)}, day_cells(p, "on")
    tap(site, SHEET + ' [data-dpk-day="2026-12-04"]')
    gone(p, SHEET, "sheet did not close")
    assert p.locator('[data-slots-for="2026-12-04"]').is_visible()


@pytest.mark.parametrize("how", ["close", "scrim", "escape"])
def test_closing_the_sheet_changes_nothing(h, site, how):
    """RED: x button, outside tap and Escape close the sheet without applying a day."""
    open_share(h, site)
    open_sheet(site)
    if how == "close":
        site.page.click(SHEET + " [data-dpk-close]")
    elif how == "scrim":
        site.page.mouse.click(195, 40)
    else:
        site.page.keyboard.press("Escape")
    gone(site.page, SHEET, f"{how} did not close the sheet")
    assert site.page.locator(FORM + " [data-slots-for]:not([hidden])").get_attribute("data-slots-for") == "2026-11-10"


def test_storage_blocked_page_and_sheet_still_work(h, site):
    """RED: localStorage throws; no pageerror, and the sheet still opens (picker must not need storage)."""
    errors = []
    site.page.on("pageerror", lambda e: errors.append(str(e)))
    site.page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})")
    open_share(h, site)
    open_sheet(site)
    tap(site, SHEET + ' [data-dpk-day="2026-11-12"]')
    assert errors == [], errors


# ---------------------------------------------------------------- languages
KEYS = ["r_day_today", "r_day_tomorrow", "r_day_after", "r_day_other", "dpk_title", "dpk_close", "dpk_prev",
        "dpk_next", "dpk_today"] + [f"dpk_month_{i}" for i in range(1, 13)]


@pytest.mark.parametrize("lang", ["en", "ko", "zh", "ru"])
def test_labels_exist_and_differ_from_vietnamese(lang):
    """RED: the keys are not in share_text.py yet."""
    import share_text
    for key in KEYS:
        assert key in share_text.TEXT["vi"], f"missing key {key}"
        assert share_text.TEXT[lang].get(key, "").strip(), f"{lang} lacks {key}"
    same = [k for k in KEYS if share_text.TEXT[lang][k] == share_text.TEXT["vi"][k]]
    assert same == [], f"{lang} still equals Vietnamese for {same}"


@pytest.mark.parametrize("lang", ["en", "ko", "zh", "ru"])
def test_sheet_speaks_the_page_language(h, site, lang):
    """RED: chips + sheet labels come from share_text in the page language, not hard-coded Vietnamese."""
    import share_text
    open_share(h, site, lang=lang)
    first = site.page.locator(QUICK).first.inner_text()
    assert share_text.text(lang, "r_day_today") in first, first
    assert share_text.text(lang, "r_day_other") in site.page.locator(MORE).inner_text()
    open_sheet(site)
    p = site.page
    assert p.get_attribute(SHEET + " [data-dpk-close]", "aria-label") == share_text.text(lang, "dpk_close")
    assert p.get_attribute(SHEET + " [data-dpk-next]", "aria-label") == share_text.text(lang, "dpk_next")
    assert share_text.text(lang, "dpk_month_11") in p.inner_text(SHEET + " [data-dpk-month]")
    assert "Hôm nay" not in p.inner_text(SHEET) and "Đóng" not in p.inner_text(SHEET)


# ---------------------------------------------------------------- colours
def test_no_new_hex_in_the_page_css_or_the_picker_css():
    """RED: PAGE_CSS has 0 hex today (baseline) and must stay 0; the picker css must exist and have 0 hex too."""
    import share
    from cal_harness import SHARED_CSS
    assert HEX.findall(share.PAGE_CSS) == []
    assert SHARED_CSS.exists(), "webapp/static/shared/day-picker.css missing"
    assert HEX.findall(SHARED_CSS.read_text(encoding="utf-8")) == []
