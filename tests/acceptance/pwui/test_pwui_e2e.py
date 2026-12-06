"""PWUI e2e: mini app screens that only had server/node tests (coverage-2026-11-10b.md items 96, 97, 57).

Real path: the real webapp server (thread, port 0, signed initData) on a temporary SQLite file,
and the real v2 mini app in headless Chromium 390 px, dark and light. Never import this file outside
pytest (tests/conftest.py isolates the DB before config loads). No product code is changed.

(a) BANDHOUR: pending booking with a part of the day -> "Xác nhận" opens the sheet "Chọn giờ xem" with
    exactly the hours the broker may still confirm; a tap posts {"time": "HH:MM"} and the row becomes
    "Đã hẹn"; a refusal from the server is shown in Vietnamese.
(b) OLDDEFAULT: "Căn phù hợp với khách" and "Quản lý căn" in select mode hide old listings by default,
    the switch "Hiện cả căn cũ" shows N, shows the old ones with their badge, keeps ticks, all-old
    shows the all_stale hint.
(c) the bottom button of the select modes exists only with >= 1 tick and hides while an input is
    focused with the keyboard open (visualViewport stub, same as test_kbbar_keyboard_only).
"""
import datetime as dt
import json
import sqlite3
import sys
import threading
import time
from contextlib import closing
from pathlib import Path

import pytest

pytest.importorskip("playwright.sync_api")
from playwright.sync_api import expect  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "uirow"))
from uirow_harness import STUB, TOKEN, signed_init_data  # noqa: E402
from mt_harness import Harness  # noqa: E402

from core import config  # noqa: E402
import db  # noqa: E402
from db import send_rules, viewing_bands  # noqa: E402

BROKER = 9611        # fresh + old listings, viewings
BROKER2 = 9612       # only old listings
DAY = 86400
VN = viewing_bands.VN
KB_STUB = """
(() => {
  const listeners = {};
  const vv = {height: 844, addEventListener: (name, fn) => { listeners[name] = fn; }};
  Object.defineProperty(window, 'visualViewport', {configurable: true, value: vv});
  window.__setKeyboardHeight = h => { vv.height = h; if (listeners.resize) listeners.resize(); };
})();
"""
SCHEMES = ["dark", "light"]


class FakeTime:
    """Clock of db.viewing_bands (which hours the list offers); everything else on `time` goes to the real module.
    write_core.confirm_viewing imports `time` inside the function, so the refusal test swaps time.time itself
    for the few seconds of one click."""
    now = 0.0

    def time(self):
        return FakeTime.now

    def __getattr__(self, name):
        return getattr(time, name)


class Site:
    def __init__(self, tmp_path):
        self.mp = pytest.MonkeyPatch()
        self.h = Harness(self.mp, tmp_path)
        import server
        self.mp.setattr(server, "BOT_TOKEN", TOKEN)
        self.mp.setattr(viewing_bands, "_time", FakeTime())
        self.path = config.DB_PATH
        self.h.broker(BROKER)
        self.h.broker(BROKER2)
        db.set_tier(BROKER, "max")
        db.set_tier(BROKER2, "max")
        self.day = dt.datetime.now(VN).date() + dt.timedelta(days=1)
        self.set_now(14, 30)                       # tomorrow 14:30: 13:00 and 14:00 have passed
        self.ids = {k: self._listing(BROKER, k, d) for k, d in
                    (("fresh", 2), ("edge", 59), ("old", 75), ("older", 200))}
        self.ids2 = {k: self._listing(BROKER2, "b2" + k, d) for k, d in (("old", 75), ("older", 200))}
        self.cid = self.h.client(BROKER, name="Lan")
        self.cid2 = self.h.client(BROKER2, name="Cũ")
        self.srv = server.Server(("127.0.0.1", 0), server.Handler)
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()
        self.base = "http://127.0.0.1:%s" % self.srv.server_address[1]
        from playwright.sync_api import sync_playwright
        self.pw = sync_playwright().start()
        self.browser = self.pw.chromium.launch(headless=True)

    def set_now(self, hour, minute=0):
        FakeTime.now = dt.datetime.combine(self.day, dt.time(hour, minute), VN).timestamp()

    def _listing(self, broker, key, days):
        lid = self.h.listing(broker, "PW" + key, photos=True)   # a sendable listing needs a photo
        ts = time.time() - days * DAY
        with closing(sqlite3.connect(self.path)) as conn:
            conn.execute("UPDATE tg_listings SET confirmed_at=?, updated_at=?, created_at=? WHERE id=?",
                         (ts, ts, ts, lid))
            conn.commit()
        return lid

    def pending(self, band="afternoon", name="Khách Buổi"):
        vid = db.create_viewing(BROKER, client_name=name, status="pending",
                                scheduled_at=viewing_bands.band_start_ts(self.day, band))
        db.update_viewing(vid, preferred_band=band)
        return vid

    def page(self, scheme, uid=BROKER):
        ctx = self.browser.new_context(viewport={"width": 390, "height": 844}, color_scheme=scheme,
                                       has_touch=True, is_mobile=True)
        pg = ctx.new_page()
        pg.set_default_timeout(8000)
        pg.add_init_script(STUB.replace("__SCHEME__", scheme).replace("__TOP__", "59").replace("__CTOP__", "48")
                           .replace("__INIT__", json.dumps(signed_init_data(uid))))
        pg.add_init_script(KB_STUB)
        # a photo request would make the server call api.telegram.org (getFile): block it, rows render without
        pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(self.base) and "/photo" not in r.request.url else r.abort())
        return pg

    def open(self, pg, path, ready):
        pg.goto(f"{self.base}/v2{path}", wait_until="networkidle")
        pg.locator(ready).first.wait_for(state="visible")

    def close(self):
        try:
            self.browser.close()
            self.pw.stop()
        finally:
            self.srv.shutdown()
            self.srv.server_close()
            self.thread.join(timeout=5)
            self.mp.undo()


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    s = Site(tmp_path_factory.mktemp("pwui"))
    yield s
    s.close()


@pytest.fixture
def pg_factory(site):
    pages = []

    def make(scheme, uid=BROKER):
        pg = site.page(scheme, uid)
        pages.append(pg)
        return pg
    yield make
    for pg in pages:
        pg.context.close()


def visible_bar(pg):
    return pg.locator(".actionbar[data-chrome]").first.is_visible() if pg.locator(".actionbar[data-chrome]").count() else False


# =============================================================== (a) BANDHOUR
@pytest.mark.parametrize("scheme", SCHEMES)
def test_band_confirm_sheet_lists_only_hours_not_passed_and_posts_chosen_hour(site, pg_factory, scheme):
    site.set_now(14, 30)
    vid = site.pending("afternoon")
    pg = pg_factory(scheme)
    posts = []
    pg.on("request", lambda r: posts.append(r.post_data) if r.method == "POST" and r.url.split("?")[0].endswith(f"/api/viewing/{vid}/confirm") else None)
    site.open(pg, "/viewings", f'[data-card="{vid}"]')
    card = pg.locator(f'[data-card="{vid}"]')
    assert "Chờ xác nhận" in card.inner_text()
    card.locator('[data-vw="confirm"]').click()
    pg.get_by_text("Chọn giờ xem").first.wait_for(state="visible")
    hours = pg.locator("[data-hour]").all_inner_texts()
    assert hours == ["15:00", "16:00"], hours                  # 13:00 and 14:00 already passed
    assert pg.locator("[data-other]").is_visible()             # "Giờ khác" stays
    assert posts == []                                          # opening the sheet confirms nothing
    pg.locator('[data-hour="15:00"]').click()
    pg.locator("#toast").get_by_text("Đã xác nhận lịch xem").wait_for(state="visible")
    assert [json.loads(p) for p in posts] == [{"time": "15:00"}], posts
    pg.wait_for_function("(id) => { const c = document.querySelector('[data-card=\"' + id + '\"]'); return c && !c.querySelector('[data-vw=confirm]'); }", arg=vid)
    text = card.inner_text()
    assert "Đã hẹn" in text and "Chờ xác nhận" not in text, text
    v = db.get_viewing(vid)
    assert v["status"] == "scheduled"
    assert dt.datetime.fromtimestamp(v["scheduled_at"], VN).strftime("%H:%M") == "15:00"


def test_band_confirm_refusal_shows_vietnamese_error_and_refreshes_hours(site, pg_factory):
    site.set_now(14, 30)
    vid = site.pending("afternoon", name="Khách Muộn")
    pg = pg_factory("dark")
    site.open(pg, "/viewings", f'[data-card="{vid}"]')
    pg.locator(f'[data-card="{vid}"] [data-vw="confirm"]').click()
    pg.locator("[data-hour]").first.wait_for(state="visible")
    assert pg.locator("[data-hour]").all_inner_texts() == ["15:00", "16:00"]
    site.set_now(15, 30)                                        # 15:00 passes while the sheet is open
    mp = pytest.MonkeyPatch()
    mp.setattr(time, "time", lambda: FakeTime.now)              # the confirm endpoint reads time.time()
    # the patched clock is tomorrow 15:30 VN; server.verify_init_data also reads time.time() and rejects an initData older than
    # INIT_DATA_MAX_AGE (24 h), so before 15:30 VN real time the click got 401 (test bug, depended on the real hour). Widen the age only here.
    import server
    mp.setattr(server, "INIT_DATA_MAX_AGE", 10 ** 7)
    try:
        pg.locator('[data-hour="15:00"]').click()
        pg.wait_for_function("() => { const t = document.getElementById('toast'); return t && t.textContent.trim(); }")
    finally:
        mp.undo()
    toast = pg.locator("#toast")
    msg = toast.inner_text()
    assert "Đã xác nhận" not in msg, msg
    assert msg.strip() and not msg.strip().lower().startswith(("hour_", "http")), msg
    assert any(ch in msg for ch in "ăâêôơưđáàảãạéèíìóòúùý"), msg   # a Vietnamese sentence, not a code
    from listings import write_core
    assert msg.strip() == write_core.HOUR_REFUSAL_VI["hour_too_soon"], msg
    assert db.get_viewing(vid)["status"] == "pending"          # nothing was confirmed
    pg.locator(f'[data-card="{vid}"] [data-vw="confirm"]').click()   # page reloaded: only 16:00 left
    pg.locator("[data-hour]").first.wait_for(state="visible")
    assert pg.locator("[data-hour]").all_inner_texts() == ["16:00"]
    site.set_now(14, 30)


def test_band_confirm_without_hours_left_has_no_confirm_button(site, pg_factory):
    """Evening booking with every hour passed: the server sends band_hours = [] and the page offers no one-tap confirm."""
    site.set_now(20, 0)
    vid = site.pending("evening", name="Khách Tối Muộn")
    pg = pg_factory("dark")
    site.open(pg, "/viewings", f'[data-card="{vid}"]')
    assert pg.locator(f'[data-card="{vid}"] [data-vw="confirm"]').count() == 0
    assert pg.locator(f'[data-card="{vid}"] [data-vw="resched"]').count() == 1
    site.set_now(14, 30)


# =============================================================== (b) OLDDEFAULT
def row(pg, lid):
    return pg.locator(f'[data-pick="{lid}"]')


def toggle(pg):
    return pg.locator("[data-stale]").first


def stale_sub(pg):
    return pg.locator(".tn-stale-tg").first.inner_text()


@pytest.mark.parametrize("scheme", SCHEMES)
def test_matches_hides_old_by_default_switch_shows_them_with_badge_and_keeps_ticks(site, pg_factory, scheme):
    ids = site.ids
    pg = pg_factory(scheme)
    site.open(pg, f"/clients/{site.cid}/matches", ".tn-stale-tg")
    row(pg, ids["fresh"]).wait_for(state="visible")
    assert toggle(pg).get_attribute("aria-checked") == "false"
    assert "2 căn" in stale_sub(pg), stale_sub(pg)             # N = old listings (75 and 200 days)
    assert row(pg, ids["fresh"]).count() == 1 and row(pg, ids["edge"]).count() == 1
    assert row(pg, ids["old"]).count() == 0 and row(pg, ids["older"]).count() == 0
    assert pg.get_by_text("2 căn hợp").count() >= 1
    row(pg, ids["fresh"]).click()                               # tick a fresh one first
    toggle(pg).click()
    row(pg, ids["old"]).wait_for(state="visible")
    assert toggle(pg).get_attribute("aria-checked") == "true"
    assert row(pg, ids["older"]).count() == 1
    assert row(pg, ids["fresh"]).get_attribute("aria-pressed") == "true"      # tick survives the switch
    assert pg.get_by_text("4 căn hợp").count() >= 1
    old_row = pg.locator(f'.tn-cr[data-id="{ids["old"]}"]')
    expect(old_row).to_contain_text("Cũ · 75 ngày")             # the badge may land with the second fetch
    assert pg.locator(f'.tn-cr[data-id="{ids["fresh"]}"] .tn-st--stale').count() == 0
    toggle(pg).click()                                          # off again: old gone, tick kept
    pg.wait_for_function("(id) => !document.querySelector('[data-pick=\"' + id + '\"]')", arg=ids["old"])
    assert row(pg, ids["fresh"]).get_attribute("aria-pressed") == "true"


def test_matches_ticked_old_listing_is_dropped_when_switch_goes_off(site, pg_factory):
    ids = site.ids
    pg = pg_factory("dark")
    site.open(pg, f"/clients/{site.cid}/matches", ".tn-stale-tg")
    toggle(pg).click()
    row(pg, ids["old"]).wait_for(state="visible")
    row(pg, ids["old"]).click()
    row(pg, ids["edge"]).click()
    toggle(pg).click()
    pg.wait_for_function("(id) => !document.querySelector('[data-pick=\"' + id + '\"]')", arg=ids["old"])
    assert row(pg, ids["edge"]).get_attribute("aria-pressed") == "true"
    assert pg.get_by_text("Gửi 1 căn cho Lan").count() >= 1 or visible_bar(pg)


@pytest.mark.parametrize("scheme", SCHEMES)
def test_select_to_send_hides_old_by_default_and_switch_shows_them(site, pg_factory, scheme):
    ids = site.ids
    pg = pg_factory(scheme)
    site.open(pg, "/listings", "[data-select-start]")
    pg.locator("[data-select-start]").click()
    pg.locator(".tn-stale-tg").first.wait_for(state="visible")
    row(pg, ids["fresh"]).wait_for(state="visible")
    assert "2 căn" in stale_sub(pg)
    assert row(pg, ids["old"]).count() == 0 and row(pg, ids["older"]).count() == 0
    row(pg, ids["edge"]).click()
    toggle(pg).click()
    row(pg, ids["older"]).wait_for(state="visible")
    assert toggle(pg).get_attribute("aria-checked") == "true"
    expect(pg.locator(f'.tn-cr[data-id="{ids["older"]}"]')).to_contain_text("Cũ · 200 ngày")   # badge lands with the reload after the tap
    assert row(pg, ids["edge"]).get_attribute("aria-pressed") == "true"
    toggle(pg).click()
    pg.wait_for_function("(id) => !document.querySelector('[data-pick=\"' + id + '\"]')", arg=ids["older"])
    assert row(pg, ids["edge"]).get_attribute("aria-pressed") == "true"


def test_every_candidate_old_shows_the_all_stale_hint_on_both_screens(site, pg_factory):
    pg = pg_factory("dark", BROKER2)
    site.open(pg, f"/clients/{site.cid2}/matches", ".tn-stale-tg")
    body = pg.locator("section.view:not([hidden])").inner_text()
    assert send_rules.ALL_STALE_TITLE in body, body
    assert "2 căn" in stale_sub(pg)
    toggle(pg).click()                                          # the switch is the way out
    pg.locator("[data-pick]").first.wait_for(state="visible")
    assert pg.locator("[data-pick]").count() == 2
    site.open(pg, "/listings", "[data-select-start]")
    pg.locator("[data-select-start]").click()
    pg.get_by_text(send_rules.ALL_STALE_TITLE).first.wait_for(state="visible")
    assert pg.get_by_text("Bật công tắc để xem các căn cũ.").count() == 1
    assert pg.locator("[data-pick]").count() == 0
    toggle(pg).click()
    pg.locator("[data-pick]").first.wait_for(state="visible")
    assert pg.locator("[data-pick]").count() == 2


# =============================================================== (c) bottom button of the select modes
@pytest.mark.parametrize("scheme", SCHEMES)
def test_select_mode_bottom_button_only_with_a_tick_and_hides_with_keyboard(site, pg_factory, scheme):
    ids = site.ids
    pg = pg_factory(scheme)
    site.open(pg, "/listings", "[data-select-start]")
    assert not visible_bar(pg)                                  # list mode: no bottom button
    pg.locator("[data-select-start]").click()
    row(pg, ids["fresh"]).wait_for(state="visible")
    assert not visible_bar(pg)                                  # select mode, nothing ticked
    row(pg, ids["fresh"]).click()
    pg.locator(".actionbar[data-chrome]").first.wait_for(state="visible")
    assert pg.locator(".actionbar[data-chrome]").first.inner_text().strip() == "Tiếp (1)"
    pg.evaluate("window.__setKeyboardHeight(844)")
    pg.locator("#search").focus()
    pg.evaluate("window.__setKeyboardHeight(600)")              # keyboard open + input focused
    assert pg.locator(".actionbar[data-chrome]").first.is_hidden()
    pg.evaluate("window.__setKeyboardHeight(844)")              # keyboard closed, field keeps focus
    assert pg.locator(".actionbar[data-chrome]").first.is_visible()
    row(pg, ids["fresh"]).click()                               # untick -> bar gone again
    pg.wait_for_function("() => { const b = document.querySelector('.actionbar[data-chrome]'); return !b || b.hidden || b.offsetParent === null; }")
    assert not visible_bar(pg)


def test_matches_bottom_button_only_with_a_tick(site, pg_factory):
    ids = site.ids
    pg = pg_factory("dark")
    site.open(pg, f"/clients/{site.cid}/matches", ".tn-stale-tg")
    row(pg, ids["fresh"]).wait_for(state="visible")
    assert not visible_bar(pg)
    row(pg, ids["fresh"]).click()
    pg.locator(".actionbar[data-chrome]").first.wait_for(state="visible")
    assert pg.locator(".actionbar[data-chrome]").first.inner_text().strip() == "Gửi 1 căn cho Lan"
    row(pg, ids["fresh"]).click()
    pg.wait_for_function("() => { const b = document.querySelector('.actionbar[data-chrome]'); return !b || b.hidden || b.offsetParent === null; }")
    assert not visible_bar(pg)
