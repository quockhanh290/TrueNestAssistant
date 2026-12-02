"""COMPARE spec section 9, 10, 12: five languages, the public bootstrap texts, the sale-bot buttons, the page map,
and the rules of the static files. No sentence is pinned (G10): existence, translation, slots, keywords."""
import json
import pathlib
import re

import pytest

from compare_harness import (L, LANGS, RENTER_TG, ROOT, ROUTE, SON_TRA, app, need, page_of, prod, rw, say)

SLOTS = dict(n=5, x=4, gap="500", date="01/11", beds=2, baths=2, name="Linh", price="11")
REQUIRED = """offer_title btn_offers offer_loading offer_empty offer_error_network offer_session_expired offer_retry
offer_view_brokers offer_view_compare offer_pill_brokers offer_pill_homes offer_pill_contacted offer_section_hint
offer_block_meta offer_fit offer_per_month offer_row_home offer_row_broker offer_row_price offer_row_fit offer_row_area
offer_row_size offer_row_rooms offer_row_deposit offer_row_furnishing offer_row_pets offer_row_available
offer_row_negotiate offer_legend_best offer_scroll_hint offer_confirm_title offer_confirm_body
offer_confirm_send offer_confirm_cancel offer_intent_saved offer_contacted_label offer_contact_hidden btn_home_detail
btn_unselect offer_gone_label offer_locked_closed offer_locked_expired offer_avail_now offer_avail_from
offer_avail_unknown offer_deposit_months offer_rooms offer_studio offer_broker_fallback offer_cheaper
offer_cheaper_short""".split()
PUBLIC_NEW = ("offer_title", "offer_loading", "offer_empty", "offer_error_network", "offer_session_expired", "offer_retry")
# RENTERUI2 gate r1 (09/11): generic labels the Offers/detail state screens and spec grid need before login.
RUI2_PUBLIC = ("renter_reopen_bot", "hub_open_bot", "offer_row_bedrooms", "offer_row_bathrooms")
OLD_PUBLIC = ("edit_loading", "edit_error_network", "edit_session_expired", "edit_empty", "edit_retry", "edit_title")
V2 = pathlib.Path(ROOT) / "webapp" / "static" / "v2"
VI_LETTERS = re.compile("[ăâđêôơưĂÂĐÊÔƠƯáàảãạấầẩẫậắằẳẵặéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]")


def test_every_kind_exists_in_all_five_languages():
    text = prod("renter.renter_text")
    kinds = need("renter.renter_text", "OFFER_KINDS")
    missing = [k for k in REQUIRED if k not in kinds]
    assert not missing, missing
    for kind in kinds:
        assert kind in text.KINDS, kind
        values = {lang: text.get(kind, lang, **SLOTS) for lang in LANGS}
        assert all(v and v.strip() for v in values.values()), kind
        assert not any("{" in v or "}" in v for v in values.values()), f"unfilled slot in {kind}"
        if kind not in ("offer_studio",):
            assert len(set(values.values())) >= 3, f"{kind} is not really translated"


@pytest.mark.parametrize("kind,slot", [("offer_fit", "x"), ("offer_cheaper", "gap"), ("offer_cheaper_short", "gap"),
                                       ("btn_schedule_n", "n"), ("offer_avail_from", "date")])
def test_the_slots_carry_the_value_in_every_language(kind, slot):
    text = prod("renter.renter_text")
    need("renter.renter_text", "OFFER_KINDS")
    need("renter.renter_text", "SCHEDULE_KINDS")
    for lang in LANGS:
        assert "98765" in text.get(kind, lang, **{**SLOTS, slot: "98765"}), (kind, lang)


def test_the_vietnamese_empty_sentence_does_not_promise_a_message_that_cb3_owns():
    value = say("offer_empty", "vi").lower()
    assert "đề xuất" in value
    assert "bot sẽ" not in value and "báo" not in value, "no proactive message exists in this lane"


def test_the_vietnamese_chips_and_button_say_what_the_sample_says():
    assert "môi giới" in say("offer_view_brokers", "vi").lower()
    assert "so sánh" in say("offer_view_compare", "vi").lower()
    assert "lịch" in say("btn_schedule_n", "vi", n=2).lower() and "2" in say("btn_schedule_n", "vi", n=2)
    assert "khớp" in say("offer_fit", "vi", x=4).lower() and "4/5" in say("offer_fit", "vi", x=4)


@pytest.mark.parametrize("lang", LANGS)
def test_the_screen_comes_in_the_language_of_the_request_not_of_telegram(app, rw, lang):
    rid, _, ids = rw.scene(lang=lang)
    page = page_of(app, rid)
    text = prod("renter.renter_text")
    assert page["request"]["language"] == lang
    assert page["texts"]["offer_title"] == text.get("offer_title", lang)
    home = page["homes"][0]
    assert home["price_vnd"] == 11_000_000
    assert home["price_text"] == text.money(11, lang, short=True)
    assert home["fit_text"] == text.get("offer_fit", lang, x=5)
    assert home["furnishing_text"] == prod("listings.listing_codes").label("furnishing", "full", lang)
    assert home["deposit_text"] == text.get("offer_deposit_months", lang, n=2)
    assert page["homes"][1]["pet_text"] == prod("listings.listing_codes").label("pet_policy", "allowed", lang)


def test_half_a_million_and_the_block_line_use_money(app, rw):
    rid, _, _ = rw.scene(lang="zh")
    page = page_of(app, rid)
    home = next(h for h in page["homes"] if h["price_vnd"] == 12_500_000)
    assert home["price_text"] == prod("renter.renter_text").money(12.5, "zh", short=True)
    linh = next(b for b in page["brokers"] if b["from_price_vnd"] == 11_000_000)
    assert prod("renter.renter_text").money(11, "zh", short=True) in linh["meta_text"]


def test_a_request_in_an_unknown_language_falls_back_to_english(app, rw):
    rid, _, _ = rw.scene()
    import sqlite3
    from contextlib import closing
    with closing(sqlite3.connect(rw.path)) as conn:
        conn.execute("UPDATE renter_requests SET language='de' WHERE id=?", (rid,))
        conn.commit()
    assert page_of(app, rid)["texts"]["offer_title"] == prod("renter.renter_text").get("offer_title", "en")


@pytest.mark.parametrize("lang", LANGS)
def test_public_bootstrap_keeps_the_six_old_keys_and_adds_the_screen(app, rw, lang):
    status, body = app.call("GET", "/api/renter/texts/" + lang)
    assert status == 200
    texts = body["texts"]
    text = prod("renter.renter_text")
    for key in OLD_PUBLIC:
        assert texts[key] == text.get(key, lang), "the edit screen depends on it"
    for key in PUBLIC_NEW:
        assert texts.get(key) and texts[key] == say(key, lang), key


def test_public_bootstrap_falls_back_to_english_for_an_unknown_code(app, rw):
    assert app.call("GET", "/api/renter/texts/de")[1]["texts"].get("offer_title") == say("offer_title", "en")


def test_public_bootstrap_stays_free_of_any_request_data(app, rw):
    rid, _, _ = rw.scene()
    assert page_of(app, rid)
    keys = set(app.call("GET", "/api/renter/texts/vi")[1]["texts"])
    assert keys == set(OLD_PUBLIC) | set(PUBLIC_NEW) | set(RUI2_PUBLIC), "only generic screen texts may be public"


# ---- sale bot buttons ------------------------------------------------------------------------------------------

def _offers(markup):
    return [b for row in markup.inline_keyboard for b in row
            if getattr(b, "web_app", None) and "/v3/offers/" in b.web_app.url]


@pytest.mark.parametrize("lang", LANGS)
def test_my_and_start_have_the_offers_button_of_the_sale_bot(rw, lang):
    feat = prod("renter.feat_renter")
    text = prod("renter.renter_text")
    rid = rw.request(lang=lang, bridge=False)
    for mine in (False, True):
        _, markup = feat._open_view(rw.rr(rid), lang, mine=mine)
        found = _offers(markup)
        assert len(found) == 1
        assert found[0].web_app.url.endswith("/v3/offers/" + rid) and found[0].text == text.get("btn_offers", lang)


def test_the_just_saved_message_has_it_too(rw):
    feat = prod("renter.feat_renter")
    rid = rw.request(bridge=False)
    _, markup = feat._saved_view(rid, "vi")
    # RENTERMSG2 (Khanh 02/12): no Compare offers on the saved message before any offer; it appears with the first one
    assert _offers(markup) == []
    from compare_harness import OTHER_TG
    rid = rw.scene(tg=OTHER_TG)[0]                       # another renter: one open request each
    _, markup = feat._saved_view(rid, "vi")
    assert len(_offers(markup)) == 1
    counts = [b for row in markup.inline_keyboard for b in row if str(getattr(b, "callback_data", "")).startswith("rb:nb:")]
    # LEADPRIO L6 (owner 2/11): the 3/5/10 broker count buttons are gone from the saved message.
    assert counts == [], "the broker count buttons are removed"


def test_edit_and_close_stay_where_they_were(rw):
    feat = prod("renter.feat_renter")
    rid = rw.request(bridge=False)
    _, markup = feat._open_view(rw.rr(rid), "vi", mine=True)
    first = markup.inline_keyboard[0]
    assert first[0].callback_data == "rb:close:" + rid and "/v3/request/" in first[1].web_app.url
    assert _offers(markup), "control: the new button exists, on its own row"
    assert all("/v3/offers/" not in (getattr(b.web_app, "url", "") if getattr(b, "web_app", None) else "") for b in first)


def test_the_broker_bot_files_are_not_touched():
    need("renter.renter_offers", "offers_page")
    for name in ("bot.py", "broker_clients/feat_match.py", "intake/feat_intake.py"):
        src = (pathlib.Path(ROOT) / name).read_text(encoding="utf-8")
        assert "renter_offers" not in src and "/offers/" not in src, name


# ---- the rules of the static files --------------------------------------------------------------------------------

def _page_js():
    path = V2 / "pages-offers.js"
    assert path.exists(), "pages-offers.js does not exist yet"
    return path.read_text(encoding="utf-8")


def _css():
    path = V2 / "offers.css"
    assert path.exists(), "offers.css does not exist yet"
    return path.read_text(encoding="utf-8")


def test_page_file_is_loaded_by_the_shell():
    _page_js()
    html = (V2 / "index.html").read_text(encoding="utf-8")
    assert "pages-offers.js" in html and "offers.css" in html


def test_no_hex_colour_anywhere_in_the_new_files():
    for src in (_page_js(), _css()):
        assert not re.findall(r"#[0-9a-fA-F]{3,8}\b", src)


def test_colours_only_through_tokens():
    src = _css()
    assert not re.search(r"\b(rgb|rgba|hsl|hsla)\(", src)
    assert not re.search(r"(^|[^-\w])(white|black)\b", src)
    assert "var(--acc-" in src or "var(--acc-" in _page_js(), "the initial uses the six accents"


def test_the_page_touches_no_fetch_telegram_or_location():
    src = _page_js()
    for word in ("fetch(", "XMLHttpRequest", "window.Telegram", "root.Telegram", "location.", "initData"):
        assert word not in src, word


def test_every_word_comes_from_the_server():
    assert not VI_LETTERS.search(_page_js()), "no Vietnamese letter in the page file"


def test_no_tab_bar_fab_or_own_back_button():
    src = _page_js().lower()
    for word in ("fab", "tabbar", "tab-bar", "btn-back", "data-back"):
        assert word not in src, word


def test_the_url_lives_only_in_api2():
    api2 = (V2 / "api2.js").read_text(encoding="utf-8")
    assert "/api/renter/offers/" in api2
    assert "/api/renter/offers" not in _page_js()
    for name in ("renterOffers", "renterOfferHome", "renterShortlist"):
        assert name in api2, name


def test_page_map_records_the_screen_and_the_three_tap_exception():
    doc = (pathlib.Path(ROOT) / "docs" / "design" / "navigation-2026-10-17.md").read_text(encoding="utf-8")
    assert "/v2/offers/" in doc and "o_<12hex>" in doc
    section = doc[doc.index("/v2/offers/"):]
    assert "3" in section and ("ngoại lệ" in section.lower() or "exception" in section.lower())
