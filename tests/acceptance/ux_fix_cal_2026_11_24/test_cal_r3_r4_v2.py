"""R3 (renter availability /v2/schedule/:id) and R4 (move_in on /v2/request/:id): self-drawn calendar sheet.
Real mini app (index.html + v2 scripts) in Chromium 390x844 with a fake Telegram, real server, fixed server clock
Tue 03/11/2026 08:00 VN (CB3 / RENTERUI4 harness). Spec: docs/specs/ux-fix-cal-2026-11-24.md R3, R4.
"""
import datetime as dt
import pathlib
import sys

for _sub in ("renterui4", "cb3", "compare"):
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / _sub))

from rui4_harness import L, SCHED_READY, T, app, get_times, phone, pick_homes, rw  # noqa: F401,E402
from cal_harness import SHEET, appear, day_cells, gone  # noqa: E402

VN = dt.timezone(dt.timedelta(hours=7))
OPEN = "[data-schedule-day-open]"


def slot_days(app, rid):
    status, body = get_times(app, rid)
    assert status == 200, (status, body)
    return sorted({dt.datetime.fromtimestamp(int(s["slot_at"]), VN).date().isoformat() for s in body["slots"]})


def ready(app, rw, phone):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone()
    p.schedule(rid, SCHED_READY)
    return rid, p


def open_day_sheet(p):
    assert p.page.locator(OPEN).count() == 1, "[data-schedule-day-open] missing: the day rows are not replaced by a calendar sheet"
    p.page.locator(OPEN).click()
    appear(p.page, SHEET, "[data-schedule-day-open] did not open the calendar sheet")


# ---------------------------------------------------------------- R3
def test_day_button_opens_sheet_and_only_days_with_slots_are_tappable(app, rw, phone):
    """RED: no [data-schedule-day-open] / sheet yet; the sheet's enabled days == days the server returned slots for."""
    rid, p = ready(app, rw, phone)
    days = slot_days(app, rid)
    assert len(days) >= 3, days
    open_day_sheet(p)
    first_month = days[0][:7]
    assert p.page.get_attribute(SHEET + " [data-dpk-month]", "data-dpk-month") == first_month
    on = [d for d in day_cells(p.page, "on") if d.startswith(first_month)]
    assert on == [d for d in days if d.startswith(first_month)], (on, days)
    off = day_cells(p.page, "off")
    missing = [d for d in off if d in days]
    assert missing == [], f"days with slots are locked: {missing}"
    # a calendar day inside the range but without slots is locked, not just absent
    lo, hi = dt.date.fromisoformat(days[0]), dt.date.fromisoformat(days[-1])
    gaps = [(lo + dt.timedelta(n)).isoformat() for n in range((hi - lo).days + 1)
            if (lo + dt.timedelta(n)).isoformat() not in days]
    for g in gaps:
        if g.startswith(first_month):
            assert g in off, f"{g} has no slots but is tappable"


def test_tapping_an_allowed_day_closes_the_sheet_and_shows_its_hours(app, rw, phone):
    """RED: one tap on a day with slots applies at once and shows that day's detail with [data-slot] chips."""
    rid, p = ready(app, rw, phone)
    day = slot_days(app, rid)[-1]
    open_day_sheet(p)
    p.page.locator(f'{SHEET} [data-dpk-day="{day}"]').click()
    gone(p.page, SHEET, "sheet stayed open after the day tap")
    detail = p.page.locator(f'[data-detail-day="{day}"]')
    assert detail.count() == 1, "the chosen day's hours are not shown"
    assert detail.locator("[data-slot]").count() >= 1


def test_tapping_a_locked_day_changes_nothing(app, rw, phone):
    """RED: a day without slots is inert."""
    rid, p = ready(app, rw, phone)
    days = slot_days(app, rid)
    open_day_sheet(p)
    locked = [d for d in day_cells(p.page, "off") if d.startswith(days[0][:7])][0]
    p.page.locator(f'{SHEET} [data-dpk-day="{locked}"]').click(force=True)
    assert p.page.locator(SHEET).is_visible()
    assert p.page.locator(f'[data-detail-day="{locked}"]').count() == 0


def test_guard_slot_chips_and_bands_keep_working(app, rw, phone):
    """GUARD (green): the page still ships hour chips for the open day and the actionbar count strip."""
    rid, p = ready(app, rw, phone)
    assert p.page.locator("[data-schedule-page] [data-slot]").count() >= 1
    assert p.page.locator("[data-schedule-count]").count() == 1


# ---------------------------------------------------------------- R4
def test_move_in_is_not_a_native_date_input_and_opens_the_sheet(app, rw, phone):
    """RED: move_in is type=date today (native picker, English placeholder); must become a readonly text field + sheet."""
    rid, _, _ = rw.one_home_request(L, lang="vi", building_name="Monarchy", area_m2=68, bedrooms=2)
    p = phone()
    p.page.goto(p.base + "/v2/request/" + rid, wait_until="domcontentloaded")
    p.page.wait_for_selector(".tn-form", timeout=8000)
    field = '[data-row="move_in"] [name="move_in"]'
    assert p.page.get_attribute(field, "type") != "date", "move_in still uses the native date input"
    p.page.locator(field).click(force=True)
    appear(p.page, SHEET, "tapping move_in did not open the calendar sheet")


def test_move_in_pick_writes_the_value_and_fires_change(app, rw, phone):
    """RED: the picked ISO day lands in the input, input+change events fire, sheet closes; past days are locked."""
    rid, _, _ = rw.one_home_request(L, lang="vi", building_name="Monarchy", area_m2=68, bedrooms=2)
    p = phone()
    p.page.goto(p.base + "/v2/request/" + rid, wait_until="domcontentloaded")
    p.page.wait_for_selector(".tn-form", timeout=8000)
    field = '[data-row="move_in"] [name="move_in"]'
    p.page.evaluate("f => { window.__ev = []; const e = document.querySelector(f);"
                    " ['input','change'].forEach(k => e.addEventListener(k, () => window.__ev.push(k))); }", field)
    p.page.locator(field).click(force=True)
    appear(p.page, SHEET, "tapping move_in did not open the calendar sheet")
    today_cell = p.page.locator(SHEET + " [data-dpk-today]")
    assert today_cell.count() == 1
    past = p.page.eval_on_selector_all(".dpk [data-dpk-day]:not([disabled])", "e => e.map(x => x.dataset.dpkDay)")
    today = today_cell.get_attribute("data-dpk-day")
    assert past and min(past) >= today, "days before today must be locked"
    pick = max(past)
    p.page.locator(f'{SHEET} [data-dpk-day="{pick}"]').click()
    gone(p.page, SHEET, "sheet stayed open")
    assert p.page.input_value(field) == pick
    ev = p.page.evaluate("window.__ev")
    assert "input" in ev and "change" in ev, ev
