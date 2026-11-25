"""v3 Lich ranh, ready state, in the real mini app (Chromium 390x844). Spec §3, §4.
Decisions: QUYET-DINH.md 25/11 (phuong an B + o tom tat mo sheet "Gio da chon"; khoa nut day khi 0 gio; "Ca buoi n/m";
"Het gio"; sheet ngay cham = chon + dong, chi mo ngay con gio; 4 kenh, "Dien thoai"; ghi chu rieng tu cuoi trang).
ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.
"""
import datetime as dt
import re
from zoneinfo import ZoneInfo

from s3_harness import (DAY0, DAY1, MAIN, READY, VI, app, free_days, main_disabled, phone, pressed, ready,  # noqa: F401
                        rw, schedule_api, schedule_posts, slot_sel, state_of, vn_ts)

SHEET = ".dpk[data-dpk]"
PICKED = "[data-s3-picked-sheet]"
D0_15, D0_18, D1_09 = vn_ts(0, 15), vn_ts(0, 18), vn_ts(1, 9)


def _sum_n(p):
    return int(p.text("[data-s3-sum-n]").strip())


def _pick_three(app, rid, p):
    body = schedule_api(app, rid)
    for ts in (D0_15, D0_18, D1_09):
        assert state_of(body, ts) == "free", f"fixture: {ts} should be free at 08:00 on 03/11"
    p.tap(slot_sel(D0_15))
    p.tap(slot_sel(D0_18))
    p.tap("[data-s3-day-open]")
    p.wait(SHEET)
    p.tap(f'{SHEET} [data-dpk-day="{DAY1}"]')
    p.wait(f'[data-detail-day="{DAY1}"]')
    p.tap(slot_sel(D1_09))


def test_first_frame_zero_hours(app, rw, phone):
    rid, p = ready(app, rw, phone)
    body = schedule_api(app, rid)
    assert p.text("h1").strip() == VI["s3_heading"]
    # summary tile: 0 hours, not a button, no chevron
    assert _sum_n(p) == 0
    tile = p.page.locator("[data-s3-sum]").first
    assert tile.get_attribute("role") != "button", "the summary must not be tappable with 0 hours"
    assert p.count("[data-s3-sum-chev]") == 0
    # bottom button: shown, locked, approved words
    assert p.main_button().strip() == VI["s3_send_none"]
    assert main_disabled(p), "with 0 hours the send button is locked"
    # day row: first free day is the server's today, caption counts the free days
    assert p.count(f'[data-detail-day="{DAY0}"]') == 1
    assert p.text("[data-s3-day-label]").strip() == "Thứ 3, 03/11 · Hôm nay"      # spec §3.6
    n = len(free_days(body))
    assert p.text("[data-s3-day-caption]").strip() == VI["s3_day_caption"].replace("{n}", str(n))
    # first frame (spec §3.11): h1, summary, day row and the first band header above the bottom bar
    bar_top = p.top_of_bar()
    for sel in ("h1", "[data-s3-sum]", "[data-s3-day-open]", "[data-s3-band]"):
        assert p.bottom_of(sel) <= bar_top, f"{sel} is not in the first frame"
    # privacy note: last block of the page and below the first frame
    last = p.page.evaluate("() => { const m = document.querySelector('[data-schedule3]'); "
                           "return m.lastElementChild && m.lastElementChild.hasAttribute('data-share-note'); }")
    assert last, "the phone privacy note must be the last block of the page (spec §3.9)"
    top = p.page.locator("[data-share-note]").first.evaluate("el => el.getBoundingClientRect().top")
    assert top >= 844, "the privacy note shows in the first frame; it must only appear on scroll"


def test_bands_whole_session_and_no_hours(app, rw, phone):
    rid, p = ready(app, rw, phone)
    body = schedule_api(app, rid)
    morning = p.page.locator('[data-band="morning"]').first
    assert morning.is_disabled(), "03/11 morning hours are all too soon: the band button is locked"
    assert VI["s3_band_none"] in morning.inner_text()
    def vn(ts):
        return dt.datetime.fromtimestamp(ts, ZoneInfo("Asia/Ho_Chi_Minh"))
    free_pm = [s for s in body["slots"] if s["state"] == "free" and 13 <= vn(s["slot_at"]).hour <= 16
               and vn(s["slot_at"]).date().isoformat() == DAY0]
    k = len(free_pm)
    assert k >= 2, f"fixture: expected several free afternoon hours on 03/11, got {k}"
    band = '[data-band="afternoon"]'
    assert VI["s3_band_all"] in p.text(band)
    assert p.text(f"{band} [data-band-count]").strip() == f"0/{k}"
    assert pressed(p, band) == "false"
    p.tap(band)
    assert pressed(p, band) == "true"
    assert p.text(f"{band} [data-band-count]").strip() == f"{k}/{k}"
    assert all(pressed(p, slot_sel(s["slot_at"])) == "true" for s in free_pm)
    assert _sum_n(p) == k
    p.tap(slot_sel(free_pm[0]["slot_at"]))
    assert pressed(p, band) == "mixed"
    p.tap(band)                                    # partial -> select all
    assert pressed(p, band) == "true"
    p.tap(band)                                    # full -> clear
    assert pressed(p, band) == "false" and _sum_n(p) == 0
    # a too-soon hour is a disabled, crossed slot
    assert p.page.locator(slot_sel(vn_ts(0, 9))).first.is_disabled()


def test_day_sheet_marks_and_only_free_days(app, rw, phone):
    rid, p = ready(app, rw, phone)
    body = schedule_api(app, rid)
    p.tap(slot_sel(D0_15))
    p.tap("[data-s3-day-open]")
    p.wait(f"{SHEET}.dpk--v3")
    on = p.page.eval_on_selector_all(f"{SHEET} [data-dpk-day]:not([disabled])",
                                     "els => els.map(e => e.getAttribute('data-dpk-day'))")
    assert sorted(on) == free_days(body), "only days that still have a free hour can be tapped"
    assert p.text("[data-dpk-hint]").strip() == VI["s3_sheet_hint"]
    legend = p.page.eval_on_selector_all("[data-dpk-legend-item]", "els => els.map(e => e.innerText.trim())")
    assert legend == [VI["s3_leg_open"], VI["s3_leg_mark"]]
    marked = p.page.eval_on_selector_all(f"{SHEET} [data-dpk-mark]", "els => els.map(e => e.getAttribute('data-dpk-day'))")
    assert marked == [DAY0], f"only the day with a picked hour carries the dot: {marked}"
    # no number badge: every day cell shows only its day number
    texts = p.page.eval_on_selector_all(f"{SHEET} [data-dpk-day]:not([data-dpk-outside])", "els => els.map(e => e.innerText.trim())")
    assert all(re.fullmatch(r"\d{1,2}", t) for t in texts), f"a day cell shows more than its number: {texts}"
    p.tap(f'{SHEET} [data-dpk-day="{DAY1}"]')
    p.wait(SHEET, state="detached")
    p.wait(f'[data-detail-day="{DAY1}"]')
    assert p.text("[data-s3-day-label]").strip() == "Thứ 4, 04/11"
    assert _sum_n(p) == 1, "changing the day keeps the hours already picked"
    assert p.text("[data-s3-sum-title]").strip() == "giờ rảnh đã chọn · 1 ngày"


def test_summary_opens_picked_list_and_unpicks(app, rw, phone):
    rid, p = ready(app, rw, phone)
    _pick_three(app, rid, p)
    assert _sum_n(p) == 3
    assert p.text("[data-s3-sum-title]").strip() == "giờ rảnh đã chọn · 2 ngày"
    assert p.page.locator("[data-s3-sum]").first.get_attribute("role") == "button"
    assert p.count("[data-s3-sum-chev]") == 1
    # the removed chip line ("Thu 4 25/11 · 2 gio") must not come back anywhere on the page
    assert not re.search(r"\d{2}/\d{2} · \d+ giờ", p.text("[data-schedule3]")), "the old chip line is back"
    assert p.main_button().strip() == VI["s3_send_n"].replace("{n}", "3") and not main_disabled(p)
    p.tap("[data-s3-sum]")
    p.wait(PICKED)
    assert p.text(f"{PICKED} h2, {PICKED} [data-s3-picked-title]").strip() == VI["s3_picked_title"]
    days = p.page.eval_on_selector_all("[data-s3-picked-day]", "els => els.map(e => e.getAttribute('data-s3-picked-day'))")
    assert days == [DAY0, DAY1]
    items = p.page.eval_on_selector_all("[data-s3-picked-item]", "els => els.map(e => e.getAttribute('data-s3-picked-item'))")
    assert items == [str(int(D0_15)), str(int(D0_18)), str(int(D1_09))]
    assert p.main_button() is None, "the bottom button hides while the picked-hours sheet is open"
    item = f'[data-s3-picked-item="{int(D0_18)}"]'
    p.tap(item)
    assert pressed(p, item) == "false"
    assert p.count("[data-s3-picked-item]") == 3, "an unpicked row stays until the sheet closes"
    p.tap(item)                                    # re-pick, then unpick again: the toggle goes both ways
    assert pressed(p, item) == "true"
    p.tap(item)
    p.tap("[data-s3-picked-done]")
    p.wait(PICKED, state="detached")
    assert _sum_n(p) == 2
    assert p.main_button().strip() == VI["s3_send_n"].replace("{n}", "2")
    p.tap("[data-s3-day-open]")
    p.wait(SHEET)
    p.tap(f'{SHEET} [data-dpk-day="{DAY0}"]')
    p.wait(f'[data-detail-day="{DAY0}"]')
    assert pressed(p, slot_sel(D0_18)) == "false" and pressed(p, slot_sel(D0_15)) == "true"


def test_send_posts_the_picked_hours_and_contact(app, rw, phone):
    rid, p = ready(app, rw, phone)
    _pick_three(app, rid, p)
    labels = p.page.eval_on_selector_all("[data-channel]", "els => els.map(e => e.innerText.trim())")
    assert labels == [VI["s3_channel_phone"], "Zalo", "WhatsApp", "Telegram"]
    assert pressed(p, '[data-channel="phone"]') == "true"
    p.page.fill("[data-contact-input]", "0977888999")
    p.tap(MAIN)
    p.page.wait_for_timeout(600)
    posts = schedule_posts(p, rid)
    assert len(posts) == 1, f"one POST expected, saw {len(posts)}"
    sent = posts[0]
    assert sorted(int(x) for x in sent["slots"]) == sorted(int(x) for x in (D0_15, D0_18, D1_09))
    assert sent.get("channel") == "phone" and sent.get("contact") == "0977888999"
    body = schedule_api(app, rid)
    stored = sorted(int(s["slot_at"]) for s in body["slots"] if s.get("selected"))
    assert stored == sorted(int(x) for x in (D0_15, D0_18, D1_09)), "the server did not store the picked hours"
