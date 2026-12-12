"""SASKQ UI (Khanh 08-09/12): the guest side of «Ask more about this home» on /s/<token>.

Server side (render_share_page on a temp database): one ask block per home that is not rented, the six chips, the
«from the listing» answers only from the home's own data, the five languages carry every sentence, no hex colour.
Browser side (real Chromium, 390 px, the real server + api_share_questions): a chip question posts the preset, free text posts
text, a contact in the text shows the server's line, 3 waiting questions lock the send button, an answered question shows
the answer + «Auto-translated», a network failure shows a line, and a page with blocked localStorage runs without error.
Nothing here writes to a real database (config.DB_PATH is a temp file)."""
import json
import os
import re
import shutil
import sqlite3
import sys
import tempfile
import threading
from contextlib import closing
from unittest.mock import patch

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "webapp"))

import test_flows  # noqa: E402,F401  (config reads the DB path at import time; same order as the other share suites)

from core import config  # noqa: E402
import db  # noqa: E402
import share  # noqa: E402
import api_share_questions as api  # noqa: E402
from db import share as share_db, share_questions as sq  # noqa: E402
from webapp import share_text  # noqa: E402

BROKER = 993001
WARD = {"ward": "An Hải", "district": "Sơn Trà"}


class World:
    def __init__(self):
        self.tmp = tempfile.mkdtemp(prefix="tn_saskq_ui_")
        self.patch = patch.object(config, "DB_PATH", os.path.join(self.tmp, "t.db"))
        self.patch.start()
        db.init_db()
        db.get_or_create_broker(BROKER, "broker", "Broker One")
        db.update_broker(BROKER, display_name="Kevin Do", phone="0905 123 456", zalo="0905123456")
        self.n = 0

    def close(self):
        self.patch.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def home(self, status="submitted", extra=None):
        self.n += 1
        parsed = dict({"bedrooms": 2, "bathrooms": 2, "area_m2": 60 + self.n, "building_name": f"Tower{self.n}",
                       "price_vnd": 9_000_000 + self.n * 500_000, "property_type": "apartment"}, **WARD)
        parsed.update(extra or {})
        lid = db.create_listing(BROKER, raw_text=f"Tower{self.n}", status=status, parsed=parsed)
        db.update_listing(lid, photo_urls=[f"/media/{lid}-0.jpg"])
        return lid

    def link(self, ids, **kw):
        return share_db.create_share_page(BROKER, ids, **kw)

    def html(self, token, lang=None):
        share._rate_hits.clear()
        out, status = share.render_share_page(token, requested_lang=lang)
        assert status == 200
        return re.sub(r"<(script|style)\b.*?</\1>", "", out, flags=re.S)


@pytest.fixture(scope="module")
def w():
    world = World()
    yield world
    world.close()


@pytest.fixture(autouse=True)
def _fresh_rate_counters():
    share._rate_hits.clear()
    share._invalid_rate_hits.clear()
    api.clear_rate()
    yield


def ask_block(html, lid):
    m = re.search(r'<section class="card-b card-pad sq" data-ask="%s".*?</section>' % re.escape(lid), html, re.S)
    return m.group(0) if m else ""


# ------------------------------------------------------------------ server side
def test_every_home_that_can_be_asked_has_the_block_and_a_rented_one_has_none(w):
    a, b = w.home(), w.home()
    gone = w.home(status="rented")
    html = w.html(w.link([a, b, gone]))
    assert ask_block(html, a) and ask_block(html, b)
    assert not ask_block(html, gone)
    block = ask_block(html, a)
    assert block.count("data-preset=") == 6
    for text in ("Hỏi thêm về căn", "Cọc mấy tháng?", "Khi nào vào ở được?", "Gửi câu hỏi",
                 "Gõ câu hỏi của bạn (tối đa 300 ký tự)", "Chọn câu hỏi hoặc tự gõ. Câu nào tin đăng đã có, bạn thấy câu trả lời ngay."):
        assert text in block, text
    assert 'maxlength="300"' in block and "data-sq-send" in block and " disabled" in block


def test_a_one_home_link_has_the_block_too_and_the_form_stays(w):
    a = w.home()
    html = w.html(w.link([a]))
    assert ask_block(html, a)
    assert 'data-form="book"' not in html and 'data-form="bookall"' in html   # M-MAUD 11/12: luồng đặt lịch chung


def test_quick_answers_come_only_from_the_home_data(w):
    full = w.home(extra={"deposit_months": 2, "min_lease_months": 6, "electricity_price": 3500, "water_price": 18000})
    bare = w.home()
    qa_full = json.loads(re.search(r'data-qa="([^"]*)"', ask_block(w.html(w.link([full])), full)).group(1)
                         .replace("&quot;", '"').replace("&#x27;", "'").replace("&amp;", "&"))
    assert qa_full["Q1"] == "Cọc 2 tháng"
    assert "6" in qa_full["Q2"] and "Q4" not in qa_full
    qa_bare = json.loads(re.search(r'data-qa="([^"]*)"', ask_block(w.html(w.link([bare])), bare)).group(1)
                         .replace("&quot;", '"').replace("&#x27;", "'").replace("&amp;", "&"))
    assert "Q1" not in qa_bare and "Q2" not in qa_bare and "Q3" not in qa_bare


def test_the_five_languages_carry_every_sentence(w):
    keys = [k for k in share_text.TEXT["vi"] if k.startswith("sq_")]
    assert len(keys) == 19
    ph = lambda s: sorted(re.findall(r"\{(\w+)\}", s))
    for lang in share_text.LANGS:
        for key in keys:
            value = share_text.TEXT[lang][key]
            assert value.strip(), (lang, key)
            assert ph(value) == ph(share_text.TEXT["vi"][key]), (lang, key)
    assert len({share_text.TEXT[lang]["sq_t"] for lang in share_text.LANGS}) == 5
    a = w.home()
    token = w.link([a])
    for lang in share_text.LANGS:
        html = w.html(token, lang).replace("&#x27;", "'")
        assert share_text.TEXT[lang]["sq_t"] in html and share_text.TEXT[lang]["sq_send"] in html, lang


def test_the_new_css_has_no_hex_colour_and_no_cdn():
    new = share.PAGE_CSS.split("SASKQ 09/12", 1)[1]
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
    pg.errors, pg.asks = [], []
    pg.on("pageerror", lambda e: pg.errors.append(str(e)))
    pg.on("request", lambda r: pg.asks.append(json.loads(r.post_data)) if r.url.endswith("/ask") else None)
    pg.route("**/*", lambda r: r.continue_() if r.request.url.startswith(site.base) else r.abort())
    yield pg
    ctx.close()


def open_home(site, page, token, lid=None, lang=None, many=False):
    page.goto(f"{site.base}/s/{token}" + (f"?lang={lang}" if lang else ""))
    if many:
        page.locator(f'.s2-lrow[data-lid="{lid}"]').first.click()
    sec = page.locator(f'[data-ask="{lid}"]')
    sec.wait_for(state="visible")
    return sec


def count_rows(token):
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        return conn.execute("SELECT COUNT(*) FROM share_questions WHERE token=?", (token,)).fetchone()[0]


def test_a_chip_question_posts_the_preset_and_shows_it_waiting(w, site, page):
    a = w.home()
    token = w.link([a])
    sec = open_home(site, page, token, a)
    send = sec.locator("[data-sq-send]")
    assert send.is_disabled()
    sec.locator('[data-preset="Q4"]').click()                       # no data about the fee -> no quick answer, send is on
    assert sec.locator(".sq-ans").count() == 0 and send.is_enabled()
    send.click()
    sec.locator(".sq-q").first.wait_for()
    assert page.asks == [{"listing_id": a, "preset": "Q4", "lang": "vi"}]
    assert sec.locator(".sq-ok").inner_text() == sq.words("vi", "sent")
    assert "Giá đã gồm phí quản lý chưa?" in sec.locator(".sq-q .q").first.inner_text()
    assert sec.locator(".sq-q .chip").first.inner_text() == "Đang chờ trả lời"
    assert re.search(r"Hôm nay \d\d:\d\d", sec.locator(".sq-q .when").first.inner_text())
    assert count_rows(token) == 1 and page.errors == []


def test_a_question_the_listing_answers_shows_the_card_and_still_asks_on_request(w, site, page):
    a = w.home(extra={"deposit_months": 2})
    token = w.link([a])
    sec = open_home(site, page, token, a)
    sec.locator('[data-preset="Q1"]').click()
    card = sec.locator(".sq-ans")
    assert "Theo tin đăng:" in card.inner_text() and "Cọc 2 tháng" in card.inner_text()
    assert sec.locator("[data-sq-send]").is_disabled()              # answered from the listing: nothing is sent
    card.locator("[data-sq-still]").click()
    assert sec.locator("[data-sq-send]").is_enabled() and sec.locator(".sq-ans").count() == 0
    sec.locator("[data-sq-send]").click()
    sec.locator(".sq-q").first.wait_for()
    assert page.asks[0]["preset"] == "Q1" and count_rows(token) == 1


def test_a_free_question_posts_text_and_counts_characters(w, site, page):
    a = w.home()
    token = w.link([a])
    sec = open_home(site, page, token, a)
    text = "Căn này có chỗ để xe máy trong nhà không?"
    sec.locator("[data-sq-text]").fill(text)
    assert sec.locator("[data-sq-cnt]").inner_text() == f"{len(text)}/300"
    sec.locator("[data-sq-send]").click()
    sec.locator(".sq-q").first.wait_for()
    assert page.asks == [{"listing_id": a, "text": text, "lang": "vi"}]
    assert sec.locator("[data-sq-text]").input_value() == ""


def test_a_phone_number_in_the_text_shows_the_servers_line(w, site, page):
    a = w.home()
    sec = open_home(site, page, w.link([a]), a)
    sec.locator("[data-sq-text]").fill("Gọi mình số 0905 123 456 nhé")
    sec.locator("[data-sq-send]").click()
    sec.locator("[data-sq-err]").filter(has_text="số điện thoại").wait_for()
    assert sec.locator("[data-sq-err]").inner_text() == sq.words("vi", "contact")
    assert sec.locator("[data-sq-text]").input_value() == "Gọi mình số 0905 123 456 nhé"   # the text stays to be fixed
    assert sec.locator("[data-sq-send]").is_enabled() and page.errors == []


def test_three_waiting_questions_lock_the_send_button(w, site, page):
    a = w.home()
    token = w.link([a])
    page_row = share_db.get_share_page(token, bump_view=False)
    ids = [sq.create(page_row, a, p, None, "vi")[0]["item"]["id"] for p in ("Q1", "Q2", "Q3")]
    page.add_init_script("localStorage.setItem('tn_ask_%s', %s)" % (token, json.dumps(json.dumps(ids))))
    sec = open_home(site, page, token, a)
    sec.locator(".sq-q").nth(2).wait_for()                           # read back with ids
    sec.locator("[data-sq-text]").fill("Một câu nữa")
    assert sec.locator("[data-sq-send]").is_disabled()
    assert sec.locator("[data-sq-lock]").inner_text() == share_text.TEXT["vi"]["sq_pending"] == sq.words("vi", "pending")
    assert page.asks == []


def test_a_fourth_question_from_another_device_gets_the_servers_409_line(w, site, page):
    a = w.home()
    token = w.link([a])
    page_row = share_db.get_share_page(token, bump_view=False)
    for p in ("Q1", "Q2", "Q3"):
        sq.create(page_row, a, p, None, "vi")                         # no ids in this browser: the page cannot know
    sec = open_home(site, page, token, a)
    sec.locator("[data-sq-text]").fill("Một câu nữa")
    sec.locator("[data-sq-send]").click()
    sec.locator("[data-sq-err]").filter(has_text="3 câu").wait_for()
    assert sec.locator("[data-sq-err]").inner_text() == sq.words("vi", "pending")
    assert sec.locator("[data-sq-send]").is_disabled() and count_rows(token) == 3


def test_an_answered_question_shows_the_answer_and_the_translation_label(w, site, page):
    a = w.home()
    token = w.link([a])
    page_row = share_db.get_share_page(token, bump_view=False)
    qid = sq.create(page_row, a, "Q5", None, "en")[0]["item"]["id"]
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE share_questions SET status='answered', answer_vi=?, answer_tr=?, answered_at=? WHERE id=?",
                     ("Được nuôi mèo nhỏ.", "Small cats are allowed.", 1_800_000_000.0, qid))
        conn.commit()
    page.add_init_script("localStorage.setItem('tn_ask_%s', %s)" % (token, json.dumps(json.dumps([qid]))))
    sec = open_home(site, page, token, a, lang="en")
    sec.locator(".sq-q .a").wait_for()
    a_box = sec.locator(".sq-q .a").inner_text()
    assert "Agent's answer:" in a_box and "Small cats are allowed." in a_box and "Auto-translated" in a_box
    assert "Được nuôi mèo nhỏ." not in a_box
    assert sec.locator(".sq-q .chip").first.inner_text() == "Answered"
    assert sec.locator("h2.sq-t").inner_text() == "Ask more about this home"


def test_an_untranslated_answer_shows_the_note_and_a_waiting_one_the_servers_status(w, site, page):
    a = w.home()
    token = w.link([a])
    page_row = share_db.get_share_page(token, bump_view=False)
    q1 = sq.create(page_row, a, "Q5", None, "en")[0]["item"]["id"]
    q2 = sq.create(page_row, a, "Q6", None, "en")[0]["item"]["id"]
    with closing(sqlite3.connect(config.DB_PATH)) as conn:
        conn.execute("UPDATE share_questions SET status='answered', answer_vi=?, answered_at=? WHERE id=?",
                     ("Được nuôi mèo nhỏ.", 1_800_000_000.0, q1))
        conn.execute("UPDATE share_questions SET ops_at=? WHERE id=?", (1_800_000_000.0, q2))
        conn.commit()
    page.add_init_script("localStorage.setItem('tn_ask_%s', %s)" % (token, json.dumps(json.dumps([q1, q2]))))
    sec = open_home(site, page, token, a, lang="en")
    sec.locator(".sq-q").nth(1).wait_for()
    text = sec.locator("[data-sq-list]").inner_text()
    assert sq.words("en", "untranslated") in text and "Được nuôi mèo nhỏ." in text
    assert sq.words("en", "noreply") in text


def test_a_network_failure_shows_a_line_and_the_text_stays(w, site, page):
    a = w.home()
    token = w.link([a])
    sec = open_home(site, page, token, a)
    page.route("**/ask", lambda r: r.abort())
    sec.locator("[data-sq-text]").fill("Có gửi xe không?")
    sec.locator("[data-sq-send]").click()
    sec.locator("[data-sq-err]").filter(has_text="Lỗi mạng").wait_for()
    assert sec.locator("[data-sq-err]").inner_text() == share_text.TEXT["vi"]["network"]
    assert sec.locator("[data-sq-text]").input_value() == "Có gửi xe không?" and sec.locator("[data-sq-send]").is_enabled()
    assert count_rows(token) == 0


def test_the_page_works_when_local_storage_is_blocked(w, site, page):
    a, b = w.home(), w.home()
    page.add_init_script("Object.defineProperty(window,'localStorage',{get(){throw new Error('blocked')}})")
    sec = open_home(site, page, w.link([a, b]), a, many=True)
    sec.locator('[data-preset="Q4"]').click()
    sec.locator("[data-sq-send]").click()
    sec.locator(".sq-q").first.wait_for()                            # the id lives in memory for the visit
    assert page.errors == []


def test_the_pinned_bar_and_the_heart_of_the_many_homes_page_are_untouched(w, site, page):
    a, b = w.home(), w.home()
    token = w.link([a, b])
    sec = open_home(site, page, token, a, many=True)
    assert page.locator(f'#v-can-1 .bk2-bm[data-bm="{a}"]').count() == 1
    assert page.locator("[data-bk-bar]").count() == 1
    assert sec.locator("[data-sq-send]").bounding_box()["height"] >= 44
    assert min(bx["height"] for bx in (c.bounding_box() for c in sec.locator("[data-preset]").all())) >= 44


# ------------------------------------------------------------------ 5 languages of the server lines + the state flag
def test_server_lines_exist_in_all_five_languages_with_the_same_placeholders():
    ph = lambda s: sorted(re.findall(r"\{(\w+)\}", s))
    assert set(sq.TEXT) == {"vi", "en", "ko", "zh", "ru"}
    for lang in ("ko", "zh", "ru"):
        assert set(sq.TEXT[lang]) == set(sq.TEXT["vi"]), lang
        for key, value in sq.TEXT[lang].items():
            assert value.strip() and ph(value) == ph(sq.TEXT["en"][key]), (lang, key)
    # the page's own words for the same states agree with the server's
    for lang in ("en", "ko", "zh", "ru"):
        assert share_text.TEXT[lang]["sq_pending"] == sq.words(lang, "pending"), lang
        assert share_text.TEXT[lang]["sq_wait"] == sq.words(lang, "waiting"), lang
    assert share_text.TEXT["vi"]["sq_wait"] == sq.words("vi", "waiting")


def test_the_item_carries_a_state_hint(w):
    a = w.home()
    token = w.link([a])
    row = share_db.get_share_page(token, bump_view=False)
    qid = sq.create(row, a, "Q1", None, "ko")[0]["item"]["id"]
    got = lambda: sq.list_items(token, "ko", ids=[qid])[0]

    def update(sql, *args):
        with closing(sqlite3.connect(config.DB_PATH)) as conn:
            conn.execute(sql, args)
            conn.commit()
    update("UPDATE share_questions SET status='sent_to_broker' WHERE id=?", qid)
    assert got()["state_hint"] == "waiting" and got()["status_text"] == sq.words("ko", "waiting")
    update("UPDATE share_questions SET ops_at=1800000000 WHERE id=?", qid)
    assert got()["state_hint"] == "stale" and got()["status_text"] == sq.words("ko", "noreply")
    for status, hint in (("broker_unreachable", "unreachable"), ("expired", "expired"), ("answered", "answered")):
        update("UPDATE share_questions SET status=?, answer_vi='x' WHERE id=?", status, qid)
        assert got()["state_hint"] == hint, status
