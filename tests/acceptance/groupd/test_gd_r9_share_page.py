"""GROUPD item R9 (and the page half of S5): the /s/ page speaks the link language.

ACCEPTANCE FILE (rule R21): written by the gate. Codex must not edit, rename,
skip or xfail these tests. Make them pass by changing product code only.

Measured on main 57668a7 (rule R8), POST /api/share {"lang": "en"} then GET
/s/<token> on the real server:
  - share_pages.lang is "en" (db/send_rules.py:146-149 writes it), but the page
    is <html lang="vi"> (webapp/share.py:961), the listing is localized with a
    fixed "vi" (webapp/share.py:916), and the page holds "Đặt lịch xem",
    "Báo tin sai", "Gửi yêu cầu", "Gọi ngay", "Còn trống";
  - there is no language switch ("Tiếng Việt" and "English" both absent);
    GET /s/<token>?lang=vi answers the same page;
  - PAGE_JS (webapp/share.py:766-883) holds Vietnamese strings (11 lines);
  - the booking replies are Vietnamese only (webapp/share.py:136-146, 977+);
  - the description fallback label is Vietnamese
    (db/translations.py:8 FALLBACK_LABEL).
Owner decision 19/10 (project-language-decisions-19-10): the link carries the
language chosen at send time; the page has a switch to the other four
languages. 21/10: the page never waits for a translation (stored one, else
Vietnamese description + label). Contract chosen in _spec_groupd.md part 3:
the switch is a plain link to the same page with ?lang=<code>, so a reload
keeps the choice and the stored link language never changes.
"""
import asyncio

import pytest

import db
from gd_harness import (OWNER, XF, Harness, html_lang, links, make_client,
                        public_get, public_post, script_text, share_lang,
                        vietnamese_words, visible_text)

VI_UI = ("Đặt lịch xem", "Báo tin sai", "Gửi yêu cầu", "Gọi ngay", "Còn trống")
NATIVE = {"vi": "Tiếng Việt", "en": "English", "ko": "한국어", "zh": "中文", "ru": "Русский"}
VI_DESC = "Căn hộ đẹp, gần biển, ban công rộng, yên tĩnh."
EN_DESC = "Bright apartment close to the beach with a wide balcony."
BUILDING = "Toa Lang"


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    harness.lid = harness.listing(building_name=BUILDING, description=VI_DESC)
    harness.lid2 = harness.listing(building_name="Toa Hai", description=VI_DESC, price_vnd=11_000_000)
    from db import translations, rawdesc
    for lid in (harness.lid, harness.lid2):
        rawdesc.mark_broker(lid)  # DESCSRC Khanh 08/11: this fixture text stands for a broker-typed description (confirmed)
        row = db.get_listing(lid)
        translations.save_translation(lid, "en", translations.public_source_text(row), EN_DESC)
    harness.cid = make_client(name="John Smith")
    import share as public_share         # webapp/share.py, as the server loads it
    public_share._rate_hits.clear()      # the per-IP limit is module state (share.py:36)
    yield harness
    harness.close()


def _share(h, lang, ids=None):
    s, body = h.web("POST", "/api/share", {"listing_ids": ids or [h.lid], "client_id": h.cid, "lang": lang})
    assert s == 200 and body.get("token"), body
    return body["token"]


def _page(h, token, query=""):
    s, html = public_get(h, f"/s/{token}{query}")
    assert s == 200, html[:300]
    return html


def _switch(html, token):
    """Language switch links as (href, native language name). Mau B (RENTERUI1): the switch is five round chips with the
    code (EN VI RU ZH KO) as visible text, and the native name lives in the link's aria-label; the meaning checked here
    is "each other language is offered once, under its own name"."""
    import html as _html
    import re
    found = []
    for tag in re.findall(r"<a\b[^>]*>", html):
        href = re.search(r'href="([^"]*)"', tag)
        label = re.search(r'aria-label="([^"]*)"', tag)
        if href and label and f"/s/{token}?lang=" in _html.unescape(href.group(1)):
            found.append((_html.unescape(href.group(1)), _html.unescape(label.group(1))))
    return found


# ---------------------------------------------------------------- English link
def test_control_link_language_is_stored(h):
    """Control (green on main): the send already stores the link language."""
    assert share_lang(_share(h, "en")) == "en"


def test_english_link_opens_an_english_page(h):
    html = _page(h, _share(h, "en"))
    assert html_lang(html) == "en", html_lang(html)
    text = visible_text(html)
    assert not [w for w in VI_UI if w in text], [w for w in VI_UI if w in text]
    assert vietnamese_words(text, allowed=(BUILDING, NATIVE["vi"])) == []


def test_english_page_script_has_no_vietnamese_text(h):
    """Booking and report texts shown by the page script are in the page language."""
    html = _page(h, _share(h, "en"))
    assert vietnamese_words(script_text(html)) == []


def test_english_page_shows_the_stored_translation(h):
    html = _page(h, _share(h, "en"))
    text = visible_text(html)
    assert EN_DESC in text, text[:1500]
    assert VI_DESC not in text
    from db import translations
    assert translations.FALLBACK_LABEL not in text


def test_english_compare_page_is_english_too(h):
    html = _page(h, _share(h, "en", [h.lid, h.lid2]))
    text = visible_text(html)
    assert html_lang(html) == "en"
    assert "So sánh" not in text and "Danh sách" not in text, text[:1500]
    assert vietnamese_words(text, allowed=(BUILDING, "Toa Hai", NATIVE["vi"])) == []


# ---------------------------------------------------------------- switch
def test_english_page_offers_the_other_four_languages_once_each(h):
    token = _share(h, "en")
    sw = _switch(_page(h, token), token)
    texts = sorted(t for _, t in sw)
    assert texts == sorted([NATIVE["vi"], NATIVE["ko"], NATIVE["zh"], NATIVE["ru"]]), sw


def test_switch_to_vietnamese_turns_the_whole_page_and_survives_reload(h):
    token = _share(h, "en")
    vi = [href for href, t in _switch(_page(h, token), token) if t == NATIVE["vi"]]
    assert len(vi) == 1, vi
    path = vi[0].split("sim.example.test")[-1]
    for _ in range(2):                       # open, then reload the same address
        s, html = public_get(h, path)
        assert s == 200 and html_lang(html) == "vi", (s, html_lang(html))
        text = visible_text(html)
        assert "Đặt lịch xem" in text and VI_DESC in text, text[:800]
        assert EN_DESC not in text
    assert share_lang(token) == "en"


def test_switching_does_not_change_the_link_itself(h):
    token = _share(h, "en")
    _page(h, token, "?lang=vi")
    assert html_lang(_page(h, token)) == "en"


def test_unknown_language_in_the_address_keeps_the_link_language(h):
    token = _share(h, "en")
    assert html_lang(_page(h, token, "?lang=xx")) == "en"


def test_korean_link_without_translation_shows_vietnamese_description_and_label(h):
    token = _share(h, "ko")
    html = _page(h, token)
    assert html_lang(html) == "ko"
    text = visible_text(html)
    assert VI_DESC in text, text[:800]
    assert not [w for w in VI_UI if w in text], [w for w in VI_UI if w in text]
    from db import translations
    assert translations.FALLBACK_LABEL not in text, "the label must be in the page language"
    assert sorted(t for _, t in _switch(html, token)) == sorted(
        [NATIVE["vi"], NATIVE["en"], NATIVE["zh"], NATIVE["ru"]])


def test_control_vietnamese_link_is_unchanged(h):
    html = _page(h, _share(h, "vi"))
    assert html_lang(html) == "vi"
    text = visible_text(html)
    # 5c1bbd54 (01/12): the pinned bar with the "Gọi ngay" text is gone; the call is the phone icon in the broker box
    # (a tel: link with the number as its aria-label), so the call is checked as a link, not as visible text.
    assert all(w in text for w in ("Đặt lịch xem", "Báo tin sai")), text[:800]
    assert 'data-action="call"' in html and 'href="tel:' in html, "the broker call link is missing"
    assert VI_DESC in text


# ---------------------------------------------------------------- replies
def _past_booking(lang=None):
    body = {"listing_id": None, "name": "John Smith", "phone": "0905123999",
            "preferred_date": "2026-01-02", "note": "", "consent": True}
    if lang:
        body["lang"] = lang
    return body


def test_booking_reply_on_an_english_page_is_english(h):
    token = _share(h, "en")
    body = _past_booking("en")
    body["listing_id"] = h.lid
    s, reply = public_post(h, f"/s/{token}/book", body)
    assert isinstance(reply, dict), reply
    msg = reply.get("message")
    assert msg and vietnamese_words(msg) == [], reply


def test_bad_input_reply_on_an_english_page_is_english(h):
    token = _share(h, "en")
    s, reply = public_post(h, f"/s/{token}/book", {"listing_id": h.lid, "name": "", "phone": "1", "lang": "en", "consent": True})
    assert s == 400, reply
    assert reply.get("message") and vietnamese_words(reply["message"]) == [], reply
    assert reply.get("error_vi"), reply                      # kept for old pages


def test_control_bad_input_reply_without_lang_stays_vietnamese(h):
    token = _share(h, "en")
    s, reply = public_post(h, f"/s/{token}/book", {"listing_id": h.lid, "name": "", "phone": "1", "consent": True})
    assert s == 400 and vietnamese_words(reply["error_vi"]), reply


def test_control_broker_notice_of_an_english_booking_stays_vietnamese(h):
    """Q4 commit 876f4aac: run send_tick before checking the broker's Vietnamese notice."""
    token = _share(h, "en")
    import datetime as dt
    day = (dt.date.today() + dt.timedelta(days=3)).isoformat()
    s, reply = public_post(h, f"/s/{token}/book", {"listing_id": h.lid, "name": "John Smith",
                                                   "phone": "0905123999", "preferred_date": day,
                                                   "contact_channel": "call", "band": "morning",  # UX-FIX2 §2: bắt chọn buổi
                                                   "lang": "en", "consent": True})
    assert s == 200, reply
    cursor = len(h.outbox)
    h.flush_outbox()
    from renter import feat_renter_dispatch
    asyncio.run(feat_renter_dispatch.send_tick(h.ctx(0)))
    sent = [e.get("text") or "" for e in h.outbox[cursor:] if e.get("chat_id") == OWNER]
    assert sent, [r["ntype"] for r in h.outbox_rows()]
    assert all(vietnamese_words(t) for t in sent if t), sent
