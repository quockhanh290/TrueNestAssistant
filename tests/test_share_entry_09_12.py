"""SHAREENTRY (Khanh 09/12/2026): the way from /s/<token> into the renter bot.

1. /start s_<token>: live token + broker not shut out by the group gate + under the broker's daily cap -> RENTERGATE pass;
   bad / expired / shut-out -> like a bare /start. The payload never holds a broker or listing id.
   TERMS8 (Điều 8.5): over the broker's daily cap the renter STILL gets the pass; only the source is not written.
2. The renter's source broker: a request made within 3 days of the last /s/ entry carries source_broker_id.
3. First round only: the source broker gets the lead before Premium (even when he is Free), is not held behind
   Premium, and reads the source sentence; everyone else is still invited (not exclusive).
4. /s/ draws the «Continue on Telegram» card in the five languages; the broker row hides when his /m/ does not open.
Run: python -m pytest tests/test_share_entry_09_12.py -q --timeout=120
"""
import datetime as dt
import os
import pathlib
import re
import shutil
import sys
import tempfile
import time
from unittest.mock import patch

import pytest

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "webapp"))
sys.path.insert(0, str(HERE / "acceptance" / "reqedit"))
from reqedit_harness import ADMIN, B1, B2, B3, RENTER_TG, rw  # noqa: E402,F401

from zoneinfo import ZoneInfo  # noqa: E402

VN = ZoneInfo("Asia/Ho_Chi_Minh")


def _daytime(w):
    w.clock.t = dt.datetime(2026, 12, 10, 10, 0, tzinfo=VN).timestamp()


def _page(w, broker):
    made = w.db.create_share_page(broker, [w.listings[broker]])
    return made["token"] if isinstance(made, dict) else made


# ----- 1. the gate ---------------------------------------------------------------------------------------------------

def test_valid_token_gives_the_broker_link_pass_and_a_bare_start_does_not(rw):
    from core import renter_gate
    from db import settings
    settings.set("RENTERGATE_MODE", 1, ADMIN, source="test")
    renter_gate.reset_state()
    w = rw
    w.lister(B1)
    token = _page(w, B1)
    stranger = 777001
    assert renter_gate.allowed(stranger, None) is False
    assert renter_gate.allowed(stranger, "s_" + token) is True
    assert renter_gate.allowed(stranger, None) is True, "the pass keeps him valid for good"
    assert renter_gate.has_pass(stranger)


@pytest.mark.parametrize("bad", ["s_", "s_zzzzzzzzzzzz", "s_" + "a" * 80, "s_12345", "s_1;DROP", "S_abc123456789"])
def test_bad_tokens_are_a_bare_start(rw, bad):
    from core import renter_gate
    from db import settings
    settings.set("RENTERGATE_MODE", 1, ADMIN, source="test")
    renter_gate.reset_state()
    rw.lister(B1)
    _page(rw, B1)
    assert renter_gate.allowed(777002, bad) is False
    assert not renter_gate.has_pass(777002)


def test_a_broker_id_is_not_a_token(rw):
    from db import share_entry
    rw.lister(B1)
    assert share_entry.grant(777003, "s_%d" % B1) is False
    assert share_entry.source_for(777003) is None


def test_expired_and_cancelled_pages_do_not_grant(rw):
    from db import share_entry
    w = rw
    w.lister(B1)
    token = _page(w, B1)
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("UPDATE share_pages SET expires_at=? WHERE token=?", (time.time() - 5, token))
        conn.commit()
    assert share_entry.grant(777004, "s_" + token) is False
    other = _page(w, B1)
    assert share_entry.grant(777004, "s_" + other) is True
    with closing(sqlite3.connect(w.path)) as conn:
        conn.execute("UPDATE share_pages SET cancelled_at=? WHERE token=?", (time.time(), other))
        conn.commit()
    assert share_entry.grant(777005, "s_" + other) is False


def test_a_broker_outside_the_test_group_does_not_grant(rw):
    from db import share_entry, group_status
    rw.lister(B1)
    token = _page(rw, B1)
    with patch.object(group_status, "renter_excluded", lambda path=None: {B1}):
        assert share_entry.grant(777006, "s_" + token) is False
    assert share_entry.grant(777006, "s_" + token) is True


def test_daily_cap_counts_new_renters_per_broker_only(rw):
    from db import settings, share_entry
    w = rw
    w.lister(B1)
    w.lister(B2)
    settings.set("SHARE_START_DAILY_CAP", 2, ADMIN, source="test")
    t1, t2 = _page(w, B1), _page(w, B2)
    now = time.time()
    assert share_entry.grant(1001, "s_" + t1, now=now)
    assert share_entry.grant(1002, "s_" + t1, now=now)
    assert share_entry.grant(1001, "s_" + t1, now=now + 5), "a renter already counted comes in again freely"
    assert share_entry.grant(1003, "s_" + t1, now=now) is True, "TERMS8 8.5: the third NEW renter still gets in ..."
    assert share_entry.source_for(1003, now=now) is None, "... but B1 is not his source (not notified first)"
    assert share_entry.source_for(1002, now=now) == B1
    assert share_entry.grant(1003, "s_" + t2, now=now), "another broker has his own count"
    assert share_entry.source_for(1003, now=now) == B2
    assert share_entry.grant(1004, "s_" + t1, now=now + 25 * 3600), "a day later the window has moved on"
    assert share_entry.source_for(1004, now=now + 25 * 3600) == B1


def test_over_cap_still_gets_the_pass_at_the_gate_but_no_source(rw):
    from core import renter_gate
    from db import settings
    settings.set("RENTERGATE_MODE", 1, ADMIN, source="test")
    settings.set("SHARE_START_DAILY_CAP", 1, ADMIN, source="test")
    renter_gate.reset_state()
    rw.lister(B1)
    token = _page(rw, B1)
    assert renter_gate.allowed(2001, "s_" + token) is True
    assert renter_gate.allowed(2002, "s_" + token) is True, "TERMS8 8.5: over the cap the renter still enters the bot"
    assert renter_gate.has_pass(2002)
    from db import share_entry
    assert share_entry.source_for(2001) == B1 and share_entry.source_for(2002) is None


def test_over_cap_request_has_an_empty_source_broker_id(rw):
    """TERMS8 8.5 end to end: the over-cap renter creates a request and source_broker_id stays empty."""
    from db import settings, share_entry
    w = rw
    _daytime(w)
    w.lister(B2)
    settings.set("SHARE_START_DAILY_CAP", 1, ADMIN, source="test")
    token = _page(w, B2)
    assert share_entry.grant(RENTER_TG + 5, "s_" + token, now=w.clock.t)
    assert share_entry.grant(RENTER_TG, "s_" + token, now=w.clock.t) is True
    rid = w.request(bridge=False)
    assert w.rr(rid)["source_broker_id"] is None


def test_setting_text_is_the_notified_first_meaning(rw):
    from db import settings
    spec = settings.REGISTRY["SHARE_START_DAILY_CAP"]
    assert spec.label == "Yêu cầu được báo trước qua trang /s/ mỗi ngày"
    assert "báo trước" in spec.help_vi and "vẫn vào bot" in spec.help_vi and "chờ duyệt" in spec.help_vi


def test_setting_is_registered_in_the_renter_group_default_20(rw):
    from db import settings
    spec = settings.REGISTRY["SHARE_START_DAILY_CAP"]
    assert (spec.type, spec.default, spec.group) == ("int", 20, "renter")
    assert settings.get("SHARE_START_DAILY_CAP") == 20


# ----- 2. the source on the request ---------------------------------------------------------------------------------

def test_request_carries_the_source_for_three_days_only(rw):
    from db import share_entry
    w = rw
    _daytime(w)
    w.lister(B2)
    token = _page(w, B2)
    assert share_entry.grant(RENTER_TG, "s_" + token, now=w.clock.t)
    rid = w.request(bridge=False)
    assert w.rr(rid)["source_broker_id"] == B2


def test_no_entry_no_source_and_an_old_entry_is_forgotten(rw):
    from db import share_entry
    w = rw
    _daytime(w)
    w.lister(B2)
    rid = w.request(bridge=False)
    assert w.rr(rid)["source_broker_id"] is None
    token = _page(w, B2)
    assert share_entry.grant(RENTER_TG + 1, "s_" + token, now=w.clock.t - 4 * 86400)
    assert share_entry.source_for(RENTER_TG + 1, now=w.clock.t) is None
    assert share_entry.source_for(RENTER_TG + 1, now=w.clock.t - 3.5 * 86400) == B2


def test_the_latest_page_wins(rw):
    from db import share_entry
    w = rw
    _daytime(w)
    w.lister(B1)
    w.lister(B2)
    assert share_entry.grant(RENTER_TG, "s_" + _page(w, B1), now=w.clock.t - 100)
    assert share_entry.grant(RENTER_TG, "s_" + _page(w, B2), now=w.clock.t - 50)
    assert share_entry.source_for(RENTER_TG, now=w.clock.t) == B2


# ----- 3. the first round ---------------------------------------------------------------------------------------------

def _entered(w, broker):
    from db import share_entry
    assert share_entry.grant(RENTER_TG, "s_" + _page(w, broker), now=w.clock.t)


def _setup(w, premium=(), free=(), source=None):
    _daytime(w)
    for uid in (*premium, *free):
        w.lister(uid)
    for uid in premium:
        w.db.set_tier(uid, "premium", days=30)
    if source:
        _entered(w, source)
    rid = w.request()
    return rid, w.mr_of(rid)


def test_a_free_source_broker_is_sent_before_premium(rw):
    from db import send_queue
    send_queue.OVERALL_PER_SECOND  # exists
    with patch.object(send_queue, "OVERALL_PER_SECOND", 1):
        _rid, mr = _setup(rw, premium=(B1,), free=(B2,), source=B2)
        bot = rw.bot()
        rw.send_ticks(bot, n=1)
        assert len(rw.texts_to(bot, B2)) == 1, "the source broker is the first one sent"
        assert rw.texts_to(bot, B1) == []
        rw.send_ticks(bot, n=3)
        assert len(rw.texts_to(bot, B1)) == 1, "not exclusive: Premium is invited too"


def test_without_a_source_premium_goes_first_as_before(rw):
    from db import send_queue
    with patch.object(send_queue, "OVERALL_PER_SECOND", 1):
        _rid, mr = _setup(rw, premium=(B1,), free=(B2,))
        bot = rw.bot()
        rw.send_ticks(bot, n=1)
        assert len(rw.texts_to(bot, B1)) == 1
        assert rw.texts_to(bot, B2) == []


def test_the_source_broker_is_not_held_behind_premium(rw):
    _rid, mr = _setup(rw, premium=(B1,), free=(B2, B3), source=B2)
    bot = rw.bot()
    rw.send_ticks(bot, n=1)
    assert len(rw.texts_to(bot, B1)) == 1
    assert len(rw.texts_to(bot, B2)) == 1
    assert rw.texts_to(bot, B3) == [], "an ordinary Free broker still waits for the Premium head start"
    rw.send_ticks(bot, n=6)
    assert len(rw.texts_to(bot, B3)) == 1


def test_only_the_source_broker_reads_the_source_sentence(rw):
    from db import share_entry
    _rid, mr = _setup(rw, premium=(B1,), free=(B2,), source=B2)
    mine = rw.lead_text(mr, B2)
    other = rw.lead_text(mr, B1)
    sentence = share_entry.source_note("bạn")
    assert sentence in mine
    assert share_entry.source_note("anh") not in other and "đầu tiên trong toàn hệ thống" not in other
    # the sentence is the approved meaning: seen the homes sent, wants more options, new request, first, send more
    for part in ("yêu cầu của khách TrueNest", "đến từ link", "đã xem các căn", "thêm lựa chọn", "yêu cầu mới", "đầu tiên trong toàn hệ thống", "gửi thêm căn"):
        assert part in sentence


def _cannot_receive(broker, why):
    from db import broker_terms
    real = broker_terms.can_receive_truenest_clients
    return patch.object(broker_terms, "can_receive_truenest_clients",
                        lambda b, now=None, path=None: (False, why) if b == broker else real(b, now=now, path=path))


@pytest.mark.parametrize("why", ["fee_overdue", "terms_missing"])
def test_a_source_broker_without_the_right_is_not_notified_first_8_12(rw, why):
    """TERMS8 Điều 8.12: overdue fee or terms not accepted = no «notified first»: no queue jump, no source sentence,
    and he is held behind Premium like every Free broker."""
    from db import send_queue, share_entry
    with _cannot_receive(B2, why):
        _rid, mr = _setup(rw, premium=(B1,), free=(B2, B3), source=B2)
        assert share_entry.request_source(mr) is None
        assert share_entry.source_eligible(B2) is False and share_entry.source_eligible(B3) is True
        assert "đầu tiên trong toàn hệ thống" not in rw.lead_text(mr, B2)
        bot = rw.bot()
        rw.send_ticks(bot, n=1)
        assert len(rw.texts_to(bot, B1)) == 1
        assert rw.texts_to(bot, B2) == [], "no longer sent ahead of Premium"
    # the right comes back by itself once the broker pays / agrees again
    assert share_entry.request_source(mr) == B2


def test_the_sentence_follows_the_brokers_pronoun_and_has_an_english_text(rw):
    from db import share_entry
    assert "anh gửi" in share_entry.source_note("anh") and "chị gửi" in share_entry.source_note("chị")
    assert share_entry.source_note("anh", "en").startswith("This is a TrueNest renter request")
    w = rw
    w.lister(B2)
    w.db.update_broker(B2, pronoun="chị")
    _daytime(w)
    _entered(w, B2)
    rid = w.request()
    assert "chị gửi" in w.lead_text(w.mr_of(rid), B2)


def test_no_source_sentence_without_a_source(rw):
    _rid, mr = _setup(rw, free=(B2,))
    assert "đầu tiên trong toàn hệ thống" not in rw.lead_text(mr, B2)


# ----- 4. the /s/ page ------------------------------------------------------------------------------------------------

BOT = "truenest_sale_testbot"


@pytest.fixture
def world(monkeypatch):
    tmp = tempfile.mkdtemp(prefix="tn_shareentry_")
    from core import config
    import db
    monkeypatch.setenv("RENTER_BOT_USERNAME", BOT)
    monkeypatch.setattr(config, "DB_PATH", os.path.join(tmp, "t.db"))
    db.init_db()
    db.get_or_create_broker(993101, "agentx", "Agent X")
    db.update_broker(993101, display_name="Hải Yến")
    parsed = {"bedrooms": 2, "bathrooms": 2, "area_m2": 60, "building_name": "TowerZ", "price_vnd": 9_000_000,
              "property_type": "apartment", "ward": "An Hải", "district": "Sơn Trà"}
    lid = db.create_listing(993101, raw_text="TowerZ", status="submitted", parsed=parsed)
    db.update_listing(lid, photo_urls=[f"/media/{lid}-0.jpg"])
    from db import share as share_db
    made = share_db.create_share_page(993101, [lid])
    token = made["token"] if isinstance(made, dict) else made
    yield {"token": token, "broker": 993101, "lid": lid}
    shutil.rmtree(tmp, ignore_errors=True)


def _render(token, lang):
    import share
    share._rate_hits.clear()
    html, status = share.render_share_page(token, requested_lang=lang)
    assert status == 200
    return html


def _open_m_page(broker, lid, slug="agentx"):
    import db
    from db import broker_page
    db.get_or_create_broker(broker, "agentx", "Agent X")
    db.set_tier(broker, "premium", days=30)       # /m/ is a Premium feature (s_stock)
    broker_page.get_or_create_page(broker)


def test_card_sits_at_the_end_with_both_buttons_and_the_browser_note(world):
    html = _render(world["token"], "vi")
    assert "data-tgs" in html
    assert f"https://t.me/{BOT}?start=s_{world['token']}" in html
    assert "Tiếp tục trên Telegram" in html and "Tạo yêu cầu thuê nhà" in html
    assert "Xem kho nhà TrueNest" not in html
    assert 'data-tgs-kho' not in html
    assert "Cần có Telegram. Chưa cài? Tải Telegram rồi quay lại bấm nút này." in html
    assert html.index("data-tgs>") < html.index('class="rt-foot"'), "the card comes right before the page foot"
    # the payload is only the token: no broker id, no listing id
    start = re.search(r"start=(s_[^\"&]+)", html).group(1)
    assert start == "s_" + world["token"]
    assert str(world["broker"]) not in start and world["lid"] not in start


def test_en_lines_and_no_card_without_a_renter_bot(world, monkeypatch):
    html = _render(world["token"], "en")
    for line in ("Continue on Telegram", "Tell us what you need",
                 "Save homes you like, get new matches and message your agent right in Telegram.",
                 "Telegram required. Don&#x27;t have it? Install Telegram, then come back and tap here."):
        assert line in html or line.replace("&#x27;", "&#39;") in html or line.replace("&#x27;", "'") in html, line
    monkeypatch.delenv("RENTER_BOT_USERNAME")
    assert "data-tgs" not in _render(world["token"], "en").replace("TGS_JS", "").split("<script>")[0]


def test_agent_row_shows_when_the_m_page_opens_and_hides_otherwise(world):
    from db import broker_page
    _open_m_page(world["broker"], world["lid"])
    page = broker_page.get_page(world["broker"])
    html = _render(world["token"], "vi")
    assert "data-tgs-agent" in html and f'href="/m/{page["slug"]}"' in html
    assert "Xem danh mục cho thuê của môi giới này" in html and "1 căn đang có" in html
    en = _render(world["token"], "en")
    assert "1 homes available" in en
    with patch.object(broker_page, "resolve_public", lambda slug, path=None: "not_found"):
        assert "data-tgs-agent" not in _render(world["token"], "vi")


def test_no_agent_row_when_the_broker_has_no_page_or_no_homes(world):
    assert "data-tgs-agent" not in _render(world["token"], "vi")      # no /m/ page row yet


def test_five_languages_carry_every_key_and_no_hex():
    from webapp import share_text
    keys = ("tgs_title", "tgs_sub", "tgs_agent", "tgs_agent_n", "tgs_btn_new", "tgs_note")
    for lang in share_text.LANGS:
        for key in keys:
            value = share_text.TEXT[lang].get(key)
            assert value and value != key, (lang, key)
        assert "{n}" in share_text.TEXT[lang]["tgs_agent_n"] and "{n}" not in share_text.TEXT[lang]["tgs_note"]
    assert share_text.TEXT["vi"]["tgs_agent"] != share_text.TEXT["en"]["tgs_agent"]
    import share
    css = share.PAGE_CSS[share.PAGE_CSS.index("SHAREENTRY"):]
    css = css[:css.index("BOOKALL + SMAP")]
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b", css), "colours only through tokens"


def test_in_telegram_the_button_opens_the_link_natively_and_the_note_goes(world):
    pw = pytest.importorskip("playwright.sync_api")
    import share
    html = _render(world["token"], "vi")
    card = html[html.index("<section class=\"tgs\""):]
    card = card[:card.index("</section>") + len("</section>")]
    page_html = f"<style>{share.PAGE_CSS}</style><html data-renter><body>{card}</body></html>"
    with pw.sync_playwright() as play:
        browser = play.chromium.launch(headless=True)
        try:
            for in_tg in (False, True):
                page = browser.new_page(viewport={"width": 390, "height": 844})
                page.set_content(page_html)
                page.evaluate("document.documentElement.setAttribute('data-renter','')")
                if in_tg:
                    page.evaluate("window.__opened=[];window.Telegram={WebApp:{initData:'query_id=x',"
                                  "isVersionAtLeast:function(){return true},"
                                  "openTelegramLink:function(u){window.__opened.push(u)}}};")
                page.evaluate(share.TGS_JS)
                note_visible = page.locator("[data-tgs-note]").is_visible()
                arrow_visible = page.locator("[data-tgs-arrow]").is_visible()
                if in_tg:
                    assert not note_visible and not arrow_visible
                    page.evaluate("document.querySelector('[data-tgs-tg]').click()")
                    assert page.evaluate("window.__opened") == [f"https://t.me/{BOT}?start=s_{world['token']}"]
                else:
                    assert note_visible and arrow_visible
                page.close()
        finally:
            browser.close()
