"""MENUFIX item 3 (Khanh 10/11): in a foreign-language "Gửi khách" message, a highlight the broker typed
(not in the HIGHLIGHT_I18N catalog) uses the stored AI translation (db/translations.py highlights_json, the
same row /s/ reads in translate.listing_for_public_render) in the message language; with no usable stored
translation it stays folded (old behaviour). Catalog highlights keep the table. Catalog lookup ignores case.
No AI call while sending. Bot and web share one function, so they print the same line. vi is unchanged.

Today: db/send_message.py:261-263 -> highlight_i18n.translate_highlight (highlight_i18n.py:47-57): exact
case-sensitive table lookup, else fold_place_name. Spec section 3.

ACCEPTANCE FILE (rule R21): the coder must not edit, rename, skip or xfail anything here.
Real paths (R7): the bot send flow through bot.on_callback (send2client:start -> toggle -> done, client
language known), POST /api/send/preview on the real server, and db.send_message.build_client_message.
Stored translations are written with the real db.translations.save_content_translation.
"""
import pytest

import db
from db import send_message, translations
from mf_harness import (OWNER, Harness, composed_text, make_client, send_taps, sparkle_items,
                        sparkle_lines)

CATALOG = "View biển"          # highlight_i18n.py HIGHLIGHT_I18N key; en "Sea view"
CUSTOM_1 = "Hầm xe rộng"        # broker-typed, not in the catalog
CUSTOM_2 = "Gần Vincom"
HL = [CATALOG, CUSTOM_1, CUSTOM_2]

# Stored AI rows translate EVERY highlight (translate.py public content); the catalog item gets a
# deliberately different AI wording so the test can see which source won.
AI = {
    "en": ["Ocean outlook", "Spacious garage", "Near Vincom"],
    "ko": ["바다 전망 AI", "넓은 주차장", "빈컴 근처"],
    "zh": ["海景AI", "宽敞车库", "靠近Vincom"],
    "ru": ["вид на море ИИ", "просторный гараж", "рядом с Vincom"],
}


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _listing(h, highlights=HL):
    return h.listing(highlights=list(highlights))


def _store(lid, lang, translated, provider="ai", source=None):
    listing = db.get_listing(lid)
    src = source if source is not None else translations.public_source_content(listing)
    ok = translations.save_content_translation(
        lid, lang, src, {"description": "", "highlights": list(translated), "custom_amenities": []},
        provider=provider)
    assert ok, "fixture: save_content_translation refused the row"


def _message(lid, lang):
    return send_message.build_client_message({"name": "Ann"}, [db.get_listing(lid)], "anh", lang)


def _table(key, lang):
    from core.highlight_i18n import HIGHLIGHT_I18N
    return HIGHLIGHT_I18N[key][lang]


def test_mf3_en_custom_highlights_use_the_stored_translation(h):
    # blocks: M3.1 translate_highlight keeps folding custom items although a stored row exists.
    lid = _listing(h)
    _store(lid, "en", AI["en"])
    items = sparkle_items(_message(lid, "en"))
    assert items == ["Sea view", "Spacious garage", "Near Vincom"], items


def test_mf3_catalog_item_keeps_the_table_even_with_a_stored_row(h):
    # blocks: M3.2 replace the whole highlight list with the stored AI list (the /s/ way) - owner: catalog
    # items "vẫn dịch theo bảng như hiện nay".
    lid = _listing(h)
    _store(lid, "en", AI["en"])
    items = sparkle_items(_message(lid, "en"))
    assert "Ocean outlook" not in items and items[0] == _table(CATALOG, "en"), items


def test_mf3_en_without_stored_translation_keeps_the_fold(h):
    # must-stay (green on main): no row -> old behaviour, Vietnamese without marks.
    lid = _listing(h)
    assert sparkle_items(_message(lid, "en")) == ["Sea view", "Ham xe rong", "Gan Vincom"]


@pytest.mark.parametrize("lang", ["ko", "zh", "ru"])
def test_mf3_other_languages_use_their_own_stored_row(h, lang):
    # blocks: M3.3 always read the "en" row (or the first row found) whatever the message language.
    lid = _listing(h)
    for code in ("en", lang):
        _store(lid, code, AI[code])
    items = sparkle_items(_message(lid, lang))
    assert items == [_table(CATALOG, lang), AI[lang][1], AI[lang][2]], items


def test_mf3_language_without_its_own_row_does_not_borrow_another(h):
    # edge, must-stay: only an en row exists, the message is ko -> fold, never English inside a Korean message.
    lid = _listing(h)
    _store(lid, "en", AI["en"])
    items = sparkle_items(_message(lid, "ko"))
    assert items == [_table(CATALOG, "ko"), "Ham xe rong", "Gan Vincom"], items


def test_mf3_vi_message_is_unchanged_with_rows_stored(h):
    # must-stay: vi prints the broker's words exactly (send_message.py:239-241).
    lid = _listing(h)
    _store(lid, "en", AI["en"])
    assert sparkle_lines(_message(lid, "vi")) == ["✨ " + ", ".join(HL)]


def test_mf3_stale_row_is_not_used(h):
    # edge: the stored row was made for other highlights (content hash differs) -> content_stale -> fold,
    # same rule as /s/ (translate.py:537-544). blocks: M3.4 ignore content_stale.
    lid = _listing(h)
    _store(lid, "en", ["Old garage"], source={"description": "", "highlights": ["Hầm xe cũ"],
                                              "custom_amenities": []})
    items = sparkle_items(_message(lid, "en"))
    assert items == ["Sea view", "Ham xe rong", "Gan Vincom"], items


def test_mf3_stale_row_with_same_item_count_is_not_used(h):
    # edge (coordinator 10/11, after MENUFIX mutations: M3.4 survived because the stale test above also
    # trips the count rule): the stored row has the SAME number of items but was made for different
    # highlights (broker edited one) -> content_stale -> fold. blocks: M3.4 ignore content_stale.
    lid = _listing(h)
    stale_src = {"description": "", "highlights": ["View biển", "Hầm xe cũ", "Gần Vincom"],
                 "custom_amenities": []}
    _store(lid, "en", AI["en"], source=stale_src)
    items = sparkle_items(_message(lid, "en"))
    assert items == ["Sea view", "Ham xe rong", "Gan Vincom"], items


def test_mf3_free_provider_row_is_not_used(h):
    # edge: /s/ ignores rows from the free providers mymemory/lingva (translate.py:537-539); the message
    # follows the same rule. blocks: M3.5 drop the provider check.
    lid = _listing(h)
    _store(lid, "en", AI["en"], provider="mymemory")
    items = sparkle_items(_message(lid, "en"))
    assert items == ["Sea view", "Ham xe rong", "Gan Vincom"], items


def test_mf3_row_with_a_different_count_is_not_used(h):
    # edge (spec 3.3): AI returned fewer items than the source; positions cannot be trusted -> fold.
    # blocks: M3.6 zip a short list and give "Gần Vincom" the translation of another item.
    lid = _listing(h)
    _store(lid, "en", ["Ocean outlook", "Spacious garage"])
    items = sparkle_items(_message(lid, "en"))
    assert items == ["Sea view", "Ham xe rong", "Gan Vincom"], items


def test_mf3_catalog_lookup_ignores_case(h):
    # blocks: M3.7 keep HIGHLIGHT_I18N.get(raw) exact (highlight_i18n.py:53): "view biển" was folded.
    lid = _listing(h, ["view biển", "HỒ BƠI"])
    items = sparkle_items(_message(lid, "en"))
    assert items == ["Sea view", _table("Hồ bơi", "en")], items


def test_mf3_no_ai_call_while_building_the_message(h, monkeypatch):
    # owner: "Không gọi AI lúc gửi (chỉ đọc bản đã lưu)". blocks: M3.8 translate on the fly when a row is
    # missing or stale (translate_listing / schedule / provider call inside the message path).
    from ai import translate

    def forbid(*a, **k):
        raise AssertionError("AI/translation called while building the client message")

    lid = _listing(h)
    _store(lid, "en", AI["en"])
    for name in ("_anthropic", "_call_provider", "translate", "translate_listing",
                 "schedule_listing_translation", "translate_post"):
        monkeypatch.setattr(translate, name, forbid)
    assert sparkle_items(_message(lid, "en"))[1] == "Spacious garage"
    other = _listing(h, [CUSTOM_2])            # no row at all: still no call, folded
    assert sparkle_items(_message(other, "en")) == ["Gan Vincom"]


def test_mf3_bot_and_web_print_the_same_highlight_line(h):
    # Bot = web (feedback-bot-web-parity): the bot send flow (3 taps, client language en) and
    # POST /api/send/preview give the same "✨" line, with the stored translation.
    # blocks: M3.9 put the lookup in feat_sendclient / webapp only (one side keeps the fold).
    lid = _listing(h)
    _store(lid, "en", AI["en"])
    cid = make_client(language="en")
    bot_msg = composed_text(send_taps(h, cid, lid))
    assert bot_msg is not None, "bot flow produced no composed message"
    status, body = h.web("POST", "/api/send/preview", {"listing_ids": [lid], "client_id": cid})
    assert status == 200, body
    assert body.get("lang") == "en", body
    web_line = sparkle_lines(body.get("text"))
    assert sparkle_lines(bot_msg) == web_line, (bot_msg, body.get("text"))
    assert "Spacious garage" in web_line[0], web_line
