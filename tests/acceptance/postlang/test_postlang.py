"""POSTLANG acceptance (round 0, gate rule G1; owner decisions 30/10/2026).

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.
Spec: .coord/postlang/_task_postlang.md. Everything is reached through real
paths (web server on a temporary port, bot.on_callback / bot.on_text with fake
Telegram objects); the translator is ONE fake at translate.translate, never a
real provider. Assertions check meaning (which text went where, what was
saved, which keys exist), not whole sentences (G10).

Contract keys that this file pins (all defined in the spec):
  generate failure : web 400 {"error": "translation_failed", "error_vi"}
  regenerate       : 200 {"regenerated", "skipped", "failed": [{"lang","error_vi"}]}
  PUT /api/post vi : 200 {"lang","langs","translated","kept","failed","notice_vi"}
  GET /api/post    : {"outdated", "vi_edit_pending"}
"""
import hashlib
import sys
import unicodedata
from pathlib import Path

import pytest

_REGEN = Path(__file__).resolve().parents[1] / "regen"
if str(_REGEN) not in sys.path:
    sys.path.insert(0, str(_REGEN))

import db  # noqa: E402
from ai import translate  # noqa: E402
from regen_harness import Harness, fold  # noqa: E402

VI_DESC = "Căn góc, thoáng, nội thất mới."
EN_DESC = "Bright corner unit with a sea view and new furniture."
VI_OF_EN_DESC = "Căn góc sáng sủa nhìn ra biển, nội thất mới."
KO_OF_EN_DESC = "바다 전망이 있는 밝은 코너 유닛"
RETRY = "thử lại"  # owner 30/10: "chưa dịch được, thử lại sau"


def ascii_fold(text):
    out = unicodedata.normalize("NFD", text.replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in out if not unicodedata.combining(c))


def viet_marks(text):
    """Count Vietnamese-only letters (tone marks, circumflex, breve, horn, d-stroke)."""
    nfd = unicodedata.normalize("NFD", text or "")
    count, base = 0, ""
    for c in nfd:
        if unicodedata.combining(c):
            # Cyrillic letters decompose too (й = и + U+0306), only Latin bases count.
            if ord(c) in (0x300, 0x301, 0x302, 0x303, 0x306, 0x309, 0x31B, 0x323) and base < "ɐ":
                count += 1
        else:
            base = c
            count += c in "đĐ"
    return count


def line_with(text, icon):
    hits = [ln for ln in text.split("\n") if ln.startswith(icon)]
    assert len(hits) == 1, (icon, text)
    return hits[0]


class FakeTranslator:
    """The only translation seam: translate.translate(text, target, source_lang)."""

    def __init__(self):
        self.calls = []  # (text, target_lang, source_lang)
        self.mode = "good"
        self.table = {(EN_DESC, "vi"): VI_OF_EN_DESC, (EN_DESC, "ko"): KO_OF_EN_DESC}

    def __call__(self, text, target_lang, source_lang="vi", *_a, **_k):
        self.calls.append((text, target_lang, source_lang))
        if self.mode == "none":
            return None
        if self.mode == "empty":
            return ""
        if self.mode == "blank":
            return "   "
        if self.mode == "raises":
            raise RuntimeError("provider down")
        if self.mode == "two_words":  # owner Q2: 1-2 Vietnamese words are accepted
            return "Nice unit near Sơn Trà beach"
        if self.mode == "three_words":  # owner Q2: 3 or more is a failed translation
            return "Nice unit near Mỹ Khê Sơn beach"
        if self.mode == "leftover":
            return "Bản dịch chưa xong. Căn góc rất thoáng, nội thất mới hoàn toàn, giá tốt."
        if (text, target_lang) in self.table:
            return self.table[(text, target_lang)]
        return f"{ascii_fold(text)} ({target_lang})"

    def sent(self, lang=None):
        return [c[0] for c in self.calls if lang is None or c[1] == lang]


@pytest.fixture
def pl(monkeypatch, tmp_path):
    h = Harness(monkeypatch, tmp_path)
    fake = FakeTranslator()
    monkeypatch.setattr(translate, "translate", fake)
    h.fake = fake
    h.clock = [1_900_000_000.0]
    monkeypatch.setattr(translate, "time", lambda: h.clock[0])
    yield h
    h.close()


def mk(h, uid=61001, tier="pro", **over):
    h.broker(uid, tier=tier)
    return uid, h.listing(uid, **over)


def gen_ok(h, uid, lid, lang):
    status, body = h.web_generate(uid, lid, lang)
    assert status == 200, (lang, status, body)
    return body["text"]


# ---- 1. description language (owner 30/10, item 7) ---------------------

def test_vi_post_gets_english_description_translated_to_vietnamese(pl):
    uid, lid = mk(pl, description=EN_DESC)
    text = gen_ok(pl, uid, lid, "vi")
    assert VI_OF_EN_DESC in text
    assert EN_DESC not in text
    assert (EN_DESC, "vi", "en") in pl.fake.calls  # source language is stated


def test_vi_post_does_not_translate_a_vietnamese_description(pl):
    uid, lid = mk(pl, description=VI_DESC)
    text = gen_ok(pl, uid, lid, "vi")
    assert VI_DESC in text
    assert pl.fake.sent("vi") == []


def test_en_post_keeps_an_english_description_untouched(pl):
    uid, lid = mk(pl, description=EN_DESC)
    text = gen_ok(pl, uid, lid, "en")
    assert EN_DESC in text
    assert EN_DESC not in pl.fake.sent()


def test_ko_post_translates_english_description_from_english_not_vietnamese(pl):
    uid, lid = mk(pl, description=EN_DESC)
    text = gen_ok(pl, uid, lid, "ko")
    assert KO_OF_EN_DESC in text
    assert (EN_DESC, "ko", "en") in pl.fake.calls


def test_vi_post_with_english_description_fails_cleanly_when_translation_fails(pl):
    uid, lid = mk(pl, description=EN_DESC)
    pl.fake.mode = "none"
    status, body = pl.web_generate(uid, lid, "vi")
    assert status == 400 and body["error"] == "translation_failed", body
    assert RETRY in fold(body["error_vi"])
    assert db.get_saved_post(lid, "vi") is None


# ---- 2. failed translation never saves (three sources) ------------------

FAIL_MODES = ["none", "empty", "blank", "raises", "leftover"]


@pytest.mark.parametrize("mode", FAIL_MODES)
def test_generate_foreign_post_saves_nothing_when_translation_fails(pl, mode):
    uid, lid = mk(pl, description=VI_DESC)
    pl.fake.mode = mode
    status, body = pl.web_generate(uid, lid, "en")
    assert status == 400 and body["error"] == "translation_failed", (mode, body)
    assert RETRY in fold(body["error_vi"])
    assert db.get_saved_post(lid, "en") is None
    assert db.get_saved_post_langs(lid) == []


def test_generate_with_nothing_to_translate_works_while_the_translator_is_down(pl):
    uid, lid = mk(pl, description="", highlights=None, amenities=["pool"])
    pl.fake.mode = "none"
    text = gen_ok(pl, uid, lid, "en")
    assert "Pool" in line_with(text, "✨")
    assert db.get_saved_post(lid, "en") == text


def _two_langs(pl, uid, lid):
    gen_ok(pl, uid, lid, "vi")
    gen_ok(pl, uid, lid, "en")
    return db.get_saved_post(lid, "vi"), db.get_saved_post(lid, "en")


@pytest.mark.parametrize("mode", FAIL_MODES)
def test_regenerate_keeps_the_old_foreign_post_when_translation_fails(pl, mode):
    uid, lid = mk(pl, description=VI_DESC)
    _vi_before, en_before = _two_langs(pl, uid, lid)
    status, _ = pl.web_edit(uid, lid, {"price_vnd": 16_000_000})
    assert status == 200
    pl.fake.mode = mode
    status, body = pl.web_regenerate(uid, lid)
    assert status == 200, body
    assert "en" not in body["regenerated"] and "vi" in body["regenerated"]
    assert [f["lang"] for f in body["failed"]] == ["en"]
    assert RETRY in fold(body["failed"][0]["error_vi"])
    assert db.get_saved_post(lid, "en") == en_before
    assert "16.000.000" in db.get_saved_post(lid, "vi")


@pytest.mark.parametrize("mode", FAIL_MODES)
def test_editing_vietnamese_keeps_the_old_foreign_post_when_translation_fails(pl, mode):
    uid, lid = mk(pl, description=VI_DESC)
    _vi, en_before = _two_langs(pl, uid, lid)
    pl.fake.mode = mode
    status, body = pl.web_save(uid, lid, "vi", "Bản sửa lần một")
    assert status == 200, body
    assert db.get_saved_post(lid, "vi") == "Bản sửa lần một"
    assert db.get_saved_post(lid, "en") == en_before  # not the Vietnamese fallback
    assert body["failed"] == ["en"] and body["translated"] == []
    assert RETRY in fold(body["notice_vi"])


def test_automatic_retranslation_is_not_retried_for_one_hour_after_a_failure(pl):
    uid, lid = mk(pl, description=VI_DESC)
    _two_langs(pl, uid, lid)
    pl.fake.mode = "none"
    pl.web_save(uid, lid, "vi", "Bản sửa lần một")
    n1 = len(pl.fake.calls)
    pl.web_save(uid, lid, "vi", "Bản sửa lần hai")
    assert len(pl.fake.calls) == n1  # failure key still active
    pl.clock[0] += 3601
    pl.web_save(uid, lid, "vi", "Bản sửa lần ba")
    assert len(pl.fake.calls) > n1  # key expired


def test_explicit_regenerate_ignores_the_one_hour_failure_key(pl):
    uid, lid = mk(pl, description=VI_DESC)
    _two_langs(pl, uid, lid)
    pl.fake.mode = "none"
    pl.web_save(uid, lid, "vi", "Bản sửa lần một")
    n1 = len(pl.fake.calls)
    status, _ = pl.web_regenerate(uid, lid, confirm=True)
    assert status == 200
    assert len(pl.fake.calls) > n1


# ---- 3. hand-edited foreign post survives a Vietnamese edit -----------

def test_vietnamese_edit_does_not_overwrite_a_hand_edited_english_post(pl):
    uid, lid = mk(pl, description=VI_DESC)
    _two_langs(pl, uid, lid)
    assert pl.web_save(uid, lid, "en", "My own English wording\n0905 123 456")[0] == 200
    pl.fake.calls.clear()
    status, body = pl.web_save(uid, lid, "vi", "Bản sửa lần một")
    assert status == 200
    assert db.get_saved_post(lid, "en") == "My own English wording\n0905 123 456"
    assert body["kept"] == ["en"] and body["translated"] == [] and body["failed"] == []
    assert pl.fake.calls == []  # no provider call is wasted on a kept language
    assert "Tạo lại" in body["notice_vi"]


def test_kept_english_post_is_flagged_until_the_broker_regenerates(pl):
    uid, lid = mk(pl, description=VI_DESC)
    _two_langs(pl, uid, lid)
    pl.web_save(uid, lid, "en", "My own English wording")
    assert pl.web_read(uid, lid, "en")[1]["vi_edit_pending"] is False
    pl.web_save(uid, lid, "vi", "Bản sửa lần một")
    assert pl.web_read(uid, lid, "en")[1]["vi_edit_pending"] is True
    assert pl.web_read(uid, lid, "vi")[1]["vi_edit_pending"] is False
    status, _ = pl.web_regenerate(uid, lid, confirm=True)
    assert status == 200
    body = pl.web_read(uid, lid, "en")[1]
    assert body["vi_edit_pending"] is False
    assert "My own English wording" not in body["text"]


def test_untouched_foreign_post_is_retranslated_on_every_vietnamese_edit(pl):
    uid, lid = mk(pl, description=VI_DESC)
    _two_langs(pl, uid, lid)
    for word, folded in (("một", "mot"), ("hai", "hai")):
        status, body = pl.web_save(uid, lid, "vi", f"Bản sửa lần {word}")
        assert status == 200 and body["translated"] == ["en"] and body["kept"] == []
        assert f"lan {folded}" in db.get_saved_post(lid, "en")
        # the translated post carries provenance, so the next round does not
        # mistake it for a hand edit
        meta = db.get_saved_post_meta(lid, "en")
        assert meta["built_text_hash"] == hashlib.sha256(
            db.get_saved_post(lid, "en").encode("utf-8")).hexdigest()


# ---- 4. posts saved before provenance existed ---------------------------

def test_foreign_post_saved_without_provenance_is_marked_outdated(pl):
    uid, lid = mk(pl, description=VI_DESC)
    pl.legacy_post(lid, {"vi": "Bài cũ", "en": "Old English post"})
    status, body = pl.web_read(uid, lid, "en")
    assert status == 200 and body["outdated"] is True


def test_post_with_provenance_and_unchanged_listing_is_not_outdated(pl):
    uid, lid = mk(pl, description=VI_DESC)
    gen_ok(pl, uid, lid, "en")
    assert pl.web_read(uid, lid, "en")[1]["outdated"] is False


# ---- 5. amenities outside the code table --------------------------------

def test_en_post_translates_a_free_text_amenity_and_keeps_table_ones(pl):
    uid, lid = mk(pl, description="", highlights=None,
                  amenities=["pool", "Hồ bơi vô cực"])
    text = gen_ok(pl, uid, lid, "en")
    line = line_with(text, "✨")
    assert "Pool" in line
    assert "Hồ bơi vô cực" not in line and viet_marks(line) == 0
    assert pl.fake.sent("en") == ["Hồ bơi vô cực"]  # table value is not sent


def test_vi_post_leaves_a_free_text_amenity_alone(pl):
    uid, lid = mk(pl, description="", highlights=None,
                  amenities=["pool", "Hồ bơi vô cực"])
    text = gen_ok(pl, uid, lid, "vi")
    assert "Hồ bơi vô cực" in line_with(text, "✨")
    assert pl.fake.calls == []


# ---- 6. place names: no diacritics, no "Đường", never translated ------

PLACES = {"street": "Đường Trần Hưng Đạo", "ward": "Mỹ An", "district": "Hải Châu",
          "building_name": "Tòa Sông Hàn"}


@pytest.mark.parametrize("lang", ["en", "ko", "zh", "ru"])
def test_foreign_post_writes_place_names_without_diacritics(pl, lang):
    uid, lid = mk(pl, description="", highlights=None, **PLACES)
    text = gen_ok(pl, uid, lid, lang)
    where = line_with(text, "📍")
    # (the ward is re-derived by the listing writer, so it is checked only by
    # the diacritics rule below and by the pure-function test)
    for expected in ("Tran Hung Dao", "Hai Chau"):
        assert expected in where, (lang, where)
    assert "Đường" not in where and "Duong" not in where and viet_marks(where) == 0
    assert "Hai Chau" in text.split("\n")[0]  # title location too
    assert "Song Han" in text.split("\n")[0]
    assert viet_marks(text) == 0, text
    sent = " ".join(pl.fake.sent())
    for name in ("Hải Châu", "Mỹ An", "Trần Hưng Đạo", "Hai Chau", "Song Han"):
        assert name not in sent  # names are never translated


def test_vietnamese_post_keeps_place_names_with_diacritics(pl):
    uid, lid = mk(pl, description="", highlights=None, **PLACES)
    text = gen_ok(pl, uid, lid, "vi")
    where = line_with(text, "📍")
    assert "Trần Hưng Đạo" in where and "Hải Châu" in where


def test_pure_template_function_applies_the_place_rule_without_a_translator():
    from listings.post_template import build_post
    parsed = {"price_vnd": 6_000_000, "primary_phone": "0905123456", "bedrooms": 1,
              "property_type": "apartment", **PLACES}
    text = build_post(parsed, "en", None, None)
    where = line_with(text, "📍")
    assert "Tran Hung Dao" in where and "My An" in where and "Hai Chau" in where
    assert viet_marks(text) == 0


# ---- 7. bot = web --------------------------------------------------------

def test_bot_and_web_generate_the_same_english_post(pl):
    uid = pl.broker(61010, tier="pro")
    a = pl.listing(uid, description=VI_DESC, **PLACES)
    b = pl.listing(uid, description=VI_DESC, **PLACES)
    web_text = gen_ok(pl, uid, a, "en")
    pl.bot_generate(uid, b, "en")
    assert db.get_saved_post(b, "en") == web_text
    assert viet_marks(web_text) == 0


@pytest.mark.parametrize("mode", FAIL_MODES)
def test_bot_and_web_refuse_the_same_way_when_generate_translation_fails(pl, mode):
    uid = pl.broker(61011, tier="pro")
    a = pl.listing(uid, description=VI_DESC)
    b = pl.listing(uid, description=VI_DESC)
    pl.fake.mode = mode
    status, body = pl.web_generate(uid, a, "en")
    assert status == 400 and body["error"] == "translation_failed"
    entries = pl.bot_generate(uid, b, "en")
    shown = " ".join(e["text"] for e in entries)
    assert body["error_vi"] in shown and RETRY in fold(shown)
    assert db.get_saved_post(a, "en") is None and db.get_saved_post(b, "en") is None


def test_bot_and_web_report_a_failed_regenerate_with_the_same_text(pl):
    uid = pl.broker(61012, tier="pro")
    a = pl.listing(uid, description=VI_DESC)
    b = pl.listing(uid, description=VI_DESC)
    for lid in (a, b):
        gen_ok(pl, uid, lid, "vi")
        gen_ok(pl, uid, lid, "en")
    en_a, en_b = db.get_saved_post(a, "en"), db.get_saved_post(b, "en")
    pl.fake.mode = "none"
    status, body = pl.web_regenerate(uid, a)
    assert status == 200 and [f["lang"] for f in body["failed"]] == ["en"]
    # A fresh post has no Tạo lại button, so press it the way a stale post would.
    entries = pl.tap(uid, f"postregen:{b}:vi")
    shown = " ".join(e["text"] for e in entries)
    assert body["failed"][0]["error_vi"] in shown
    assert db.get_saved_post(a, "en") == en_a and db.get_saved_post(b, "en") == en_b


def _bot_edit(pl, uid, lid, lang, text):
    pl.tap(uid, f"writeedit:{lid}:{lang}")
    return pl.type_text(uid, text)


def test_bot_and_web_report_a_vietnamese_edit_with_a_kept_hand_edit_the_same_way(pl):
    uid = pl.broker(61013, tier="pro")
    a = pl.listing(uid, description=VI_DESC)
    b = pl.listing(uid, description=VI_DESC)
    for lid in (a, b):
        gen_ok(pl, uid, lid, "vi")
        gen_ok(pl, uid, lid, "en")
        assert pl.web_save(uid, lid, "en", "My own English wording")[0] == 200
    status, body = pl.web_save(uid, a, "vi", "Bản sửa lần một")
    assert status == 200 and body["kept"] == ["en"]
    entries = _bot_edit(pl, uid, b, "vi", "Bản sửa lần một")
    shown = " ".join(e["text"] for e in entries)
    assert body["notice_vi"] in shown
    assert db.get_saved_post(b, "en") == "My own English wording"
    assert pl.web_read(uid, b, "en")[1]["vi_edit_pending"] is True


def test_bot_and_web_report_a_vietnamese_edit_with_failed_translation_the_same_way(pl):
    uid = pl.broker(61014, tier="pro")
    a = pl.listing(uid, description=VI_DESC)
    b = pl.listing(uid, description=VI_DESC)
    for lid in (a, b):
        gen_ok(pl, uid, lid, "vi")
        gen_ok(pl, uid, lid, "en")
    en_b = db.get_saved_post(b, "en")
    pl.fake.mode = "none"
    status, body = pl.web_save(uid, a, "vi", "Bản sửa lần một")
    assert status == 200 and body["failed"] == ["en"]
    entries = _bot_edit(pl, uid, b, "vi", "Bản sửa lần một")
    shown = " ".join(e["text"] for e in entries)
    assert body["notice_vi"] in shown and RETRY in fold(shown)
    assert db.get_saved_post(b, "en") == en_b


# ---- 8. owner Q2 (30/10): threshold is exactly 3 Vietnamese words ---------

def test_translation_with_two_vietnamese_words_is_accepted(pl):
    uid, lid = mk(pl, description=VI_DESC, highlights=None)
    pl.fake.mode = "two_words"
    status, body = pl.web_generate(uid, lid, "en")
    assert status == 200, body
    assert "Nice unit near Son Tra beach" in db.get_saved_post(lid, "en")


def test_translation_with_three_vietnamese_words_is_a_failure(pl):
    uid, lid = mk(pl, description=VI_DESC, highlights=None)
    pl.fake.mode = "three_words"
    status, body = pl.web_generate(uid, lid, "en")
    assert status == 400 and body["error"] == "translation_failed", body
    assert db.get_saved_post(lid, "en") is None


# ---- 9. owner Q1 (30/10): editing the Vietnamese listing description -------
# Untouched foreign posts are translated again; hand-edited ones are kept with
# the notice. Contract: edit_listing_field(..., "description", ...) result and
# the web PUT /api/listing response carry "post_sync" =
# {"translated", "kept", "failed", "notice_vi"} (same shape as the post edit).

NEW_DESC = "Căn góc mới sơn lại hoàn toàn"


def test_description_edit_translates_untouched_foreign_posts_again(pl):
    uid, lid = mk(pl, description=VI_DESC, highlights=None)
    _two_langs(pl, uid, lid)
    status, body = pl.web_edit(uid, lid, {"description": NEW_DESC})
    assert status == 200, body
    sync = body["post_sync"]
    assert sync["translated"] == ["en"] and sync["kept"] == [] and sync["failed"] == []
    en = db.get_saved_post(lid, "en")
    assert ascii_fold(NEW_DESC) in en and "noi that moi" not in en
    assert pl.web_read(uid, lid, "en")[1]["outdated"] is False


def test_description_edit_keeps_a_hand_edited_foreign_post_and_says_so(pl):
    uid, lid = mk(pl, description=VI_DESC, highlights=None)
    _two_langs(pl, uid, lid)
    pl.web_save(uid, lid, "en", "My own English wording")
    status, body = pl.web_edit(uid, lid, {"description": NEW_DESC})
    assert status == 200, body
    sync = body["post_sync"]
    assert sync["kept"] == ["en"] and sync["translated"] == []
    assert "Tạo lại" in sync["notice_vi"]
    assert db.get_saved_post(lid, "en") == "My own English wording"
    assert pl.web_read(uid, lid, "en")[1]["vi_edit_pending"] is True


def test_description_edit_with_failed_translation_keeps_the_old_foreign_post(pl):
    uid, lid = mk(pl, description=VI_DESC, highlights=None)
    _vi, en_before = _two_langs(pl, uid, lid)
    pl.fake.mode = "none"
    status, body = pl.web_edit(uid, lid, {"description": NEW_DESC})
    assert status == 200, body
    assert body["post_sync"]["failed"] == ["en"]
    assert RETRY in fold(body["post_sync"]["notice_vi"])
    assert db.get_saved_post(lid, "en") == en_before


def test_description_edit_through_the_shared_function_returns_the_same_sync(pl):
    from db import listing_rules
    uid, lid = mk(pl, description=VI_DESC, highlights=None)
    _two_langs(pl, uid, lid)
    result = listing_rules.edit_listing_field(uid, lid, "description", NEW_DESC, source="bot")
    assert result["ok"] and result["post_sync"]["translated"] == ["en"]
    assert ascii_fold(NEW_DESC) in db.get_saved_post(lid, "en")


# ---- 10. owner Q3 (30/10): posts saved without provenance -------------------

def test_legacy_vietnamese_post_without_provenance_is_not_marked_outdated(pl):
    uid, lid = mk(pl, description=VI_DESC)
    pl.legacy_post(lid, {"vi": "Bài cũ", "en": "Old English post"})
    assert pl.web_read(uid, lid, "vi")[1]["outdated"] is False
    assert pl.web_read(uid, lid, "en")[1]["outdated"] is True


def test_regenerate_over_posts_without_provenance_asks_first(pl):
    from db import listing_rules
    uid, lid = mk(pl, description=VI_DESC)
    pl.legacy_post(lid, {"vi": "Bài cũ", "en": "Old English post"})
    result = listing_rules.regenerate_posts(uid, lid)
    assert result["ok"] is False and result["kind"] == "hand_edited"
    assert set(result["langs"]) == {"vi", "en"}
    assert db.get_saved_post(lid, "en") == "Old English post"
    status, body = pl.web_regenerate(uid, lid, confirm=True)
    assert status == 200 and set(body["regenerated"]) == {"vi", "en"}
    assert db.get_saved_post(lid, "en") != "Old English post"


def test_bot_and_web_both_ask_before_regenerating_over_posts_without_provenance(pl):
    uid = pl.broker(61020, tier="pro")
    a = pl.listing(uid, description=VI_DESC)
    b = pl.listing(uid, description=VI_DESC)
    for lid in (a, b):
        pl.legacy_post(lid, {"vi": "Bài cũ", "en": "Old English post"})
    status, body = pl.web_regenerate(uid, a)
    assert status == 409 and body["error"] == "hand_edited" and "en" in body["langs"]
    _data, entries = pl.bot_regenerate(uid, b)
    last = pl.last_with_markup(entries)
    assert body["error_vi"] in last["text"]
    assert pl.has_button(last, "Vẫn tạo lại")
    assert db.get_saved_post(a, "en") == db.get_saved_post(b, "en") == "Old English post"
