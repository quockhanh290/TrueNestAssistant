"""LABELS-KZR acceptance: phone line, Russian title and Russian counts.

ACCEPTANCE FILE (rule R21): Codex must not edit, rename, skip or xfail it.

Owner 23/10 (popup, Q4 merged into this lane): measured on main d6936a2,
  - every post ends "📞 0905 123 456 (Zalo/Call)" (post_template.py:204), so
    ko/zh/ru posts print the English word Call;
  - the ru title is "🏠 2 спальня квартира Сдаётся — ..." (post_template.py:133-134:
    bedrooms, type, then the rent word last, and the singular noun after 2);
  - the ru specs line repeats the singular noun: "🛏️ 2 спальня · 🛁 2 ванная"
    (post_template.py:117, 154, 156).
vi and en stay as they are (vi keeps "(Zalo/Call)", en keeps "(Zalo/Call)";
pinned by test_labels_kzr_vi_en_unchanged.py).
Spec: _spec_labels_kzr.md section J.

Posts are produced through POST /api/post/<id>/generate (webapp/server.py:317).
"""
import pytest

from kzr_harness import Harness, file_label, lines_of


LOC = "Toà A, An Hải, Sơn Trà"      # title location of kzr_harness BASE (full level)
PHONE_LINE = {"ko": "📞 0905 123 456 (Zalo/전화)",
              "zh": "📞 0905 123 456 (Zalo/电话)",
              "ru": "📞 0905 123 456 (Zalo/звонки)"}


@pytest.fixture
def h(monkeypatch, tmp_path):
    harness = Harness(monkeypatch, tmp_path)
    yield harness
    harness.close()


@pytest.mark.parametrize("lang", sorted(PHONE_LINE))
def test_phone_line_is_in_the_post_language(h, lang):
    uid = h.broker(92000 + sorted(PHONE_LINE).index(lang))
    text = h.web_post(uid, h.listing(uid, "apartment_full"), lang)
    assert lines_of(text)[-1] == PHONE_LINE[lang], text
    assert "Call" not in text, text


# (fixture, overrides, expected ru title before " — ").
# Form: "🏠 Сдаётся <type label> с <n> спальней|спальнями". The bedroom part is
# left out for studio, room and when bedrooms is empty. Instrumental case:
# "спальней" when n ends in 1 but not 11, otherwise "спальнями". Stored
# bedrooms are 0..10 (db/validate.py:261), so 1 is the only "спальней" case.
RU_TITLES = [
    ("apartment_full", {"bedrooms": 1}, "🏠 Сдаётся квартира с 1 спальней"),
    ("apartment_full", {"bedrooms": 2}, "🏠 Сдаётся квартира с 2 спальнями"),
    ("apartment_full", {"bedrooms": 3}, "🏠 Сдаётся квартира с 3 спальнями"),
    ("apartment_full", {"bedrooms": 5}, "🏠 Сдаётся квартира с 5 спальнями"),
    ("apartment_full", {"bedrooms": 10}, "🏠 Сдаётся квартира с 10 спальнями"),
    ("apartment_full", {"bedrooms": None}, "🏠 Сдаётся квартира"),
    ("house_empty", {"bedrooms": 4}, "🏠 Сдаётся дом с 4 спальнями"),
    ("villa_every_view_amenity", {"bedrooms": 4}, "🏠 Сдаётся вилла с 4 спальнями"),
    ("studio", {}, "🏠 Сдаётся студия"),
    ("room", {"bedrooms": 1}, "🏠 Сдаётся комната"),
    ("commercial", {}, "🏠 Сдаётся коммерческое помещение"),
]


@pytest.mark.parametrize("name,over,expected", RU_TITLES,
                         ids=[f"{n}-{o.get('bedrooms', 'x')}" for n, o, _e in RU_TITLES])
def test_russian_title_reads_rent_word_first_with_correct_case(h, name, over, expected):
    uid = h.broker(92100 + RU_TITLES.index((name, over, expected)))
    text = h.web_post(uid, h.listing(uid, name, **over), "ru")
    assert lines_of(text)[0] == f"{expected} — {LOC}", text


# Russian counting form (1 / 2-4 / 5-20, then by last digit except 11-14).
RU_SPECS = [
    (1, 1, "1 спальня", "1 ванная"),
    (2, 2, "2 спальни", "2 ванные"),
    (4, 3, "4 спальни", "3 ванные"),
    (5, 5, "5 спален", "5 ванных"),
    (10, 10, "10 спален", "10 ванных"),
]
# db/validate.py:257-262 limits bedrooms and bathrooms to 0..10, so 11-14 and
# 21+ cannot be stored; the spec still gives the full rule.


@pytest.mark.parametrize("bedrooms,bathrooms,bed_text,bath_text", RU_SPECS,
                         ids=[f"{b}-{w}" for b, w, _x, _y in RU_SPECS])
def test_russian_specs_line_uses_the_counting_form(h, bedrooms, bathrooms, bed_text, bath_text):
    uid = h.broker(92200 + bedrooms)
    text = h.web_post(uid, h.listing(uid, "apartment_full", bedrooms=bedrooms,
                                     bathrooms=bathrooms), "ru")
    specs = [line for line in lines_of(text) if "📐" in line]
    assert len(specs) == 1, text
    parts = specs[0].split(" · ")
    assert parts[0].startswith("🛏") and parts[0].endswith(" " + bed_text), parts
    assert parts[1] == "🛁 " + bath_text, parts
    assert parts[-1] == file_label("furnishing", "full", "ru"), parts


def test_korean_villa_title_uses_the_detached_villa_word(h):
    """Owner 23/10 (Q4): 빌라 alone also means a low-rise apartment block."""
    uid = h.broker(92300)
    text = h.web_post(uid, h.listing(uid, "villa_every_view_amenity"), "ko")
    title = lines_of(text)[0]
    assert file_label("property_type", "villa", "ko") == "단독 빌라"
    assert title.startswith("🏠 4 침실 단독 빌라 임대 — "), title
