"""FURN-SEND gate round 1 tests (gate rule G1: added by the gate, not Codex).

Owner decision 23/10 (memory project-regen-decisions-23-10, spec
_spec_furn_send.md sections 1, 4 and 9): the client send message says the
furnishing with the words of the post in all five languages, in every
template that shows the furnishing; the /s/ page keeps "Đầy đủ / Cơ bản /
Trống" and broker screens keep their short words.

The round 0 tests call only the greet template with a named client and the
three exact codes. These tests close what they leave open:
  G1 viewing template and nameless recipient (MULTI templates, ceefb48);
     short template stays without a detail line (approved MULTI design).
  G2 a stored code with other casing or spaces (" Full ", "BASIC") reads
     the word the post prints for the same value; an unknown value passes
     through unchanged, as on main.
  G3 db/send_message.py holds no furnishing word of its own (spec N3).
  G4 GUARD: /s/ value, bot list line and bot pre-save summary keep their
     words (spec N6).
Each test is red under a mutation listed in the gate report.
"""
import io
import os

import pytest

from listings import listing_codes
from listings import post_template
from core import utils
from db import send_message
from webapp import share

LANGS = ("vi", "en", "ko", "zh", "ru")
CODES = ("full", "basic", "empty")
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.dirname(os.path.abspath(__file__)))))


def _parsed(code):
    return {"district": "Sơn Trà", "bedrooms": 2.0, "price_vnd": 9_000_000.0,
            "building_name": "GTOA", "area_m2": 60.0, "furnishing": code,
            "property_type": "apartment"}


def _furn_segments(msg):
    out = []
    for line in (msg or "").splitlines():
        if "📐" in line and "m², " in line:
            out.append(line.split("m², ", 1)[1].strip())
    return out


def _source_word(code, lang):
    """The word in the table the post reads (coordinator ruling 24/10):
    LANG_TABLES for vi and en, listing_codes.CODE_TABLE for ko, zh, ru."""
    if lang in ("vi", "en"):
        word = post_template.LANG_TABLES[lang]["furnishing"][code]
    else:
        word = listing_codes.CODE_TABLE["furnishing"][code][lang]
    return word.lower() if lang == "vi" else word


def _msg(code, lang, template, name):
    return send_message.build_client_message(
        {"name": name}, [{"parsed": _parsed(code)}], "chị", lang,
        template=template)


# ---------------------------------------------------------------- G1
@pytest.mark.parametrize("lang", LANGS)
def test_viewing_template_and_nameless_message_use_the_post_words(lang):
    for code in CODES:
        word = _source_word(code, lang)
        assert word in post_template.build_post(_parsed(code), lang), (lang, code)
        for template in ("greet", "viewing"):
            for name in ("Lan", ""):
                msg = _msg(code, lang, template, name)
                assert _furn_segments(msg) == [word], (lang, code, template, name, msg)


@pytest.mark.parametrize("lang", LANGS)
def test_short_template_still_has_no_furnishing_line(lang):
    words = [_source_word(c, lang) for c in CODES]
    for code in CODES:
        for name in ("Lan", ""):
            msg = _msg(code, lang, "short", name)
            assert "📐" not in msg, (lang, code, msg)
            assert not any(w in msg for w in words), (lang, code, msg)


# ---------------------------------------------------------------- G2
@pytest.mark.parametrize("lang", ["vi", "ko"])
@pytest.mark.parametrize("stored,code", [(" Full ", "full"), ("BASIC", "basic"),
                                         ("Empty", "empty")])
def test_stored_code_with_other_casing_reads_like_the_post(lang, stored, code):
    word = _source_word(code, lang)
    post = post_template.build_post(_parsed(stored), lang)
    assert word in post, (lang, stored, post)
    msg = _msg(stored, lang, "greet", "Lan")
    assert _furn_segments(msg) == [word], (lang, stored, msg)


@pytest.mark.parametrize("lang", LANGS)
def test_unknown_furnishing_value_passes_through_unchanged(lang):
    msg = _msg("semi", lang, "greet", "Lan")
    assert _furn_segments(msg) == ["semi"], (lang, msg)


# ---------------------------------------------------------------- G3
def test_send_message_source_holds_no_furnishing_word():
    path = os.path.join(_ROOT, "db", "send_message.py")
    src = io.open(path, encoding="utf-8").read()
    words = set()
    for code in CODES:
        for lang in LANGS:
            words.add(post_template.LANG_TABLES[lang]["furnishing"][code])
            words.add(listing_codes.CODE_TABLE["furnishing"][code][lang])
    words.update({"full nội thất", "nhà trống", "Cơ bản", "Trống"})
    found = sorted(w for w in words if w in src)
    assert found == [], found


# ---------------------------------------------------------------- G4 GUARD
def test_guard_share_page_value_keeps_short_words(monkeypatch):
    # the market box reads the database; it is not what this guard checks
    monkeypatch.setattr(share.market, "get_market_insight", lambda *a, **k: None)
    got = {}
    for code in CODES:
        facts = share._facts({"id": 1, "parsed": _parsed(code), "status": "available",
                              "photos": []}, 1)
        got[code] = facts["furnishing"]
    assert got == {"full": "Đầy đủ", "basic": "Cơ bản", "empty": "Trống"}, got


def test_guard_bot_list_line_and_summary_keep_short_words():
    assert utils._FURN_SHORT == {"full": "Full", "basic": "Cơ bản", "empty": "Trống"}
    want = {"full": "🛋️ Full NT", "basic": "🛋️ NT cơ bản", "empty": "🛋️ Trống"}
    for code in CODES:
        line = utils.listing_line({"parsed": _parsed(code), "view_count": 0,
                                   "status": "available", "created_at": None,
                                   "confirmed_at": None, "updated_at": None})
        assert want[code] in line, (code, line)
