"""REGEN-B gate round 1: NEW tests for product bugs shown with a reproduction
(rule G1). ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or
xfail it; the gate removes each mark once its test passes.

G1  Vietnamese reasons of regenerate are readable text (no double-encoded
    UTF-8 such as "Ã" or "Ä‘") and carry no hard-coded pronoun.
G2  After "Tạo lại bài" the bot shows the post view again (spec D3): the new
    text plus the Copy and Sửa buttons, not a bare message with no buttons.
G3  One formatter: when a stored description translation is current, the
    regenerate function writes exactly what /generate writes for the same
    listing and setting (MUTATIONS "Must not happen": two formatters).
G4  A language skipped by the tier gate is not silent: the bot message and
    the mini app after the tap show the skipped reason.
G6  Tapping Tạo lại bài ends a pending post-edit step (spec E, like writeview).
G5  Brief item 4 corrected (REGEN-A-CLEAN gap): ko, zh and ru posts never
    contain the English bedroom code (1BR/2BR/3BR) or a raw listing code.
"""
import re

import pytest

import db
from regen_harness import (HAND_EDITED_ERROR, Harness, fake_translation, fold,
                           lines_of)

MOJIBAKE = re.compile("[ÃÄÆÅÂ][\u0080-ÿ‘-›]|á»|áº")


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _edit_ok(h, uid, lid, **fields):
    status, body = h.web_edit(uid, lid, fields)
    assert status == 200, (fields, status, body)


def _assert_leftover_rejected(h, uid):
    """D3 probe: Vietnamese leftovers make foreign generation fail closed."""
    h.translator = fake_translation
    probe = h.listing(uid)
    status, _body = h.web_generate(uid, probe, "en")
    assert status == 400
    assert db.get_saved_post(probe, "en") is None


def _clean_vi(text):
    assert text and not MOJIBAKE.search(text), text
    words = re.findall(r"\w+", fold(text))
    for w in ("anh", "chị"):
        assert w not in words, ("hard-coded pronoun", text)


def test_regenerate_reasons_are_readable_vietnamese_without_a_fixed_pronoun(h):
    uid = h.broker(56001)
    lid = h.listing(uid)
    status, body = h.web_regenerate(uid, lid)                 # no post yet
    assert status == 400, (status, body)
    _clean_vi(body.get("error_vi"))
    post = h.generated(uid, lid, "vi")
    assert h.web_save(uid, lid, "vi", post + "\n\nGọi trước 9h.")[0] == 200
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    status, body = h.web_regenerate(uid, lid)                 # hand edit
    assert status == 409 and body.get("error") == HAND_EDITED_ERROR, (status, body)
    _clean_vi(body.get("error_vi"))
    status, body = h.web("POST", f"/api/post/{lid}/regenerate", ["not", "an", "object"], uid)
    assert status == 400, (status, body)
    _clean_vi(body.get("error_vi"))


def test_bot_regenerate_shows_the_post_view_with_copy_and_edit(h):
    uid = h.broker(56002)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    _data, entries = h.bot_regenerate(uid, lid)
    last = entries[-1]
    assert lines_of(h.stored_posts(lid)["vi"])[1] in last["text"]
    texts = [t for t, _d, _w in h.buttons(last)]
    for label in ("Copy", "Sửa"):
        assert h.has_button(last, label), (label, texts)


def test_regenerate_writes_what_generate_writes_with_a_stored_translation(h):
    from db import translations
    uid = h.broker(56003, tier="pro")
    h.translator = fake_translation
    lid, twin = h.listing(uid), h.listing(uid)
    for x in (lid, twin):
        src = db.get_listing(x)["parsed"]["description"]
        assert src, "the harness listing must have a description"
        translations.save_translation(x, "en", src, "Stored AI translation.", provider="ai")
    h.generated(uid, lid, "en")
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    _edit_ok(h, uid, twin, price_vnd=16_000_000)
    assert "Stored AI translation." in h.generated(uid, twin, "en")
    status, body = h.web_regenerate(uid, lid)
    assert status == 200, (status, body)
    assert h.stored_posts(lid)["en"] == h.stored_posts(twin)["en"]


def test_bot_regenerate_tells_a_free_broker_which_language_was_skipped(h):
    uid = h.broker(56004)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    h.legacy_post(lid, {"vi": h.stored_posts(lid)["vi"], "ko": "🏠 한국어 옛 게시물"})
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    status, body = h.web_regenerate(uid, lid)
    # POSTLANG R-J: a legacy post without provenance needs explicit confirmation.
    assert status == 409 and body["error"] == HAND_EDITED_ERROR, body
    status, body = h.web_regenerate(uid, lid, confirm=True)
    assert status == 200 and body["skipped"], body
    reason = body["skipped"][0]["error_vi"]
    _edit_ok(h, uid, lid, price_vnd=17_000_000)
    _data, entries = h.bot_regenerate(uid, lid, "vi")
    ask = h.last_with_markup(entries)
    confirm = h.callback_for(ask, "Vẫn tạo lại")
    confirmed = h.tap(uid, confirm)
    assert any(fold(reason) in fold(e["text"]) for e in confirmed), [e["text"] for e in confirmed]


def test_regenerate_tap_ends_a_pending_post_edit_step(h):
    """Spec E: postregen and postregenok are wired like writeview in
    bot._LEAVE_STEP_PREFIXES, so text typed after the tap is not saved as a
    hand edit of the post that was just rebuilt."""
    uid = h.broker(56020)
    lid = h.listing(uid)
    h.generated(uid, lid, "vi")
    _edit_ok(h, uid, lid, price_vnd=16_000_000)
    view = h.bot_view(uid, lid, "vi")
    regen = h.callback_for(view, "Tạo lại bài")
    edit = h.callback_for(view, "Sửa")
    assert regen and edit, [t for t, _d, _w in h.buttons(view)]
    h.tap(uid, edit)                                   # the bot now waits for the new text
    h.tap(uid, regen)                                  # broker changes mind: rebuild instead
    rebuilt = h.stored_posts(lid)["vi"]
    assert lines_of(rebuilt)[1].startswith("💰 16.000.000đ/tháng"), rebuilt
    h.type_text(uid, "Nhắn em trước khi xem nhà.")
    assert h.stored_posts(lid)["vi"] == rebuilt

BEDROOM_CODE = re.compile(r"\b[1-9]\s?BR\b", re.IGNORECASE)
CODE_FIELDS = ("property_type", "furnishing", "view", "balcony_direction", "amenities",
               "lease_type", "pet_policy", "ev_policy")


def _codes(parsed):
    """Codes whose English label does not contain the code as a word (so a
    hit is the raw code, not an English label such as "EV allowed")."""
    from listings.listing_codes import label
    out = set()
    for field in CODE_FIELDS:
        value = parsed.get(field)
        for code in (value if isinstance(value, list) else [value]):
            if not (isinstance(code, str) and code.isascii() and code.strip()):
                continue
            en = str(label(field, code, "en") or "").lower()
            if not re.search(r"(?<![a-z_])" + re.escape(code.lower()) + r"(?![a-z_])", en):
                out.add(code)
    return out


@pytest.mark.parametrize("bedrooms", [1, 2, 3])
def test_ko_zh_ru_posts_never_carry_the_english_bedroom_code_or_raw_codes(h, bedrooms):
    """Corrected brief item 4 (REGEN-A-CLEAN gap). English titles keep 2BR by
    design (test_regen_template.py:73); ko, zh and ru never do. Green today;
    guards the gap left by REGEN-A (gate checked it turns red when 2BR or a raw
    furnishing code is put back into a ko/zh/ru line)."""
    from listings.post_template import build_post
    uid = h.broker(56010 + bedrooms, tier="pro")
    _assert_leftover_rejected(h, uid)
    h.translator = lambda _text, lang: f"Translated {lang}"
    lid = h.listing(uid, bedrooms=bedrooms)
    parsed = db.get_listing(lid)["parsed"]
    assert parsed.get("bedrooms") == bedrooms
    codes = _codes(parsed)
    assert len(codes) >= 3, codes                               # the probe has codes to find
    en = build_post(parsed, "en", None, None)
    assert BEDROOM_CODE.search(lines_of(en)[0]), en             # the probe can see 2BR
    for lang in ("ko", "zh", "ru"):
        built = build_post(parsed, lang, None, None)
        stored = h.generated(uid, lid, lang)
        for body in (built, stored):
            lines = lines_of(body)
            assert lines, (lang, body)
            assert not [ln for ln in lines if BEDROOM_CODE.search(ln)], (lang, lines)
            raw = [(c, ln) for c in sorted(codes) for ln in lines
                   if re.search(r"(?<![A-Za-z_])" + re.escape(c) + r"(?![A-Za-z_])", ln)]
            assert not raw, (lang, raw)
