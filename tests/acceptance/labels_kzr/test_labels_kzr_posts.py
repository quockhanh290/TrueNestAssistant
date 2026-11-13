"""LABELS-KZR acceptance: ko/zh/ru posts print the stored labels, no English.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Owner 23/10: posts in ko, zh and ru showed "Sea, City", "Pool, Gym,
Elevator", "Long term · Small pets only" (measured on main d6936a2: 15 of
the 42 ASCII words of the full ko post came from en labels). The labels come
from data/listing_codes.json, read when the post is built, with no AI and no
network (spec _spec_labels_kzr.md sections D and E).

Posts are produced through POST /api/post/<id>/generate (webapp/server.py:317)
and the bot button writegenlang (bot.py:1029), never by calling the formatter.
Frame words are read from post_template.FRAME (post_template.py:34-40) and the
line shapes follow post_template.py:164-171 and 196-200.
"""
import importlib

import pytest

from listings import listing_codes
from listings import post_template
from kzr_harness import (FIXTURES, KZR, Harness, allowed_text, ascii_words,
                         english_words, file_label, line_starting)


CASES = [(name, lang) for name in FIXTURES for lang in KZR]


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


def _uid(name, lang, base):
    return base + list(FIXTURES).index(name) * 10 + KZR.index(lang)


def _expect_stored_labels(text, name, lang):
    """Exact lines built from the stored labels (post_template.py:164-171,
    196-200; FRAME at post_template.py:37-39)."""
    p = FIXTURES[name]
    frame = post_template.FRAME[lang]
    title = text.split("\n")[0]
    ptype = file_label("property_type", p["property_type"], lang)
    assert ptype in title, f"title has no {lang} property type {ptype!r}: {title}"
    views = ", ".join(file_label("view", v, lang) for v in p["view"])
    expected_view = "🌅 " + views
    if p.get("balcony_direction"):
        expected_view += f" · {frame['balcony']} " + file_label(
            "balcony_direction", p["balcony_direction"], lang)
    assert line_starting(text, "🌅 ") == expected_view
    expected_amen = f"✨ {frame['amenities']}: " + ", ".join(
        file_label("amenities", a, lang) for a in p["amenities"])
    assert line_starting(text, "✨ ") == expected_amen
    terms = " · ".join(file_label(f, p[f], lang) for f in
                       ("lease_type", "pet_policy", "foreigner_ok", "ev_policy"))
    terms_line = line_starting(text, "📋 ")
    assert terms_line.endswith(" · " + terms), f"{terms_line!r} must end with {terms!r}"
    furn = file_label("furnishing", p["furnishing"], lang)
    specs = [line for line in text.split("\n") if "📐" in line]
    assert len(specs) == 1 and specs[0].endswith(" · " + furn), (specs, furn)


@pytest.mark.parametrize("name,lang", CASES)
def test_post_has_no_word_from_the_english_label_table(h, name, lang):
    uid = h.broker(_uid(name, lang, 94000))
    text = h.web_post(uid, h.listing(uid, name), lang)
    for kept in allowed_text(lang):      # brand words listed in the harness
        text = text.replace(kept, "")
    banned = english_words()
    left = [w for w in ascii_words(text) if w.lower() in banned]
    assert not left, f"{lang} post {name} still prints English label words {left}:\n{text}"


@pytest.mark.parametrize("name,lang", CASES)
def test_post_lines_use_the_labels_stored_in_the_code_table(h, name, lang):
    uid = h.broker(_uid(name, lang, 95000))
    text = h.web_post(uid, h.listing(uid, name), lang)
    _expect_stored_labels(text, name, lang)


@pytest.fixture
def sentinel_table():
    """Put marker labels in the loaded table, then rebuild post_template so
    a copy taken at import time also sees them; undo after and put back the
    original module objects, so modules that bound post_template tables at
    import (feat_write.PTYPE_KO and the other aliases) still share them."""
    mp = pytest.MonkeyPatch()
    saved = dict(vars(post_template))
    try:
        yield mp
    finally:
        mp.undo()
        for name in [k for k in vars(post_template) if k not in saved]:
            delattr(post_template, name)
        vars(post_template).update(saved)


@pytest.mark.parametrize("lang", KZR)
def test_post_reads_the_label_from_the_loaded_code_table(h, sentinel_table, lang):
    marks = {("view", "sea"): f"KZR-VIEW-{lang}",
             ("amenities", "gym"): f"KZR-AMEN-{lang}",
             ("lease_type", "long_term"): f"KZR-LEASE-{lang}"}
    for (group, code), mark in marks.items():
        sentinel_table.setitem(listing_codes.CODE_TABLE[group][code], lang, mark)
    importlib.reload(post_template)
    uid = h.broker(96000 + KZR.index(lang))
    text = h.web_post(uid, h.listing(uid, "apartment_full"), lang)
    assert line_starting(text, "🌅 ").startswith(f"🌅 KZR-VIEW-{lang}, "), text
    assert f", KZR-AMEN-{lang}, " in line_starting(text, "✨ "), text
    assert f" · KZR-LEASE-{lang} · " in line_starting(text, "📋 "), text


@pytest.mark.parametrize("lang", KZR)
def test_no_translation_ai_or_network_call_while_building_posts(h, lang):
    uid = h.broker(97000 + KZR.index(lang))
    for name in FIXTURES:
        web_text = h.web_post(uid, h.listing(uid, name), lang)
        bot_text = h.bot_post(uid, h.listing(uid, name), lang)
        _expect_stored_labels(web_text, name, lang)
        _expect_stored_labels(bot_text, name, lang)
    # translate.py spies (kzr_harness.TRANSLATE_SPIED); a fixture has no free
    # text, so the template needs no translation at all.
    assert h.translate_calls == [], h.translate_calls


@pytest.mark.parametrize("lang", KZR)
def test_bot_and_web_build_the_same_post_with_stored_labels(h, lang):
    uid = h.broker(98000 + KZR.index(lang))
    web_text = h.web_post(uid, h.listing(uid, "villa_every_view_amenity"), lang)
    bot_text = h.bot_post(uid, h.listing(uid, "villa_every_view_amenity"), lang)
    assert bot_text == web_text.strip()
    _expect_stored_labels(bot_text, "villa_every_view_amenity", lang)
