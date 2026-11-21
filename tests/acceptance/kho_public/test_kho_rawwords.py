"""RAWWORDS 21/11: no raw field code ("east", "washer", "no") in the sentence on /kho or in the admin preview.
Red when someone adds a catalogue code (data/listing_codes.json) and forgets to translate it."""
import re
from pathlib import Path

import pytest

from kho_public_harness import db  # noqa: F401  (fixture)

import webapp.server  # noqa: E402,F401  (puts webapp/ on sys.path)
from listings import listing_codes  # noqa: E402
from webapp import kho_public  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
LANGS = ("vi", "en", "ko", "zh", "ru")
# enum fields the admin preview (pages-admin.js FIELD_WORDS) shows
ADMIN_FIELDS = ("balcony_direction", "view", "furnishing", "pet_policy", "foreigner_ok", "ev_policy", "lease_type",
                "property_subtype", "alley_info", "amenities")


def admin_words():
    src = (ROOT / "webapp/static/v2/pages-admin.js").read_text(encoding="utf-8")
    body = src[src.index("var FIELD_WORDS = {"):src.index("var WORD_VI")]
    out = {}
    for m in re.finditer(r"(\w+): \{([^{}]*)\}", body):
        out[m.group(1)] = dict(re.findall(r"(\w+): '([^']*)'", m.group(2)))
    return out


@pytest.mark.parametrize("field", kho_public.LABEL_FIELDS)
def test_every_catalogue_code_has_all_five_languages_for_kho(field):
    assert listing_codes.codes(field) and LANGS
    for code in listing_codes.codes(field):
        for lang in LANGS:
            text = listing_codes.label(field, code, lang)
            assert text and text != code, (field, code, lang)


def test_the_eight_balcony_directions_are_all_in_the_catalogue():
    from core.schema import BALCONY_DIRECTIONS
    assert set(listing_codes.codes("balcony_direction")) == set(BALCONY_DIRECTIONS)


def test_aliases_point_at_catalogue_codes_and_come_out_translated(db):
    assert kho_public.LABEL_ALIASES and all(kho_public.LABEL_ALIASES.values())
    for field, extra in kho_public.LABEL_ALIASES.items():
        for alias, target in extra.items():
            assert target in listing_codes.codes(field), (field, alias, target)
    for i, lang in enumerate(LANGS):
        body, status = kho_public.market_table({"lang": lang}, "9.9.9.%d" % i, path=db)
        assert status == 200
        for field, extra in kho_public.LABEL_ALIASES.items():
            for alias, target in extra.items():
                assert body["labels"][field][alias] == body["labels"][field][target] != alias, (lang, field, alias)


@pytest.mark.parametrize("field", ADMIN_FIELDS)
def test_every_catalogue_code_has_a_vietnamese_word_in_the_admin_preview(field):
    words = admin_words()
    assert field in words and listing_codes.codes(field), field
    for code in listing_codes.codes(field):
        assert words[field].get(code), (field, code)


def test_admin_words_for_the_codes_that_started_it():
    w = admin_words()
    assert w["balcony_direction"]["east"] == "Đông" and w["amenities"]["washer"] and w["pet_policy"]["no"]


def test_unknown_code_reads_as_words_not_a_raw_code():
    js = (ROOT / "webapp/static/kho/kho-data.js").read_text(encoding="utf-8")
    assert "replace(/_+/g, ' ')" in js
    adm = (ROOT / "webapp/static/v2/pages-admin.js").read_text(encoding="utf-8")
    assert "replace(/_+/g, ' ')" in adm and "FIELD_WORDS[key]" in adm
