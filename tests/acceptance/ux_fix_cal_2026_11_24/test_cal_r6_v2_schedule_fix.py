"""R6 (renter availability /v2/schedule/:id, 24/11): two faults seen on shot 18-v2-lich-ranh-da-chon.png.

1. Layout: the old day-matrix column header (Sang / Chieu / Toi, `.schedule-mhead`) is still drawn right on top of
   the day button `[data-schedule-day-open]`. Right: the day-choosing block carries no column header row; band labels
   live only in the hour grid of the open day (`[data-detail-day]`), and no band label box touches the day button.
2. "Today" of the calendar sheet comes from the phone clock (`UI.dayKey(Date.now())`). Right: the server sends the
   Vietnam day it computed (`today`: "YYYY-MM-DD" in GET /api/renter/schedule/:id) and the sheet marks that day.

Real mini app in Chromium 390x844, real server, server clock fixed Tue 03/11/2026 08:00 VN (CB3 / RENTERUI4 harness).
The browser clock is moved to Fri 06/11/2026 12:00 VN so a phone-clock "today" and the server "today" differ.
ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.
"""
import datetime as dt
import pathlib
import re
import sys

import pytest

_ACC = pathlib.Path(__file__).resolve().parent.parent
for _sub in ("renterui4", "cb3", "compare", "ux_fix_cal_2026_11_24"):
    sys.path.insert(0, str(_ACC / _sub))

from rui4_harness import L, RENTER_TG, SCHED_READY, T, app, phone, pick_homes, rw  # noqa: F401,E402
from cal_harness import SHEET, appear  # noqa: E402

VN = dt.timezone(dt.timedelta(hours=7))
OPEN = "[data-schedule-day-open]"
SCHEDULE_API = "/api/renter/schedule/"
SERVER_DAY = "2026-11-03"                                   # cb3 harness BASE_DAY, server clock 08:00 VN
PHONE_TIME = dt.datetime(2026, 11, 6, 12, 0, tzinfo=VN)     # another day, same month as the slots
PHONE_DAY = PHONE_TIME.date().isoformat()
BAND_KEYS = ("morning", "afternoon", "evening")
DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

# every leaf element of the page whose visible text is exactly a band label, with its box and where it sits
LABEL_BOXES = """
(labels) => {
  const out = [];
  for (const el of document.querySelectorAll('[data-schedule-page] *')) {
    if (el.children.length) continue;
    const txt = (el.textContent || '').trim();
    if (!labels.includes(txt)) continue;
    const r = el.getBoundingClientRect();
    if (!r.width || !r.height) continue;
    out.push({text: txt, cls: String(el.className || (el.parentElement && el.parentElement.className) || ''),
              inDetail: !!el.closest('[data-detail-day]'), box: [r.left, r.top, r.right, r.bottom]});
  }
  return out;
}
"""


def _intersects(a, b):
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def get_schedule(app, rid):
    status, body = app.call("GET", SCHEDULE_API + rid, uid=RENTER_TG)
    assert status == 200, (status, body)
    return body


def ready(app, rw, phone, browser_time=None):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone()
    if browser_time is not None:
        p.page.clock.set_system_time(browser_time)
    p.schedule(rid, SCHED_READY)
    return rid, p


def band_labels(app, rid):
    texts = get_schedule(app, rid).get("texts") or {}
    labels = [texts.get("schedule_band_" + k) for k in BAND_KEYS]
    assert all(labels), f"schedule texts lack band labels: {labels}"
    return labels


# ---------------------------------------------------------------- fault 1: column header on the day button
def test_no_band_column_header_outside_the_hour_grid(app, rw, phone):
    """RED: `.schedule-mhead` (Sang / Chieu / Toi) is drawn in `.schedule-days` right before the day button."""
    rid, p = ready(app, rw, phone)
    labels = band_labels(app, rid)
    assert p.page.locator(OPEN).count() == 1, "day button [data-schedule-day-open] missing"
    found = p.page.evaluate(LABEL_BOXES, labels)
    assert found, "no band label is visible at all: the hour grid of the open day lost its labels"
    assert any(f["inDetail"] for f in found), f"band labels must stay in the hour grid of the open day: {found}"
    stray = [f for f in found if not f["inDetail"]]
    assert stray == [], f"band column header outside the hour grid (old day matrix leftover): {stray}"
    assert p.page.locator(".schedule-days .schedule-mhead").count() == 0, \
        "the day-choosing block still renders the column header row .schedule-mhead"


def test_no_band_label_box_touches_the_day_button(app, rw, phone):
    """RED: the header row is glued on top of the day button; no band label box may touch the button box
    (grown by 4 px, so 'glued on top' counts, not only a strict overlap)."""
    rid, p = ready(app, rw, phone)
    labels = band_labels(app, rid)
    btn = p.page.locator(OPEN)
    assert btn.count() == 1, "day button [data-schedule-day-open] missing"
    r = btn.bounding_box()
    assert r and r["width"] > 0 and r["height"] > 0, r
    pad = 4
    box = [r["x"] - pad, r["y"] - pad, r["x"] + r["width"] + pad, r["y"] + r["height"] + pad]
    found = p.page.evaluate(LABEL_BOXES, labels)
    assert found, "no band label is visible at all"
    touching = [f for f in found if _intersects(f["box"], box)]
    assert touching == [], f"band labels touch/overlap the day button {box}: {touching}"


# ---------------------------------------------------------------- fault 2: today from the server, not the phone
def test_schedule_api_sends_the_server_vietnam_day(app, rw):
    """RED: GET /api/renter/schedule/:id has no `today`; it must be the server's Vietnam day as YYYY-MM-DD."""
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    body = get_schedule(app, rid)
    assert "today" in body, f"schedule JSON has no 'today' field; keys: {sorted(body)}"
    assert isinstance(body["today"], str) and DAY_RE.match(body["today"]), body["today"]
    assert body["today"] == SERVER_DAY, (body["today"], SERVER_DAY)


def test_sheet_marks_the_server_day_as_today_not_the_phone_day(app, rw, phone):
    """RED: the sheet's today mark follows Date.now() of the phone (06/11) instead of the server day (03/11)."""
    rid, p = ready(app, rw, phone, browser_time=PHONE_TIME)
    phone_day = p.page.evaluate("new Date(Date.now() + 7 * 3600e3).toISOString().slice(0, 10)")   # VN day, like UI.dayKey
    assert phone_day == PHONE_DAY, f"control: the browser clock was not moved ({phone_day})"
    assert p.page.locator(OPEN).count() == 1, "day button [data-schedule-day-open] missing"
    p.page.locator(OPEN).click()
    appear(p.page, SHEET, "[data-schedule-day-open] did not open the calendar sheet")
    cells = p.page.eval_on_selector_all(SHEET + " [data-dpk-day]", "els => els.map(e => e.getAttribute('data-dpk-day'))")
    assert cells and SERVER_DAY in cells and PHONE_DAY in cells, f"control: sheet does not show November 2026: {cells[:5]}"
    marked = p.page.eval_on_selector_all(SHEET + " [data-dpk-today]", "els => els.map(e => e.getAttribute('data-dpk-day'))")
    assert PHONE_DAY not in marked, f"sheet marks the phone day {PHONE_DAY} as today: {marked}"
    assert marked == [SERVER_DAY], f"sheet must mark the server day {SERVER_DAY} as today, got {marked}"


# ---------------------------------------------------------------- fault 3 (Khanh 25/11): /s/ bottom Call bar
# A cancelled viewing (by the broker or by the renter) hides the page's bottom Call button ([data-actionbar]
# [data-action="call"]), not only the Call button of the booking card. Other states keep today's behaviour.
from cal_harness import BROKER, booked, card, h, open_with_code, set_vn_clock, site  # noqa: E402,F401

BAR_CALL = '[data-actionbar] [data-action="call"]'
BAR_CALL_SHOWN = """
() => [...document.querySelectorAll('[data-actionbar] [data-action="call"]')]
  .filter(e => e.checkVisibility() && e.getBoundingClientRect().height > 0).length
"""


@pytest.fixture
def s_site(h, request):
    """The `site` fixture starts its own sync Playwright; close the shared one the mini-app Phone tests of this module
    left running first (compare_harness keeps one per module), or Playwright refuses a second sync loop."""
    from compare_harness import shutdown_shared_browser
    shutdown_shared_browser()
    return request.getfixturevalue("site")


def _bar_calls_shown(site, state):
    c = card(site)                                    # wait for booking-status to be applied
    assert c.get_attribute("data-bk-card") == state, c.get_attribute("data-bk-card")
    assert site.page.locator(BAR_CALL).count() >= 1, "control: the broker has a number, the page ships a bottom Call"
    return site.page.evaluate(BAR_CALL_SHOWN)


def test_s_page_cancelled_by_broker_hides_the_bottom_call_bar(h, s_site):
    """RED: bkVis(l, false) for 'cancelled' shows the bottom bar again with its Call button."""
    from listings import write_core
    b = booked(h)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    assert write_core.close_viewing(BROKER, b["viewing_id"], "cancelled", origin="broker").get("ok")
    open_with_code(s_site, b["token"], b["lid"], b["code"])
    assert _bar_calls_shown(s_site, "cancelled") == 0, "cancelled by broker: the bottom Call button is still shown"


def test_s_page_cancelled_by_renter_hides_the_bottom_call_bar(h, s_site):
    """RED: same path; the renter cancels the pending viewing from the card on the page."""
    from ux_harness import Web
    b = booked(h)
    with Web() as w:
        st, body = w.call("POST", f"/s/{b['token']}/booking-cancel", {"code": b["code"], "lang": "vi"})
    assert st == 200 and body.get("state") == "cancelled", (st, body)
    open_with_code(s_site, b["token"], b["lid"], b["code"])
    assert _bar_calls_shown(s_site, "cancelled") == 0, "cancelled by renter: the bottom Call button is still shown"


def test_guard_s_page_without_booking_keeps_the_bottom_call(h, s_site):
    """GUARD (green): no booking code on this phone -> the bottom bar keeps Book + Call as today."""
    b = booked(h)
    s_site.page.goto(f"{s_site.base}/s/{b['token']}")
    s_site.page.wait_for_selector("[data-actionbar]", state="visible")
    assert s_site.page.locator(BAR_CALL).count() >= 1
    assert s_site.page.evaluate(BAR_CALL_SHOWN) >= 1, "no booking: the bottom Call button must stay"


def test_guard_s_page_pending_and_confirmed_keep_the_bottom_call(h, s_site):
    """GUARD (green): pending and confirmed keep the bottom Call button (Book hidden, Call alone) as today."""
    b = booked(h)
    open_with_code(s_site, b["token"], b["lid"], b["code"])
    assert _bar_calls_shown(s_site, "pending") >= 1, "pending: the bottom Call button must stay"
    set_vn_clock(h, 2026, 11, 10, 10, 0)
    h.tap(BROKER, f"vw:cfh:14:{b['viewing_id']}")
    set_vn_clock(h, 2026, 11, 10, 11, 0)
    s_site.page.reload()
    assert _bar_calls_shown(s_site, "confirmed") >= 1, "confirmed: the bottom Call button must stay"
