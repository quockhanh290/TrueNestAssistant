"""R5: the standalone day picker webapp/static/shared/day-picker.js (+ .css): no shell, no Telegram, no fetch, no Date.now.
Loaded into a bare about:blank page in Chromium 390x844 (nothing else on the page) and driven through its public API.
"""
import re

import pytest

from cal_harness import HEX, ROOT, SHARED_CSS, SHARED_JS, SHEET, appear, gone

LABELS = {"title": "ZZ-title", "close": "ZZ-close", "prev": "ZZ-prev", "next": "ZZ-next", "today": "ZZ-today",
          "weekdays": ["w1", "w2", "w3", "w4", "w5", "w6", "w7"],
          "months": ["M%02d" % i for i in range(1, 13)]}


@pytest.fixture
def blank():
    from playwright.sync_api import sync_playwright
    play = sync_playwright().start()
    browser = play.chromium.launch(headless=True)
    page = browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True).new_page()
    page.set_default_timeout(4000)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.set_content("<!doctype html><meta charset=utf-8><meta name=viewport content=\"width=device-width,initial-scale=1\"><body style='margin:0'><p id=x>host</p></body>")
    page.errors = errors
    yield page
    browser.close()
    play.stop()


def load(page):
    assert SHARED_JS.exists(), "webapp/static/shared/day-picker.js missing"
    assert SHARED_CSS.exists(), "webapp/static/shared/day-picker.css missing"
    page.add_style_tag(path=str(SHARED_CSS))
    page.add_script_tag(path=str(SHARED_JS))
    assert page.evaluate("typeof window.TrueNestDayPicker === 'object' && typeof window.TrueNestDayPicker.open === 'function'"), \
        "window.TrueNestDayPicker.open is not exposed"


def open_picker(page, **extra):
    opts = {"today": "2026-11-12", "min": "2026-11-10", "max": "2026-12-04", "labels": LABELS,
            "allowedDays": ["2026-11-12", "2026-11-14", "2026-12-02"], **extra}
    page.evaluate("o => { window.__picked = []; window.__closed = 0; o.onPick = d => window.__picked.push(d);"
                  " o.onClose = () => window.__closed++; window.__h = window.TrueNestDayPicker.open(o); }", opts)
    appear(page, SHEET, "picker did not draw .dpk[data-dpk]")


# ---------------------------------------------------------------- static source
def test_files_exist_and_name_no_shell_or_telegram():
    """RED: the files do not exist yet."""
    assert SHARED_JS.exists() and SHARED_CSS.exists(), "webapp/static/shared/day-picker.{js,css} missing"
    src = SHARED_JS.read_text(encoding="utf-8")
    for banned in ("TrueNestUI", "TrueNestPlatform", "TrueNestApp", "window.Telegram", "Telegram.WebApp", "fetch(",
                   "Date.now", "new Date()", "localStorage"):
        assert banned not in src, f"day-picker.js must not reference {banned}"
    assert HEX.findall(SHARED_CSS.read_text(encoding="utf-8")) == [], "no hex colour in day-picker.css"


def test_guard_v3_picker_still_in_place():
    """GUARD (green): the v3 picker keeps its entry point and CSS; tests/test_v3_picker.py covers the behaviour."""
    ui3 = (ROOT / "webapp" / "static" / "v3" / "ui3.js").read_text(encoding="utf-8")
    assert "nativeDateTime" in ui3 and "data-pk-day" in ui3
    assert ".v3-pk__sheet" in (ROOT / "webapp" / "static" / "v3" / "v3.css").read_text(encoding="utf-8")


# ---------------------------------------------------------------- behaviour
def test_open_needs_today_from_outside(blank):
    """RED: `today` is required; without it open() throws instead of reading the device clock."""
    load(blank)
    threw = blank.evaluate("() => { try { window.TrueNestDayPicker.open({}); return false; } catch (e) { return true; } }")
    assert threw, "open() without today must throw"
    assert blank.locator(SHEET).count() == 0


def test_cells_follow_min_max_and_allowed_days_and_use_given_today(blank):
    """RED: only allowedDays inside min/max are tappable; today marker is the given date, not the device date."""
    load(blank)
    open_picker(blank)
    on = blank.eval_on_selector_all(".dpk [data-dpk-day]:not([disabled])", "e => e.map(x => x.dataset.dpkDay)")
    assert on == ["2026-11-12", "2026-11-14"], on
    assert blank.get_attribute(SHEET + " [data-dpk-today]", "data-dpk-day") == "2026-11-12"
    assert blank.locator(SHEET + " [data-dpk-day][disabled]").first.get_attribute("aria-disabled") == "true"
    assert blank.get_attribute(SHEET + " [data-dpk-month]", "data-dpk-month") == "2026-11"
    assert blank.is_enabled(SHEET + " [data-dpk-next]") and blank.is_disabled(SHEET + " [data-dpk-prev]")
    blank.click(SHEET + " [data-dpk-next]")
    assert blank.get_attribute(SHEET + " [data-dpk-month]", "data-dpk-month") == "2026-12"
    assert blank.eval_on_selector_all(".dpk [data-dpk-day]:not([disabled])", "e => e.map(x => x.dataset.dpkDay)") == ["2026-12-02"]


def test_labels_are_the_ones_passed_in(blank):
    """RED: title, close/prev/next aria-labels, weekday row and month name all come from `labels`."""
    load(blank)
    open_picker(blank)
    assert blank.get_attribute(SHEET, "aria-label") == "ZZ-title"
    assert blank.get_attribute(SHEET + " [data-dpk-close]", "aria-label") == "ZZ-close"
    assert blank.get_attribute(SHEET + " [data-dpk-next]", "aria-label") == "ZZ-next"
    assert blank.get_attribute(SHEET + " [data-dpk-prev]", "aria-label") == "ZZ-prev"
    assert blank.inner_text(SHEET + " [data-dpk-month]").startswith("M11")
    dow = blank.inner_text(SHEET + " .dpk__dow")
    assert all(w in dow for w in LABELS["weekdays"]), dow
    assert "Hôm nay" not in blank.inner_text(SHEET), "no hard-coded Vietnamese in the picker"


def test_tapping_an_enabled_day_calls_onpick_once_and_closes(blank):
    """RED: apply at once, no OK; onClose is not called for a pick."""
    load(blank)
    open_picker(blank)
    blank.click(SHEET + ' [data-dpk-day="2026-11-14"]')
    gone(blank, SHEET, "sheet stayed open after a pick")
    assert blank.evaluate("window.__picked") == ["2026-11-14"]
    assert blank.evaluate("window.TrueNestDayPicker.isOpen()") is False


def test_locked_day_tap_does_nothing(blank):
    """RED: a disabled cell neither picks nor closes."""
    load(blank)
    open_picker(blank)
    blank.locator(SHEET + ' [data-dpk-day="2026-11-13"]').click(force=True)
    assert blank.evaluate("window.__picked") == [] and blank.locator(SHEET).is_visible()


@pytest.mark.parametrize("how", ["close", "escape", "api"])
def test_closing_never_picks_and_reports_onclose(blank, how):
    """RED: x / Escape / handle.close() close without onPick; onClose runs once."""
    load(blank)
    open_picker(blank)
    if how == "close":
        blank.click(SHEET + " [data-dpk-close]")
    elif how == "escape":
        blank.keyboard.press("Escape")
    else:
        blank.evaluate("window.__h.close()")
    gone(blank, SHEET, "did not close")
    assert blank.evaluate("window.__picked") == [] and blank.evaluate("window.__closed") == 1


def test_value_selected_and_month_follows_value(blank):
    """RED: `value` opens its month with aria-pressed=true on it."""
    load(blank)
    open_picker(blank, value="2026-12-02", allowedDays=None)
    assert blank.get_attribute(SHEET + " [data-dpk-month]", "data-dpk-month") == "2026-12"
    assert blank.get_attribute(SHEET + ' [data-dpk-day="2026-12-02"]', "aria-pressed") == "true"


def test_sheet_is_pinned_to_the_bottom_and_leaves_no_errors(blank):
    """RED: sheet bottom edge sits at the viewport bottom (844), inside 390 width; no page error."""
    load(blank)
    open_picker(blank)
    box = blank.locator(SHEET + " .dpk__sheet").bounding_box()
    assert abs(box["y"] + box["height"] - 844) <= 1 and box["width"] <= 390 + 0.5, box
    assert blank.errors == [], blank.errors
