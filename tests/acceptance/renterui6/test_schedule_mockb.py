"""Dat lich xem /v2/schedule/:id ve mau B (15/11/2026): luoi ngay x buoi, "x/n" moi o, dai "N da chon", dau gon.

Y nghia, khong phai markup: lua chon o luoi phai ra DUNG cac khung gio nhu ban cu (moi gio chon = mot slot_at, chi gio
con 'free', quy tac >= 4 gio do may chu quyet), payload POST khong doi. Chay JS that trong Chromium 390x844 voi may chu that.
"""
import datetime as dt
import json
import pathlib
import re
import sys

for _sub in ("renterui4", "cb3", "compare"):
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / _sub))

from rui4_harness import (BAR_BTN, DAY_AFTER, L, MAIN, SCHED_READY, T, TOMORROW, app, digits, get_times, phone,  # noqa: F401
                          pick_homes, rect, rw, vn_ts)

DAY = "[data-schedule-page] [data-detail-day]"
HOURS = {"morning": (9, 10, 11), "afternoon": (13, 14, 15, 16), "evening": (18, 19)}


def ready(app, rw, phone):
    rid, _, _ = rw.scene()
    pick_homes(app, rid, L, T)
    p = phone()
    p.schedule(rid, SCHED_READY)
    return rid, p


def api_slots(app, rid):
    status, body = get_times(app, rid)
    assert status == 200, (status, body)
    return body["slots"]


def sent_body(p):
    """Tap the bottom button and return the JSON the page POSTs."""
    with p.page.expect_request(lambda r: "/api/renter/schedule/" in r.url and r.method == "POST") as info:
        p.tap(MAIN)
    return json.loads(info.value.post_data)


def vn_hour(ts):
    return dt.datetime.fromtimestamp(ts, dt.timezone(dt.timedelta(hours=7))).hour


def choose_day(p, selector):
    # Khanh 24/11: lịch tự vẽ; chỉ đổi cách chọn ngày, không đổi ý nghĩa ca kiểm.
    day = re.search(r'data-day="([^"]+)', selector).group(1)
    p.tap('[data-schedule-day-open]')
    p.tap(f'.dpk [data-dpk-day="{day}"]')
    return day


def choose_some(p):
    """Tomorrow morning (band), day-after 14:00 (single chip), day-after evening (band)."""
    day = choose_day(p, TOMORROW)
    p.tap(f'[data-detail-day="{day}"] [data-band="morning"]')
    day = choose_day(p, DAY_AFTER)
    p.tap(f'[data-slot="{int(vn_ts(2, 14))}"]')
    p.tap(f'[data-detail-day="{day}"] [data-band="evening"]')


def expected_for(slots):
    want = set()
    for s in slots:
        ts, h = int(s["slot_at"]), vn_hour(int(s["slot_at"]))
        day1 = vn_ts(1, 0) <= ts < vn_ts(2, 0)
        day2 = vn_ts(2, 0) <= ts < vn_ts(3, 0)
        if s["state"] != "free":
            continue
        if (day1 and h in HOURS["morning"]) or (day2 and (h == 14 or h in HOURS["evening"])):
            want.add(ts)
    return sorted(want)


def test_grid_sends_exactly_the_slots_of_the_chosen_cells(app, rw, phone):
    rid, p = ready(app, rw, phone)
    want = expected_for(api_slots(app, rid))
    assert len(want) == 3 + 1 + 2, ("set-up: 3 morning hours + 14:00 + 2 evening hours are free", want)
    choose_some(p)
    body = sent_body(p)
    assert sorted(int(x) for x in body["slots"]) == want, (body["slots"], want)
    assert set(body) >= {"slots", "channel", "contact"}, "same payload shape as before the grid"


def test_a_band_cell_never_sends_a_locked_hour(app, rw, phone):
    rid, p = ready(app, rw, phone)
    slots = api_slots(app, rid)
    locked = {int(s["slot_at"]) for s in slots if s["state"] != "free"}
    assert locked, "set-up: today's early hours are inside the 4 hour rule"
    days = sorted({dt.datetime.fromtimestamp(int(s["slot_at"]), dt.timezone(dt.timedelta(hours=7))).strftime("%Y-%m-%d") for s in slots})
    for day in days:
        choose_day(p, f'[data-day="{day}"]')
        for band in ("morning", "afternoon", "evening"):
            cell = p.page.locator(f'{DAY}[data-detail-day="{day}"] [data-band="{band}"]:not([disabled])')
            if cell.count(): cell.click()
    body = sent_body(p)
    sent = {int(x) for x in body["slots"]}
    assert sent and not (sent & locked), "the 4 hour rule is the server's: no locked slot goes out"
    assert sent == {int(s["slot_at"]) for s in slots if s["state"] == "free"}, "every free hour, nothing else"


def test_each_cell_shows_chosen_over_free_hours_and_the_strip_counts_them(app, rw, phone):
    rid, p = ready(app, rw, phone)
    slots = api_slots(app, rid)
    choose_some(p)
    for key in sorted({dt.datetime.fromtimestamp(int(s["slot_at"]), dt.timezone(dt.timedelta(hours=7))).strftime("%Y-%m-%d") for s in slots}):
        choose_day(p, f'[data-day="{key}"]')
        day = p.page.locator(f'{DAY}[data-detail-day="{key}"]')
        for band, hours in HOURS.items():
            cell = day.locator(f"[data-band='{band}']")
            free = [s for s in slots if s["state"] == "free" and vn_hour(int(s["slot_at"])) in hours
                    and dt.datetime.fromtimestamp(int(s["slot_at"]), dt.timezone(dt.timedelta(hours=7))).strftime("%Y-%m-%d") == key]
            if not free:
                assert cell.is_disabled() and not re.search(r"\d/\d", cell.inner_text()), (key, band)
            else:
                chosen = {"2026-11-04": {"morning": 3}, "2026-11-05": {"afternoon": 1, "evening": 2}}.get(key, {}).get(band, 0)
                assert cell.inner_text().strip() == f"{chosen}/{len(free)}", (key, band, cell.inner_text())
    assert p.text("[data-schedule-count] b").strip() == "6"
    assert digits(p.main_button()) == [6], "strip and button show the same number"


def test_send_button_is_dimmed_at_zero_and_live_after_a_choice(app, rw, phone):
    _, p = ready(app, rw, phone)
    assert p.page.locator(MAIN).first.is_disabled() and p.text("[data-schedule-count] b").strip() == "0"
    day = choose_day(p, TOMORROW)
    p.tap(f'[data-detail-day="{day}"] [data-band="morning"]')
    assert not p.page.locator(MAIN).first.is_disabled() and p.text("[data-schedule-count] b").strip() == "3"


def test_the_main_question_and_the_whole_grid_are_in_the_first_frame_and_the_note_covers_no_day(app, rw, phone):
    _, p = ready(app, rw, phone)
    assert p.count("[data-schedule-day-open]") == 1 and p.count("[data-schedule-page] [data-band]") == 3
    assert rect(p, "[data-schedule-page] h1")["bottom"] < 120, "the question is at the top"
    assert rect(p, "[data-schedule-page] [data-schedule-count]")["bottom"] < 200
    note_top = rect(p, "[data-share-note]")["top"]
    last = p.page.locator(DAY).last
    assert last.bounding_box()["y"] + last.bounding_box()["height"] <= 844, "all seven days in 390x844 without scrolling"
    assert last.bounding_box()["y"] + last.bounding_box()["height"] <= note_top, "the fixed note does not sit over the last day"
    p.page.evaluate("document.scrollingElement.scrollTop = 99999")
    p.page.wait_for_timeout(300)
    note_top = rect(p, "[data-share-note]")["top"]
    assert rect(p, "[data-schedule-home]")["bottom"] <= note_top + 1 or rect(p, ".schedule-bottom-note")["bottom"] <= note_top + 1
    assert rect(p, ".schedule-bottom-note")["bottom"] <= note_top + 1, "the end of the page clears the note"
