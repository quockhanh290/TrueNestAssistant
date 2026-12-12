"""BOOKALL + SMAP (Khanh 08/12): the /s/ page of a link with several homes.

Server side (render_share_page on a temp database): the one-home link keeps its form, a many-homes link has the
«add to viewing list» button + the one form on the list page, rented homes cannot be added, the List / Grid / Map switch,
the map pins (one per located home of THIS link, same-spot pins spread on a 15 px ring, the approximate-position note, no
Google Maps link for the whole group), and the five languages carry every sentence.
Browser side (real Chromium, 390 px, the real server): add by bookmark, one send for several homes = ONE viewing,
the request / confirmed / not-confirmed-yet cards, grid, map, and a page whose localStorage is blocked.
Nothing here writes to a real database (config.DB_PATH is a temp file)."""
import base64
import math
import os
import re
import shutil
import sys
import tempfile
import threading
from unittest.mock import patch

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "webapp"))

import test_flows  # noqa: E402,F401  (config reads the DB path at import time; same order as the other share suites)

from core import config  # noqa: E402
import db  # noqa: E402
import share  # noqa: E402
from db import share as share_db, viewing_listings as vl  # noqa: E402
from listings import write_core  # noqa: E402
from webapp import share_text  # noqa: E402

BROKER = 993001
KEYS = {"GOOGLE_MAPS_KEY": "testkey",
        "GOOGLE_MAPS_SIGNING_SECRET": base64.urlsafe_b64encode(b"test-secret-test").decode()}
WARD = {"ward": "An Hải", "district": "Sơn Trà"}
NOTE_VI = "Ghim là vị trí gần đúng, không phải địa chỉ chính xác. Chạm một căn để xem chi tiết."


class World:
    def __init__(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_bookall_share_")
        self.patch = patch.object(config, "DB_PATH", os.path.join(self.tmp, "t.db"))
        self.patch.start()
        db.init_db()
        db.get_or_create_broker(BROKER, "broker", "Broker One")
        db.update_broker(BROKER, display_name="Kevin Do", phone="0905 123 456", zalo="0905123456")
        self.n = 0
        self.keys = pytest.MonkeyPatch()
        for k, v in KEYS.items():
            self.keys.setenv(k, v)

    def phone(self):
        """A new renter phone per test: the same phone + day + part of day would join the earlier viewing (BOOKALL merge)."""
        self.phones = getattr(self, "phones", 0) + 1
        return "+8490512%04d" % self.phones

    def close(self):
        self.keys.undo()
        self.patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def home(self, loc=None, status="submitted", price=9_000_000):
        self.n += 1
        parsed = dict({"bedrooms": 2, "bathrooms": 2, "area_m2": 60 + self.n, "building_name": f"Tower{self.n}",
                       "price_vnd": price + self.n * 500_000, "property_type": "apartment"}, **(loc or WARD))
        lid = db.create_listing(BROKER, raw_text=f"Tower{self.n}", status=status, parsed=parsed)
        db.update_listing(lid, photo_urls=[f"/media/{lid}-0.jpg"])
        return lid

    def link(self, ids, **kw):
        return share_db.create_share_page(BROKER, ids, **kw)

    def html(self, token, lang=None):
        """The page markup without its <script> and <style> text (so a rule or a selector inside them is never a hit)."""
        share._rate_hits.clear()
        out, status = share.render_share_page(token, requested_lang=lang)
        assert status == 200
        return re.sub(r"<(script|style)\b.*?</\1>", "", out, flags=re.S)

    def raw(self, token):
        out, status = share.render_share_page(token)
        assert status == 200
        return out


@pytest.fixture(scope="module")
def w():
    world = World()
    yield world
    world.close()


@pytest.fixture(autouse=True)
def _fresh_rate_counters():
    """The public booking limit is 3 per 10 minutes per IP; every test starts with empty counters."""
    share._rate_hits.clear()
    share._invalid_rate_hits.clear()
    yield


def frame(html, view_id):
    """The html of one <div class="view" id="..."> (up to the next view)."""
    m = re.search(r'<div class="view" id="%s"[^>]*>(.*?)(?=<div class="view" id="|<div class="rt-foot")' % re.escape(view_id),
                  html, re.S)
    assert m, view_id
    return m.group(1)


def test_one_home_link_has_no_form_but_one_bottom_button_and_the_shared_confirm_step(w):
    # M-MAUD 11/12 (Khanh duyệt s-2/s-4, thay «link 1 căn giữ form cũ»): không còn form đặt lịch trong trang; 1 nút đáy
    # «Đặt lịch xem» mở cùng bước xác nhận + màn gửi xong của BOOKALL; danh sách ẩn (data-bk-one) chỉ mang dữ liệu căn.
    html = w.html(w.link([w.home()]))
    assert 'data-form="book"' not in html and 'data-form="bookall"' in html and "data-bk-anchor=" in html
    assert "data-bk-one hidden" in html and "data-bk-bar" in html and 'id="v-bk"' in html
    assert "data-view-set" not in html, "không có thanh Danh sách / Lưới / Bản đồ"


def test_many_homes_link_has_add_buttons_and_the_form_is_on_the_list_page(w):
    ids = [w.home(), w.home(), w.home()]
    html = w.html(w.link(ids))
    assert html.count("data-pick-block=") == 3 and html.count('class="bk2-bm gl gl--l"') == 3 and html.count('class="bk2-bm gl gl--d"') == 3
    assert "＋ Thêm vào danh sách xem" in html
    assert html.count('data-form="bookall"') == 1 and 'data-form="book"' not in html
    assert 'data-form="bookall"' in frame(html, "v-bk")
    for k in (1, 2, 3):
        detail = frame(html, f"v-can-{k}")
        assert "data-pick-block=" in detail and 'data-form="book' not in detail and 'data-form="report"' in detail
    assert html.count("data-bk-bar") == 1 and "data-bk-select" not in html               # P1: one thin pinned bar, no block
    assert "Thêm các căn bạn thích" not in html                                          # Khanh: the old hint line is gone


def test_a_rented_home_cannot_be_added(w):
    a, b, c = w.home(), w.home(status="rented"), w.home()
    html = w.html(w.link([a, b, c]))
    assert html.count('class="bk2-bm gl gl--l"') == 2 and html.count('class="bk2-bm gl gl--d"') == 2
    rented = frame(html, "v-can-2")
    assert "disabled" in rented and f'data-bm="{b}"' not in rented
    assert "Căn này đã cho thuê nên không thêm vào danh sách xem được." in rented


def test_the_list_page_has_the_view_switch_and_grid_rules(w):
    token = w.link([w.home(), w.home()])
    html = w.html(token)
    bar = re.search(r'data-viewbar>(.*?)</div>', html, re.S).group(1)
    assert 'data-view-set="list"' in bar and 'data-view-set="grid"' in bar and 'data-view-set="map"' in bar
    assert "2 căn" in bar
    assert '#v-list[data-view="grid"] > .s2-rows{display:grid!important;grid-template-columns:1fr 1fr' in w.raw(token)


def test_no_map_button_without_keys_or_without_any_located_home(w):
    ids = [w.home(), w.home()]
    with pytest.MonkeyPatch.context() as mp:
        mp.delenv("GOOGLE_MAPS_KEY")
        html = w.html(w.link(ids))
    assert 'data-view-set="map"' not in html and "data-map-panel" not in html
    nowhere = [w.home({"district": "Ngũ Hành Sơn"}), w.home({"district": "Hải Châu"})]
    html = w.html(w.link(nowhere))
    assert 'data-view-set="map"' not in html and 'data-view-set="grid"' in html


def pins(html):
    out = []
    for m in re.finditer(r'<a class="sm-pin[^"]*" href="#can-(\d+)"[^>]*data-pin="([^"]+)" style="([^"]+)"', html):
        style = dict(p.split(":") for p in m.group(3).split(";"))
        out.append((int(m.group(1)), m.group(2), style))
    return out


def test_map_has_one_numbered_pin_per_located_home_and_lists_every_home(w):
    a = w.home(WARD)
    b = w.home(WARD)                                              # same ward as a: same spot
    c = w.home({"building_name": "Aria Grand", "district": "Sơn Trà"})
    d = w.home({"district": "Hải Châu"})                          # no spot at all
    html = w.html(w.link([a, b, c, d]))
    panel = re.search(r'<section class="sm-panel".*?</section>', html, re.S).group(0)
    found = pins(panel)
    assert [p[0] for p in found] == [1, 2, 3] and [p[1] for p in found] == [a, b, c]
    assert panel.count("<a class=\"sm-card") == 4                     # every home is listed under the picture
    assert "1 căn chưa có vị trí trên bản đồ" in panel
    assert NOTE_VI in panel
    assert "google.com/maps/search" not in panel and "<a href=\"https://www.google" not in panel and "_blank" not in panel   # no link for the whole group
    assert panel.count("maps.googleapis.com/maps/api/staticmap") >= 2        # the signed image (light + dark)
    # a and b sit on one spot: spread on the 15 px ring; c stays alone
    sa, sb, sc = found[0][2], found[1][2], found[2][2]
    assert sa["left"] == sb["left"] and sa["top"] == sb["top"]
    assert math.hypot(float(sa["--dx"][:-2]), float(sa["--dy"][:-2])) == pytest.approx(15, abs=0.2)
    assert (sa["--dx"], sa["--dy"]) != (sb["--dx"], sb["--dy"])
    assert sc["--dx"] == "0.0px" and sc["--dy"] == "0.0px"


def test_pins_only_for_this_links_homes_not_the_sent_earlier_ones(w):
    lan = db.create_client(BROKER, name="Lan")
    older = w.home(WARD)
    w.link([older], client_id=lan)
    now_a, now_b = w.home(WARD), w.home({"building_name": "Aria Grand", "district": "Sơn Trà"})
    token = w.link([now_a, now_b], client_id=lan)
    html = w.html(token)
    assert 'class="s2-earlier"' in html                           # the older home is on the page ...
    panel = re.search(r'<section class="sm-panel".*?</section>', html, re.S).group(0)
    assert [p[1] for p in pins(panel)] == [now_a, now_b]          # ... but not on the map
    assert panel.count("<a class=\"sm-card") == 2


def test_spread_pins_rules():
    same = share._spread_pins([(40.0, 40.0)] * 3)
    angles = sorted(round(math.degrees(math.atan2(dy, dx))) % 360 for _l, _t, dx, dy in same)
    assert angles == [30, 150, 270]                              # 120 degrees apart, the first at the top (-90 = 270)
    assert all(math.hypot(dx, dy) == pytest.approx(15, abs=0.2) for _l, _t, dx, dy in same)
    far = share._spread_pins([(10.0, 10.0), (90.0, 90.0)])
    assert [(dx, dy) for _l, _t, dx, dy in far] == [(0.0, 0.0), (0.0, 0.0)]
    # 29 px apart (at the 366 px frame) = one group; 31 px apart = two
    gap = lambda px: px / share._PIN_FRAME_W * 100
    assert share._spread_pins([(10.0, 10.0), (10.0 + gap(29), 10.0)])[0][2:] != (0.0, 0.0)
    assert share._spread_pins([(10.0, 10.0), (10.0 + gap(31), 10.0)])[0][2:] == (0.0, 0.0)
    # chained: a-b 25 px, b-c 25 px (a-c 50 px) is one group of three
    chain = share._spread_pins([(10.0, 10.0), (10.0 + gap(25), 10.0), (10.0 + gap(50), 10.0)])
    assert all((dx, dy) != (0.0, 0.0) for _l, _t, dx, dy in chain)


APPROVED = {   # sentences Khanh approved on the mock, verbatim (m_vi.html / m_en.html)
    "bk_add": ("＋ Thêm vào danh sách xem", "＋ Add to viewing list"),
    "bk_bar_l": ("Danh sách xem", "Viewing list"),
    "bk_bar_add": ("Thêm vào danh sách", "Add to list"),
    "bk_bar_done": ("Đã thêm ✓", "Added ✓"),
    "bk_bar_book": ("Đặt lịch xem", "Book a viewing"),
    "bk_chip": ("✓ Trong danh sách xem", "✓ In viewing list"),
    "bk_c_h": ("Xác nhận đặt lịch xem", "Confirm your viewing request"),
    "bk_gone": ("Đã cho thuê, không đặt được", "Rented, cannot be booked"),
    "bk_l_t": ("Môi giới chưa xác nhận", "The agent has not confirmed yet"),
    "bk_pl_y": ("Xem được", "Can view"),
    "bk_pl_n": ("Không xem được", "Cannot view"),
    "bk_m_note": (NOTE_VI, "Pins show an approximate position, not the exact address. Tap a home for details."),
}


def test_five_languages_carry_every_new_sentence_and_the_approved_ones_are_verbatim():
    keys = [k for k in share_text.TEXT["vi"] if k.startswith("bk_")]
    assert len(keys) >= 55
    for lang in share_text.LANGS:
        for key in keys:
            value = share_text.TEXT[lang].get(key)
            assert value and value.strip(), (lang, key)
            ph = lambda s: sorted(re.findall(r"\{(\w+)\}", s))
            assert ph(value) == ph(share_text.TEXT["vi"][key]), (lang, key)
    for key, (vi, en) in APPROVED.items():
        assert share_text.TEXT["vi"][key] == vi and share_text.TEXT["en"][key] == en
    assert len({share_text.TEXT[lang]["bk_add"] for lang in share_text.LANGS}) == 5


def test_every_language_renders_the_many_homes_page(w):
    token = w.link([w.home(), w.home()])
    for lang in share_text.LANGS:
        html = w.html(token, lang)
        assert share_text.TEXT[lang]["bk_add"] in html.replace("&#x27;", "'").replace("&quot;", '"')
        assert share_text.TEXT[lang]["bk_v_grid"] in html and share_text.TEXT[lang]["bk_m_note"].split(".")[0][:6] in html


def test_the_page_has_no_hex_colour_in_the_new_css_and_no_cdn():
    new = share.PAGE_CSS.split("BOOKALL + SMAP 08/12", 1)[1]
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", new)
    assert "http" not in new and "@import" not in new


# ------------------------------------------------------------------ browser side
pw = pytest.importorskip("playwright.sync_api")


@pytest.fixture(scope="module")
def site(w):
    import server
    from playwright.sync_api import sync_playwright
    srv = server.Server(("127.0.0.1", 0), server.Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%s" % srv.server_address[1]
    play = sync_playwright().start()
    browser = play.chromium.launch(headless=True)

    class Site:
        pass
    s = Site()
    s.base, s.browser = base, browser
    yield s
    browser.close()
    play.stop()
    srv.shutdown()
    srv.server_close()


@pytest.fixture
def page(site):
    ctx = site.browser.new_context(viewport={"width": 390, "height": 844}, has_touch=True, is_mobile=True, locale="vi-VN")
    pg = ctx.new_page()
    pg.set_default_timeout(5000)
    pg.errors = []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(site.base) else r.abort())
    yield pg
    ctx.close()


def open_page(site, page, token):
    page.goto(f"{site.base}/s/{token}")
    page.locator('.bk2-bm').first.wait_for(state="visible")


def fill_and_send(page, w, tomorrow=False):
    f = page.locator("#v-bk form")
    f.locator("input[name=name]").fill("Emma Wilson")
    f.locator("input[name=phone]").fill(w.phone())
    f.locator("[data-channel=zalo]").click()
    f.locator("input[name=consent]").check()
    if tomorrow:           # a day with every part of the day open, so a broker can fix 10:00 on it
        f.locator("[data-day]:not([data-band]):not([data-day-more])").nth(1).click()
    f.locator(".slots:not([hidden]) .slot:not([disabled])").first.click()
    f.locator("button[type=submit]").click()


def viewing_rows():
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        return conn.execute("SELECT id FROM viewings ORDER BY rowid").fetchall()


def test_add_by_bookmark_then_one_send_makes_one_viewing(w, site, page):
    a, b, c = w.home(), w.home(), w.home()
    token = w.link([a, b, c])
    open_page(site, page, token)
    assert page.locator("[data-bar-n]").inner_text() == "0 căn" and page.locator("[data-bar-pill]").inner_text() == "Đặt lịch xem"
    page.locator("[data-bar-pill]").click()
    assert "Chọn ít nhất một căn" in page.locator("[data-bk-toast]").inner_text()              # nothing picked: a line, no jump
    page.locator(f'#v-list .bk2-bm[data-bm="{a}"]').click()
    page.locator(f'#v-list .bk2-bm[data-bm="{c}"]').click()
    assert page.locator(f'#v-list .bk2-bm[data-bm="{a}"]').get_attribute("aria-pressed") == "true"
    assert page.locator(f'#v-list .bk2-bm[data-bm="{b}"]').get_attribute("aria-pressed") == "false"
    assert page.locator("[data-bar-n]").inner_text() == "2 căn"
    before = len(viewing_rows())
    bodies = []
    page.on("request", lambda r: bodies.append(r.post_data) if r.url.endswith("/book") else None)
    page.locator("[data-bk-sel-b]").click()
    page.locator("#v-bk").wait_for(state="visible")
    assert page.locator("[data-bk-tick]").count() == 2 and "(2/5)" in page.locator("[data-bk-homes-t]").inner_text()
    page.locator(f'[data-bk-tick="{c}"]').uncheck()
    assert "(1/5)" in page.locator("[data-bk-homes-t]").inner_text()
    page.locator(f'[data-bk-tick="{c}"]').check()
    fill_and_send(page, w)
    page.locator("#v-bk[data-sent]").wait_for()
    assert len(bodies) == 1 and f'"listing_ids":["{a}","{c}"]' in bodies[0].replace(" ", "")
    assert len(viewing_rows()) == before + 1
    assert set(vl.states_map(viewing_rows()[-1][0])) == {a, c}
    assert "Đã gửi yêu cầu cho 2 căn" in page.locator("#v-bk").inner_text()
    page.locator("[data-state=sent] [data-go=list]").click()
    card = page.locator("[data-bk-card=pending]")
    card.wait_for(state="visible")
    assert "Yêu cầu xem 2 căn" in card.inner_text() and card.locator(".chip").count() == 2
    assert page.locator(f'#v-list .bk2-bm[data-bm="{a}"]').get_attribute("aria-pressed") == "true"
    assert page.locator("[data-bk-bar]").is_hidden()          # selection was spent and a request exists: no bar
    assert page.errors == []
    # a returning renter sees the same card again (the codes live in localStorage)
    page.reload()
    page.locator("[data-bk-card=pending]").wait_for(state="visible")
    assert page.errors == []


def test_not_confirmed_after_two_awake_hours_shows_the_broker_contact_block(w, site, page):
    a, b = w.home(), w.home()
    token = w.link([a, b])
    open_page(site, page, token)
    page.locator(f'#v-list .bk2-bm[data-bm="{a}"]').click()
    page.locator(f'#v-list .bk2-bm[data-bm="{b}"]').click()
    page.locator("[data-bk-sel-b]").click()
    fill_and_send(page, w)
    page.locator("#v-bk[data-sent]").wait_for()
    with patch.object(vl, "awake_deadline", lambda t, seconds=7200: t - 1):
        page.reload()
        late = page.locator("[data-bk-card=late]")
        late.wait_for(state="visible")
    assert "Môi giới chưa xác nhận" in late.inner_text() and "2 căn" in late.inner_text()
    links = late.locator("a[data-contact]")
    assert links.count() >= 2 and links.first.get_attribute("href").startswith("tel:")
    assert late.locator("[data-g-cancel]").count() == 1
    assert page.locator("[data-bk-card=pending]").count() == 0
    assert page.errors == []


def test_confirmed_visit_shows_a_pill_for_each_home_and_the_fixed_time(w, site, page):
    a, b, c = w.home(), w.home(), w.home()
    token = w.link([a, b, c])
    open_page(site, page, token)
    for lid in (a, b, c):
        page.locator(f'#v-list .bk2-bm[data-bm="{lid}"]').click()
    page.locator("[data-bk-sel-b]").click()
    fill_and_send(page, w, tomorrow=True)
    page.locator("#v-bk[data-sent]").wait_for()
    vid = viewing_rows()[-1][0]
    out = write_core.confirm_viewing(BROKER, vid, source="web", hour="10:00", ok_listing_ids=[a, c])
    assert out["ok"], out
    page.reload()
    hero = page.locator("[data-bk-card=confirmed]")
    hero.wait_for(state="visible")
    text = hero.inner_text()
    assert "Đã hẹn xem · 2 trong 3 căn xem được" in text and "10:00" in text and "Môi giới Kevin Do đã xác nhận" in text
    assert hero.locator(".chip--open").count() == 2 and hero.locator(".chip--rented").count() == 1
    assert "Căn không xem được" not in text and "chủ nhà" not in text      # Khanh 08/12: only the state, never the reason
    off = hero.locator(".bk2-li.bk2-off")
    assert off.count() == 1 and "Không xem được" in off.inner_text()           # the declined home is greyed out, whole row
    assert page.evaluate("getComputedStyle(document.querySelector('.bk2-off img')).filter") == "grayscale(1)"
    assert hero.locator(".bk2-li:not(.bk2-off)").count() == 2
    assert page.errors == []


def test_grid_has_two_columns_and_a_pick_mark_on_every_open_home(w, site, page):
    ids = [w.home(), w.home(status="rented"), w.home(), w.home()]
    open_page(site, page, w.link(ids))
    page.locator("[data-view-set=grid]").click()
    cols = page.evaluate("getComputedStyle(document.querySelector('#v-list > .s2-rows')).gridTemplateColumns.split(' ').length")
    assert cols == 2
    assert page.locator("#v-list .bk2-bm").count() == 3 and page.locator("#v-list > .s2-rows .bk2-bm:visible").count() == 3
    page.locator(f'#v-list .bk2-bm[data-bm="{ids[0]}"]').click()
    assert page.locator(f'#v-list .bk2-bm[data-bm="{ids[0]}"]').get_attribute("aria-pressed") == "true"
    assert page.evaluate("location.hash") == ""               # the mark never opens the home
    page.reload()                                              # the mode and the pick survive a reload
    assert page.locator("#v-list").get_attribute("data-view") == "grid"
    assert page.locator(f'#v-list .bk2-bm[data-bm="{ids[0]}"]').get_attribute("aria-pressed") == "true"
    assert page.errors == []


def test_map_pins_open_the_home_and_show_what_was_picked(w, site, page):
    a, b = w.home(WARD), w.home({"building_name": "Aria Grand", "district": "Sơn Trà"})
    open_page(site, page, w.link([a, b]))
    page.locator(f'#v-list .bk2-bm[data-bm="{a}"]').click()
    page.locator("[data-view-set=map]").click()
    assert page.locator(".sm-pin").count() == 2
    assert page.locator(f'.sm-pin[data-pin="{a}"].saved').count() == 1 and page.locator(f'.sm-pin[data-pin="{b}"].saved').count() == 0
    assert page.locator("[data-sel-chip]:visible").count() == 1
    assert page.locator("#v-list > .s2-rows").is_hidden() and page.locator(".sm-note").inner_text() == NOTE_VI
    page.locator(".sm-pin").nth(1).click()
    page.locator("#v-can-2").wait_for(state="visible")
    assert page.errors == []


def test_the_page_works_when_local_storage_is_blocked(w, site, page):
    a, b = w.home(), w.home()
    page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})")
    open_page(site, page, w.link([a, b]))
    page.locator(f'#v-list .bk2-bm[data-bm="{a}"]').click()             # the pick lives in memory for the visit
    assert page.locator(f'#v-list .bk2-bm[data-bm="{a}"]').get_attribute("aria-pressed") == "true"
    page.locator("[data-view-set=grid]").click()
    page.locator("[data-bk-sel-b]").click()
    page.locator("#v-bk").wait_for(state="visible")
    assert page.locator("[data-bk-tick]").count() == 1
    assert page.errors == []


def test_the_list_has_no_cap_but_one_viewing_ticks_at_most_five(w, site, page):
    # M-MAUD 11/12 (Khanh «Tách lưu và đặt», thay «căn thứ 6 bị từ chối khi thêm»): danh sách xem không giới hạn; bước xác
    # nhận tích sẵn 5 căn thêm gần nhất, căn còn lại không tích; tích căn thứ 6 -> câu bk_max.
    ids = [w.home() for _ in range(6)]
    open_page(site, page, w.link(ids))
    for lid in ids:
        page.locator(f'#v-list .bk2-bm[data-bm="{lid}"]').click()
    assert page.locator(f'#v-list .bk2-bm[data-bm="{ids[5]}"]').get_attribute("aria-pressed") == "true"
    assert page.locator("[data-bar-n]").inner_text() == "6 căn"
    page.locator("[data-bar-pill]").click()
    page.locator("#v-bk").wait_for(state="visible")
    assert page.locator("[data-bk-homes-t]").inner_text() == "Các căn sẽ xem (5/5)"
    assert not page.locator(f'[data-bk-tick="{ids[0]}"]').is_checked() and page.locator(f'[data-bk-tick="{ids[5]}"]').is_checked()
    page.locator(f'[data-bk-tick="{ids[0]}"]').click()
    assert not page.locator(f'[data-bk-tick="{ids[0]}"]').is_checked()
    assert "tối đa 5 căn" in page.locator("[data-bk-toast]").inner_text()
    assert page.errors == []


def test_one_home_link_in_the_browser_books_through_the_confirm_step(w, site, page):
    # M-MAUD 11/12 (Khanh duyệt s-2/s-4): 1 nút đáy rộng hết khung, mở bước xác nhận (1/5), gửi xong -> màn D-7 + thẻ trạng thái
    a = w.home()
    page.goto(f"{site.base}/s/{w.link([a])}")
    book = page.locator("[data-bar-book]")
    book.wait_for(state="visible")
    assert page.locator("[data-bar-pill]").is_hidden() and page.locator('[data-form="book"]').count() == 0
    assert book.bounding_box()["width"] > 300
    book.click()
    page.locator("#v-bk").wait_for(state="visible")
    assert page.locator("[data-bk-homes-t]").inner_text() == "Các căn sẽ xem (1/5)"
    # M-MAUD 11/12 đêm: link 1 căn không có danh sách, nên nút quay lại ghi «‹ Chi tiết căn» và đưa về đúng trang chi tiết
    back = page.locator("#v-bk .backbar button")
    assert back.inner_text() == "‹ Chi tiết căn"
    back.click()
    page.locator("#v-can-1").wait_for(state="visible")
    assert page.locator("#v-bk").is_hidden()
    book.click()
    page.locator("#v-bk").wait_for(state="visible")
    fill_and_send(page, w)
    page.locator(".bk2-sentbox").wait_for(state="visible")
    assert page.locator(".bk2-sentbox h2").inner_text() == "Đã gửi yêu cầu cho 1 căn"
    page.locator("[data-sent-back]").click()
    page.locator("#v-can-1 [data-bk-card]").wait_for(state="visible")
    assert page.locator("[data-bk-bar]").is_hidden(), "căn đã có lịch: chỉ thẻ trạng thái như trước"
    assert page.errors == []


def test_glass_heart_on_the_photo_and_the_thin_bottom_bar_in_the_detail(w, site, page):
    a, b = w.home(), w.home()
    open_page(site, page, w.link([a, b]))
    assert "m19 21-7-4-7 4V5" in page.locator(f'#v-list .bk2-bm[data-bm="{a}"]').inner_html()   # MFIX 12/12 (Khanh): a bookmark again (reverses ICONSWAP 11/12 heart)
    bar = page.locator("[data-bk-bar]")
    assert bar.is_visible() and page.locator("[data-bar-pill]").inner_text() == "Đặt lịch xem"
    page.locator(".s2-lrow").first.click()
    page.locator("#v-can-1").wait_for(state="visible")
    heart = page.locator("#v-can-1 .bk2-bm.gl--d")
    assert heart.is_visible() and "blur" in page.evaluate("getComputedStyle(document.querySelector('#v-can-1 .gl--d')).backdropFilter")
    assert "Thêm các căn bạn thích" not in page.locator("#v-can-1").inner_text()
    # M-MAUD 11/12 (Khanh duyệt s-1): chi tiết có 2 nút không chia đều (nút phụ hẹp «Thêm vào danh sách» | «Đặt lịch xem»),
    # dòng «Danh sách xem · N căn» chỉ khi N >= 1 (thay thanh 1 nút có ô «Danh sách xem» bấm về danh sách)
    pill = page.locator("[data-bar-pill]")
    assert pill.inner_text() == "Thêm vào danh sách" and page.locator("[data-bar-line]").is_hidden()
    assert pill.bounding_box()["width"] < page.locator("[data-bar-book]").bounding_box()["width"]
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    bb = bar.bounding_box()
    assert abs((bb["y"] + bb["height"]) - 844) < 2 and bb["width"] >= 389 and bb["height"] < 130   # pinned, full width
    pill.click()
    assert pill.inner_text() == "Đã thêm ✓" and page.locator("[data-bar-line]").inner_text() == "Danh sách xem · 1 căn"
    assert heart.get_attribute("aria-pressed") == "true"
    page.go_back()
    page.locator("#v-list").wait_for(state="visible")
    assert page.locator("[data-bar-pill]").inner_text() == "Đặt lịch xem" and page.locator("[data-bar-n]").inner_text() == "1 căn"
    assert page.errors == []


@pytest.mark.parametrize("truenest_client", [False, True])
def test_sent_screen_carries_the_pages_own_broker_card(w, site, page, truenest_client):
    # Khanh 11/12 «Thẻ MG theo luật trang»: màn gửi xong (D-7) dùng ĐÚNG thẻ môi giới của trang (_broker_card, cùng
    # visible=share_contact_visible): link không gắn khách -> có số + nút liên hệ; khách TrueNest (PHONEGATE, nguồn
    # renter_bot) chưa chốt giờ -> chỉ tên.
    a, b = w.home(), w.home()
    kw = {}
    if truenest_client:
        kw["client_id"] = db.create_client(BROKER, name="Khách TrueNest", phone="0911222333", client_source="renter_bot")
    open_page(site, page, w.link([a, b], **kw))
    page.locator(f'#v-list .bk2-bm[data-bm="{a}"]').click()
    page.locator("[data-bar-pill]").click()
    page.locator("#v-bk").wait_for(state="visible")
    fill_and_send(page, w)
    page.locator(".bk2-sentbox").wait_for(state="visible")
    card = page.locator(".bk2-sentmb[data-broker-card]")
    assert card.is_visible() and "Kevin Do" in card.inner_text()
    if truenest_client:
        assert card.locator(".broker-b__phone").count() == 0 and card.locator("[data-contact]").count() == 0
    else:
        assert "0905 123 456" in card.locator(".broker-b__phone").inner_text()
        assert card.locator(".s2-rb").count() == 1
    assert page.errors == []


def test_back_label_of_the_confirm_step_names_the_detail_only_on_a_one_home_link(w):
    # M-MAUD 11/12 đêm: link nhiều căn vẫn «‹ Danh sách»; link 1 căn «‹ Chi tiết căn» (5 ngôn ngữ có câu)
    import re as _re
    one = share.render_share_page(w.link([w.home()]))[0]
    many = share.render_share_page(w.link([w.home(), w.home()]))[0]
    pick = lambda html: _re.search(r'id="v-bk".*?<div class="backbar"><button type="button" data-go="list">([^<]*)</button>', html, _re.S).group(1)
    assert pick(one) == "‹ Chi tiết căn" and pick(many) == "‹ Danh sách"
    for lang in ("vi", "en", "ko", "zh", "ru"):
        assert share_text.text(lang, "bk_back_one").startswith("‹ ")
